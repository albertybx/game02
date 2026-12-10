// =====================================================================
// 畫面風格切換（測試中）
// 網址後面加 ?style=2 或 ?style=3 就會用新風格，例如 https://albertybx.github.io/game02/?style=3
// 沒加就是原本的風格（地面、顏色是原版，樹和地標建築用風格 8 的），一般玩家看不到這個開關。
// ?style=0：完全原版（原本的樹和建築），留著比較用。
//   風格 2：灰綠柔和（使用者用 GPT 重畫的地圖）
//   風格 3：秋天的像素城市風（使用者的城市插畫參考），淺米色細邊線
//   風格 4：跟風格 3 同一套素材，改成深色邊線
//   風格 5：直接用 Codex 畫的風格 3 概念圖當整張地面（邊線、樹、路燈都是原圖畫的）
//   風格 6：原版地圖降低飽和度、各區顏色變柔和、樹的比例統一
//   風格 8：風格 7＋使用者自己畫的 8 個地標建築（台北車站、總統府、中正紀念堂、龍山寺、紅樓、剝皮寮、霞海城隍廟、101）
//   風格 7：風格 6＋一套新畫的樹（8 種、深灰外框、像素大小一致）
// 新風格的圖放在 assets/style2/、assets/style3/，檔名和原本的一樣；STYLE_FILES 沒列到的圖就照用原本的。
// =====================================================================
const STYLE = (() => {
  try { const q = new URLSearchParams(window.location.search).get('style'); const v = q === null || q === '' ? 8 : Number(q); return [0, 1, 2, 3, 4, 5, 6, 7, 8].includes(v) ? v : 8; } catch (e) { return 8; } // 沒指定＝風格 8（2026-12-05 起）
})();

// 地面素材（風格 2、3 都有新圖）
const GROUND_FILES = [
  'assets/ground/iso_grass.png',
  'assets/ground/iso_road.png',
  'assets/ground/iso_plaza.png',
  'assets/ground/water.png',
  'assets/ground/tree1.png',
  'assets/ground/tree2.png',
  'assets/ground/tree3.png',
];
// 每個風格已經有新圖的檔案
const STYLE_FILES = {
  2: new Set(GROUND_FILES),
  3: new Set(GROUND_FILES),
  4: new Set(GROUND_FILES),
  5: new Set(GROUND_FILES),
  6: new Set([...GROUND_FILES, 'assets/ground/fountain.png']),
  7: new Set([...GROUND_FILES, 'assets/ground/fountain.png']),
  8: new Set([...GROUND_FILES, 'assets/ground/fountain.png']),
};
// 風格 8：使用者自己畫的地標建築（assets/style8/buildings/，檔名跟原本一樣）
// 2026-12-10：再加入使用者用 Nano Banana 畫的 12 張（大稻埕碼頭、台大、北投圖書館、政大、北投溫泉博物館、士林夜市、市政府、行天宮、小巨蛋、關渡宮、迪化街、北美館），並換掉龍山寺、美麗華、總統府、故宮
const STYLE8_BUILDINGS = ['station', 'presidential', 'cks', 'longshan', 'redhouse', 'bopiliao', 'xiahai', 'taipei101',
  'chief', 'office', 'site', 'palace', 'airport', 'ferriswheel', 'nangangexpo', 'dadaocheng', 'ntu', 'beitoulibrary', 'nccu', 'beitou', 'nightmarket', 'cityhall', 'xingtian', 'arena', 'guandu', 'dihua', 'artmuseum',
  'grandhotel', 'shilinresidence', 'raohe', 'zoo', 'sunyatsen', 'bishan']; // 2026-12-09 起：airport＝松山機場、ferriswheel＝美麗華、chief＝里長格（頭人厝＋大榕樹）、nangangexpo＝南港展覽館，都是使用者用 Nano Banana 畫的；舊註解：ferriswheel＝美麗華摩天輪（使用者 GPT 畫）、palace＝故宮（使用者 GPT 畫）、airport＝松山機場（Codex 新流程）；里長格＝地方勢力、蓋到第 2 階段＝服務處、第 1 階段（原本的工地）＝平面停車場
// 每個風格的圖放在哪個資料夾（風格 4 共用風格 3 的圖）
const STYLE_DIR = { 2: 'style2', 3: 'style3', 4: 'style3', 5: 'style3', 6: 'style6', 7: 'style6', 8: 'style6' };

