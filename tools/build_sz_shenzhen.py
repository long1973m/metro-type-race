#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build Shenzhen (sz) metro package.js from OSM Overpass + DataV boundary.
   WGS-84 coords from OSM; DataV boundary cropped to "station bbox + 10% padding".
   Shenzhen-specific handling:
     - filter by network=="深圳地铁" (bbox also caught 港铁/广州/东莞/香港轻铁/坪山云巴/华为有轨电车)
     - 8号线 OSM duplicated 2号线西段 (溪涌→赤湾 vs 赤湾→溪涌 站集高度重合) -> drop 8号线, keep 2号线(43站完整西段)
     - 2号线 OSM split into 湾厦→莲塘(27) + 溪涌→赤湾(43) -> take most complete (43站)
"""
import json, re, os
from collections import defaultdict

ROOT = "/Users/mare/WorkBuddy/projects/beijing-subway-h5"
CITY_ID = "sz"
CITY_NAME = "深圳"
CITY_EN = "SHENZHEN"
CITY_COLOR = "#00ab39"

# ---- read OSM ----
osm = json.load(open("/tmp/sz_shenzhen_full.json", encoding="utf-8"))
rels = [e for e in osm["elements"] if e["type"] == "relation"]
nodes = {e["id"]: e for e in osm["elements"] if e["type"] == "node" and e.get("tags")}
print(f"relations={len(rels)} tagged_nodes={len(nodes)}")

def collect_stations(rel):
    stop_ids = []
    for m in rel.get("members", []):
        if m.get("type") == "node":
            rid = m.get("ref")
            if rid and rid not in stop_ids:
                stop_ids.append(rid)
    out = []
    for sid in stop_ids:
        n = nodes.get(sid)
        if not n:
            continue
        nm = n.get("tags", {}).get("name", "")
        if not nm:
            continue
        out.append((nm, n["lon"], n["lat"]))
    return out

# ---- collect Shenzhen segments ----
raw = []  # (num, branch, name, color, stations)
SKIP_LINE = {8}  # 8号线与2号线西段重复，丢弃
for rel in rels:
    tags = rel.get("tags", {})
    if tags.get("route") not in ("subway", "light_rail", "monorail"):
        continue
    if tags.get("network") != "深圳地铁":
        continue
    name = tags.get("name", "")
    # parse line number + branch
    m = re.search(r"地铁\s*(\d+)\s*号线(支线)?", name)
    if not m:
        print("  skip(no-line-no):", name)
        continue
    num = int(m.group(1))
    branch = bool(m.group(2))
    if num in SKIP_LINE:
        print(f"  skip(dup 8号线):", name)
        continue
    stations = collect_stations(rel)
    if len(stations) < 2:
        continue
    color = tags.get("colour") or tags.get("color") or "#888"
    if not color.startswith("#"):
        color = "#" + color
    label = f"{num}号线" + ("支线" if branch else "")
    raw.append((num, branch, label, color, stations))
    print(f"  + {label:8} stations={len(stations):3d} color={color}  {name[:22]}")

# ---- group by (num, branch) ----
by_key = defaultdict(list)
for r in raw:
    by_key[(r[0], r[1])].append(r)

def dedup_by_stationset(segs):
    uniq = []
    seen = set()
    for s in segs:
        key = frozenset(st[0] for st in s[4])
        if key in seen:
            continue
        seen.add(key)
        uniq.append(s)
    return uniq

final = []  # (name, color, stations)
for key, segs in by_key.items():
    u = dedup_by_stationset(segs)
    # take the most complete segment (most stations)
    best = max(u, key=lambda s: len(s[4]))
    final.append((best[2], best[3], best[4]))
    print(f"  >> {best[2]}: {len(best[4])} stations (from {len(u)} seg)")

# sort by line number
def num_of(name):
    m = re.search(r"(\d+)", name)
    return int(m.group(1)) if m else 99
final.sort(key=lambda x: num_of(x[0]))

# ---- pinyin ----
from pypinyin import pinyin, Style
from opencc import OpenCC
cc = OpenCC("t2s")
def gen_pinyin(zh):
    zh = cc.convert(zh)
    zh = re.sub(r"[（(][^（）()]*[）)]", "", zh)  # strip parenthetical notes e.g. 镇海大道(慈海)
    raw = pinyin(zh, style=Style.NORMAL, heteronym=False)
    syl = [re.sub(r"[^a-z]", "", x[0]) for x in raw]
    syl = [s for s in syl if s]
    return "".join(syl), syl

# ---- boundary crop ----
all_pts = [(s[1], s[2]) for _, _, stations in final for s in stations]
minLon, maxLon = min(p[0] for p in all_pts), max(p[0] for p in all_pts)
minLat, maxLat = min(p[1] for p in all_pts), max(p[1] for p in all_pts)
PAD = 0.10
padLon = (maxLon - minLon) * PAD
padLat = (maxLat - minLat) * PAD
minlng, maxlng = minLon - padLon, maxLon + padLon
minlat, maxlat = minLat - padLat, maxLat + padLat
print(f"station bbox {maxLon-minLon:.3f}x{maxLat-minLat:.3f}°, crop pad 10%")

bound = json.load(open("/tmp/sz_shenzhen_bound.json", encoding="utf-8"))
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
out_lines = []
empty_py = []
for (name, color, stations) in final:
    sts = []
    for (zh, lng, lat) in stations:
        py, syl = gen_pinyin(zh)
        if not py:
            empty_py.append(zh)
        sts.append({"zh": zh, "py": py, "syl": syl,
                    "lng": round(lng, 6), "lat": round(lat, 6)})
    out_lines.append({"name": name, "full": name, "color": color,
                      "loop": False, "stations": sts})

if empty_py:
    print("WARN empty pinyin:", empty_py)

pkg = {"id": CITY_ID, "name": CITY_NAME, "en": CITY_EN, "color": CITY_COLOR,
       "lines": out_lines, "base": {"districts": districts}}

os.makedirs(f"{ROOT}/data/{CITY_ID}", exist_ok=True)
with open(f"{ROOT}/data/{CITY_ID}/package.js", "w", encoding="utf-8") as f:
    f.write(f'window.CITY_PKGS["{CITY_ID}"] = ')
    json.dump(pkg, f, ensure_ascii=False, separators=(",", ":"))
print(f"DONE {CITY_NAME}: {len(out_lines)} lines, {len(districts)} boundary rings")
