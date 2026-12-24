// 測試頁（ground-test.html）的背景街區：把市區空地鋪滿房子、學校、公園…（只是裝飾，不影響規則）
// 圖由 tools/cityart/tiles.py 產生。n＝佔幾格（1 或 2×2），h＝圖裡最高的高度，w＝出現機率，
// size：low＝矮（公園、球場，可以放在地標前面）、mid＝一般房子、tall＝高樓（不放在路的前面，免得擋住角色）
const CITY_BLOCKS = {
  homes1: { n: 1, h: 84, w: 5, size: 'mid' },
  homes2: { n: 1, h: 84, w: 5, size: 'mid' },
  homes3: { n: 1, h: 84, w: 5, size: 'mid' },
  homes4: { n: 1, h: 84, w: 5, size: 'mid' },
  homes5: { n: 1, h: 84, w: 5, size: 'mid' },
  homes6: { n: 1, h: 84, w: 5, size: 'mid' },
  shops2: { n: 1, h: 84, w: 6, size: 'mid' },
  shops: { n: 1, h: 84, w: 6, size: 'mid' },
  tower: { n: 1, h: 100, w: 5, size: 'tall' },
  office: { n: 1, h: 84, w: 4, size: 'tall' },
  market: { n: 1, h: 60, w: 3, size: 'mid' },
  courts: { n: 1, h: 40, w: 3, size: 'low' },
  park: { n: 1, h: 44, w: 5, size: 'low' },
  pond: { n: 1, h: 44, w: 3, size: 'low' },
  forest: { n: 1, h: 44, w: 3, size: 'low' },
  flowers: { n: 1, h: 36, w: 2, size: 'low' },
  farm: { n: 1, h: 36, w: 1.5, size: 'low' },
  gas: { n: 1, h: 44, w: 2, size: 'mid' },
  hospital: { n: 1, h: 60, w: 1.5, size: 'mid' },
  fire: { n: 1, h: 60, w: 1.5, size: 'mid' },
  busstation: { n: 1, h: 44, w: 2, size: 'mid' },
  construction: { n: 1, h: 84, w: 1.5, size: 'tall' },
  church: { n: 1, h: 84, w: 1.2, size: 'tall' },
  parking: { n: 1, h: 30, w: 2.5, size: 'low' },
  library: { n: 1, h: 50, w: 2, size: 'mid' },
  riverside: { n: 1, h: 36, w: 0, size: 'low' },
  grove1: { n: 1, h: 40, w: 0, size: 'low' },
  grove2: { n: 1, h: 40, w: 0, size: 'low' },
  grove3: { n: 1, h: 40, w: 0, size: 'low' },
  school: { n: 2, h: 64, w: 0, size: 'mid' },
  baseball: { n: 2, h: 70, w: 0, size: 'low' },
  bigpark: { n: 2, h: 44, w: 0, size: 'low' },
};
// 各區的味道：這些種類在這一區比較常出現
const CITY_FLAVOR = {
  '信義區': { office: 4, tower: 3 }, '中山區': { office: 2, shops: 2 }, '松山區': { homes1: 1.5, park: 1.5 }, '大安區': { tower: 2, library: 2, park: 2 },
  '中正區': { library: 2, office: 2, church: 1.5 }, '大同區': { shops: 2, shops2: 2, market: 3, office: 0 }, '萬華區': { shops: 2, market: 3, office: 0 },
  '南港區': { office: 2, construction: 3 }, '內湖區': { office: 3, tower: 2 }, '士林區': { market: 2, farm: 2, forest: 2 }, '北投區': { farm: 3, forest: 3, flowers: 3, office: 0 }, '文山區': { farm: 3, forest: 3, office: 0 },
};
const CHIEF_ZOOM = 1.1; // 區長的房子有 12 棟一樣的，只放大一點點，才不會搶走地標
const LANDMARK_ZOOM = 1.4; // 測試頁：地標放大幾倍，才不會被背景的房子淹沒

function cityLoad(scene, v) {
  for (const k of Object.keys(CITY_BLOCKS)) scene.load.image(`city_${k}`, `assets/cityblocks/${k}.png${v}`);
}