// 圖片路徑：用新風格而且有新圖，就換成 assets/style2/、assets/style3/ 裡的
// 測試：網址加 ?bld=A（外框加深）或 ?bld=B（外框加深＋對比、飽和度提高），新畫的 512 寬建築改用 buildings_A／buildings_B 的版本（2026-12-10）
const BLD_VARIANT = ['A', 'B'].includes(new URLSearchParams(location.search).get('bld')) ? new URLSearchParams(location.search).get('bld') : null;
const BLD_VARIANT_KEYS = new Set(['airport', 'arena', 'artmuseum', 'beitou', 'beitoulibrary', 'beitouspring', 'bishan', 'chief', 'cityhall', 'ciyou', 'dadaocheng', 'dihua', 'dome', 'ferriswheel', 'grandhotel', 'guandu', 'lalaport', 'longshan', 'maokongtea', 'nangangexpo', 'nccu', 'nightmarket', 'ntu', 'palace', 'presidential', 'raohe', 'shilinresidence', 'skm', 'sunyatsen', 'tpac', 'watermuseum', 'xingtian', 'zhinan', 'zoo']);
function bldVariant(p) {
  const m = BLD_VARIANT && p.match(/^assets\/style8\/buildings\/(\w+)\.png$/);
  return m && BLD_VARIANT_KEYS.has(m[1]) ? `assets/style8/buildings_${BLD_VARIANT}/${m[1]}.png` : p;
}
function stylePath(path) {
  if (STYLE === 8 || STYLE === 1) { // 預設風格也用使用者畫的地標
    const m = path.match(/^assets\/buildings\/(\w+)\.png$/);
    if (m && STYLE8_BUILDINGS.includes(m[1])) return bldVariant(`assets/style8/buildings/${m[1]}.png`);
    if (path.startsWith('assets/style8/buildings/')) return bldVariant(path);
  }
  return STYLE > 1 && STYLE_FILES[STYLE].has(path) ? path.replace('assets/', `assets/${STYLE_DIR[STYLE]}/`) : path;
}

