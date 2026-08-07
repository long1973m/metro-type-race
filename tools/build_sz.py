#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build Suzhou (sz) metro package.js from OSM Overpass + DataV boundary.
   WGS-84 coords from OSM; DataV boundary cropped to "station bbox + 10% padding".
   Suzhou-specific handling:
     - filter by network=="苏州轨道交通" (bbox also caught 无锡/常州/南通/上海17)
     - 4号线 is a Y: 龙道浜→同里 (main) + 龙道浜→木里 (branch) -> split into
       4号线 + 4号线支线
     - 6号线 came in two segments sharing 南斜步 -> merge into one line
     - exclude 11号线大站快车 (express)
"""
import json, re, os
from collections import defaultdict

ROOT = "/Users/mare/WorkBuddy/projects/beijing-subway-h5"
CITY_ID = "su"
CITY_NAME = "苏州"
CITY_EN = "SUZHOU"
CITY_COLOR = "#E0529C"

# ---- read OSM ----
osm = json.load(open("/tmp/sz_full.json", encoding="utf-8"))
rels = [e for e in osm["elements"] if e["type"] == "relation"]
nodes = {e["id"]: e for e in osm["elements"] if e["type"] == "node" and e.get("tags")}
print(f"relations={len(rels)} tagged_nodes={len(nodes)}")

# ---- read boundary ----
bound = json.load(open("/tmp/sz_bound.json", encoding="utf-8"))

def seg_has_station(stations, zh):
    return any(s[0] == zh for s in stations)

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

# ---- collect Suzhou segments ----
raw = []  # (ref, name, color, stations)
for rel in rels:
    tags = rel.get("tags", {})
    if tags.get("route") not in ("subway", "light_rail", "monorail"):
        continue
    if tags.get("network") != "苏州轨道交通":
        continue
    name = tags.get("name", "")
    if "大站快车" in name:
        print("  skip(express):", name)
        continue
    ref = tags.get("ref", "")
    stations = collect_stations(rel)
    if len(stations) < 2:
        continue
    color = tags.get("colour") or tags.get("color") or "#888"
    if not color.startswith("#"):
        color = "#" + color
    raw.append((ref, name, color, stations))
    print(f"  + ref={ref:3} stations={len(stations):3d} color={color}  {name[:24]}")

# ---- group by ref ----
by_ref = defaultdict(list)
for r in raw:
    by_ref[r[0]].append(r)

def dedup_by_stationset(segs):
    """segs: list of (ref,name,color,stations); keep one per unique station-set."""
    uniq = []
    seen = set()
    for s in segs:
        key = frozenset(st[0] for st in s[3])
        if key in seen:
            continue
        seen.add(key)
        uniq.append(s)
    return uniq

def merge_segments(uniq):
    """join segments that share an endpoint station name."""
    segs = [list(s[3]) for s in uniq]
    result = segs[0]
    rest = segs[1:]
    changed = True
    while changed and rest:
        changed = False
        for i, s in enumerate(rest):
            if result[-1][0] == s[0][0]:
                result = result + s[1:]; rest.pop(i); changed = True; break
            if result[0][0] == s[-1][0]:
                result = s[:-1] + result; rest.pop(i); changed = True; break
            if result[-1][0] == s[-1][0]:
                result = result + s[:-1][::-1]; rest.pop(i); changed = True; break
            if result[0][0] == s[0][0]:
                result = s[1:][::-1] + result; rest.pop(i); changed = True; break
    return result

COLOR_FIX = {"4号线支线": "#6FA8DC"}

final = []  # (name, color, stations)
for ref, segs in by_ref.items():
    if ref == "4":
        main = [s for s in segs if not seg_has_station(s[3], "木里")]
        branch = [s for s in segs if seg_has_station(s[3], "木里")]
        for grp, label in [(main, "4号线"), (branch, "4号线支线")]:
            u = dedup_by_stationset(grp)
            _, _, color, _ = u[0]
            final.append((label, COLOR_FIX.get(label, color), u[0][3]))
            print(f"  >> {label}: {len(u[0][3])} stations")
    else:
        u = dedup_by_stationset(segs)
        merged = merge_segments(u) if len(u) > 1 else u[0][3]
        _, _, color, _ = u[0]
        final.append((f"{ref}号线", color, merged))
        print(f"  >> {ref}号线: {len(merged)} stations (merged {len(u)} seg)")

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

pkg = {"id": CITY_ID, "name": CITY_NAME, "en": CITY_EN, "color": CITY_COLOR,
       "lines": out_lines, "base": {"districts": districts}}

os.makedirs(f"{ROOT}/data/{CITY_ID}", exist_ok=True)
with open(f"{ROOT}/data/{CITY_ID}/package.js", "w", encoding="utf-8") as f:
    f.write(f'window.CITY_PKGS["{CITY_ID}"] = ')
    json.dump(pkg, f, ensure_ascii=False, separators=(",", ":"))
    f.write(";")

print(f"\nDONE: {len(out_lines)} lines, "
      f"{sum(len(L['stations']) for L in out_lines)} station-records, "
      f"{len(districts)} boundary rings")
print("LINES:", [(L["name"], len(L["stations"])) for L in out_lines])
if empty_py:
    print("WARN empty pinyin:", empty_py)