function drawCityBlocks(scene) {
  const { land, taken, key, district, lots, path } = scene.board;
  const rnd = new Phaser.Math.RandomDataGenerator(['city-1']);
  const road = new Set(path.map((p) => key(p.col, p.row)));
  const lotSet = new Set(lots.filter(Boolean).map((l) => key(l.col, l.row)));
  const cells = [...land].filter((k) => !taken.has(k)).map((k) => k.split(',').map(Number)).sort((a, b) => a[0] + a[1] - b[0] - b[1] || a[0] - b[0]);
  const free = new Set(cells.map(([c, r]) => key(c, r)));
  const placed = []; // [種類, col, row]
  // 後面（畫面上方）是地標：只能放矮的，地標才看得清楚
  const hidesLot = (c, r) => [[-1, 0], [0, -1], [-1, -1]].some(([a, b]) => lotSet.has(key(c + a, r + b)));
  const hidesRoad = (c, r) => [[-1, 0], [0, -1]].some(([a, b]) => road.has(key(c + a, r + b)));
  const urban = (c, r) => scene.urban.has(key(c, r));
  const put = (name, c, r) => {
    const b = CITY_BLOCKS[name], o = scene.iso(c + (b.n - 1) / 2, r + (b.n - 1) / 2);
    for (let i = 0; i < b.n; i++) for (let j = 0; j < b.n; j++) { free.delete(key(c + i, r + j)); taken.add(key(c + i, r + j)); }
    const im = scene.add.image(o.x, o.y, `city_${name}`).setOrigin(0.5, (b.h + 48 * b.n - 1) / (96 * b.n + b.h)).setScale(ISO_W / 384);
    if (b.size === 'low') scene.keepStatic(im.setDepth(-560 + (c + r) * 0.01)); else im.setDepth(o.y - 1);
    placed.push([name, c, r]);
  };
  const near = (name, c, r, d) => placed.some(([n, a, b]) => n === name && Math.max(Math.abs(a - c), Math.abs(b - r)) <= d);
  // 1) 先放 2×2 的大塊：學校、大公園、棒球場
  const spots = rnd.shuffle(cells.slice());
  for (const [name, max, gap] of [['school', 5, 7], ['bigpark', 4, 7], ['baseball', 2, 12]]) {
    let n = 0;
    for (const [c, r] of spots) {
      if (n >= max) break;
      const q = [[0, 0], [1, 0], [0, 1], [1, 1]].map(([a, b]) => [c + a, r + b]);
      if (!q.every(([a, b]) => free.has(key(a, b)) && urban(a, b))) continue;
      if (near(name, c, r, gap)) continue;
      if (name === 'school' && q.some(([a, b]) => hidesLot(a, b))) continue;
      put(name, c, r); n++;
    }
  }
  // 2) 剩下的一格一格挑：旁邊放過的種類不重複
  for (const [c, r] of cells) {
    if (!free.has(key(c, r))) continue;
    if (!urban(c, r)) { put(`grove${rnd.between(1, 3)}`, c, r); continue; } // 河邊、山邊留綠地，種幾群樹
    const fl = CITY_FLAVOR[district.get(key(c, r))] || {};
    const lowOnly = hidesLot(c, r), noTall = hidesRoad(c, r);
    let list = Object.entries(CITY_BLOCKS).filter(([, b]) => b.w > 0 && b.n === 1 && !(lowOnly && b.size !== 'low') && !(noTall && b.size === 'tall'));
    for (const d of [3, 2, 1]) { const l = list.filter(([n, b]) => !near(n, c, r, b.w >= 5 ? Math.min(d, 2) : d + 1)); if (l.length) { list = l; break; } }
    const wt = ([n, b]) => b.w * (fl[n] ?? 1);
    let pick = rnd.frac() * list.reduce((s, x) => s + wt(x), 0);
    put((list.find((x) => (pick -= wt(x)) < 0) || list[0])[0], c, r);
  }
  // 3) 市界外面的新北：零星幾群樹（離河邊一格以上，樹才不會長到水上）
  const { world } = scene.board;
  for (const k of world) {
    if (land.has(k) || taken.has(k) || rnd.frac() > 0.35) continue;
    const [c, r] = k.split(',').map(Number);
    if ([[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1]].every(([a, b]) => world.has(key(c + a, r + b)) && !land.has(key(c + a, r + b)))) put(`grove${rnd.between(1, 2)}`, c, r);
  }
}

// 地標往沒有路的那一側挪一點再放大，比較不會壓到路
function cityLandmark(scene, bld, i) {
  const { key, land, path, lots } = scene.board, l = scene.lotCell(i);
  const busy = new Set([...path, ...lots.filter(Boolean)].map((p) => key(p.col, p.row)));
  const zoom = TILES[i].type === 'chief' ? CHIEF_ZOOM : LANDMARK_ZOOM;
  let dc = 0, dr = 0;
  for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) if (land.has(key(l.col + a, l.row + b)) && !busy.has(key(l.col + a, l.row + b))) { dc += a; dr += b; }
  const s = (zoom - 1) / 2, o = scene.iso(l.col + Math.sign(dc) * s, l.row + Math.sign(dr) * s);
  bld.setPosition(o.x, o.y + (bld.y - bld.lotY) * zoom).setScale(bld.scaleX * zoom, bld.scaleY * zoom);
}
