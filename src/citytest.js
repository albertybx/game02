// 測試頁（ground-test.html）的背景：一格只放一棟大房子，房子之間留空地（只是裝飾，不影響規則）
// 圖由 tools/cityart/tiles.py 產生。n＝佔幾格（1 或 2×2），h＝圖裡最高的高度，w＝出現機率，
// size：low＝矮（可以放在地標前面）、mid＝一般房子、tall＝高樓（不放在路的前面，免得擋住角色）
// kind：house＝房子、green＝公園球場、trees＝幾棵樹（沒有地面）、big＝2×2 大塊
const CITY_BLOCKS = {
  apt1: { n: 1, h: 100, w: 4, size: 'mid', kind: 'house' },
  apt2: { n: 1, h: 100, w: 4, size: 'mid', kind: 'house' },
  apt3: { n: 1, h: 100, w: 4, size: 'mid', kind: 'house' },
  apt4: { n: 1, h: 100, w: 4, size: 'mid', kind: 'house' },
  villa1: { n: 1, h: 70, w: 3, size: 'mid', kind: 'house' },
  villa2: { n: 1, h: 70, w: 3, size: 'mid', kind: 'house' },
  arcade: { n: 1, h: 70, w: 3, size: 'mid', kind: 'house' },
  highrise1: { n: 1, h: 130, w: 3, size: 'tall', kind: 'house' },
  highrise2: { n: 1, h: 130, w: 3, size: 'tall', kind: 'house' },
  glass: { n: 1, h: 135, w: 3, size: 'tall', kind: 'house' },
  cafe: { n: 1, h: 60, w: 3, size: 'mid', kind: 'house' },
  market: { n: 1, h: 44, w: 2, size: 'low', kind: 'house' },
  courts: { n: 1, h: 40, w: 2, size: 'low', kind: 'green' },
  park: { n: 1, h: 44, w: 5, size: 'low', kind: 'green' },
  pond: { n: 1, h: 44, w: 2, size: 'low', kind: 'green' },
  flowers: { n: 1, h: 36, w: 1.5, size: 'low', kind: 'green' },
  farm: { n: 1, h: 36, w: 1, size: 'low', kind: 'green' },
  gas: { n: 1, h: 44, w: 1.5, size: 'mid', kind: 'house' },
  hospital: { n: 1, h: 60, w: 1.2, size: 'mid', kind: 'house' },
  fire: { n: 1, h: 60, w: 1.2, size: 'mid', kind: 'house' },
  construction: { n: 1, h: 84, w: 1, size: 'tall', kind: 'house' },
  church: { n: 1, h: 84, w: 1.2, size: 'mid', kind: 'house' },
  library: { n: 1, h: 50, w: 1.5, size: 'mid', kind: 'house' },
  trees1: { n: 1, h: 44, w: 3, size: 'low', kind: 'trees' },
  trees2: { n: 1, h: 44, w: 4, size: 'low', kind: 'trees' },
  trees3: { n: 1, h: 44, w: 3, size: 'low', kind: 'trees' },
  school: { n: 2, h: 64, w: 0, size: 'mid', kind: 'big' },
  baseball: { n: 2, h: 70, w: 0, size: 'low', kind: 'big' },
  bigpark: { n: 2, h: 44, w: 0, size: 'low', kind: 'big' },
};
const CITY_EMPTY = 0.4; // 房子旁邊的空格，有多少比例完全留白
// 各區的味道：這些種類在這一區比較常出現
const CITY_FLAVOR = {
  '信義區': { glass: 4, highrise1: 2 }, '中山區': { glass: 2, cafe: 2 }, '大安區': { highrise1: 2, library: 2, cafe: 2 }, '中正區': { library: 2, arcade: 2 },
  '大同區': { arcade: 4, glass: 0, market: 2 }, '萬華區': { arcade: 4, glass: 0, market: 2 }, '南港區': { glass: 2, construction: 3 }, '內湖區': { glass: 3 },
  '士林區': { villa1: 2, villa2: 2 }, '北投區': { villa1: 3, villa2: 3, glass: 0 }, '文山區': { villa1: 3, villa2: 3, farm: 3, glass: 0 },
};
const CHIEF_ZOOM = 1.1; // 區長的房子有 12 棟一樣的，只放大一點點，才不會搶走地標
const LANDMARK_ZOOM = 1.4; // 測試頁：地標放大幾倍，才不會被背景的房子淹沒

function cityLoad(scene, v) {
  for (const k of Object.keys(CITY_BLOCKS)) scene.load.image(`city_${k}`, `assets/cityblocks/${k}.png${v}`);
}

// 每張圖做兩種大小：拉近用 3 倍放大（一格像素變 3×3，邊緣才清楚），拉遠用原始大小（縮小時不會閃）
function cityTextures(scene) {
  const tm = scene.textures;
  for (const k of Object.keys(CITY_BLOCKS)) {
    if (tm.exists(`citynear_${k}`)) continue;
    const src = tm.get(`city_${k}`).getSourceImage();
    const cv = tm.createCanvas(`citynear_${k}`, src.width * 3, src.height * 3);
    cv.context.imageSmoothingEnabled = false;
    cv.context.drawImage(src, 0, 0, src.width * 3, src.height * 3);
    cv.refresh();
  }
}