// 地圖的顏色：海岸側面、各區草地的顏色、區界線
// tints 是 null 就用 game.js 原本的 DISTRICT_TINTS
const MAP_STYLES = {
  2: {
  cliffRight: 0x7a5038, cliffRightTop: 0x9b6d4b,
  cliffLeft: 0x93623f, cliffLeftTop: 0xb3825a,
  tintAlpha: 0.7,
  tints: {
    中正區: 0x6da055, 萬華區: 0x487453, 大同區: 0xa6b550, 中山區: 0xb8cf78, 士林區: 0x90c95f, 北投區: 0x536c55,
    內湖區: 0x97d562, 松山區: 0xc2d68a, 南港區: 0x7ab283, 信義區: 0x7fa35a, 文山區: 0x5f8a4e, 大安區: 0xa9c06a,
  },
  borderAlpha: 0.12,
  roadLineAlpha: 0,      // 路面格子之間不畫線（路看起來是連續的一條）
  outline: 0x2b2433,     // 深色邊線：道路外緣、島嶼邊緣、懸崖轉角和底部
  shoreLine: 0xe8eef2,   // 岸邊和水面交界的白色細邊
  treeRate: 0.45,        // 樹的多寡（1 = 跟原本一樣多）
  treeTint: 0xb4c8ac,    // 樹的顏色稍微壓深
  },
  3: { // 秋天的像素城市風（Codex 照使用者的參考圖重畫，配色從概念圖取色）
  cliffRight: 0x996d59, cliffRightTop: 0xcbb3a8,
  cliffLeft: 0xb9896b, cliffLeftTop: 0xe5d0c6,
  tintAlpha: 0.48,
  tints: {
    中正區: 0xb1b474, 萬華區: 0xb3be7c, 大同區: 0xabaa5a, 中山區: 0x909d54, 士林區: 0xb1bd7a, 北投區: 0x91ab86,
    內湖區: 0x9fad73, 松山區: 0xa0b373, 南港區: 0xa9ae5a, 信義區: 0xaebc7a, 文山區: 0xa7b47e, 大安區: 0xb2be7b,
  },
  borderAlpha: 0,
  roadLineAlpha: 0,
  outline: 0xe4ddbb,
  outlineWidth: 2,
  outlineDistricts: true,
  shoreLine: 0x537f85,
  treeRate: 0.85,
  treeTint: null,
  },
  1: {
  cliffRight: 0x6b4226, cliffRightTop: 0x7d7d7d,
  cliffLeft: 0x8a5a33, cliffLeftTop: 0x9e9e9e,
  tintAlpha: 0.45,
  tints: null,
  borderAlpha: 0.55,
  roadLineAlpha: 0.5,
  outline: null,
  shoreLine: null,
  treeRate: 1,
  treeTint: null,
  },
};
// 風格 4：風格 3 換成深色邊線（道路外緣、島嶼邊緣、懸崖），各區之間不畫線
MAP_STYLES[4] = { ...MAP_STYLES[3], outline: 0x3a2b33, outlineWidth: 3, outlineDistricts: false };
// 風格 5：整張地面直接用概念圖（ground 是圖片和它在地圖上的位置，跟遊戲格子對齊過）
// 程式不再畫草地、道路、人行磚、懸崖、樹和邊線，只畫遊戲需要的東西（空地框、路上的標記、建築）
MAP_STYLES[5] = { ...MAP_STYLES[3], outline: null, waterColor: 0x397884, ground: { image: 'assets/style3/map_concept.jpg', x: 46, y: -80, w: 1708, h: 1992 } };
// 風格 6：原版的樣子，但沒那麼鮮豔
// 各區顏色：原版的顏色往灰綠拉一半（不那麼搶眼），疊淡一點
const SOFT_TINTS = (() => {
  const base = { 中正區: 0x8dc63f, 萬華區: 0x3f7a1a, 大同區: 0xf7941d, 中山區: 0xf7cc1d, 士林區: 0xf5be91, 北投區: 0xed9471,
    內湖區: 0xc5ff49, 松山區: 0xfff949, 南港區: 0x004a80, 信義區: 0x7da7d8, 文山區: 0x002157, 大安區: 0xacd373 };
  const mix = (c, m, t) => Math.round(((c >> 16) & 255) * (1 - t) + ((m >> 16) & 255) * t) << 16
    | Math.round(((c >> 8) & 255) * (1 - t) + ((m >> 8) & 255) * t) << 8 | Math.round((c & 255) * (1 - t) + (m & 255) * t);
  const out = {};
  for (const [k, c] of Object.entries(base)) out[k] = mix(c, 0x8fa874, 0.55);
  return out;
})();
MAP_STYLES[6] = {
  ...MAP_STYLES[1],
  cliffRight: 0x6e5040, cliffRightTop: 0x86817c, cliffLeft: 0x8a6a52, cliffLeftTop: 0x9d9a95,
  tints: SOFT_TINTS, tintAlpha: 0.38, borderAlpha: 0.35,
  // 三種樹用同一個縮放比例（像素大小一致），隨機大小變化縮小
  treeScale: 0.3, treeJitter: [0.95, 1.05],
};
// 風格 7：風格 6 的地面＋新畫的 5 種樹（[圖片代號, 檔案, 出現機率]）
MAP_STYLES[7] = {
  ...MAP_STYLES[6],
  treeScale: 0.32,
  trees: [
    ['bld_tree_round', 'assets/style7/trees/tree_round.png', 5],
    ['bld_tree_cone', 'assets/style7/trees/tree_cone.png', 3],
    ['bld_tree_bush', 'assets/style7/trees/tree_bush.png', 4],
    ['bld_tree_palm', 'assets/style7/trees/tree_palm.png', 1],
    ['bld_tree_flower', 'assets/style7/trees/tree_flower.png', 1],
    ['bld_tree_sakura', 'assets/style7/trees/tree_sakura.png', 1.5], // 櫻花
    ['bld_tree_tung', 'assets/style7/trees/tree_tung.png', 1.5],     // 油桐花
    ['bld_tree_cypress', 'assets/style7/trees/tree_cypress.png', 1.5], // 落羽松
  ],
};
// 風格 8：風格 7＋使用者畫的 8 個地標
// 風格 8 的建築圖：底座菱形左右兩個角在圖片高度的哪裡（0＝最上、1＝最下）。
// 放到地圖上時，用這一排對齊地磚的左右兩個角（不用圖片最底下對齊，因為底座下面還有一段地基側面）
const STYLE8_ANCHORS = {
  bopiliao: 0.569, chief: 0.681, cks: 0.595, longshan: 0.63, office: 0.621, presidential: 0.658, redhouse: 0.594,
  site: 0.479, station: 0.631, taipei101: 0.758, xiahai: 0.559, palace: 0.603, airport: 0.545, ferriswheel: 0.697,
  nangangexpo: 0.572, dadaocheng: 0.513, ntu: 0.536, beitoulibrary: 0.583, nccu: 0.535, beitou: 0.626,
  nightmarket: 0.636, cityhall: 0.616, xingtian: 0.532, arena: 0.559, guandu: 0.629, dihua: 0.631, artmuseum: 0.532,
  grandhotel: 0.554, shilinresidence: 0.552, skm: 0.773, raohe: 0.594, lalaport: 0.583, beitouspring: 0.583,
  ciyou: 0.653, tpac: 0.678, zhinan: 0.67, maokongtea: 0.666, watermuseum: 0.583, dome: 0.532, zoo: 0.595,
  sunyatsen: 0.579, bishan: 0.615,
};
// 底座上下壓扁成剛好 2:1（每張量出底座的寬高比，例如里長豪宅 1.73:1 → 高度乘 0.865）
const STYLE8_SQUASH = {
  bopiliao: 0.928, chief: 0.978, cks: 0.853, longshan: 1, office: 0.842, presidential: 1, redhouse: 1, site: 0.842,
  station: 0.877, taipei101: 0.853, xiahai: 0.853, palace: 1, airport: 1, ferriswheel: 0.966, nangangexpo: 1,
  dadaocheng: 1, ntu: 0.977, beitoulibrary: 0.998, nccu: 0.977, beitou: 0.961, nightmarket: 1, cityhall: 0.961,
  xingtian: 0.977, arena: 1, guandu: 0.986, dihua: 0.834, artmuseum: 0.978, grandhotel: 0.979, shilinresidence: 0.98,
  skm: 0.982, raohe: 0.95, lalaport: 0.987, beitouspring: 0.998, ciyou: 1, tpac: 0.982, zhinan: 1, maokongtea: 1,
  watermuseum: 0.98, dome: 0.978, zoo: 1, sunyatsen: 1, bishan: 1,
};
MAP_STYLES[8] = { ...MAP_STYLES[7], fullTileBuildings: true, buildingAnchors: STYLE8_ANCHORS, buildingSquash: STYLE8_SQUASH }; // 里長、停車場、服務處的圖都有整塊地基，放大到跟地標一樣鋪滿一格
// 預設風格（1）：原版的地面和顏色＋風格 8 的樹和地標建築。完全原版改成 ?style=0
MAP_STYLES[0] = MAP_STYLES[1];
MAP_STYLES[1] = { ...MAP_STYLES[1], trees: MAP_STYLES[8].trees, treeScale: MAP_STYLES[8].treeScale, treeJitter: MAP_STYLES[8].treeJitter,
  fullTileBuildings: true, buildingAnchors: STYLE8_ANCHORS, buildingSquash: STYLE8_SQUASH };
