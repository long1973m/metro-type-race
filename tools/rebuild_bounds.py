#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""统一所有城市灰底边界范围：以「地铁网 bbox + 10% 统一留白」裁剪 DataV 边界。
   保留 lines / 拼音等字段不动，只重写 base.districts。
   目标：12 城灰底范围一致（不再有 2.5~14x 差异），不含远郊邻市残片、清理碎片环。
"""
import json, re, os

ROOT = "/Users/mare/WorkBuddy/projects/beijing-subway-h5"
CITIES = [
    ("bj", 110000), ("sh", 310000), ("gz", 440100), ("sz", 440300),
    ("hk", 810000), ("cq", 500000), ("cd", 510100), ("wh", 420100),
    ("nj", 320100), ("hz", 330100), ("zz", 410100), ("xa", 610100),
    ("tj", 120000), ("qd", 370200), ("su", 320500), ("nb", 330200),
]
PAD_RATIO = 0.10  # 统一留白比例（相对地铁网跨度），保证各城留白比例一致

def load_pkg(cid):
    txt = open(f"{ROOT}/data/{cid}/package.js", encoding="utf-8").read()
    m = re.search(r'=\s*(\{.*\})\s*;', txt, re.S)
    return json.loads(m.group(1))

def save_pkg(cid, pkg):
    out = f'window.CITY_PKGS = window.CITY_PKGS || {{}};\n'
    out += f'window.CITY_PKGS["{cid}"] = '
    out += json.dumps(pkg, ensure_ascii=False, separators=(",", ":"))
    out += ";"
    with open(f"{ROOT}/data/{cid}/package.js", "w", encoding="utf-8") as f:
        f.write(out)

def city_bbox(pkg):
    pts = [(s["lng"], s["lat"]) for L in pkg["lines"] for s in L["stations"]
           if "lng" in s and "lat" in s]
    lngs = [p[0] for p in pts]; lats = [p[1] for p in pts]
    return min(lngs), max(lngs), min(lats), max(lats)

def crop_ring(ring, minlng, maxlng, minlat, maxlat):
    out = [p for p in ring if minlng <= p[0] <= maxlng and minlat <= p[1] <= maxlat]
    return out if len(out) >= 4 else None

for cid, adcode in CITIES:
    pkg = load_pkg(cid)
    minLon, maxLon, minLat, maxLat = city_bbox(pkg)
    padLon = (maxLon - minLon) * PAD_RATIO
    padLat = (maxLat - minLat) * PAD_RATIO
    minlng, maxlng = minLon - padLon, maxLon + padLon
    minlat, maxlat = minLat - padLat, maxLat + padLat

    bpath = f"/tmp/bound_{cid}.json"
    if not os.path.exists(bpath):
        print(f"{cid}: 缺少边界文件 {bpath}，跳过"); continue
    bound = json.load(open(bpath, encoding="utf-8"))

    before = len(pkg.get("base", {}).get("districts", []))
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
                cr = crop_ring(pts, minlng, maxlng, minlat, maxlat)
                if cr:
                    districts.append(cr)
    pkg["base"] = {"districts": districts}
    save_pkg(cid, pkg)
    print(f"{cid:4s} 边界环 {before:3d} -> {len(districts):3d}  (地铁网 {maxLon-minLon:.3f}x{maxLat-minLat:.3f}°, 留白±{PAD_RATIO*100:.0f}%)")
print("\nDONE: 12 城灰底边界已统一为「地铁网+10%留白」裁剪")