function drawCityBlocks(scene) {
  cityTextures(scene);
  const sprites = [];
  const { land, taken, key, district, lots, path, world } = scene.board;
  const rnd = new Phaser.Math.RandomDataGenerator(['city-2']);
  const road = new Set(path.map((p) => key(p.col, p.row)));
  const lotSet = new Set(lots.filter(Boolean).map((l) => key(l.col, l.row)));
  const cells = [...land].filter((k) => !taken.has(k)).map((k) => k.split(',').map(Number)).sort((a, b) => a[0] + a[1] - b[0] - b[1] || a[0] - b[0]);
  const free = new Set(cells.map(([c, r]) => key(c, r)));
  const placed = []; // [種類, col, row]
  const house = new Set(); // 已經有房子的格子
  const SIDE = [[1, 0], [-1, 0], [0, 1], [0, -1]];
  const at = (set, c, r, list) => list.some(([a, b]) => set.has(key(c + a, r + b)));
  const BACK = [[-1, 0], [0, -1], [-1, -1]];
  const urban = (c, r) => scene.urban.has(key(c, r));
  const put = (name, c, r) => {
    const b = CITY_BLOCKS[name], o = scene.iso(c + (b.n - 1) / 2, r + (b.n - 1) / 2);
    for (let i = 0; i < b.n; i++) for (let j = 0; j < b.n; j++) { const k = key(c + i, r + j); free.delete(k); taken.add(k); if (b.kind === 'house' || b.kind === 'big') house.add(k); }
    const im = scene.add.image(o.x, o.y, `city_${name}`).setOrigin(0.5, (b.h + 48 * b.n - 1) / (96 * b.n + b.h)).setScale(ISO_W / 192);
    im.setDepth(b.size === 'low' ? -560 + (c + r) * 0.01 : o.y - 1);
    sprites.push([im, name]);
    placed.push([name, c, r]);
  };
  const near = (name, c, r, d) => placed.some(([n, a, b]) => n === name && Math.max(Math.abs(a - c), Math.abs(b - r)) <= d);
  const choose = (kind, c, r, ok = () => true) => {
    const fl = CITY_FLAVOR[district.get(key(c, r))] || {};
    let list = Object.entries(CITY_BLOCKS).filter(([, b]) => b.kind === kind && b.w > 0 && ok(b));
    for (const d of [4, 3, 2, 1]) { const l = list.filter(([n]) => !near(n, c, r, d)); if (l.length) { list = l; break; } }
    const wt = ([n, b]) => b.w * (fl[n] ?? 1);
    let pick = rnd.frac() * list.reduce((s, x) => s + wt(x), 0);
    return (list.find((x) => (pick -= wt(x)) < 0) || list[0])?.[0];
  };
  // 1) 2×2 的大塊：學校、大公園、棒球場，各放一點點
  const spots = rnd.shuffle(cells.slice());
  for (const [name, max, gap] of [['school', 3, 9], ['bigpark', 2, 12], ['baseball', 1, 12]]) {
    let n = 0;
    for (const [c, r] of spots) {
      if (n >= max) break;
      const q = [[0, 0], [1, 0], [0, 1], [1, 1]].map(([a, b]) => [c + a, r + b]);
      if (!q.every(([a, b]) => free.has(key(a, b)) && urban(a, b)) || near(name, c, r, gap)) continue;
      if (q.some(([a, b]) => at(house, a, b, SIDE) || (name === 'school' && at(lotSet, a, b, BACK)))) continue;
      put(name, c, r); n++;
    }
  }
  // 2) 房子：上下左右都不能緊貼另一棟房子；地標正前方不放
  for (const [c, r] of cells) {
    if (!free.has(key(c, r)) || !urban(c, r) || at(house, c, r, SIDE) || at(lotSet, c, r, BACK)) continue;
    const noTall = at(road, c, r, BACK);
    const name = choose('house', c, r, (b) => !(noTall && b.size === 'tall'));
    if (name) put(name, c, r);
  }
  // 3) 剩下的空格：一部分完全留白，一部分放幾棵樹，少數放公園、球場
  for (const [c, r] of cells) {
    if (!free.has(key(c, r))) continue;
    const f = rnd.frac();
    if (f < CITY_EMPTY) continue;
    const green = urban(c, r) && f > 0.78 && !placed.some(([n, a, b]) => CITY_BLOCKS[n].kind === 'green' && Math.abs(a - c) + Math.abs(b - r) <= 2);
    put(choose(green ? 'green' : 'trees', c, r), c, r);
  }
  // 4) 市界外面的新北：零星幾棵樹（離河邊一格以上）
  for (const k of world) {
    if (land.has(k) || taken.has(k) || rnd.frac() > 0.22) continue;
    const [c, r] = k.split(',').map(Number);
    if ([...SIDE, [1, 1], [-1, -1]].every(([a, b]) => world.has(key(c + a, r + b)) && !land.has(key(c + a, r + b)))) put(`trees${rnd.between(1, 3)}`, c, r);
  }
  cells.forEach(([c, r]) => taken.add(key(c, r))); // 留白的地方也不要再種樹
  // 鏡頭拉近、拉遠時換圖
  let nearNow = false;
  const swap = () => {
    const want = scene.cameras.main.zoom * ISO_W > 230; // 一格在螢幕上超過 230 點就用清楚版
    if (want === nearNow) return;
    nearNow = want;
    for (const [im, n] of sprites) im.setTexture(`${want ? 'citynear' : 'city'}_${n}`).setScale(ISO_W / (want ? 576 : 192));
  };
  scene.events.on('postupdate', swap);
  scene.events.once('shutdown', () => scene.events.off('postupdate', swap));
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
