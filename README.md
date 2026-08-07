# 地铁 · 打字冲刺 (Metro Type Race)

> 中文说明 · English version: [README.en.md](./README.en.md)

一个**零依赖**的网页小游戏，把地铁线网变成打字练习场。
选一座城市、选一条线路，当"列车"沿轨道行进时，把每个站名的**拼音**打出来即可过关。
适合想边练打字速度、边熟悉地铁线网的中文用户。

> 教育 / 娱乐向的粉丝项目，与任何地铁运营方均无隶属关系。

## 怎么玩

1. 选择城市。
2. 选择一条线路（地图默认显示整张线网；点某条线可平滑放大到该线附近，其余线路淡出）。
3. 列车出发。每到一个站，会显示中文站名及其拼音。
4. 打出拼音（声调与空格自动忽略）即可清掉该站、让列车继续前进。
5. 完成后生成一张**带二维码的可分享成绩卡**。

## 特性

- **16 城 · 200+ 条线 · 5000+ 站** —— 北京、上海、广州、深圳、香港、重庆、成都、武汉、南京、杭州、郑州、西安、天津、青岛、苏州、宁波。
- 拼音全覆盖，含多音字校正；**香港**以繁体中文显示、用普通话拼音打字。
- 干净的**方形地图底**（不再有被切出直边的行政边界多边形）。
- 点线路即放大聚焦，其余线网淡出。
- 带二维码的成绩卡，方便分享；最高分通过 `localStorage` 本机保存。
- 移动端自适应布局；到站站名可通过 Web Speech API 朗读（不支持时自动降级，不影响游戏）。
- 零构建、零后端 —— 纯静态 HTML/CSS/JS。

## 技术栈

- 原生 HTML/CSS/JS，无框架、无打包器。
- **数据 / 引擎解耦**：`data/manifest.js` 存放城市清单；每座城市的线路与行政边界放在 `data/<id>/package.js`；`js/loader.js` 仅在选中某城时才懒加载其数据包（并在内存中缓存）。
  加一座城市 = 放一个包文件 + 在清单加一行；游戏引擎代码**零改动**。
- 站名拼音与简体中文归一化，由 `pypinyin` + `opencc` 离线生成。
- 地图数据来源于 **OpenStreetMap**（Overpass API，`route` 关系）与 **DataV.GeoAtlas** 行政边界。

## 项目结构

```
.
├── index.html            # 单页游戏（界面 + 引擎）
├── data/
│   ├── manifest.js       # CITY_MANIFEST：城市 id / 名称 / 颜色 / 路径
│   └── <id>/package.js   # 每城线路 + 边界，例如 sh、bj、gz ...
├── js/
│   ├── loader.js         # 城市数据包懒加载器
│   └── qrcode.min.js     # 二维码库（已内置）
├── assets/
│   ├── logo/             # 应用图标 + favicon
│   └── fonts/            # 子集化的书法字体
└── tools/                # 离线数据构建脚本（Python）
    ├── build_*.py        # 从 OSM Overpass 抓取某城 -> package.js
    ├── scan_lines.py     # 拓扑自检（Y 形支线、环线等）
    └── rebuild_bounds.py # 重新生成 DataV 边界裁切
```

## 如何新增一座城市

1. 复制 `tools/build_zz.py` 为 `tools/build_<id>.py`，设置 `CITY_ID` 及对应的 OSM 包围盒（bbox）和 `network` 标签，运行后即可生成 `data/<id>/package.js`。
2. 在 `data/manifest.js` 追加一条记录：
   `{"id":"<id>","name":"城市","en":"CITY","color":"#RRGGBB","path":"data/<id>/package.js"}`。
3. （可选）发布前运行 `tools/scan_lines.py`，提前发现支线拆分、环线未闭合等拓扑问题。

## 数据来源与署名

- 线路拓扑与站点坐标：© [OpenStreetMap](https://www.openstreetmap.org/copyright) 贡献者，经 Overpass API 获取。
- 行政边界：DataV.GeoAtlas（高德），仅供学习使用。
- 拼音：[`pypinyin`](https://github.com/mozillazg/python-pinyin)；繁简转换：`opencc`。
- 地铁线路色与 logo 为各运营方商标；本项目使用自托管文字标识，**并非**官方产品。

## 许可证

[MIT](./LICENSE) © 2026 long1973m
