#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
扫描各城市地铁线数据，检测站序错乱 / Y型叉路 / 重复站等拓扑隐患。
判定规则：
  - DUP: 一线内出现重复站名（Y型交汇点被串成单线时常见）
  - SCATTER: 相邻站跳变 max_jump 远大于中位 med_jump（站序被打乱，线路跨城乱穿）
    触发条件: max_jump>5km 且 max_jump>6*med_jump
  - LOOP_CHECK: 标记 loop 状态，供人工复核
注：bj/sh/sz/hk/gz 为 GCJ-02(高德系)，cq/cd/wh/nj/hz/zz/xa 为 WGS-84(OSM)；
    单线内相对跳变不跨 CRS，比较安全。
"""
import json, re, math, os

CITIES = {
    "bj": "北京", "sh": "上海", "gz": "广州", "sz": "深圳", "hk": "香港",
    "cq": "重庆", "cd": "成都", "wh": "武汉",
    "nj": "南京", "hz": "杭州", "zz": "郑州", "xa": "西安", "tj": "天津", "qd": "青岛",
    "su": "苏州", "nb": "宁波",
}
ROOT = "/Users/mare/WorkBuddy/projects/beijing-subway-h5/data"


def haversine(a, b):
    lat1, lon1 = a["lat"], a["lng"]
    lat2, lon2 = b["lat"], b["lng"]
    R = 6371.0
    p1 = math.radians(lat1); p2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1); dl = math.radians(lon2 - lon1)
    h = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def load(cid):
    path = os.path.join(ROOT, cid, "package.js")
    txt = open(path, encoding="utf-8").read()
    m = re.search(r'window\.CITY_PKGS\["' + cid + '"\]\s*=\s*(\{.*\})\s*;', txt, re.S)
    if not m:
        return None
    return json.loads(m.group(1))


def main():
    flagged = []
    total = 0
    for cid, cname in CITIES.items():
        d = load(cid)
        if d is None:
            print("PARSE FAIL", cid); continue
        for line in d["lines"]:
            sts = line["stations"]
            total += 1
            names = [s["zh"] for s in sts]
            seen = {}
            for n in names:
                seen[n] = seen.get(n, 0) + 1
            dups = [k for k, v in seen.items() if v > 1]
            jumps = [haversine(sts[i - 1], sts[i]) for i in range(1, len(sts))] if len(sts) > 1 else []
            if jumps:
                mx = max(jumps); med = sorted(jumps)[len(jumps) // 2]
            else:
                mx = med = 0.0
            ratio = round(mx / med, 1) if med > 0 else 0.0
            reasons = []
            if dups:
                reasons.append("DUP:" + "/".join(dups))
            if med > 0 and mx > 5 and mx > 6 * med:
                reasons.append("SCATTER max=%.1f med=%.1f x%.1f" % (mx, med, mx / med))
            rec = {
                "city": cname, "line": line["name"], "loop": line.get("loop", False),
                "n": len(sts), "dups": dups, "maxjump": round(mx, 2),
                "medjump": round(med, 2), "ratio": ratio, "reasons": reasons,
            }
            if reasons:
                flagged.append(rec)
    # 输出
    print("=== 命中疑点 ===")
    for r in sorted(flagged, key=lambda x: -x["maxjump"]):
        print("[%s] %s | loop=%s n=%d | max=%.1fkm med=%.1fkm x%s | %s"
              % (r["city"], r["line"], r["loop"], r["n"], r["maxjump"], r["medjump"], r["ratio"], " ".join(r["reasons"])))
    print("--- 总线条数:", total, " 命中:", len(flagged))
    # 详查：把命中线的相邻跳变都打印，便于判断
    if flagged:
        print("\n=== 命中线逐站跳变（idx: 站名→下一站 km）===")
        for r in flagged:
            # 重新定位
            d = None
            for cid in CITIES:
                if CITIES[cid] == r["city"]:
                    d = load(cid); break
            for line in d["lines"]:
                if line["name"] == r["line"]:
                    sts = line["stations"]
                    seq = []
                    for i in range(1, len(sts)):
                        j = haversine(sts[i - 1], sts[i])
                        mark = " <== 大跳变" if (j > 5 and j > 6 * (r["medjump"] or 1)) else ""
                        seq.append("%d:%s→%s %.1f%s" % (i, sts[i - 1]["zh"], sts[i]["zh"], j, mark))
                    print("\n[%s] %s n=%d loop=%s" % (r["city"], r["line"], len(sts), r["loop"]))
                    print("  " + " | ".join(seq))
                    break


if __name__ == "__main__":
    main()
