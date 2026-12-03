"""Decision Layer demo: data generator (F3 decision engine, rule-based v0).

Writes one dataset in three forms so every screen and the map agree:
  js/data.js               -> window.DL_DATA for the website (works from file://)
  data/building_hours.csv  -> one row per building per hour, for an ArcGIS time-enabled layer
  data/buildings.csv       -> one row per building (points layer)

All buildings, prices, rates and program terms are illustrative.
Run:  python tools/generate_data.py
"""
import csv, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAY = "2026-07-22"
EVENT = range(14, 18)          # Con Ed event 2-6 pm
PRECOOL = (12, 13)             # shift hours before the event
PRICE = [42, 38, 36, 35, 37, 45, 62, 85, 110, 140, 175, 210, 260, 320, 390, 470, 540, 560, 480, 360, 240, 150, 90, 60]  # $/MWh, illustrative
TEMP = [79, 78, 77, 77, 77, 78, 80, 83, 86, 88, 90, 92, 93, 95, 96, 96, 95, 94, 92, 89, 86, 84, 82, 80]  # deg F
LL97_FINE = 268  # $ per tCO2e over the limit

SHAPE = {
    "multifamily": [.62, .58, .56, .55, .56, .60, .68, .74, .76, .78, .82, .86, .90, .93, .96, .98, 1.0, .99, .97, .92, .84, .76, .70, .65],
    "office":      [.35, .33, .32, .32, .33, .38, .50, .68, .85, .93, .97, .99, 1.0, 1.0, .99, .98, .95, .88, .72, .55, .45, .40, .37, .36],
}
W_PER_SQFT = {"multifamily": 1.9, "office": 3.2}

def eq(hvac, wh=0, ev=0, bat=0):
    out = [{"kind": "HVAC", "flexKW": hvac, "limit": "Indoor max 78°F"}]
    if wh: out.append({"kind": "Water heater", "flexKW": wh, "limit": "Tank min 120°F"})
    if ev: out.append({"kind": "EV chargers", "flexKW": ev, "limit": "Full by 7 am"})
    if bat: out.append({"kind": "Battery", "flexKW": bat, "limit": "Keep 20% reserve"})
    return out

# LL97 limits in tCO2e per sq ft (2024-29, 2030-34), approximate; check with an LL97 consultant
LIMITS = {"multifamily": (0.00675, 0.00407), "office": (0.00846, 0.00453)}
# id, name, type, neighborhood, lat, lon, tier, sqft, equipment, pledged, perf, emissions as a share of the 2024 limit
RAW = [
    ("B01", "Halsey Court", "multifamily", "Upper East Side", 40.7712, -73.9540, 2, 110000, eq(30, 8, 4, 8), 42, .96, 0.97),
    ("B02", "Mercer Lofts", "office", "SoHo", 40.7245, -74.0005, 2, 85000, eq(48, 0, 6, 0), 45, .94, 1.08),
    ("B03", "Tenth Avenue Studios", "office", "Chelsea", 40.7460, -74.0030, 2, 120000, eq(62, 0, 8, 12), 70, .97, 0.92),
    ("B04", "Riverside Terrace", "multifamily", "Upper West Side", 40.7930, -73.9750, 2, 95000, eq(26, 10, 0, 0), 30, .95, 0.95),
    ("B05", "Lenox Commons", "multifamily", "Harlem", 40.8080, -73.9450, 1, 80000, eq(22, 8, 0, 0), 25, .93, 0.58),
    ("B06", "Park and 36th", "office", "Murray Hill", 40.7480, -73.9780, 2, 140000, eq(70, 0, 0, 20), 80, .98, 1.05),
    ("B07", "Gramercy House", "multifamily", "Gramercy", 40.7370, -73.9850, 2, 70000, eq(20, 6, 4, 0), 26, .94, 0.9),
    ("B08", "Midtown Exchange", "office", "Midtown", 40.7560, -73.9830, 2, 160000, eq(80, 0, 10, 15), 90, .96, 1.02),
    ("B09", "Fort Washington Gardens", "multifamily", "Washington Heights", 40.8470, -73.9380, 1, 90000, eq(24, 9, 0, 0), 28, .92, 0.55),
    ("B10", "Pearl Street Offices", "office", "Financial District", 40.7060, -74.0080, 2, 100000, eq(52, 0, 6, 10), 60, .95, 1.06),
]

UPGRADES = {
    "multifamily": [
        {"year": 2026, "name": "Heat pump water heater", "t": 60, "note": "Before 2027: double electrification credit; also adds flexible load"},
        {"year": 2027, "name": "Smart thermostats and HVAC controls", "t": 45, "note": "Same controls the box uses for pre-cooling"},
        {"year": 2028, "name": "Lighting and ventilation upgrade", "t": 25, "note": "Common areas"},
        {"year": 2029, "name": "Heat pump conversion, phase 1", "t": 160, "note": "Biggest single cut before the 2030 limit"},
    ],
    "office": [
        {"year": 2026, "name": "Building management system tune-up", "t": 50, "note": "Same controls the box uses for curtailment"},
        {"year": 2027, "name": "LED retrofit and occupancy sensors", "t": 40, "note": "Tenant spaces and common areas"},
        {"year": 2028, "name": "Variable-speed drives on fans and pumps", "t": 55, "note": "Also deepens flexible load"},
        {"year": 2029, "name": "Heat pump conversion, phase 1", "t": 180, "note": "Biggest single cut before the 2030 limit"},
    ],
}

