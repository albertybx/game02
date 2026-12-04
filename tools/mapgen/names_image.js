// 產生「新台北地圖：各區與每一格名字」的圖：先在 repo 根目錄開 python3 -m http.server 8123，再 node tools/mapgen/names_image.js docs/images/新地圖-各區與格子名稱.png
const { chromium } = require('playwright');
(async () => {
  const out = process.argv[2];
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 1400, height: 900 } });
  await pg.goto('http://localhost:8123/index.html');
  await pg.waitForTimeout(1500);
  const data = await pg.evaluate(() => {
    applyTileOptions({ quiz: false, map: 'taipei2' });
    return {
      tiles: TILES.map((t, i) => ({ i, type: t.type, name: t.name, district: t.district || t.area, area: t.area, loop: t.loop, junction: t.junction || null, col: NEW_MAP.tiles[i].col, row: NEW_MAP.tiles[i].row, price: t.price || 0, landmarks: t.district ? LANDMARKS[t.district].map((l) => l.name) : null })),
      land: NEW_MAP.land, rivers: NEW_MAP.rivers, outside: NEW_MAP.outside || [], spawn: NEW_MAP.spawn, districts: DISTRICTS,
      tints: Object.fromEntries(Object.entries(DISTRICT_TINTS_EXPORT || {}).map(([k, v]) => [k, v])),
    };
  }).catch(async () => null);
  let d = data;
  if (!d || !d.tiles) {
    d = await pg.evaluate(() => {
      applyTileOptions({ quiz: false, map: 'taipei2' });
      return {
        tiles: TILES.map((t, i) => ({ i, type: t.type, name: t.name, district: t.district || t.area, area: t.area, loop: t.loop, junction: t.junction || null, col: NEW_MAP.tiles[i].col, row: NEW_MAP.tiles[i].row, price: t.price || 0, landmarks: t.district ? LANDMARKS[t.district].map((l) => l.name) : null })),
        land: NEW_MAP.land, rivers: NEW_MAP.rivers, outside: NEW_MAP.outside || [], spawn: NEW_MAP.spawn, districts: DISTRICTS,
      };
    });
  }
  // 有給 LAYOUT（landmark_layout.json）：照提案把每區 5 格改成地標格，標上地標名字
  const LAYOUT = process.env.LAYOUT ? JSON.parse(require('fs').readFileSync(process.env.LAYOUT, 'utf8')) : null;
  if (LAYOUT) {
    for (const [dist, v] of Object.entries(LAYOUT.districts)) for (const l of v.lots) {
      const t = d.tiles[l.tile];
      t.type = 'property'; t.district = dist; t.lm = l.name; t.undecided = !l.key;
    }
    // 沒被選到的原本空地：改成機會／命運（每區剛好 5 塊地標格）
    d.tiles.forEach((t) => { if (t.type === 'property' && !t.lm) { t.type = t.i % 2 ? 'chance' : 'fate'; t.wasLot = true; } });
  }
  const COL = { 中正區: '#9fd36a', 萬華區: '#6fa84a', 大同區: '#f7a34a', 中山區: '#f5d04a', 士林區: '#f3c39b', 北投區: '#e9967a', 內湖區: '#c9f06a', 松山區: '#f2ec6a', 南港區: '#6f9fd8', 信義區: '#93b8e6', 文山區: '#5a78c0', 大安區: '#b4dc8a' };
  const SHORT = { chance: '機會', fate: '命運', talent: '招募站', mrt: '捷運站', jam: '塞車', tow: '拖吊場', chief: '里長', property: '空地', quiz: '英文' };
  const TYPE_COL = { property: '#ffffff', chief: '#ffec27', chance: '#ff9f43', fate: '#a55eea', talent: '#26de81', mrt: '#29adff', jam: '#ff004d', tow: '#ff004d', road: '#c8c8c8' };
  const W = 100, Hh = 50; // 菱形寬、高
  const iso = (c, r) => ({ x: (c - r) * W / 2, y: (c + r) * Hh / 2 });
  const all = [...d.land.map(([c, r]) => [c, r]), ...d.tiles.map((t) => [t.col, t.row])];
  const xs = all.map(([c, r]) => iso(c, r).x); const ys = all.map(([c, r]) => iso(c, r).y);
  const minX = Math.min(...xs) - W, maxX = Math.max(...xs) + W, minY = Math.min(...ys) - Hh * 2, maxY = Math.max(...ys) + Hh * 2;
  const dia = (c, r, fill, stroke = 'none', sw = 0, op = 1) => { const { x, y } = iso(c, r); return `<polygon points="${x},${y - Hh / 2} ${x + W / 2},${y} ${x},${y + Hh / 2} ${x - W / 2},${y}" fill="${fill}" stroke="${stroke}" stroke-width="${sw}" opacity="${op}"/>`; };
  let svg = '';
  for (const o of d.outside) { const [c, r] = Array.isArray(o) ? o : [o.col, o.row]; const p = iso(c, r); if (p.x < minX || p.x > maxX || p.y < minY || p.y > maxY) continue; svg += dia(c, r, '#d9d2bf'); }
  for (const [c, r, dist] of d.land) svg += dia(c, r, COL[dist] || '#ccc', '#00000010', 0.5, 0.75);
  for (const [, cells] of Object.entries(d.rivers)) for (const [c, r] of cells) { const p = iso(c, r); if (p.x < minX || p.x > maxX || p.y < minY || p.y > maxY) continue; svg += dia(c, r, '#4a90d9'); }
  // 區名（大字，放在該區陸地中心）
  // 區名放在這一區離道路最遠的陸地格（才不會蓋到格子名字）
  const cent = {};
  for (const [c, r, dist] of d.land) {
    const far = Math.min(...d.tiles.map((t) => Math.hypot(t.col - c, t.row - r)));
    const e = cent[dist];
    if (!e || far > e.far) { const p = iso(c, r); cent[dist] = { x: p.x, y: p.y, n: 1, far }; }
  }
  // 路格
  for (const t of d.tiles) {
    const fill = t.loop === 'outer' ? '#3b3b44' : '#7a3b3b';
    svg += dia(t.col, t.row, fill, '#000', 1.5);
  }
  for (const t of d.tiles) {
    const { x, y } = iso(t.col, t.row);
    const label = t.wasLot ? `${SHORT[t.type]}＊` : t.lm ? t.lm : t.type === 'road' ? t.name : t.type === 'property' ? `${(t.district || '').replace('區', '')}空地` : t.type === 'chief' ? `${(t.district || '').replace('區', '')}里長` : SHORT[t.type] || t.type;
    const col = t.undecided ? '#ff77a8' : TYPE_COL[t.type] || '#fff';
    if (t.junction) svg += `<circle cx="${x}" cy="${y}" r="20" fill="#ffec27" stroke="#000" stroke-width="2"/><text x="${x}" y="${y + 6}" class="jn">${t.junction}</text>`;
    svg += `<text x="${x}" y="${y - (t.junction ? 18 : 3)}" class="num">${t.i}</text><text x="${x}" y="${y + (t.junction ? 30 : 12)}" class="nm" fill="${col}">${label}</text>`;
  }
  for (const [dist, e] of Object.entries(cent)) svg += `<text x="${e.x / e.n}" y="${e.y / e.n}" class="dist">${dist}</text>`;
  // 起點附近出生位置
  const legend = Object.entries(TYPE_COL).map(([k, c]) => `<span><i style="background:${c}"></i>${k === 'road' ? '一般道路／橋' : SHORT[k]}</span>`).join('');
  // 各區清單
  const byD = {};
  for (const t of d.tiles) { const dd = t.district || t.area || '其他'; (byD[dd] = byD[dd] || []).push(t); }
  const rows = d.districts.map((dist) => {
    const ts = byD[dist] || [];
    const own = ts.filter((t) => t.type === 'property' || t.type === 'chief');
    const lm = (own.find((t) => t.landmarks) || {}).landmarks || [];
    const list = ts.map((t) => `<b style="color:${TYPE_COL[t.type]}">${t.i}</b> ${t.type === 'road' ? t.name : t.type === 'property' ? (t.lm ? `<span style="color:${t.undecided ? '#ff77a8' : '#fff'}">${t.lm}</span>` : `空地 $${t.price}`) : t.type === 'chief' ? `里長 $${t.price}` : SHORT[t.type]}${t.junction ? `（路口${t.junction}）` : ''}${t.loop !== 'outer' ? '・捷徑' : ''}`).join('、');
    return `<tr><td class="dn" style="background:${COL[dist]}">${dist}<small>${ts.length} 格</small></td><td>${list}${LAYOUT ? '' : `<div class="lm">地標可能蓋成：${lm.join('、')}</div>`}</td></tr>`;
  }).join('');
  const counts = {}; d.tiles.forEach((t) => { counts[t.type] = (counts[t.type] || 0) + 1; });
  const html = `<!doctype html><html><head><meta charset="utf-8"><style>
    @font-face { font-family: Cubic; src: url('http://localhost:8123/assets/fonts/Cubic_11.woff2'); }
    body { margin: 0; background: #1d2b53; color: #fff1e8; font-family: Cubic, sans-serif; width: ${maxX - minX + 40}px; }
    h1 { margin: 20px 30px 4px; font-size: 44px; color: #ffec27; } p.sub { margin: 0 30px 10px; font-size: 20px; color: #c2c3c7; }
    .num { font-size: 15px; fill: #fff; text-anchor: middle; } .nm { font-size: 13px; text-anchor: middle; paint-order: stroke; stroke: #000; stroke-width: 2.5px; }
    .jn { font-size: 18px; text-anchor: middle; fill: #000; } .dist { font-size: 40px; text-anchor: middle; fill: #fff; stroke: #000; stroke-width: 6px; paint-order: stroke; opacity: .92; }
    .lg { margin: 0 30px 10px; font-size: 20px; display: flex; flex-wrap: wrap; gap: 18px; } .lg i { display: inline-block; width: 18px; height: 18px; margin-right: 6px; vertical-align: -3px; border: 2px solid #000; }
    table { margin: 10px 30px 30px; border-collapse: collapse; font-size: 19px; width: ${maxX - minX - 20}px; } td { border: 2px solid #0b1020; padding: 8px 10px; vertical-align: top; background: #29366f; line-height: 1.6; }
    td.dn { width: 110px; color: #000; font-size: 24px; text-align: center; } td.dn small { display: block; font-size: 15px; } .lm { color: #c2c3c7; font-size: 16px; margin-top: 4px; }
  </style></head><body>
    <h1>${LAYOUT ? '新台北地圖：每區 5 個地標格（提案）' : '新台北地圖：各區與每一格'}</h1>${LAYOUT ? '<p class="sub">白字＝現有地標，照真實位置排到最近的格子；粉紅「未定」＝之後要新增的地標；＊＝原本的空地，改成機會／命運。里長格不變。</p>' : ''}
    <p class="sub">版本 ${'VER'}・共 ${d.tiles.length} 格（外圈 ${d.tiles.filter((t) => t.loop === 'outer').length} 格＋捷徑 ${d.tiles.filter((t) => t.loop !== 'outer').length} 格）・深灰＝外圈、暗紅＝捷徑、黃圈＝路口・數字是格子編號（照外圈順向排）・出生位置：${d.spawn.join('、')}</p>
    <p class="sub">格子數量：空地 ${counts.property}、里長 ${counts.chief}、機會 ${counts.chance}、命運 ${counts.fate}、招募站 ${counts.talent}、捷運站 ${counts.mrt}、塞車 ${counts.jam}、拖吊場 ${counts.tow}、道路／橋 ${counts.road}</p>
    <div class="lg">${legend}<span><i style="background:#4a90d9"></i>河</span><span><i style="background:#d9d2bf"></i>新北</span></div>
    <svg width="${maxX - minX}" height="${maxY - minY}" viewBox="${minX} ${minY} ${maxX - minX} ${maxY - minY}" style="margin-left:20px">${svg}</svg>
    <table>${rows}</table>
  </body></html>`;
  const ver = await pg.evaluate(() => window.GAME_VERSION);
  await pg.setViewportSize({ width: Math.ceil(maxX - minX + 60), height: 900 });
  await pg.setContent(html.replace("${'VER'}", ver).replace('VER', ver));
  await pg.waitForTimeout(1200);
  await pg.screenshot({ path: out, fullPage: true });
  console.log('ok', ver);
  await b.close();
})();
