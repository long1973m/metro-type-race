# 地铁 · 打字冲刺 (Metro Type Race)

> English · 中文说明: [README.md](./README.md)

A tiny, dependency-free web game that turns subway maps into a typing trainer.
Pick a city and a line, then type the **pinyin** (romanization) of each station
name as the "train" runs along the route. Built for Chinese metro fans who want
to practice typing speed while learning the network.

> Educational / entertainment fan project. Not affiliated with any metro operator.

## Play it

Open `index.html` directly in a browser (no build step, no server needed),
or visit the live demo:
https://93a9b218e118477395322ecf19493dda.app.codebuddy.work

Works on desktop (physical keyboard) and mobile (the page prompts you to use a
Latin / English keyboard layout while typing).

## How to play

1. Choose a city.
2. Choose a line (the map shows the full network; click a line to zoom in).
3. The train departs. At each station the Chinese name and its pinyin appear.
4. Type the pinyin (tones and spaces are ignored) to clear the station and keep
   the train moving.
5. On finishing, a shareable score card (with a QR code) is generated.

## Features

- **16 cities, 200+ lines, 5000+ stations** — Beijing, Shanghai, Guangzhou,
  Shenzhen, Hong Kong, Chongqing, Chengdu, Wuhan, Nanjing, Hangzhou, Zhengzhou,
  Xian, Tianjin, Qingdao, Suzhou, Ningbo.
- Full pinyin coverage with multi-pronunciation correction; **Hong Kong** is
  shown in Traditional Chinese while typed in pinyin.
- Clean **square map background** (no clipped boundary polygons).
- Click-to-zoom on a line; the rest of the network fades out.
- Score card with QR code for sharing; local high scores via `localStorage`.
- Mobile-friendly layout; opening station announcement via Web Speech API
  (gracefully degrades where the API is unavailable).
- Zero build, zero backend — pure static HTML/CSS/JS.

## Tech stack

- Vanilla HTML/CSS/JS, no framework, no bundler.
- **Data / engine decoupling**: `data/manifest.js` lists cities; each city's
  lines + administrative boundary live in `data/<id>/package.js`; `js/loader.js`
  lazy-loads a city's package only when selected (and caches it in memory).
  Adding a city = drop a package file + add one line to the manifest; the game
  engine code stays untouched.
- Station pinyin and Simplified-Chinese normalization are generated offline
  with `pypinyin` + `opencc`.
- Map data is sourced from **OpenStreetMap** (Overpass API, `route` relations)
  and **DataV.GeoAtlas** administrative boundaries.

## Project structure

```
.
├── index.html            # single-page game (UI + engine)
├── data/
│   ├── manifest.js       # CITY_MANIFEST: city id / name / color / path
│   └── <id>/package.js   # per-city lines + boundary, e.g. sh, bj, gz ...
├── js/
│   ├── loader.js         # lazy city-package loader
│   └── qrcode.min.js     # QR code lib (bundled)
├── assets/
│   ├── logo/             # app icons + favicon
│   └── fonts/            # subsetted calligraphy font
└── tools/                # offline data builders (Python)
    ├── build_*.py        # fetch a city from OSM Overpass -> package.js
    ├── scan_lines.py     # topology sanity check (Y-branches, loops)
    └── rebuild_bounds.py # regenerate DataV boundary crops
```

## Adding a city

1. Copy `tools/build_zz.py` to `tools/build_<id>.py`, set `CITY_ID` plus the
   OSM bbox and `network` tag, then run it to emit `data/<id>/package.js`.
2. Append one entry to `data/manifest.js`:
   `{"id":"<id>","name":"城市","en":"CITY","color":"#RRGGBB","path":"data/<id>/package.js"}`.
3. (Optional) run `tools/scan_lines.py` to catch topology issues such as branch
   splits or unclosed loops before shipping.

## Data sources & attribution

- Line topology and station coordinates: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, via the Overpass API.
- Administrative boundaries: DataV.GeoAtlas (AutoNavi / 高德), for study use.
- Pinyin: [`pypinyin`](https://github.com/mozillazg/python-pinyin); Traditional↔Simplified conversion: `opencc`.
- Metro line colors and logos are trademarks of their respective operators; this project uses self-hosted text labels and is **not** an official product.

## License

[MIT](./LICENSE) © 2026 long1973m