def stress(h):
    return "high" if PRICE[h] >= 350 else "medium" if PRICE[h] >= 150 else "low"

def decide(b, h, base):
    """Rule-based v0. Order: (override handled live in the app) -> event -> pre-event shift -> run."""
    hvac = next(e["flexKW"] for e in b["equipment"] if e["kind"] == "HVAC")
    if h in EVENT:
        delta = round(b["pledgedKW"] * b["perf"], 1)
        return "curtail", base - delta, delta, "Con Ed event 2–6 pm · pre-cooled 12–2 pm · within comfort limits"
    if h in PRECOOL:
        extra = round(hvac * .4, 1)
        return "shift", base + extra, -extra, "Pre-cooling now so the building can curtail at 2 pm"
    if h == 18:
        return "run", base, 0.0, "Event over · back to normal, slow ramp to avoid a rebound peak"
    return "run", base, 0.0, "Grid calm · run as usual" if stress(h) == "low" else "Grid busy · no event this hour · run as usual"

buildings, rows = [], []
for (bid, name, typ, hood, lat, lon, tier, sqft, equip, pledged, perf, share) in RAW:
    l24, l30 = round(sqft * LIMITS[typ][0]), round(sqft * LIMITS[typ][1])
    em = round(l24 * share)
    ups = [dict(u, t=round(u["t"] * sqft / 110000)) for u in UPGRADES[typ]]
    peak = sqft * W_PER_SQFT[typ] / 1000
    b = {"id": bid, "name": name, "type": typ, "hood": hood, "lat": lat, "lon": lon, "tier": tier, "sqft": sqft,
         "equipment": equip, "flexKW": sum(e["flexKW"] for e in equip), "pledgedKW": pledged, "perf": perf,
         "ll97": {"emissions": em, "limit2024": l24, "limit2030": l30, "fineRate": LL97_FINE,
                  "fineNow": max(0, em - l24) * LL97_FINE, "fine2030": max(0, em - l30) * LL97_FINE,
                  "upgrades": ups}}
    hours = []
    for h in range(24):
        base = round(peak * SHAPE[typ][h], 1)
        state, actual, delta, reason = decide(b, h, base)
        earned = round(max(delta, 0) / 1000 * PRICE[h], 2)
        hr = {"h": h, "state": state, "base": base, "actual": round(actual, 1), "delta": round(delta, 1), "reason": reason, "earned": earned}
        hours.append(hr)
        rows.append({"buildingId": bid, "name": name, "lat": lat, "lon": lon, "hour": h, "timestamp": f"{DAY}T{h:02d}:00:00",
                     "state": state, "baselineKW": base, "actualKW": hr["actual"], "deltaKW": hr["delta"], "reason": reason, "earnedUSD": earned})
    b["hours"] = hours
    buildings.append(b)

grid = [{"h": h, "price": PRICE[h], "tempF": TEMP[h], "stress": stress(h), "event": h in EVENT} for h in range(24)]
data = {"day": DAY, "eventStart": min(EVENT), "eventEnd": max(EVENT) + 1, "grid": grid, "buildings": buildings,
        "rates": {"reservationPerKWMonth": 22, "ownerShare": 0.7, "summerMonths": 5}}

os.makedirs(os.path.join(ROOT, "js"), exist_ok=True)
os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
with open(os.path.join(ROOT, "js", "data.js"), "w", encoding="utf-8") as f:
    f.write("/* Generated by tools/generate_data.py — do not edit by hand. Illustrative data. */\n")
    f.write("window.DL_DATA = " + json.dumps(data, ensure_ascii=False) + ";\n")
with open(os.path.join(ROOT, "data", "building_hours.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
with open(os.path.join(ROOT, "data", "buildings.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["buildingId", "name", "type", "neighborhood", "lat", "lon", "tier", "sqft", "flexKW", "pledgedKW", "emissions_tCO2e", "limit2024", "limit2030"])
    for b in buildings:
        w.writerow([b["id"], b["name"], b["type"], b["hood"], b["lat"], b["lon"], b["tier"], b["sqft"], b["flexKW"], b["pledgedKW"],
                    b["ll97"]["emissions"], b["ll97"]["limit2024"], b["ll97"]["limit2030"]])

tot = sum(sum(x["earned"] for x in b["hours"]) for b in buildings)
print(f"{len(buildings)} buildings, {len(rows)} building-hours, event-day earnings ${tot:,.0f}")