const MAP_STYLE = MAP_STYLES[STYLE];
// 新台北地圖的山（Codex 畫的「層次版」山，一座一張；程式放到台北市裡離路遠的空草地）
// [圖, 山腳左右兩角在圖片高度的哪裡（0＝最上、1＝最下）]
const MOUNTAIN_IMAGES = {
  yangming_1: 'assets/mountains/yangming_1.png', // 陽明山＋文化大學（只放一次，沒有溫泉）
  yangming_2: 'assets/mountains/yangming_2.png', // 陽明山＋擎天崗的牛（只放一次，沒有溫泉）
  yangming_3: 'assets/mountains/yangming_3.png', // 一般的陽明山（有溫泉煙霧，重複用）
  yangming_4: 'assets/mountains/yangming_4.png', // 一般的陽明山（沒有煙霧，北投最左邊）
  hill_1: 'assets/mountains/hill_1.png',         // 內湖、南港的丘陵
  hill_2: 'assets/mountains/hill_2.png',
  hill_3: 'assets/mountains/hill_3.png',         // 象山、四獸山的小山頭
  tea_1: 'assets/mountains/tea_1.png',           // 文山貓空的茶園
  tea_2: 'assets/mountains/tea_2.png',           // 貓空茶園＋纜車（只放一次）
};
// 山腳左右兩角（最寬的那一排）在圖片高度的位置，用來對齊地磚
const MOUNTAIN_ANCHORS = {tea_2: 0.557, yangming_4: 0.735, yangming_3: 0.735, yangming_1: 0.743, yangming_2: 0.736, hill_1: 0.672, hill_2: 0.636, hill_3: 0.619, tea_1: 0.674};
