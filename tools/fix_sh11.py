#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
修复上海 11 号线：原始数据把「嘉定北—迪士尼」主线与「嘉定新城—花桥」支线
串成单条线，导致迪士尼→上海赛车场 47km 跨城乱穿（Y 型叉路被 OSM/源压成单线）。
拆成两条简单线：
  - 11号线      : 嘉定北 → ... → 嘉定新城 → ... → 迪士尼  (stations[0:33])
  - 11号线支线  : 嘉定新城 → 上海赛车场 → ... → 花桥      ([stations[3]] + stations[33:40])
嘉定新城为两线共享岔点（同广州3号线体育西路处理）。
"""
import json, re

PATH = "/Users/mare/WorkBuddy/projects/beijing-subway-h5/data/sh/package.js"

txt = open(PATH, encoding="utf-8").read()
m = re.search(r'window\.CITY_PKGS\["sh"\]\s*=\s*(\{.*\})\s*;', txt, re.S)
assert m, "未匹配 sh package"
obj = json.loads(m.group(1))

lines = obj["lines"]
idx = next(i for i, ln in enumerate(lines) if ln["name"] == "11号线")
eleven = lines[idx]
sts = eleven["stations"]
assert len(sts) == 40, "站数异常: %d (预期40)" % len(sts)

main_stations = sts[0:33]          # 嘉定北..迪士尼
branch_stations = [sts[3]] + sts[33:40]  # 嘉定新城 + 上海赛车场..花桥

main_line = dict(eleven)
main_line["stations"] = main_stations

branch_line = {
    "name": "11号线支线",
    "full": "地铁11号线支线",
    "color": eleven["color"],
    "loop": False,
    "stations": branch_stations,
}

lines[idx] = main_line
lines.insert(idx + 1, branch_line)
obj["lines"] = lines

new_file = txt[:m.start(1)] + json.dumps(obj, ensure_ascii=False) + txt[m.end(1):]
open(PATH, "w", encoding="utf-8").write(new_file)

print("OK 上海11号线拆分完成")
print("  主线 11号线    站数:", len(main_stations), "首尾:", main_stations[0]["zh"], "→", main_stations[-1]["zh"])
print("  支线 11号线支线 站数:", len(branch_stations), "首尾:", branch_stations[0]["zh"], "→", branch_stations[-1]["zh"])
print("  上海线条总数:", len(lines))
