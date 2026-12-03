# Decision Layer — demo website

A clickable demo of the Decision Layer for NYC buildings, built from the Crit 3 deck and the build spec doc. Everything runs in the browser from one dataset. Buildings, prices, rates and program terms are illustrative.

## Open it

Double-click `index.html`. No server or install is needed. Fonts load from Google Fonts when you're online.

## Pages

| Page | Link | Spec |
| --- | --- | --- |
| Overview (landing page) | `index.html#home` | Deck slides 1–6 |
| Check your building | `#fit` | F1 fit check form |
| Sign in (owner, operator, resident) | `#login` | Demo accounts |
| Control room | `#control-room` | F4 portfolio, map, F2 playback |
| My building | `#building-b01` | F5 building view, F6 override modal |
| Bidding | `#bidding` | F9 owner bidding portal, F7 program mix |
| LL97 plan | `#ll97` | F8 |
| Compute market | `#market` | F10 resident compute auction |

## Two-minute demo path

1. **Overview:** click Check your building, change the size, then click Enroll.
2. **Sign in:** sign in as the operator to open the control room. Press Play day. Buildings pre-cool around noon (blue), and the event turns them amber at 2 pm.
3. **My building:** jump to the event and click Override building. Set a kW amount, read the payment and comfort line, then click Ok.
4. **Bidding:** submit tomorrow's bid, then press Play tomorrow to settle it. Move the strategy slider.
5. **LL97 plan:** look at the 2030 fine and the upgrade timeline.
6. **Compute market:** place a bid, close the auction, submit the task, request the invoice, then pay.

## Files

```
index.html               page shell and navigation
css/styles.css           palette (Armada RA family) and layout
js/data.js               generated dataset (do not edit by hand)
js/app.js                all screens; CONFIG.storyMapUrl at the top
tools/generate_data.py   F3 decision engine, rule-based v0
data/building_hours.csv  one row per building per hour, for ArcGIS
data/buildings.csv       one row per building, for ArcGIS
```

## Change the data

Edit the buildings, prices or rules in `tools/generate_data.py`, then run:

```
python tools/generate_data.py
```

This rewrites `js/data.js` and both CSV files, so the website and the map always agree.

## ArcGIS StoryMap

1. Upload `data/building_hours.csv` to ArcGIS Online as a hosted feature layer, using `lat` and `lon` for location.
2. Turn on time using the `timestamp` field, and style by `state`: run is gray `#c9ced5`, shift is blue `#2f6fd6` and curtail is amber `#e39a2d`.
3. Add the layer to a web map and to your StoryMap. Paste the StoryMap link into `CONFIG.storyMapUrl` at the top of `js/app.js`. An "Open StoryMap" button then appears in the control room.

## Palette

The colors are estimates taken from Armada's RA Platform screenshot, so confirm them against the brand kit. All of them are CSS variables at the top of `css/styles.css`.

- Primary (forest green): `#1f6f35`
- Background (cool gray): `#eef0f3`
- Cards: white
- Price: red `#c9372f`
- Usage: blue `#2f6fd6`
- Building states: gray for run, blue for shift, amber for curtail
