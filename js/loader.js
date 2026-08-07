// 城市包按需加载器：地图数据（线路+边界）与游戏引擎解耦。
// 只在玩家选中某城市时才动态插入该城市的 <script>，并内存缓存，二次进入秒开。
// 这样新增城市 = 在 data/ 放一个 package.js + 在 manifest.js 加一行，游戏代码零改动。
window.CITY_PKGS = window.CITY_PKGS || {};
window.CITY_CACHE = window.CITY_CACHE || {};
window.loadCity = function (id) {
  return new Promise(function (resolve, reject) {
    if (window.CITY_CACHE[id]) return resolve(window.CITY_CACHE[id]);
    if (window.CITY_PKGS[id]) {
      window.CITY_CACHE[id] = window.CITY_PKGS[id];
      return resolve(window.CITY_PKGS[id]);
    }
    var meta = (window.CITY_MANIFEST || []).find(function (c) { return c.id === id; });
    if (!meta) return reject(new Error('unknown city: ' + id));
    var s = document.createElement('script');
    s.src = meta.path;
    s.onload = function () {
      var p = window.CITY_PKGS[id];
      if (p) { window.CITY_CACHE[id] = p; resolve(p); }
      else reject(new Error('city package empty: ' + id));
    };
    s.onerror = function () { reject(new Error('load failed: ' + meta.path)); };
    document.head.appendChild(s);
  });
};
