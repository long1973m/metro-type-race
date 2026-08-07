#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build Xi'an metro package.js from OSM Overpass + DataV boundary.
   WGS-84 coords from OSM; DataV boundary kept as-is (same convention as other OSM cities).
"""
import json, re, os

ROOT = "/Users/mare/WorkBuddy/projects/beijing-subway-h5"
CITY_ID = "xa"
CITY_NAME = "西安"
CITY_EN = "XIAN"
CITY_COLOR = "#7E3DAF"

# ---- read OSM ----
with open("/tmp/xa_full.json", encoding="utf-8") as f:
    osm = json.load(f)
rels = [e for e in osm["elements"] if e["type"] == "relation"]
nodes = {e["id"]: e for e in osm["elements"] if e["type"] == "node" and e.get("tags")}
print(f"relations={len(rels)} tagged_nodes={len(nodes)}")

# ---- read boundary ----
with open("/tmp/xa_bound.json", encoding="utf-8") as f:
    bound = json.load(f)

def clean_name(name):
    if not name:
        return ""
    for sep in ["：", ":"]:
        if sep in name:
            name = name.split(sep)[0]
    name = re.sub(r"[（(][^）)]*[）)]", "", name)
    name = name.replace("西安地铁", "").replace("西安市轨道交通", "").replace("西安轨道交通", "").strip()
    name = re.sub(r"(一期|二期|三期|北段|南段|东段|西段|支线|主线|后通段|首通段|延伸段).*$", "", name)
    return name.strip()

# multi-syllable corrections: zh -> full pinyin (no tones)
SYL_FIX = {
    "小寨": "xiaozhai",            # 寨 zhài
    "鱼化寨": "yuhuazhai",          # 寨 zhài
    "甘家寨": "ganjiazhai",         # 寨 zhài
    "木塔寨": "mutazhai",           # 寨 zhài
    "三爻": "sanyao",               # 爻 yáo
    "东三爻": "dongsanyao",         # 爻 yáo
    "长乐坡": "changlepo",          # 长 cháng
    "长乐公园": "changlegongyuan",  # 长 cháng
    "韦曲南": "weiqunan",           # 曲 qū
    "韦曲西": "weiqixi",            # 曲 qū
}

EXCLUDE = ["有轨电车", "西户", "户县", "城际铁路", "城际", "贯通", "特快",
           "大站快车", "直快", "旅游", "公交", "机场联络线", "高铁", "西延", "西康", "西成",
           "轻轨", "云巴", "高新区有轨电车"]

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
    if not cname:
        continue
    # ordered stop nodes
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
    COLOR_FIX = {}  # 西安 OSM 通常带线路色，缺则补
    if cname in COLOR_FIX:
        color = COLOR_FIX[cname]
    lines.append({"name": cname, "full": cname, "color": color,
                  "loop": False, "stations": stations})
    print(f"  + {cname}  stations={len(stations)}  color={color}")

# de-dup by name (keep longest station list)
by_name = {}
for L in lines:
    if L["name"] not in by_name or len(L["stations"]) > len(by_name[L["name"]]["stations"]):
        by_name[L["name"]] = L
lines = list(by_name.values())
lines.sort(key=lambda x: [int(c) if c.isdigit() else 99 for c in re.findall(r"\d+", x["name"])] or [99])

# ---- pinyin ----
from pypinyin import pinyin, Style
from opencc import OpenCC
cc = OpenCC("t2s")
def gen_pinyin(zh):
    zh = cc.convert(zh)
    raw = pinyin(zh, style=Style.NORMAL, heteronym=False)
    syl = [re.sub(r"[^a-z]", "", x[0]) for x in raw]
    syl = [s for s in syl if s]
    py = "".join(syl)
    return py, syl

# ---- boundary: auto-crop to station bbox ----
all_pts = [(s[1], s[2]) for L in lines for s in L["stations"]]
minlng = min(p[0] for p in all_pts) - 0.06
maxlng = max(p[0] for p in all_pts) + 0.06
minlat = min(p[1] for p in all_pts) - 0.05
maxlat = max(p[1] for p in all_pts) + 0.05

def crop_ring(ring):
    out = [p for p in ring if minlng <= p[0] <= maxlng and minlat <= p[1] <= maxlat]
    return out if len(out) >= 3 else None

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
for L in lines:
    sts = []
    for (zh, lng, lat) in L["stations"]:
        if zh in SYL_FIX:
            py = SYL_FIX[zh]
            syl = [s for s in re.findall(r"[a-z]+", py)]
        else:
            py, syl = gen_pinyin(zh)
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

print(f"\nDONE: {len(lines)} lines, {sum(len(L['stations']) for L in out_stations)} station-records, {len(districts)} boundary rings")
