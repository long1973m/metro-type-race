#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build Qingdao (qd) metro package.js from OSM Overpass + DataV boundary.
   WGS-84 coords from OSM; DataV boundary cropped to "station bbox + 10% padding"
   (same convention as rebuild_bounds.py for the other cities).
   Qingdao-specific: OSM brands 11/13 as 蓝谷快线/西海岸快线 -> map to 数字号线.
"""
import json, re, os

ROOT = "/Users/mare/WorkBuddy/projects/beijing-subway-h5"
CITY_ID = "qd"
CITY_NAME = "青岛"
CITY_EN = "QINGDAO"
CITY_COLOR = "#E6A23C"

# ---- read OSM ----
osm = json.load(open("/tmp/qd_full.json", encoding="utf-8"))
rels = [e for e in osm["elements"] if e["type"] == "relation"]
nodes = {e["id"]: e for e in osm["elements"] if e["type"] == "node" and e.get("tags")}
print(f"relations={len(rels)} tagged_nodes={len(nodes)}")

# ---- read boundary ----
bound = json.load(open("/tmp/qd_bound.json", encoding="utf-8"))

def clean_name(name):
    if not name:
        return ""
    for sep in ["：", ":"]:
        if sep in name:
            name = name.split(sep)[0]
    name = (name.replace("青岛地铁", "").replace("青岛市轨道交通", "")
                 .replace("地铁", "").strip())
    return name.strip()

# OSM 快线品牌名 -> 官方数字线号
NAME_FIX = {
    "蓝谷快线": "11号线",
    "西海岸快线": "13号线",
}

# multi-syllable / heteronym corrections: zh -> full pinyin (no tones)
SYL_FIX = {
    # 青岛 tricky chars (add if pypinyin misreads)
    "鳌山卫": "aoshanwei",     # 鳌 áo
    "皋虞": "gaoyu",           # 皋 gāo
    "钱谷山": "qiangushan",    # 谷 gǔ
}

EXCLUDE = ["有轨电车", "高铁", "城际铁路", "云巴"]

lines = []
for rel in rels:
    tags = rel.get("tags", {})
    route = tags.get("route", "")
    if route not in ("subway", "light_rail", "monorail"):
        continue
    name = tags.get("name", "")
    if not name:
        continue
    if any(k in name for k in EXCLUDE):
        print("  skip(exclude):", name)
        continue
    cname = clean_name(name)
    if cname in NAME_FIX:
        cname = NAME_FIX[cname]
    if not cname:
        continue
    stop_ids = []
    for m in rel.get("members", []):
        if m.get("type") == "node":
            rid = m.get("ref")
            if rid and rid not in stop_ids:
                stop_ids.append(rid)
    stations = []
    for sid in stop_ids:
        n = nodes.get(sid)
        if not n:
            continue
        nm = n.get("tags", {}).get("name", "")
        if not nm:
            continue
        stations.append((nm, n["lon"], n["lat"]))
    if len(stations) < 2:
        continue
    color = tags.get("colour") or tags.get("color") or "#888"
    if not color.startswith("#"):
        color = "#" + color
    COLOR_FIX = {}
    if cname in COLOR_FIX:
        color = COLOR_FIX[cname]
    lines.append({"name": cname, "full": cname, "color": color,
                  "loop": False, "stations": stations})
    print(f"  + {cname:14} stations={len(stations):3d} color={color}")

# de-dup by name (keep forward direction = first, same length both ways)
by_name = {}
for L in lines:
    if L["name"] not in by_name:
        by_name[L["name"]] = L
lines = list(by_name.values())
lines.sort(key=lambda x: [int(c) for c in re.findall(r"\d+", x["name"])] or [99])

# ---- pinyin ----
from pypinyin import pinyin, Style
from opencc import OpenCC
cc = OpenCC("t2s")
def gen_pinyin(zh):
    zh = cc.convert(zh)
    raw = pinyin(zh, style=Style.NORMAL, heteronym=False)
    syl = [re.sub(r"[^a-z]", "", x[0]) for x in raw]
    syl = [s for s in syl if s]
    return "".join(syl), syl

# ---- boundary: crop to station bbox + 10% padding (match rebuild_bounds.py) ----
all_pts = [(s[1], s[2]) for L in lines for s in L["stations"]]
minLon, maxLon = min(p[0] for p in all_pts), max(p[0] for p in all_pts)
minLat, maxLat = min(p[1] for p in all_pts), max(p[1] for p in all_pts)
PAD = 0.10
padLon = (maxLon - minLon) * PAD
padLat = (maxLat - minLat) * PAD
minlng, maxlng = minLon - padLon, maxLon + padLon
minlat, maxlat = minLat - padLat, maxLat + padLat
print(f"station bbox {maxLon-minLon:.3f}x{maxLat-minLat:.3f}°, crop pad 10%")

def crop_ring(ring):
    out = [p for p in ring if minlng <= p[0] <= maxlng and minlat <= p[1] <= maxlat]
    return out if len(out) >= 4 else None

districts = []
for feat in bound.get("features", []):
    geom = feat.get("geometry", {})
    gtype = geom.get("type")
    polys = geom.get("coordinates", [])
    if gtype == "Polygon":
        polys = [polys]
    for poly in polys:
        for ring in poly:
            pts = [[round(p[0], 6), round(p[1], 6)] for p in ring]
            cr = crop_ring(pts)
            if cr:
                districts.append(cr)
print(f"boundary rings kept={len(districts)}")

# ---- assemble ----
out_stations = []
empty_py = []
for L in lines:
    sts = []
    for (zh, lng, lat) in L["stations"]:
        if zh in SYL_FIX:
            py = SYL_FIX[zh]
            syl = [s for s in re.findall(r"[a-z]+", py)]
        else:
            py, syl = gen_pinyin(zh)
        if not py:
            empty_py.append(zh)
        sts.append({"zh": zh, "py": py, "syl": syl,
                    "lng": round(lng, 6), "lat": round(lat, 6)})
    out_stations.append({"name": L["name"], "full": L["full"], "color": L["color"],
                         "loop": L["loop"], "stations": sts})

pkg = {"id": CITY_ID, "name": CITY_NAME, "en": CITY_EN, "color": CITY_COLOR,
       "lines": out_stations, "base": {"districts": districts}}

os.makedirs(f"{ROOT}/data/{CITY_ID}", exist_ok=True)
with open(f"{ROOT}/data/{CITY_ID}/package.js", "w", encoding="utf-8") as f:
    f.write(f'window.CITY_PKGS["{CITY_ID}"] = ')
    json.dump(pkg, f, ensure_ascii=False, separators=(",", ":"))
    f.write(";")

print(f"\nDONE: {len(lines)} lines, "
      f"{sum(len(L['stations']) for L in out_stations)} station-records, "
      f"{len(districts)} boundary rings")
if empty_py:
    print("WARN empty pinyin:", empty_py)
