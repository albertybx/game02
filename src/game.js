// =====================================================================
// 遊戲畫面：斜 45 度（等角）的台北街道地圖 + 遊戲規則
// 畫面上的按鈕、訊息、玩家資訊在 hud.js（另一層，不會跟著地圖捲動）
// =====================================================================

const ISO_W = 128;          // 一格菱形的寬
const ISO_H = 64;           // 一格菱形的高
const ORIGIN_X = 900;       // 地圖畫在世界座標的哪裡
const ORIGIN_Y = 150;
// 這些格子的 AI 圖本身就是一整塊地面，直接蓋在路上
const FULL_TILE_TYPES = ['go', 'jam', 'mrt', 'tow', 'talent', 'quiz'];
// 角色彈跳的高度（原本是 28 和 12，降低 40%）
const CAM_SMOOTH_MS = 70;   // 鏡頭追上角色的速度（毫秒，越小追越快）
const STEP_MS = 200;        // 角色走一格花多久（毫秒）
const HOP_WALK = 17;        // 走路每一步跳多高
const HOP_IDLE = 7;         // 輪到自己時原地跳多高
const LAND_MARGIN = 1;      // 路線外面留幾格陸地（越小，海岸線越貼著路線，地圖形狀越明顯）
const UNOWNED_COLOR = 0x9a9aa6;  // 還沒人買的地：灰色
const SHOW_BUILDING_NAMES = false; // 要不要在建築下面顯示名字
// 每一區的草地染一點不同的顏色（參考台北市行政區圖），一眼看得出哪幾格是同一區
const DISTRICT_TINTS = {
  中正區: 0x8dc63f, 萬華區: 0x3f7a1a, 大同區: 0xf7941d, 中山區: 0xf7cc1d, 士林區: 0xf5be91, 北投區: 0xed9471,
  內湖區: 0xc5ff49, 松山區: 0xfff949, 南港區: 0x004a80, 信義區: 0x7da7d8, 文山區: 0x002157, 大安區: 0xacd373,
};

class GameScene extends Phaser.Scene {
  constructor() { super('game'); }

  init(data) {
    this.playerCount = data.playerCount || 4;
    this.mode = data.mode || 'cpu';
    // 首頁選的回合數、要不要加入英文挑戰格、測驗程度
    if (data.rounds) GAME_RULES.maxRounds = data.rounds;
    this.quizOn = !!data.quiz;
    this.quizLevel = data.quizLevel || 'junior';
    applyTileOptions({ quiz: this.quizOn, map: data.map });
    this.newMap = CURRENT_MAP !== 'classic'; // 新台北、方塊台北都算新地圖（沒有起點、小額捐款…）
    this.map3 = CURRENT_MAP === 'taipei3';  // 方塊台北：路網沒有固定方向，順著來的方向直走
    this.groundImage = this.newMap ? null : MAP_STYLE.ground; // 風格 5 的整張地面圖只對得上經典地圖
    try { const d = Number(localStorage.getItem('tm_dice')); if (d >= 1 && d <= 3) GAME_RULES.dice = d; } catch (e) { /* 沒有就用預設 */ }
    QuizDeck.reset();
    this.round = 1;
    this.current = 0;
    this.gameOver = false;
    this.tileState = TILES.map(() => ({ owner: null, level: 0, since: 0, bonus: 0, favor: [0, 0, 0, 0], landmark: null }));
    this.placePrebuiltLandmarks();
    this.generals = new GeneralSystem(this);
    this.players = [];
    this.cast = normalizeCast(data.cast);
    for (let i = 0; i < this.playerCount; i++) {
      const info = castInfo(this.cast[i]);
      this.players.push({
        id: i,
        ...CHARACTERS[i],
        name: info.name,
        genId: info.genId, // 選戰將當候選人：這位戰將不能招募
        money: GAME_RULES.startMoney,
        fans: GAME_RULES.startFans,
        pos: ROUTE.spawn[i], // 起點錯開，先擲骰的人才不會太有利
        from: this.map3 ? ACTIVE_MAP.spawnFrom[i] : null, // 上一步從哪一格來（路口選方向用；方塊台北靠它決定往哪走）
        exit: null,     // 停在路口時選好的出口 { at, tile, dir }
        dir: 1,         // 行走方向：1 = 照路線順序，-1 = 反方向（搭捷運後會隨機換）
        darkAt: -99,    // 上次「神秘的金援」是第幾回合
        sponsorAt: -99, // 上次「企業贊助」是第幾回合
        visitRound: Phaser.Math.Between(1, GENERAL_RULES.visitWithin), // 第幾回合有戰將登門拜訪
        skip: 0,
        bankrupt: false,
        rallies: 0,     // 辦過幾次造勢晚會
        debated: false, // 發起過辯論挑戰了沒
        human: this.mode === 'hotseat' || i === 0,
      });
    }
    this.generals.retire(this.players.map((p) => p.genId).filter((x) => x !== undefined));
    this.chanceDeck = [];
    this.fateDeck = [];
    this.history = []; // 民調紀錄：[{ round, who, fans: [每位玩家的支持者] }]，結算畫面的趨勢報告用
  }

  recordPoll(who = null) {
    this.history.push({ round: this.round, who, fans: this.players.map((p) => (p.bankrupt ? 0 : p.fans)) });
  }

  create() {
    applyCastTextures(this, this.cast);
    this.cameras.main.setBackgroundColor(0x4a7fb5);
    Music.want('game');
    this.buildBoard();
    this.drawWater();
    this.drawGround();
    this.drawRoad();
    this.drawLots();
    this.drawOutlines();
    TILES.forEach((t, i) => this.refreshTile(i));
    this.stationIcons = [];
    this.drawMountains();
    this.drawTrees();
    this.bakeStatic();
    this.createTokens();
    this.setupCamera();

    this.events.once('shutdown', () => {
      this.gameOver = true;
      this.scene.stop('hud');
    });

    // 啟動上層的 HUD，等它準備好再開始遊戲
    this.scene.launch('hud', { game: this });
    this.hud = this.scene.get('hud');
    this.hud.events.once('create', () => {
      // 機會／命運、戰將的成果：訊息跳出畫面中央的事件框
      const boxed = (obj, fn) => {
        const orig = obj[fn].bind(obj);
        obj[fn] = async (...a) => { this.hud.boxOn++; try { return await orig(...a); } finally { this.hud.boxOn--; } };
      };
      boxed(this, 'applyCard');
      ['finishMission', 'finishWoo', 'stakeBattle', 'debate', 'scandal', 'loyaltyAll', 'onRecruit', 'visit'].forEach((fn) => boxed(this.generals, fn));
      // 卡片叫你移動後，走到的格子是一般訊息
      const rt = this.resolveTile.bind(this);
      this.resolveTile = async (...a) => { const s = this.hud.boxOn; this.hud.boxOn = 0; try { return await rt(...a); } finally { this.hud.boxOn = s; } };
      this.runGame();
    });
  }

  // ---------- 地圖形狀 ----------
  // 照 data.js 的 MAP_ROUTE 算出：路線上每一格、陸地範圍、每個地標/里長的空地、中間公園的位置
  buildBoard() {
    const key = (c, r) => `${c},${r}`;
    // 1. 路線：從每個轉彎點一格一格走到下一個轉彎點
    const path = [];
    if (this.newMap) ACTIVE_MAP.tiles.forEach((m) => path.push({ col: m.col, row: m.row }));
    else for (let k = 0; k < MAP_ROUTE.length; k++) {
      const [c0, r0] = MAP_ROUTE[k];
      const [c1, r1] = MAP_ROUTE[(k + 1) % MAP_ROUTE.length];
      const dc = Math.sign(c1 - c0);
      const dr = Math.sign(r1 - r0);
      let c = c0;
      let r = r0;
      while (c !== c1 || r !== r1) { path.push({ col: c, row: r }); c += dc; r += dr; }
    }
    if (path.length !== TILES.length) console.warn(`地圖路線有 ${path.length} 格，但 TILES 有 ${TILES.length} 格，兩個要一樣`);
    const onPath = new Set(path.map((p) => key(p.col, p.row)));
    // 方塊台北：格子之間還有不算步數的灰色路（轉角等），也是路
    const extraRoad = this.map3 ? ACTIVE_MAP.roads.map(([c, r]) => ({ col: c, row: r })) : [];
    extraRoad.forEach((p) => onPath.add(key(p.col, p.row)));

    // 2. 陸地：照 data.js 的 MAP_LAND（真實台北市的形狀）
    const land = new Set();
    if (this.newMap) ACTIVE_MAP.land.forEach(([c, r]) => land.add(key(c, r)));
    else MAP_LAND.forEach((line, r) => [...line].forEach((ch, c) => { if (ch !== '.') land.add(key(c, r)); }));
    path.forEach((p) => land.add(key(p.col, p.row)));
    const cs = [...land].map((k) => Number(k.split(',')[0]));
    const rs = [...land].map((k) => Number(k.split(',')[1]));
    const minC = Math.min(...cs) - 2;
    const maxC = Math.max(...cs) + 2;
    const minR = Math.min(...rs) - 2;
    const maxR = Math.max(...rs) + 2;

    // 3. 從外圍往內灌水，灌不到的就是路線圍起來的「城市內部」
    const outside = new Set();
    const stack = [[minC, minR]];
    while (stack.length) {
      const [c, r] = stack.pop();
      const k = key(c, r);
      if (c < minC || c > maxC || r < minR || r > maxR || outside.has(k) || onPath.has(k)) continue;
      outside.add(k);
      stack.push([c + 1, r], [c - 1, r], [c, r + 1], [c, r - 1]);
    }
    const inside = new Set([...land].filter((k) => !outside.has(k) && !onPath.has(k)));

    // 4. 地標和里長的空地：選路旁邊一格。優先選「後面」（畫面上方），建築才不會擋住路上的角色
    const taken = new Set(onPath);
    const lots = [];
    TILES.forEach((t, i) => {
      if (t.type !== 'property' && t.type !== 'chief') return;
      if (this.map3 && ACTIVE_MAP.lots[i]) { // 方塊台北：建築蓋在路旁、自己那一區的方塊裡（資料算好了）
        const [c, r] = ACTIVE_MAP.lots[i];
        taken.add(key(c, r));
        lots[i] = { col: c, row: r };
        return;
      }
      const { col, row } = path[i];
      const cands = [[col - 1, row], [col, row - 1], [col + 1, row], [col, row + 1]];
      const pick = cands.find(([c, r]) => land.has(key(c, r)) && !taken.has(key(c, r)));
      if (!pick) { console.warn(`${t.name} 旁邊找不到空地`); return; }
      taken.add(key(pick[0], pick[1]));
      lots[i] = { col: pick[0], row: pick[1] };
    });

    // 5. 公園（噴水池佔 2x2 格）：找城市內部最靠近中心、四格都空著的位置
    const insideList = [...inside].map((k) => k.split(',').map(Number));
    const cx = insideList.reduce((n, [c]) => n + c, 0) / insideList.length;
    const cy = insideList.reduce((n, [, r]) => n + r, 0) / insideList.length;
    let park = null;
    let best = Infinity;
    for (const [c, r] of insideList) {
      const block = [[c, r], [c + 1, r], [c, r + 1], [c + 1, r + 1]];
      if (!block.every(([a, b]) => inside.has(key(a, b)) && !taken.has(key(a, b)))) continue;
      const d = (c + 0.5 - cx) ** 2 + (r + 0.5 - cy) ** 2;
      if (d < best) { best = d; park = { col: c, row: r }; }
    }
    if (park) [[0, 0], [1, 0], [0, 1], [1, 1]].forEach(([a, b]) => taken.add(key(park.col + a, park.row + b)));

    // 6. 每一格陸地屬於哪一區：離它最近的路線格子是哪一區（特殊格算前一格的區）
    const tileDistrict = [];
    let last = TILES.find((t) => t.district).district;
    for (let k = 0; k < TILES.length; k++) { if (TILES[k].district) last = TILES[k].district; tileDistrict[k] = last; }
    const district = new Map();
    if (this.newMap) { // 新地圖：每一格陸地屬於哪一區，資料裡都寫好了
      ACTIVE_MAP.land.forEach(([c, r, d]) => district.set(key(c, r), d));
      ACTIVE_MAP.tiles.forEach((m) => district.set(key(m.col, m.row), m.district));
    }
    let frontier = this.newMap ? [] : path.map((p, k) => [p.col, p.row, tileDistrict[k]]);
    frontier.forEach(([c, r, d]) => district.set(key(c, r), d));
    while (frontier.length) {
      const next = [];
      for (const [c, r, d] of frontier) {
        for (const [dc, dr] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
          const k = key(c + dc, r + dr);
          if (!land.has(k) || district.has(k)) continue;
          district.set(k, d);
          next.push([c + dc, r + dr, d]);
        }
      }
      frontier = next;
    }

    // 新地圖：台北市外面還有新北的陸地（只是畫面，不能走、沒有區），world＝台北市＋新北
    const world = new Set(land);
    if (this.newMap && ACTIVE_MAP.outside) ACTIVE_MAP.outside.forEach(([c, r]) => world.add(key(c, r)));
    this.board = { path, extraRoad, land, world, inside, lots, park, taken, minC, maxC, minR, maxR, key, district };
  }

  // 把收集到的「不會動的地面」畫進一張大圖，然後刪掉原本的一百多個小物件
  bakeStatic() {
    const list = this.staticParts || [];
    if (!list.length) return;
    const pts = [...this.board.world].map((k) => { const [c, r] = k.split(',').map(Number); return this.iso(c, r); });
    const x0 = Math.floor(Math.min(...pts.map((q) => q.x)) - ISO_W);
    const y0 = Math.floor(Math.min(...pts.map((q) => q.y)) - ISO_H);
    const w = Math.ceil(Math.max(...pts.map((q) => q.x)) + ISO_W - x0);
    const h = Math.ceil(Math.max(...pts.map((q) => q.y)) + ISO_H + 60 - y0);
    // 照原本的前後順序畫；切成 2048 大小的幾塊（有些手機一張圖太大會畫不出來）
    list.sort((a, b) => a.depth - b.depth);
    const CH = 2048;
    for (let bx = 0; bx < w; bx += CH) {
      for (let by = 0; by < h; by += CH) {
        const cw = Math.min(CH, w - bx);
        const chh = Math.min(CH, h - by);
        const rt = this.add.renderTexture(x0 + bx, y0 + by, cw, chh).setOrigin(0).setDepth(-900);
        for (const o of list) rt.draw(o, -x0 - bx, -y0 - by);
        rt.render();
      }
    }
    for (const o of list) o.destroy();
    this.staticParts = [];
  }

  // 記下一個「不會動的地面」物件，等一下合成進大圖
  keepStatic(o) {
    (this.staticParts = this.staticParts || []).push(o);
    return o;
  }

  // ---------- 座標 ----------
  // 第 i 格在地圖上的 (col,row)
  ringCell(i) {
    return this.board.path[i];
  }

  // 方格 (col,row) → 螢幕上菱形中心點
  iso(col, row) {
    return { x: ORIGIN_X + (col - row) * (ISO_W / 2), y: ORIGIN_Y + (col + row) * (ISO_H / 2) };
  }

  tileCenter(i) {
    const { col, row } = this.ringCell(i);
    return this.iso(col, row);
  }

  // 地標/里長旁邊的空地
  lotCell(i) {
    return this.board.lots[i] || null;
  }

  diamond(g, cx, cy, w, h, fill, alpha = 1) {
    g.fillStyle(fill, alpha);
    g.fillPoints([
      { x: cx, y: cy - h / 2 }, { x: cx + w / 2, y: cy },
      { x: cx, y: cy + h / 2 }, { x: cx - w / 2, y: cy },
    ], true);
  }

  diamondLine(g, cx, cy, w, h, width, color, alpha = 1) {
    g.lineStyle(width, color, alpha);
    g.strokePoints([
      { x: cx, y: cy - h / 2 }, { x: cx + w / 2, y: cy },
      { x: cx, y: cy + h / 2 }, { x: cx - w / 2, y: cy },
    ], true);
  }

  // ---------- 畫地圖 ----------
  drawWater() {
    // 風格 5：地圖外面的水用純色（整張地面圖的邊緣也淡成這個顏色，接起來看不出接縫）
    if (MAP_STYLE.waterColor !== undefined) {
      this.add.rectangle(-2600, -1800, 8000, 6000, MAP_STYLE.waterColor).setOrigin(0).setDepth(-1000);
      return;
    }
    // 背景的河水：有 AI 畫的材質就鋪滿並慢慢流動，沒有就畫簡單的波紋
    if (this.textures.exists('bld_water')) {
      const water = this.add.tileSprite(-2600, -1800, 8000, 6000, 'bld_water').setOrigin(0).setDepth(-1000);
      this.tweens.add({ targets: water, tilePositionX: 128, tilePositionY: 64, duration: 9000, repeat: -1 });
      return;
    }
    const g = this.add.graphics().setDepth(-1000);
    const rnd = new Phaser.Math.RandomDataGenerator(['water']);
    for (let k = 0; k < 300; k++) {
      g.fillStyle(0x6fa3d6, 0.8);
      g.fillRect(rnd.between(-800, 2600), rnd.between(-600, 1800), rnd.between(12, 36), 4);
    }
  }

  drawGround() {
    // 風格 5：整張地面直接用一張圖（草地、懸崖、樹都畫在圖裡了）
    if (this.groundImage && this.textures.exists('style_ground')) {
      const gr = this.groundImage;
      this.add.image(gr.x, gr.y, 'style_ground').setOrigin(0).setDisplaySize(gr.w, gr.h).setDepth(-900);
      this.drawPark();
      return;
    }
    const { land, key, park } = this.board;
    const round = this.newMap; // 新地圖：海岸線修成圓弧（不是一格一格的鋸齒）
    if (round) this.drawRoundGround();
    const g = this.keepStatic(this.add.graphics().setDepth(-900));
    const sides = this.keepStatic(this.add.graphics().setDepth(-950));
    const rnd = new Phaser.Math.RandomDataGenerator(['grass']);
    const textured = this.textures.exists('bld_grass_tile');
    for (const k of round ? [] : land) {
      const [col, row] = k.split(',').map(Number);
      const { x, y } = this.iso(col, row);
      // 海岸：前面（右下、左下）沒有陸地的邊，畫出土和石頭的側面，像一塊浮在水上的地
      const R = { x: x + ISO_W / 2, y };
      const B = { x, y: y + ISO_H / 2 };
      const L = { x: x - ISO_W / 2, y };
      if (!land.has(key(col + 1, row))) {
        sides.fillStyle(MAP_STYLE.cliffRight, 1).fillPoints([R, B, { x: B.x, y: B.y + 40 }, { x: R.x, y: R.y + 40 }], true);
        sides.fillStyle(MAP_STYLE.cliffRightTop, 1).fillPoints([R, B, { x: B.x, y: B.y + 8 }, { x: R.x, y: R.y + 8 }], true);
        if (MAP_STYLE.shoreLine !== null) sides.lineStyle(3, MAP_STYLE.shoreLine, 0.9).lineBetween(R.x, R.y + 43, B.x, B.y + 43);
      }
      if (!land.has(key(col, row + 1))) {
        sides.fillStyle(MAP_STYLE.cliffLeft, 1).fillPoints([L, B, { x: B.x, y: B.y + 40 }, { x: L.x, y: L.y + 40 }], true);
        sides.fillStyle(MAP_STYLE.cliffLeftTop, 1).fillPoints([L, B, { x: B.x, y: B.y + 8 }, { x: L.x, y: L.y + 8 }], true);
        if (MAP_STYLE.shoreLine !== null) sides.lineStyle(3, MAP_STYLE.shoreLine, 0.9).lineBetween(L.x, L.y + 43, B.x, B.y + 43);
      }
      if (textured) {
        this.keepStatic(this.add.image(x, y, 'bld_grass_tile').setDepth(-899).setScale(STYLE > 1 ? 1.04 : 1));
        continue;
      }
      this.diamond(g, x, y, ISO_W, ISO_H, (col + row) % 2 === 0 ? 0x5fb34a : 0x56a843);
      for (let n = 0; n < 6; n++) {
        g.fillStyle(rnd.frac() < 0.5 ? 0x7bc85f : 0x479135, 1);
        g.fillRect(x + rnd.between(-36, 32), y + rnd.between(-12, 10), 4, 4);
      }
    }
    // 各區草地蓋一層淡淡的顏色
    const tintG = this.keepStatic(this.add.graphics().setDepth(-860));
    const tintWhole = STYLE > 1; // 新風格：整層一起半透明，相鄰格子重疊處不會變深成接縫線
    if (tintWhole) tintG.setAlpha(MAP_STYLE.tintAlpha);
    for (const k of round ? [] : land) {
      const [col, row] = k.split(',').map(Number);
      const c = (MAP_STYLE.tints || DISTRICT_TINTS)[this.board.district.get(k)];
      if (c === undefined) continue;
      const { x, y } = this.iso(col, row);
      this.diamond(tintG, x, y, ISO_W + 1, ISO_H + 1, c, tintWhole ? 1 : MAP_STYLE.tintAlpha);
    }
    // 區界線：旁邊是別的區，就在那條邊畫一條白線
    const border = this.keepStatic(this.add.graphics().setDepth(-850));
    border.lineStyle(4, 0xffffff, MAP_STYLE.borderAlpha);
    for (const k of land) {
      const [col, row] = k.split(',').map(Number);
      const d = this.board.district.get(k);
      const { x, y } = this.iso(col, row);
      const T = { x, y: y - ISO_H / 2 };
      if (land.has(key(col - 1, row)) && this.board.district.get(key(col - 1, row)) !== d) border.lineBetween(x - ISO_W / 2, y, T.x, T.y);
      if (land.has(key(col, row - 1)) && this.board.district.get(key(col, row - 1)) !== d) border.lineBetween(T.x, T.y, x + ISO_W / 2, y);
    }
    this.drawPark();
  }

  // ---------- 圓弧海岸（新地圖）----------
  // 找出陸地的外框（含河岸），把轉角修圓。道路格子的角不動，路面才不會懸在水上。
  roundCoast() {
    if (this.coastLoops) return this.coastLoops;
    const { key } = this.board;
    const land = this.board.world; // 新地圖：台北市＋外面的新北，只有河和最外圍是岸
    const road = new Set([...this.board.path, ...this.board.extraRoad].map((c) => key(c.col, c.row))); // 道路格子的角不動
    // 地標／里長的空地也不動：建築的底座是尖角菱形，岸邊修圓的話建築邊緣會突出到水上
    this.board.lots.forEach((l) => { if (l) road.add(key(l.col, l.row)); });
    // 菱形四個角在「半格座標」上的位置：上(c-.5,r-.5) 右(c+.5,r-.5) 下(c+.5,r+.5) 左(c-.5,r+.5)
    const corner = (c, r, k) => [[2 * c - 1, 2 * r - 1], [2 * c + 1, 2 * r - 1], [2 * c + 1, 2 * r + 1], [2 * c - 1, 2 * r + 1]][k];
    const nbr = (c, r, k) => [[c, r - 1], [c + 1, r], [c, r + 1], [c - 1, r]][k]; // 上→右 的邊對著 (c,r-1)…
    const edges = new Map(); // 起點 → [{to, cell}]
    const fixed = new Set();
    for (const k of land) {
      const [c, r] = k.split(',').map(Number);
      for (let s = 0; s < 4; s++) {
        const [nc, nr] = nbr(c, r, s);
        if (land.has(key(nc, nr))) continue;
        const a = corner(c, r, s), b = corner(c, r, (s + 1) % 4);
        const ak = a.join(','), list = edges.get(ak) || [];
        list.push({ a, b, cell: k, used: false });
        edges.set(ak, list);
      }
      if (road.has(k)) for (let s = 0; s < 4; s++) fixed.add(corner(c, r, s).join(','));
    }
    const loops = [];
    for (const list of edges.values()) {
      for (const e0 of list) {
        if (e0.used) continue;
        const pts = [];
        let e = e0;
        while (e && !e.used) {
          e.used = true;
          pts.push({ h: e.a, fixed: fixed.has(e.a.join(',')) });
          const cand = (edges.get(e.b.join(',')) || []).filter((x) => !x.used);
          e = cand.find((x) => x.cell === e.cell) || cand[0]; // 兩塊陸地只碰到一個角：分開走，各自修圓
        }
        if (pts.length >= 3) loops.push(pts);
      }
    }
    // 半格座標 → 畫面座標，再修圓 3 次（每個轉角切掉兩邊各 1/4）
    this.coastLoops = loops.map((pts) => {
      let p = pts.map((q) => ({ ...this.iso(q.h[0] / 2, q.h[1] / 2), fixed: q.fixed }));
      for (let it = 0; it < 3; it++) {
        const out = [];
        p.forEach((v, i) => {
          if (v.fixed) { out.push(v); return; }
          const a = p[(i + p.length - 1) % p.length], b = p[(i + 1) % p.length];
          out.push({ x: v.x + (a.x - v.x) / 4, y: v.y + (a.y - v.y) / 4 });
          out.push({ x: v.x + (b.x - v.x) / 4, y: v.y + (b.y - v.y) / 4 });
        });
        p = out;
      }
      return p;
    });
    return this.coastLoops;
  }

  // 測試頁（ground-test.html，window.GROUND_TEST）：哪些台北市的格子算「市區」，改鋪水泥地。
  // 綠地只留在：靠河、靠海的第一格（河濱），陽明山，以及內湖、南港、信義、文山、北投、士林靠新北邊界 3 格內的山邊
  urbanCells(taipei) {
    const urban = new Set();
    if (!window.GROUND_TEST) return urban;
    const { key, district, world, path } = this.board;
    const pathTop = {};
    path.forEach((p) => { const d = district.get(key(p.col, p.row)); pathTop[d] = Math.min(pathTop[d] ?? 1e9, p.col + p.row); });
    const near = (c, r, n, test) => { for (let dc = -n; dc <= n; dc++) for (let dr = -n; dr <= n; dr++) if (Math.abs(dc) + Math.abs(dr) <= n && test(key(c + dc, r + dr))) return true; return false; };
    const hilly = new Set(['內湖區', '南港區', '信義區', '文山區', '北投區', '士林區']);
    for (const k of taipei) {
      const [c, r] = k.split(',').map(Number);
      const d = district.get(k);
      if (near(c, r, 1, (nk) => !world.has(nk))) continue; // 河濱、海邊
      if ((d === '北投區' || d === '士林區') && c + r <= Math.min(pathTop['北投區'], pathTop['士林區']) - 2) continue; // 陽明山
      if (hilly.has(d) && near(c, r, 3, (nk) => world.has(nk) && !taipei.has(nk))) continue; // 靠新北的山邊
      urban.add(k);
    }
    this.urban = urban;
    return urban;
  }

  drawRoundGround() {
    let { land, key, district } = this.board;
    const loops = this.roundCoast();
    // 1) 懸崖：外框上朝下（朝向畫面前方）的線段往下長出 40 像素的土牆
    const sides = this.keepStatic(this.add.graphics().setDepth(-950));
    for (const p of loops) {
      p.forEach((a, i) => {
        const b = p[(i + 1) % p.length];
        const nx = b.y - a.y, ny = -(b.x - a.x); // 陸地外側的方向
        if (ny <= 0) return;
        const right = nx > 0;
        sides.fillStyle(right ? MAP_STYLE.cliffRight : MAP_STYLE.cliffLeft, 1)
          .fillPoints([a, b, { x: b.x, y: b.y + 40 }, { x: a.x, y: a.y + 40 }], true);
        sides.fillStyle(right ? MAP_STYLE.cliffRightTop : MAP_STYLE.cliffLeftTop, 1)
          .fillPoints([a, b, { x: b.x, y: b.y + 8 }, { x: a.x, y: a.y + 8 }], true);
        if (MAP_STYLE.shoreLine !== null) sides.lineStyle(3, MAP_STYLE.shoreLine, 0.9).lineBetween(a.x, a.y + 43, b.x, b.y + 43);
      });
    }
    // 2) 草地＋各區顏色：畫在畫布上，剪成圓弧外框的形狀（切成 2048 的幾塊，手機才畫得出來）
    const all = loops.flat();
    const x0 = Math.floor(Math.min(...all.map((q) => q.x))) - 2, y0 = Math.floor(Math.min(...all.map((q) => q.y))) - 2;
    const W = Math.ceil(Math.max(...all.map((q) => q.x))) + 2 - x0, H = Math.ceil(Math.max(...all.map((q) => q.y))) + 2 - y0;
    // 要鋪草的格子：陸地＋旁邊的水（圓弧凹進去的地方會用到一點點）
    const cells = new Map();
    const taipei = land;
    land = this.board.world; // 外面新北的格子也鋪草地（沒有區的顏色）
    for (const k of land) cells.set(k, district.get(k));
    for (const k of land) {
      const [c, r] = k.split(',').map(Number);
      for (const [dc, dr] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1], [1, -1], [-1, 1]]) {
        const nk = key(c + dc, r + dr);
        if (!cells.has(nk)) cells.set(nk, district.get(k));
      }
    }
    const grass = this.textures.exists('bld_grass_tile') ? this.textures.get('bld_grass_tile').getSourceImage() : null;
    const gs = STYLE > 1 ? 1.04 : 1;
    const urban = this.urbanCells(taipei); // 測試頁（ground-test.html）：市區的格子改成水泥、柏油色
    const urbanRnd = new Phaser.Math.RandomDataGenerator(['urban']);
    const URBAN = ['#b9b1a3', '#c3bba9', '#aea89d', '#bfb3a0', '#b4ada4'];
    const tints = MAP_STYLE.tints || DISTRICT_TINTS;
    const diamond = (ctx, x, y, w, h) => { ctx.beginPath(); ctx.moveTo(x, y - h / 2); ctx.lineTo(x + w / 2, y); ctx.lineTo(x, y + h / 2); ctx.lineTo(x - w / 2, y); ctx.closePath(); };
    const CH = 2048;
    this.roundGroundN = (this.roundGroundN || 0) + 1;
    for (let bx = 0; bx < W; bx += CH) {
      for (let by = 0; by < H; by += CH) {
        const cw = Math.min(CH, W - bx), chh = Math.min(CH, H - by);
        const tk = `round_ground_${this.roundGroundN}_${bx}_${by}`;
        if (this.textures.exists(tk)) this.textures.remove(tk);
        const tex = this.textures.createCanvas(tk, cw, chh);
        const ctx = tex.getContext();
        const ox = -x0 - bx, oy = -y0 - by;
        ctx.save();
        ctx.beginPath();
        for (const p of loops) { p.forEach((q, i) => (i ? ctx.lineTo(q.x + ox, q.y + oy) : ctx.moveTo(q.x + ox, q.y + oy))); ctx.closePath(); }
        ctx.clip('evenodd');
        for (const [k] of [...cells].sort((a, b) => { const [ac, ar] = a[0].split(',').map(Number), [bc, br] = b[0].split(',').map(Number); return ac + ar - bc - br; })) {
          const [c, r] = k.split(',').map(Number);
          const { x, y } = this.iso(c, r);
          if (urban.has(k)) {
            // 水泥地：幾種相近的灰米色隨機挑，加一點小斑點；每 2 格畫一條淡淡的線，看起來像一個個街廓
            ctx.fillStyle = URBAN[urbanRnd.between(0, URBAN.length - 1)]; diamond(ctx, x + ox, y + oy, ISO_W + 1, ISO_H + 1); ctx.fill();
            for (let n = 0; n < 8; n++) {
              ctx.fillStyle = urbanRnd.frac() < 0.5 ? 'rgba(255,255,255,0.18)' : 'rgba(60,50,40,0.12)';
              ctx.fillRect(x + ox + urbanRnd.between(-34, 30), y + oy + urbanRnd.between(-11, 9), 4, 4);
            }
            if (c % 2 === 0 || r % 2 === 0) {
              ctx.strokeStyle = 'rgba(245,240,228,0.55)'; ctx.lineWidth = 2; ctx.beginPath();
              if (c % 2 === 0) { ctx.moveTo(x + ox - ISO_W / 2, y + oy); ctx.lineTo(x + ox, y + oy - ISO_H / 2); }
              if (r % 2 === 0) { ctx.moveTo(x + ox, y + oy - ISO_H / 2); ctx.lineTo(x + ox + ISO_W / 2, y + oy); }
              ctx.stroke();
            }
          } else if (grass) ctx.drawImage(grass, x + ox - (ISO_W * gs) / 2, y + oy - (ISO_H * gs) / 2, ISO_W * gs, ISO_H * gs);
          else { ctx.fillStyle = (c + r) % 2 === 0 ? '#5fb34a' : '#56a843'; diamond(ctx, x + ox, y + oy, ISO_W + 1, ISO_H + 1); ctx.fill(); }
        }
        // 各區顏色：先整層畫好，再半透明疊上去（相鄰格子才不會有深色接縫）
        const layer = document.createElement('canvas');
        layer.width = cw; layer.height = chh;
        const lc = layer.getContext('2d');
        for (const [k, d] of cells) {
          const col = tints[d];
          if (col === undefined) continue;
          const [c, r] = k.split(',').map(Number);
          const { x, y } = this.iso(c, r);
          lc.fillStyle = '#' + col.toString(16).padStart(6, '0');
          diamond(lc, x + ox, y + oy, ISO_W + 2, ISO_H + 2); lc.fill();
        }
        ctx.globalAlpha = MAP_STYLE.tintAlpha * (urban.size ? 0.55 : 1); // 測試頁：水泥地上的區顏色淡一點
        ctx.drawImage(layer, 0, 0);
        ctx.restore();
        tex.refresh();
        this.keepStatic(this.add.image(x0 + bx, y0 + by, tk).setOrigin(0).setDepth(-899));
      }
    }
    // 3) 台北市的市界：台北市的格子旁邊是新北（不是河）就畫一條線
    const edgeG = this.keepStatic(this.add.graphics().setDepth(-845));
    edgeG.lineStyle(4, 0xffffff, 0.85);
    for (const k of taipei) {
      const [c, r] = k.split(',').map(Number);
      const { x, y } = this.iso(c, r);
      const T = { x, y: y - ISO_H / 2 }, R = { x: x + ISO_W / 2, y }, B = { x, y: y + ISO_H / 2 }, L = { x: x - ISO_W / 2, y };
      for (const [a, b, nk] of [[L, T, key(c - 1, r)], [T, R, key(c, r - 1)], [R, B, key(c + 1, r)], [B, L, key(c, r + 1)]]) {
        if (this.board.world.has(nk) && !taipei.has(nk)) edgeG.lineBetween(a.x, a.y, b.x, b.y);
      }
    }
  }

  // 圓弧海岸的深色邊線（有邊線的風格才畫）
  drawRoundOutlines(g, cliff) {
    for (const p of this.roundCoast()) {
      p.forEach((a, i) => {
        const b = p[(i + 1) % p.length], c = p[(i + 2) % p.length];
        g.lineBetween(a.x, a.y, b.x, b.y);
        const f1 = -(b.x - a.x) > 0, f2 = -(c.x - b.x) > 0;
        if (f1) cliff.lineBetween(a.x, a.y + 40, b.x, b.y + 40);
        if (f1 !== f2) cliff.lineBetween(b.x, b.y, b.x, b.y + 40); // 懸崖的左右兩端
      });
    }
  }

  // 城市中間的公園噴水池（佔 2x2 格）
  drawPark() {
    const g = this.add.graphics().setDepth(-900);
    const { park } = this.board;
    if (park) {
      const c = this.iso(park.col + 0.5, park.row + 0.5);
      if (this.textures.exists('bld_fountain')) {
        const f = this.add.image(c.x, c.y + ISO_H + 2, 'bld_fountain').setOrigin(0.5, 1);
        f.setScale((ISO_W * 2 + 4) / f.width).setDepth(c.y);
      } else {
        this.diamond(g, c.x, c.y, ISO_W * 1.8, ISO_H * 1.8, 0xd9c7a3);
        this.diamond(g, c.x, c.y, ISO_W * 0.9, ISO_H * 0.9, 0x29adff);
      }
    }
  }

  // 深色邊線（風格 2）：道路外緣、島嶼邊緣、懸崖的轉角和底部；各區草地之間不畫
  drawOutlines() {
    if (MAP_STYLE.outline === null) return;
    const { land, key } = this.board;
    const road = new Set([...this.board.path, ...this.board.extraRoad].map((c) => key(c.col, c.row)));
    const g = this.keepStatic(this.add.graphics().setDepth(-795));
    const cliff = this.keepStatic(this.add.graphics().setDepth(-940));
    const lw = MAP_STYLE.outlineWidth || 3;
    g.lineStyle(lw, MAP_STYLE.outline, 0.9);
    cliff.lineStyle(lw, MAP_STYLE.outline, 0.9);
    const district = this.board.district;
    const corners = new Map(); // 懸崖邊的端點 → 用到它的邊的方向
    const mark = (p, dir) => { const k = `${p.x},${p.y}`; const e = corners.get(k) || { p, dirs: [] }; e.dirs.push(dir); corners.set(k, e); };
    for (const k of land) {
      const [col, row] = k.split(',').map(Number);
      const { x, y } = this.iso(col, row);
      const T = { x, y: y - ISO_H / 2 }, R = { x: x + ISO_W / 2, y }, B = { x, y: y + ISO_H / 2 }, L = { x: x - ISO_W / 2, y };
      // 四條邊和旁邊那一格：左上(col-1)、右上(row-1)、右下(col+1)、左下(row+1)
      const edges = [[L, T, key(col - 1, row), 0], [T, R, key(col, row - 1), 1], [R, B, key(col + 1, row), 2], [B, L, key(col, row + 1), 3]];
      for (const [a, b, nk, side] of edges) {
        const edgeOfLand = !land.has(nk) && !this.newMap; // 新地圖的海岸另外用圓弧畫
        const edgeOfRoad = road.has(k) && !road.has(nk);
        // 各區之間：只畫左上、右上兩條邊，同一條線才不會畫兩次
        const edgeOfDistrict = MAP_STYLE.outlineDistricts && side < 2 && land.has(nk) && district.get(nk) !== district.get(k);
        if (edgeOfLand || edgeOfRoad || edgeOfDistrict) g.lineBetween(a.x, a.y, b.x, b.y);
        if (edgeOfLand && side >= 2) { // 前面的海岸：懸崖底部也描一條
          cliff.lineBetween(a.x, a.y + 40, b.x, b.y + 40);
          mark(a, side); mark(b, side);
        }
      }
    }
    if (this.newMap) this.drawRoundOutlines(g, cliff);
    // 懸崖的直立轉角：只在海岸轉彎或結束的地方畫，直直一整排的中間不畫
    for (const { p, dirs } of corners.values()) {
      if (dirs.length === 2 && dirs[0] === dirs[1]) continue;
      cliff.lineBetween(p.x, p.y, p.x, p.y + 40);
    }
  }

  drawRoad() {
    const g = this.keepStatic(this.add.graphics().setDepth(-800));
    this.roadMarkers = [];
    this.drawRiverLines();
    // 方塊台北：格子之間不算步數的路（轉角等），只畫路面
    for (const { col, row } of this.board.extraRoad) {
      const { x, y } = this.iso(col, row);
      if (this.textures.exists('bld_road_tile')) {
        this.keepStatic(this.add.image(x, y, 'bld_road_tile').setDepth(-801));
        this.diamondLine(g, x, y, ISO_W, ISO_H, 2, 0x2a2a30, MAP_STYLE.roadLineAlpha);
      } else {
        this.diamond(g, x, y + 4, ISO_W, ISO_H, 0x3b3b44);
        this.diamond(g, x, y, ISO_W, ISO_H, 0x5a5a66);
      }
    }
    TILES.forEach((t, i) => {
      const { x, y } = this.tileCenter(i);
      const special = FULL_TILE_TYPES.includes(t.type);
      // 路面：有 AI 柏油路就用，沒有就畫灰色菱形
      if (this.groundImage) {
        // 風格 5：路面畫在整張地面圖裡，只留點選格子用的範圍
        this.addNameZone(this.add.zone(x, y, ISO_W - 10, ISO_H - 6).setDepth(-790), i);
      } else if (this.textures.exists('bld_road_tile')) {
        this.keepStatic(this.add.image(x, y, 'bld_road_tile').setDepth(-801));
        this.addNameZone(this.add.zone(x, y, ISO_W - 10, ISO_H - 6).setDepth(-790), i);
        this.diamondLine(g, x, y, ISO_W, ISO_H, 2, 0x2a2a30, MAP_STYLE.roadLineAlpha);
      } else {
        this.diamond(g, x, y + 4, ISO_W, ISO_H, 0x3b3b44);
        this.diamond(g, x, y, ISO_W, ISO_H, special ? 0xb8a98a : 0x5a5a66);
        this.diamondLine(g, x, y, ISO_W, ISO_H, 2, 0x2a2a30);
      }
      if (t.type === 'road') return; // 一般道路、橋：只有路面
      // 地標、里長格：路上的小色塊（還沒人買是灰色，買下後換成地主的顏色，在 refreshTile 畫）
      if (t.type === 'property' || t.type === 'chief') {
        this.roadMarkers[i] = this.add.graphics().setDepth(-799);
        return;
      }
      // 地面測試頁：先把機會、命運的圖示藏起來，比較好看地面（格子本身和規則不變）
      if (window.GROUND_TEST && (t.type === 'chance' || t.type === 'fate')) return;
      // 其他格子：在路上放圖示
      let ic;
      if (this.textures.exists(`bld_${t.icon}`) && special) {
        // 起點、塞車、捷運、拖吊、政壇人物：AI 圖底下有一塊地面，直接蓋在這格上
        ic = this.add.image(x, y + ISO_H / 2 + 2, `bld_${t.icon}`).setOrigin(0.5, 1);
        ic.setScale((ISO_W + 4) / ic.width);
      } else if (this.textures.exists(`bld_${t.icon}`)) {
        // 機會/命運：浮在路上的小東西
        ic = addIcon(this, x, y + 8, t.icon, 64).setOrigin(0.5, 1);
        this.tweens.add({ targets: ic, y: y + 2, duration: 600, yoyo: true, repeat: -1, ease: 'Sine.easeInOut' });
      } else {
        ic = this.add.image(x, y + 6, this.textures.exists(t.icon) ? t.icon : 'chance').setOrigin(0.5, 1).setScale(3);
      }
      ic.setDepth(y - 10);
    });
  }

  // 方塊台北的基隆河：半格寬，畫在路和方塊中間（不佔格子），路面蓋在上面當作橋
  drawRiverLines() {
    if (!this.map3 || !ACTIVE_MAP.riverLines) return;
    const g = this.keepStatic(this.add.graphics().setDepth(-850));
    for (const line of ACTIVE_MAP.riverLines) {
      const pts = line.map(([c, r]) => this.iso(c, r));
      const w = ISO_H * 0.55;
      g.lineStyle(w + 8, 0x2f6f9f, 1).strokePoints(pts, false);
      g.lineStyle(w, 0x5fb6e8, 1).strokePoints(pts, false);
      pts.forEach((p) => { g.fillStyle(0x5fb6e8, 1).fillCircle(p.x, p.y, w / 2); });
    }
  }

  drawLots() {
    this.lotOverlays = [];
    this.lotRings = [];
    this.lotBuildings = [];
    const g = this.keepStatic(this.add.graphics().setDepth(-700));
    TILES.forEach((t, i) => {
      if (t.type !== 'property' && t.type !== 'chief') return;
      const cell = this.lotCell(i);
      if (!cell) return;
      const { x, y } = this.iso(cell.col, cell.row);
      // 空地：人行磚（有 AI 地磚就用）
      if (this.groundImage) {
        // 風格 5：人行磚畫在整張地面圖裡
      } else if (this.textures.exists('bld_plaza_tile')) {
        this.keepStatic(this.add.image(x, y, 'bld_plaza_tile').setDepth(-701).setScale((ISO_W - 8) / ISO_W));
      } else {
        this.diamond(g, x, y, ISO_W - 8, ISO_H - 4, 0xd9cbb0);
      }
      this.diamondLine(g, x, y, ISO_W - 8, ISO_H - 4, 3, UNOWNED_COLOR);

      // 建築：里長辦公處固定；空地上的建築看蓋到哪個階段（refreshTile 換圖）
      const full = MAP_STYLE.fullTileBuildings;
      const bld = this.add.image(x, y + ISO_H / 2 - 2 - (t.type === 'chief' && !full ? 10 : 0), 'bld_chief').setOrigin(0.5, 1).setDepth(y + 20);
      if (t.type === 'chief') bld.setScale((full ? ISO_W - 6 : ISO_W - 34) / bld.width);
      bld.lotX = x; bld.lotY = y;
      if (t.type === 'chief') this.anchorBuilding(bld, 'chief');
      this.lotBuildings[i] = bld;
      const hit = this.add.zone(x, y - 20, ISO_W - 20, ISO_H + 40).setDepth(y + 19);

      // 地圖上不顯示名字（角色踩到哪一格，畫面上方會顯示那一格的名字）
      if (SHOW_BUILDING_NAMES) {
        this.add.text(x, y + 22, t.name, {
          fontFamily: FONT, fontSize: '18px', color: '#ffffff', backgroundColor: '#1d2b53', padding: { x: 6, y: 2 },
        }).setOrigin(0.5, 0).setDepth(y + 300);
      }

      // 地主標記放這層（之後重畫）
      this.lotOverlays[i] = this.add.container(x, y).setDepth(y + 25);
      this.lotRings[i] = this.add.container(x, y).setDepth(-600); // 地主的顏色框（在建築下面）

      // 點建築看資訊（拖曳地圖時不算）
      hit.setInteractive();
      this.addNameZone(hit, i);
      hit.on('pointerup', (p) => {
        if (p.getDistance() < 12 * RS) this.showTileInfo(i);
      });
    });
  }

  // ---------- 新台北地圖的山 ----------
  // 陽明山（北投、士林北邊）、內湖南港信義的丘陵、文山的茶園。
  // 只放在沒有路、空地建築的草地，而且山不能擋到後面的路和建築。
  drawMountains() {
    this.mountainRects = [];
    this.mountainOnce = new Set();
    if (CURRENT_MAP !== 'taipei2' || !this.textures.exists('mtn_hill_1')) return; // 山的位置只對得上新台北地圖
    const { land, taken, key, district, path } = this.board;
    const pathTop = {}; // 每區的路最上面（畫面上）在哪
    path.forEach((p) => { const d = district.get(key(p.col, p.row)); pathTop[d] = Math.min(pathTop[d] ?? 1e9, p.col + p.row); });
    // 離台北市邊界（外面的新北、河）幾格：東邊、南邊的山只放在靠邊界的地方，市區留給空地和路
    const edge = new Map(); let fr = [];
    for (const k of land) {
      const [c, r] = k.split(',').map(Number);
      // 只算跟外面新北相接的邊（基隆河兩岸是平原，不放山）
      if ([[1, 0], [-1, 0], [0, 1], [0, -1]].some(([dc, dr]) => { const nk = key(c + dc, r + dr); return !land.has(nk) && this.board.world.has(nk); })) { edge.set(k, 1); fr.push([c, r]); }
    }
    for (let d = 2; d <= 3; d++) {
      const nx = [];
      for (const [c, r] of fr) for (const [dc, dr] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        const k = key(c + dc, r + dr);
        if (land.has(k) && !edge.has(k)) { edge.set(k, d); nx.push([c + dc, r + dr]); }
      }
      fr = nx;
    }
    const zoneOf = (c, r) => {
      const d = district.get(key(c, r));
      if ((d === '內湖區' || d === '南港區' || d === '信義區' || d === '文山區') && !edge.has(key(c, r))) return null;
      if ((d === '北投區' || d === '士林區') && c + r <= Math.min(pathTop['北投區'], pathTop['士林區']) - 2) return 'yangming';
      if (d === '內湖區' || d === '南港區' || d === '信義區') return 'hill';
      if (d === '文山區') return 'tea';
      return null;
    };
    // 離路的距離
    const far = new Set();
    for (const k of land) {
      const [c, r] = k.split(',').map(Number);
      const ok = !taken.has(k); // 路、空地、公園以外的草地都可以放（下面會再檢查山有沒有擋到東西）
      if (ok) far.add(k);
    }
    const used = new Set();
    const rnd = new Phaser.Math.RandomDataGenerator(['mountains']);
    const kinds = {
      yangming: [['yangming_1', 3], ['yangming_2', 3], ['yangming_3', 3], ['yangming_3', 2], ['hill_1', 1], ['yangming_3', 1]],
      hill: [['hill_1', 2], ['hill_2', 2], ['hill_3', 2], ['hill_3', 1], ['hill_2', 1]],
      tea: [['tea_2', 2], ['tea_1', 2], ['tea_1', 1]], // tea_2＝有貓空纜車（只放一次）
    };
    const tints = MAP_STYLE.tints || DISTRICT_TINTS;
    const TALL = 1; // 山的圖本身已經畫高了，不再拉長
    const takenPts = [...taken].map((k) => { const [c, r] = k.split(',').map(Number); return this.iso(c, r); });
    const cellsList = [...far].map((k) => k.split(',').map(Number)).sort((a, b) => (a[0] + a[1]) - (b[0] + b[1]) || (a[0] - b[0]));
    for (const N of [3, 2, 1]) {
      for (const [c0, r0] of cellsList) {
        const zone = zoneOf(c0, r0);
        if (!zone) continue;
        // 文化大學（yangming_1）和擎天崗的牛（yangming_2）整張地圖各只放一次，先放
        const once = ['yangming_1', 'yangming_2', 'tea_2'];
        let opts = kinds[zone].filter(([nm, n]) => n === N && !(once.includes(nm) && this.mountainOnce?.has(nm)));
        const first = opts.filter(([nm]) => once.includes(nm));
        if (first.length) opts = [first[0]];
        if (!opts.length) continue;
        let ok = true;
        for (let dc = 0; dc < N && ok; dc++) for (let dr = 0; dr < N; dr++) {
          const k = key(c0 + dc, r0 + dr);
          if (!far.has(k) || used.has(k) || zoneOf(c0 + dc, r0 + dr) !== zone) { ok = false; break; }
        }
        if (!ok) continue;
        let [name] = opts[rnd.between(0, opts.length - 1)];
        // 北投最左邊（靠淡水河那側）的陽明山不要溫泉煙霧：換成沒有煙的 yangming_4
        if (name === 'yangming_3' && c0 - r0 <= 6 && this.textures.exists('mtn_yangming_4')) name = 'yangming_4';
        if (!this.textures.exists(`mtn_${name}`)) continue;
        const tex = `mtn_${name}`;
        const src = this.textures.get(tex).getSourceImage();
        const cen = this.iso(c0 + (N - 1) / 2, r0 + (N - 1) / 2);
        const w = N * ISO_W, sc = w / src.width;
        const tall = N === 1 && name.startsWith('yangming') ? 0.7 : TALL; // 1 格大的陽明山壓矮一點（丘陵本身已經畫得矮了）
        const a = (MOUNTAIN_ANCHORS[name] ?? 0.75);
        const top = cen.y - a * src.height * sc * tall, bottom = cen.y + (1 - a) * src.height * sc * tall;
        // 山的範圍裡（山腳以上）不能有路、空地、公園，免得擋住
        const hides = takenPts.some((q) => q.x > cen.x - w / 2 + 16 && q.x < cen.x + w / 2 - 16 && q.y > top && q.y < cen.y + 8);
        if (hides) continue;
        (this.mountainOnce = this.mountainOnce || new Set()).add(name);
        for (let dc = 0; dc < N; dc++) for (let dr = 0; dr < N; dr++) { used.add(key(c0 + dc, r0 + dr)); taken.add(key(c0 + dc, r0 + dr)); }
        const m = this.keepStatic(this.add.image(cen.x, cen.y, tex).setOrigin(0.5, a).setScale(sc, sc * tall).setDepth(bottom - 2));
        // 山也蓋一層該區的顏色（跟地面一樣的做法），顏色才不會跟旁邊的草地差太多
        const tc = tints[district.get(key(c0 + Math.floor(N / 2), r0 + Math.floor(N / 2)))];
        if (tc !== undefined) this.keepStatic(this.add.image(cen.x, cen.y, tex).setOrigin(0.5, a).setScale(sc, sc * tall)
          .setTint(tc).setTintMode(Phaser.TintModes.FILL).setAlpha(MAP_STYLE.tintAlpha).setDepth(m.depth + 0.01));
        this.mountainRects.push({ x0: cen.x - w / 2, x1: cen.x + w / 2, y0: top, y1: cen.y, name, c0, r0, N });
      }
    }
    // 貓空纜車：文山的路太多，放不下 2x2 的山，就放在文山旁邊、市界外面（新北那側）緊鄰的空地
    if (!this.mountainOnce.has('tea_2') && this.textures.exists('mtn_tea_2')) {
      const ws = [...land].filter((k) => district.get(k) === '文山區').map((k) => k.split(',').map(Number));
      const outside = (c, r) => this.board.world.has(key(c, r)) && !land.has(key(c, r));
      let best = null;
      for (const [c, r] of ws) for (let dc = -2; dc <= 2; dc++) for (let dr = -2; dr <= 2; dr++) {
        const c0 = c + dc, r0 = r + dr;
        if (![[0, 0], [1, 0], [0, 1], [1, 1]].every(([x, y]) => outside(c0 + x, r0 + y))) continue;
        const near = ws.filter(([a, b2]) => Math.abs(a - c0) + Math.abs(b2 - r0) <= 2).length;
        const score = near * 10 + (c0 - r0); // 貼著文山、偏右邊（東南）
        if (!best || score > best.score) best = { c0, r0, score };
      }
      if (best) {
        const src = this.textures.get('mtn_tea_2').getSourceImage();
        const cen = this.iso(best.c0 + 0.5, best.r0 + 0.5);
        const sc = (2 * ISO_W) / src.width, a = MOUNTAIN_ANCHORS.tea_2 ?? 0.7;
        const bottom = cen.y + (1 - a) * src.height * sc;
        const m = this.keepStatic(this.add.image(cen.x, cen.y, 'mtn_tea_2').setOrigin(0.5, a).setScale(sc).setDepth(bottom - 2));
        const tc = tints['文山區'];
        // 纜車的山顏色疊淡一點，纜車的紅、藍才看得出來
        if (tc !== undefined) this.keepStatic(this.add.image(cen.x, cen.y, 'mtn_tea_2').setOrigin(0.5, a).setScale(sc)
          .setTint(tc).setTintMode(Phaser.TintModes.FILL).setAlpha(MAP_STYLE.tintAlpha * 0.3).setDepth(m.depth + 0.01));
        this.mountainOnce.add('tea_2');
      }
    }
  }

  drawTrees() {
    if (this.groundImage) return; // 風格 5：樹畫在整張地面圖裡
    const { land, inside, taken, key } = this.board;
    const rnd = new Phaser.Math.RandomDataGenerator(['trees']);
    for (const k of land) {
      if (taken.has(k)) continue;
      if (this.urban && this.urban.has(k) && rnd.frac() < 0.85) continue; // 測試頁：市區少種樹（只留一點行道樹）
      const [col, row] = k.split(',').map(Number);
      // 斜 45 度的畫面裡，樹會擋住「在它後面（左上方）」的東西。
      // 後面緊鄰的是路、建築或公園的話就不種樹，免得擋住
      if (taken.has(key(col - 1, row)) || taken.has(key(col, row - 1)) || taken.has(key(col - 1, row - 1))) continue;
      if (rnd.frac() > (inside.has(k) ? 0.5 : 0.45) * MAP_STYLE.treeRate) continue;
      // 附近兩格內都沒有路和建築的樹，畫進大圖（不會擋到角色）
      let far = true;
      for (let dc = -2; dc <= 2 && far; dc++) for (let dr = -2; dr <= 2; dr++) if (taken.has(key(col + dc, row + dr))) { far = false; break; }
      this.treeStatic = far;
      const n = rnd.between(1, 2);
      for (let m = 0; m < n; m++) {
        const { x, y } = this.iso(col, row);
        const tx = x + rnd.between(-26, 26), ty = y + rnd.between(-8, 8);
        // 新地圖：山後面（被山擋住的地方）不種樹，免得樹浮在山上
        if (this.mountainRects && this.mountainRects.some((m) => tx > m.x0 && tx < m.x1 && ty > m.y0 && ty < m.y1)) continue;
        this.drawTree(tx, ty, rnd);
      }
    }
  }

  drawTree(x, y, rnd) {
    // [圖, 高度, 出現機率]；風格有自己的一套樹（MAP_STYLE.trees）就用那套
    const kinds = (MAP_STYLE.trees
      ? MAP_STYLE.trees.map(([key, , weight]) => [key.replace(/^bld_/, ''), 0, weight])
      : [['tree1', 58, 6], ['tree2', 88, 2], ['tree3', 32, 4]])
      .filter(([k]) => this.textures.exists(`bld_${k}`));
    if (kinds.length) {
      const total = kinds.reduce((n, k) => n + k[2], 0);
      let pick = rnd.frac() * total;
      const [key, h0] = kinds.find((k) => (pick -= k[2]) < 0) || kinds[0];
      // 有設定 treeScale 的風格：每種樹用同一個縮放比例，像素大小才會一致
      const h = MAP_STYLE.treeScale ? this.textures.get(`bld_${key}`).getSourceImage().height * MAP_STYLE.treeScale : h0;
      const [j0, j1] = MAP_STYLE.treeJitter || [0.85, 1.1];
      const t = addIcon(this, x, y + 4, key, h * rnd.realInRange(j0, j1)).setOrigin(0.5, 1).setDepth(y);
      if (rnd.frac() < 0.5) t.setFlipX(true);
      if (MAP_STYLE.treeTint !== null) t.setTint(MAP_STYLE.treeTint);
      if (this.treeStatic) this.keepStatic(t);
      return;
    }
    const g = this.add.graphics().setDepth(y);
    const s = rnd.between(3, 4); // 像素大小
    const dark = rnd.frac() < 0.5 ? 0x1e7b3a : 0x2a8b46;
    g.fillStyle(0x000000, 0.25);
    g.fillEllipse(x, y, 10 * s, 3 * s);
    g.fillStyle(0x6b4226, 1);
    g.fillRect(x - s, y - 4 * s, 2 * s, 4 * s);
    const rows = [[-3, 3, -5], [-4, 4, -7], [-4, 4, -9], [-3, 3, -11], [-2, 2, -12]];
    for (const [a, b, yy] of rows) {
      g.fillStyle(dark, 1);
      g.fillRect(x + a * s, y + yy * s, (b - a) * s, 2 * s);
    }
    g.fillStyle(0x7bc85f, 1);
    g.fillRect(x - 2 * s, y - 11 * s, 2 * s, s);
    g.fillRect(x - 3 * s, y - 9 * s, s, s);
  }

  // 空地上的建築：空地沒有房子 → 工地 → 小建築 → 地標
  refreshBuilding(i) {
    const bld = this.lotBuildings && this.lotBuildings[i];
    if (!bld || TILES[i].type !== 'property') return;
    const st = this.tileState[i];
    const key = st.level === 0 ? null : st.level === 1 ? 'site' : st.level === 2 ? 'office' : st.landmark;
    if (!key || !this.textures.exists(`bld_${key}`)) { bld.setVisible(false); return; }
    bld.setTexture(`bld_${key}`).setVisible(true);
    bld.setScale((st.level === 3 || MAP_STYLE.fullTileBuildings ? ISO_W - 6 : ISO_W - 22) / bld.width);
    bld.setOrigin(0.5, 1).setPosition(bld.lotX, bld.lotY + ISO_H / 2 - 2);
    this.anchorBuilding(bld, key);
  }

  // 有記錄底座位置的建築圖（風格 8）：底座左右兩個角剛好對齊地磚的左右兩個角
  anchorBuilding(bld, key) {
    const a = MAP_STYLE.buildingAnchors && MAP_STYLE.buildingAnchors[key];
    if (a === undefined) return;
    const sq = (MAP_STYLE.buildingSquash && MAP_STYLE.buildingSquash[key]) || 1;
    const k = ISO_W / bld.frame.realWidth; // 圖片寬度不一定是 256（新畫的地標用 512，拉近比較清楚）
    bld.setOrigin(0.5, a).setPosition(bld.lotX, bld.lotY).setScale(k, k * sq);
  }

  refreshTile(i) {
    this.refreshBuilding(i);
    const ov = this.lotOverlays[i];
    if (!ov) return;
    ov.removeAll(true);
    const ring = this.lotRings[i];
    if (ring) ring.removeAll(true);
    const st = this.tileState[i];
    // 路上的小色塊
    const mk = this.roadMarkers && this.roadMarkers[i];
    if (mk) {
      const { x, y } = this.tileCenter(i);
      mk.clear();
      this.diamond(mk, x, y, 34, 17, st.owner === null ? UNOWNED_COLOR : hex(this.players[st.owner].color));
      this.diamondLine(mk, x, y, 34, 17, 2, 0x000000);
    }
    if (st.owner === null) {
      if (TILES[i].type === 'chief') {
        st.favor.forEach((f, pid) => {
          if (!f || !this.players[pid]) return;
          const g = this.add.graphics();
          for (let k = 0; k < f; k++) {
            g.fillStyle(0x000000, 1);
            g.fillCircle(-36 + pid * 22, 14 - k * 14, 8);
            g.fillStyle(hex(this.players[pid].color), 1);
            g.fillCircle(-36 + pid * 22, 14 - k * 14, 6);
          }
          ov.add(g);
        });
      }
      return;
    }
    const color = hex(this.players[st.owner].color);
    const g = this.add.graphics();
    this.diamond(g, 0, 0, ISO_W - 8, ISO_H - 4, color, 0.28);
    this.diamondLine(g, 0, 0, ISO_W - 8, ISO_H - 4, 6, color);
    (ring || ov).add(g);
    // 地主的競選旗（每蓋一層多一支）
    const makeFlag = (fx, fy, h) => {
      if (this.textures.exists('bld_flag')) return addIcon(this, fx, fy, 'flag', h).setOrigin(0.5, 1).setTint(color);
      return this.add.image(fx, fy, `flag${st.owner}`).setOrigin(0.15, 0.8).setScale(h / 16);
    };
    ov.add(makeFlag(-44, 8, st.level === 0 || TILES[i].type === 'chief' ? 44 : 32));
  }

  // 行政區看板：每一區的第一格旁邊立一塊牌子，看得出哪幾格是同一區
  drawDistrictSigns() {
    TILES.forEach((t, i) => {
      if (!t.district || TILES.findIndex((x) => x.district === t.district) !== i) return;
      const n = TILES.filter((x) => x.district === t.district).length;
      const cell = this.lotCell(i);
      const { x, y } = this.iso(cell.col, cell.row);
      const c = this.add.container(x - 46, y - 18).setDepth(-550).setAlpha(0.9);
      const txt = this.add.text(0, -30, `${t.district}${n > 1 ? ` ${n}格` : ''}`, {
        fontFamily: FONT, fontSize: '17px', color: '#ffffff', backgroundColor: '#1d2b53', padding: { x: 5, y: 2 },
      }).setOrigin(0.5, 1);
      const g = this.add.graphics();
      g.fillStyle(0x5f574f, 1);
      g.fillRect(-2, -30, 4, 30);
      c.add([g, txt]);
    });
  }

  // 格子名稱：電腦滑鼠移過去、手機手指點一下，格子上方會出現名字
  addNameZone(zone, i) {
    zone.setInteractive();
    zone.on('pointerover', (p) => { if (!p.wasTouch) this.showNameTag(i); });
    zone.on('pointerout', (p) => { if (!p.wasTouch) this.hideNameTag(i); });
    zone.on('pointerup', (p) => { if (p.getDistance() < 12 * RS) this.showNameTag(i, 2500); });
  }

  showNameTag(i, autoHide = 0) {
    if (!this.nameTag) {
      this.nameTag = this.add.text(0, 0, '', {
        fontFamily: FONT, fontSize: '22px', color: '#ffffff', backgroundColor: '#1d2b53', padding: { x: 8, y: 4 },
        stroke: '#000000', strokeThickness: 2,
      }).setOrigin(0.5, 1).setDepth(7000);
    }
    const t = TILES[i];
    const cell = (t.type === 'property' || t.type === 'chief') && this.lotCell(i) ? this.lotCell(i) : this.ringCell(i);
    const { x, y } = this.iso(cell.col, cell.row);
    this.nameTag.setText(`${this.tileName(i)}${t.district && !this.tileName(i).startsWith(t.district) ? `・${t.district}` : ''}`)
      .setPosition(x, y - 46).setScale(1 / Math.max(this.cameras.main.zoom / RS, 0.8)).setVisible(true);
    this.nameTagFor = i;
    if (this.nameTagTimer) this.nameTagTimer.remove();
    this.nameTagTimer = autoHide ? this.time.delayedCall(autoHide, () => this.hideNameTag(i)) : null;
  }

  hideNameTag(i) {
    if (this.nameTag && this.nameTagFor === i) this.nameTag.setVisible(false);
  }

  // 駐守中的戰將：站在里長辦公處旁邊，腳下有陣營顏色的圈
  refreshStations() {
    (this.stationIcons || []).forEach((o) => o.destroy());
    this.stationIcons = [];
    for (const g of this.generals.list) {
      if (g.stationedAt === null) continue;
      const cell = this.lotCell(g.stationedAt);
      const { x, y } = this.iso(cell.col, cell.row);
      // 駐守徽章：玩家顏色的小框＋戰將大頭照＋「駐守」字樣（不是玩家角色）
      const c = this.add.container(x + 40, y - 18).setDepth(y + 40);
      c.add(this.add.rectangle(0, 0, 46, 46, hex(this.players[g.owner].color)).setStrokeStyle(3, 0x000000));
      if (this.textures.exists(`genimg${g.id}`)) {
        const im = this.add.image(0, 0, `genimg${g.id}`).setOrigin(0, 0);
        const side = Math.round(im.width * 0.8);
        const cx = Math.round(im.width * 0.1);
        const s = 38 / side;
        im.setCrop(cx, 0, side, side).setScale(s).setPosition(-19 - cx * s, -19);
        c.add(im);
      }
      c.add(this.add.text(0, 25, '駐守', {
        fontFamily: FONT, fontSize: '15px', color: '#ffffff', backgroundColor: '#000000', padding: { x: 4, y: 1 },
      }).setOrigin(0.5, 0));
      this.stationIcons.push(c);
    }
  }

  // ---------- 鏡頭 ----------
  setupCamera() {
    const cam = this.cameras.main;
    // 鏡頭可以移動的範圍：整塊陸地再往外留一些
    const pts = [...this.board.land].map((k) => { const [c, r] = k.split(',').map(Number); return this.iso(c, r); });
    // 留寬一點，縮小畫面時鏡頭也能把邊緣的角色移到正中間（外面都是河水）
    const minX = Math.min(...pts.map((q) => q.x)) - 900;
    const maxX = Math.max(...pts.map((q) => q.x)) + 900;
    const minY = Math.min(...pts.map((q) => q.y)) - 900;
    const maxY = Math.max(...pts.map((q) => q.y)) + 900;
    cam.setBounds(minX, minY, maxX - minX, maxY - minY);
    cam.setZoom(ZOOM.start * RS); // 高解析度測試時，鏡頭倍數都多乘 RS（玩家看到的大小不變）
    this.dragging = false;
    this.input.addPointer(1); // 允許兩指（縮放用）
    // 用瀏覽器自己的觸控數量確認是不是真的兩指
    this.touches = 0;
    const countTouches = (e) => { this.touches = e.touches ? e.touches.length : 0; };
    const evs = ['touchstart', 'touchend', 'touchcancel'];
    evs.forEach((ev) => window.addEventListener(ev, countTouches, { passive: true }));
    this.events.once('shutdown', () => evs.forEach((ev) => window.removeEventListener(ev, countTouches)));
    this.input.on('pointerdown', (p) => {
      this.dragStart = { x: p.x, y: p.y, sx: cam.scrollX, sy: cam.scrollY };
      this.dragging = false;
    });
    this.input.on('pointermove', (p) => {
      // 兩指縮放
      const p1 = this.input.pointer1;
      const p2 = this.input.pointer2;
      if (p1.isDown && p2.isDown && this.touches >= 2) {
        const d = Phaser.Math.Distance.Between(p1.x, p1.y, p2.x, p2.y);
        if (!this.pinch) this.pinch = { d, zoom: cam.zoom };
        else this.setZoom(this.pinch.zoom * d / this.pinch.d);
        this.dragStart = null;
        return;
      }
      this.pinch = null;
      if (!p.isDown || !this.dragStart) return;
      const dx = p.x - this.dragStart.x;
      const dy = p.y - this.dragStart.y;
      if (!this.dragging && Math.hypot(dx, dy) < 12 * RS) return;
      this.dragging = true;
      this.stopFollow();
      cam.setScroll(this.dragStart.sx - dx / cam.zoom, this.dragStart.sy - dy / cam.zoom);
    });
    this.input.on('pointerup', () => { this.dragStart = null; this.pinch = null; });
    // 電腦：滑鼠滾輪縮放
    this.input.on('wheel', (pointer, objs, dx, dy) => this.setZoom(cam.zoom * (dy > 0 ? 0.9 : 1.1)));
  }

  // 鏡頭跟著角色，讓角色出現在「地圖看得到的範圍」中間（不被介面擋住）
  followOffset() {
    const z = this.cameras.main.zoom / RS;
    const cx = MAP_VIEW.x + MAP_VIEW.w / 2 - W / 2;
    const cy = MAP_VIEW.y + MAP_VIEW.h / 2 + 30 - H / 2;
    // 角色在螢幕上的位置 = 畫面中心 + 偏移 × 放大倍率，所以偏移要除以放大倍率
    return { x: cx / z, y: cy / z };
  }

  // 鏡頭跟著某位玩家的定位點（每一幀在 update() 裡追過去）
  followPlayer(p) {
    this.camTarget = this.anchors[p.id];
  }

  // 鏡頭移到某一格的空地（蓋房子時看得到）
  followTile(i) {
    const cell = this.lotCell(i);
    if (cell) this.camTarget = this.iso(cell.col, cell.row);
  }

  stopFollow() {
    this.camTarget = null;
  }

  // 每一幀：鏡頭往目標靠近。用「經過的時間」計算靠近多少，
  // 手機畫面比較卡（每秒幀數少）時，鏡頭也一樣準時跟上，不會慢半拍
  update(time, delta) {
    if (!this.camTarget) return;
    const cam = this.cameras.main;
    const o = this.followOffset();
    const tx = this.camTarget.x - o.x;
    const ty = this.camTarget.y - o.y;
    const mx = cam.scrollX + cam.width / 2;
    const my = cam.scrollY + cam.height / 2;
    const k = 1 - Math.exp(-Math.min(delta, 100) / CAM_SMOOTH_MS);
    cam.centerOn(mx + (tx - mx) * k, my + (ty - my) * k);
  }

  // 放大縮小（按鈕、兩指、滑鼠滾輪都用這個）
  setZoom(z) {
    const cam = this.cameras.main;
    cam.setZoom(Phaser.Math.Clamp(z, ZOOM.min * RS, ZOOM.max * RS));
  }

  // ---------- 棋子 ----------
  slotOffset(id) {
    return [[-22, -2], [22, -2], [-6, 12], [10, 14]][id];
  }

  tokenPos(p) {
    const { x, y } = this.tileCenter(p.pos);
    const [ox, oy] = this.slotOffset(p.id);
    return { x: x + ox, y: y + oy };
  }

  createTokens() {
    // 每個角色有一個看不見的「定位點」：只沿著路平滑移動、不會彈跳，鏡頭跟著它走
    this.anchors = this.players.map((p) => ({ ...this.tokenPos(p) }));
    this.tokens = this.players.map((p) => {
      const { x, y } = this.tokenPos(p);
      const shadow = this.add.ellipse(x, y, 34, 12, 0x000000, 0.35);
      const t = addCharacter(this, x, y, p.id, 72).setOrigin(0.5, 0.95);
      t.shadow = shadow;
      t.setDepth(y + 30);
      shadow.setDepth(y + 29);
      return t;
    });
  }

  // ---------- 小工具 ----------
  wait(ms) {
    return new Promise((res) => this.time.delayedCall(ms, res));
  }

  tweenP(cfg) {
    return new Promise((res) => this.tweens.add({ ...cfg, onComplete: () => res() }));
  }

  floatText(x, y, str, color) {
    const txt = this.add.text(x, y, str, { fontFamily: FONT, fontSize: '32px', color, stroke: '#000', strokeThickness: 8 }).setOrigin(0.5).setDepth(5000);
    this.tweens.add({ targets: txt, y: y - 60, alpha: 0, duration: 1200, ease: 'Quad.easeOut', onComplete: () => txt.destroy() });
  }

  flashTile(i) {
    const cell = this.lotCell(i);
    const { x, y } = this.iso(cell.col, cell.row);
    const g = this.add.graphics().setDepth(4000);
    this.diamond(g, x, y, ISO_W, ISO_H, 0xffffff);
    this.tweens.add({ targets: g, alpha: 0, duration: 500, ease: 'Stepped', easeParams: [4], onComplete: () => g.destroy() });
  }

  // ---------- 遊戲主流程 ----------
  async runGame() {
    this.hud.refreshPanels();
    this.followPlayer(this.players[0]);
    this.hud.say('選戰開始！\n投票日支持者最多的人當選！');
    await this.wait(1200);
    this.recordPoll();
    while (!this.gameOver) {
      await this.playTurn(this.players[this.current]);
      this.recordPoll(this.current);
      if (this.gameOver) break;
      if (this.checkEnd()) break;
      this.nextPlayer();
    }
  }

  nextPlayer() {
    do {
      this.current = (this.current + 1) % this.players.length;
      if (this.current === 0) this.round++;
    } while (this.players[this.current].bankrupt);
    this.hud.refreshPanels();
  }

  async playTurn(p) {
    if (p.human) this.hud.layoutDice();
    this.hud.refreshPanels();
    this.followPlayer(p);
    this.bounceToken(p);
    this.hud.showTile(p.pos, p);

    // 出任務的戰將回來
    await this.generals.onTurnStart(p);
    // 開局保底：戰將登門拜訪
    if (!p.visited && this.round >= p.visitRound) {
      p.visited = true;
      await this.generals.visit(p);
    }

    // 【A】每回合開始，自己的地標和里長會帶來支持者（還有整區加成）
    const income = this.fansIncomeOf(p);
    let incomeMsg = '';
    if (income > 0) {
      const got = this.changeFans(p, income);
      incomeMsg = `\n地盤支持者 +${got}${this.districtBonusOf(p) ? '（含整區）' : ''}`;
    }
    // 地標租金、里長經營費
    const hubs = TILES.filter((t, i) => this.tileState[i].owner === p.id && this.effectOf(i) === 'hub').length;
    if (hubs) { this.changeMoney(p, 50 * hubs); incomeMsg += `\n交通樞紐 +$${50 * hubs}`; }
    incomeMsg += this.turnMoney(p);
    const up = await this.payUpkeep(p);
    incomeMsg = incomeMsg ? incomeMsg + up : up.replace(/^，/, '\n');
    if (p.bankrupt) return;

    if (p.skip > 0) {
      p.skip--;
      this.hud.say(`${p.name} 還卡在車陣裡…\n這回合暫停一次${incomeMsg}`);
      Sfx.bad();
      this.hud.refreshPanels();
      await this.hud.choose([{ label: '好吧', value: 1 }], p, 1);
      return;
    }

    this.showDirArrow(p);
    await this.preRoll(p, incomeMsg + (p.human ? this.junctionHint(p) : ''));
    if (!p.bankrupt) await this.chooseExit(p);
    this.hideDirArrow();
    if (p.bankrupt) return;
    this.followPlayer(p);
    if (p.human) this.hud.layoutDice();
    const n = p.human ? GAME_RULES.dice : this.cpuDiceCount(p);
    const roll = await this.hud.rollDice(n, !p.human);
    this.hud.say(p.human ? `${p.name} 擲出 ${roll} 點！` : `${p.name} 擲 ${n} 顆骰子，擲出 ${roll} 點！`);
    await this.walk(p, roll);
    await this.resolveTile(p);
    this.hud.refreshPanels();
  }

  // 回合開始的固定收入：政治獻金、選舉補助款、地標營收
  turnMoney(p) {
    const R = GAME_RULES;
    if (p.moneyRound === this.round) return '';
    p.moneyRound = this.round;
    let total = 0;
    let msg = '';
    const chiefs = this.generals.ownChiefs(p).length;
    if (this.round % R.donationEvery === 0 && chiefs) {
      const m = R.donationBase + R.donationPerChief * chiefs;
      total += m;
      msg += `\n政治獻金 +$${m}（${chiefs} 位里長）`;
    }
    if (this.newMap && this.round % R.smallDonationEvery === 0) {
      const alive = this.players.filter((o) => !o.bankrupt);
      const last = alive.length > 1 && alive.every((o) => o === p || o.fans > p.fans); // 只有一個人最少才算
      const m = R.smallDonationBase + Math.min(R.smallDonationMaxExtra, Math.floor(p.fans / 1000) * R.smallDonationPer1000) + (last ? R.smallDonationLast : 0);
      total += m;
      msg += `\n小額捐款 +$${m}${last ? '（含落後補助）' : ''}`;
    }
    if (this.round === this.subsidyRound()) {
      const m = R.subsidyBase + R.subsidyLevels.filter((v) => p.fans >= v).length * R.subsidyStep;
      total += m;
      msg += `\n選舉補助款 +$${m}`;
    }
    if (this.round % R.revenueEvery === 0) {
      let m = 0;
      this.tileState.forEach((s, i) => {
        if (s.owner === p.id && s.level >= R.maxLevel) m += (LANDMARK_EFFECTS[this.effectOf(i)] || {}).revenue || 0;
      });
      if (m) { total += m; msg += `\n地標營收 +$${m}`; }
    }
    if (total) this.changeMoney(p, total);
    return msg;
  }

  subsidyRound() { return Math.floor(GAME_RULES.maxRounds / 2) + 1; }

  // ---------- 行走方向 ----------
  // 路網：從第 i 格往 dir（1 順向、-1 逆向）走一步可以到的格子；第一個是預設（路口：外圈接外圈）
  exits(i, dir) { return (dir > 0 ? ROUTE.next : ROUTE.prev)[i]; }

  // 方塊台北：從 cur 往前走一步（from＝剛剛從哪一格來）。
  // 順著來的方向直走；轉角跟著轉；T 字路口從中間那條來，預設右轉；沒有來的方向就走第一條
  defStep(cur, from) {
    const L = ACTIVE_MAP.links[cur];
    const back = from === null || from === undefined ? null : L.find((l) => l[0] === from);
    const rest = L.filter((l) => l[0] !== from);
    if (!rest.length) return from;
    if (!back) return rest[0][0];
    const h = [-back[1], -back[2]]; // 進來這一格時面對的方向
    const straight = rest.find((l) => l[1] === h[0] && l[2] === h[1]);
    if (straight) return straight[0];
    if (rest.length === 1) return rest[0][0];
    const right = rest.find((l) => l[1] === -h[1] && l[2] === h[0]);
    return (right || rest[0])[0];
  }

  // 方塊台北：a 走到 b 中間經過的路格（轉角），畫面上沿著路走
  viaCells(a, b) {
    if (!this.map3 || a === null || a === undefined) return [];
    const l = ACTIVE_MAP.links[a].find((x) => x[0] === b);
    return l ? l[3] : [];
  }

  // 從 pos 往 dir 照預設路線看前面 n 格；first＝第一步改走 { tile, dir }（路口選的出口）
  // from＝上一步從哪一格來（方塊台北要靠它決定直走的方向）
  aheadPath(pos, dir, n, first = null, from = null) {
    const out = [];
    if (this.map3) {
      let cur = pos;
      let prev = from;
      for (let k = 0; k < n; k++) {
        const nx = k === 0 && first ? first.tile : this.defStep(cur, prev);
        out.push(nx);
        prev = cur;
        cur = nx;
      }
      return out;
    }
    let cur = pos;
    let d = dir;
    for (let k = 0; k < n; k++) {
      let nx;
      if (k === 0 && first) { nx = first.tile; d = first.dir; } else nx = this.exits(cur, d)[0];
      out.push(nx);
      cur = nx;
    }
    return out;
  }

  // 停在路口：可以走的出口（不能回頭走來的那條）。第一個是預設
  junctionOptions(p) {
    if (!TILES[p.pos].junction) return [];
    if (this.map3) { // 方塊台北：除了來的那條，每條路都可以走；預設（直走）排第一個
      const def = this.defStep(p.pos, p.from);
      const ns = ACTIVE_MAP.links[p.pos].map((l) => l[0]).filter((t) => t !== p.from);
      ns.sort((a, b) => (b === def) - (a === def));
      return ns.length >= 2 ? ns.map((tile) => ({ tile, dir: 1 })) : [];
    }
    const opts = [];
    const add = (tile, dir) => { if (tile !== p.from && !opts.some((o) => o.tile === tile)) opts.push({ tile, dir }); };
    this.exits(p.pos, p.dir).forEach((t) => add(t, p.dir));
    this.exits(p.pos, -p.dir).forEach((t) => add(t, -p.dir));
    return opts.length >= 2 ? opts : [];
  }

  // 出口按鈕的文字：「外圈・往士林」；兩個出口看起來一樣時，多寫下一區或會走到哪個路口
  exitLabels(p, opts) {
    const here = TILES[p.pos].area;
    const info = opts.map((o) => {
      const ahead = this.aheadPath(p.pos, p.dir, 14, o, p.from);
      const ds = [];
      ahead.forEach((j) => { const a = (TILES[j].area || '').replace('區', ''); if (a && a !== here.replace('區', '') && !ds.includes(a)) ds.push(a); });
      const kind = this.map3 ? '' : String(TILES[o.tile].loop).startsWith('short') ? '捷徑' : '外圈';
      const jn = ahead.map((j) => TILES[j].junction).find(Boolean);
      return { kind, ds: ds.length ? ds : [(TILES[o.tile].area || '').replace('區', '')], jn };
    });
    const pre = (x) => (x.kind ? `${x.kind}・` : '');
    let labels = info.map((x) => `${pre(x)}往${x.ds[0]}`);
    if (new Set(labels).size < labels.length) labels = info.map((x) => `${pre(x)}往${x.ds.slice(0, 2).join('→')}`);
    if (new Set(labels).size < labels.length) labels = info.map((x, k) => `${labels[k]}${x.jn ? `（到路口${x.jn}）` : ''}`);
    return labels;
  }

  exitLabel(p, o) { return this.exitLabels(p, [o])[0]; }

  // 下次擲骰前：停在路口的人選方向（電腦比較每個出口前面的格子好不好）
  async chooseExit(p) {
    const opts = this.junctionOptions(p);
    if (!opts.length) return;
    let auto = 0;
    if (!p.human) {
      let best = -Infinity;
      opts.forEach((o, k) => { const v = this.cpuRollValue(p, p.pos, p.dir, o).best; if (v > best + (k ? 5 : 0)) { best = v; auto = k; } });
    }
    this.hud.say(`${p.name} 在路口 ${TILES[p.pos].junction}，\n要往哪邊走？`);
    const labels = this.exitLabels(p, opts);
    const v = await this.hud.choose(opts.map((o, k) => ({ label: labels[k], value: k, fill: k === 0 ? 0x29adff : 0xffa300 })), p, auto);
    p.exit = { at: p.pos, ...opts[v] };
    this.showDirArrow(p);
  }

  // 新地圖：離前面最近的路口還有幾格（給玩家瞄準用）
  junctionHint(p) {
    if (!this.newMap) return '';
    const ahead = this.aheadPath(p.pos, p.dir, 18, p.exit && p.exit.at === p.pos ? p.exit : null, p.from);
    const k = ahead.findIndex((j) => TILES[j].junction);
    return k >= 0 ? `\n離路口 ${TILES[ahead[k]].junction} 還有 ${k + 1} 格（剛好停在路口可以選方向）` : '';
  }

  // 走最短的路，找最近的某種格子（新地圖的「前往某格」卡片用）
  nearestOfType(from, type) {
    const seen = new Set([from]);
    let q = [from];
    while (q.length) {
      const nq = [];
      for (const i of q) for (const j of [...ROUTE.next[i], ...ROUTE.prev[i]]) {
        if (seen.has(j)) continue;
        if (TILES[j].type === type) return j;
        seen.add(j);
        nq.push(j);
      }
      q = nq;
    }
    return from;
  }

  // 直接送到某一格（不經過沿路的格子）
  async jumpTo(p, target) {
    const t = this.tokens[p.id];
    this.tweens.killTweensOf(t);
    await this.tweenP({ targets: [t, t.shadow], alpha: 0, duration: 220 });
    p.pos = target;
    p.from = null;
    p.exit = null;
    const { x, y } = this.tokenPos(p);
    t.setPosition(x, y).setDepth(y + 30);
    t.shadow.setPosition(x, y).setDepth(y + 29);
    Object.assign(this.anchors[p.id], { x, y });
    this.followPlayer(p);
    this.hud.showTile(p.pos, p);
    await this.tweenP({ targets: [t, t.shadow], alpha: 1, duration: 220 });
  }

  // 順著自己的方向，走到 target 要幾步
  stepsTo(p, target) {
    const L = TILES.length;
    return p.dir === -1 ? (p.pos - target + L) % L : (target - p.pos + L) % L;
  }

  // 角色腳下的箭頭：接下來往哪邊走（擲骰子後就消失）
  showDirArrow(p, autoHide = 0) {
    if (p.bankrupt) return;
    if (!this.dirArrow) {
      const g = this.add.graphics();
      const pts = [[-26, -11], [4, -11], [4, -24], [32, 0], [4, 24], [4, 11], [-26, 11]].map(([x, y]) => new Phaser.Math.Vector2(x, y));
      g.fillStyle(0xffec27, 1).fillPoints(pts, true);
      g.lineStyle(5, 0x000000, 1).strokePoints(pts, true);
      this.dirArrow = this.add.container(0, 0, [g]).setDepth(6800).setVisible(false);
    }
    const a = this.tileCenter(p.pos);
    const b = this.tileCenter(p.exit && p.exit.at === p.pos ? p.exit.tile : this.map3 ? this.defStep(p.pos, p.from) : this.exits(p.pos, p.dir)[0]);
    const ang = Math.atan2(b.y - a.y, b.x - a.x);
    const x = a.x + (b.x - a.x) * 0.62;
    const y = a.y + (b.y - a.y) * 0.62;
    this.tweens.killTweensOf(this.dirArrow);
    this.dirArrow.setPosition(x, y).setRotation(ang).setScale(1, 0.75).setAlpha(1).setVisible(true);
    // 往前一點一點的動，比較看得出方向
    this.tweens.add({ targets: this.dirArrow, x: x + Math.cos(ang) * 14, y: y + Math.sin(ang) * 14, duration: 420, yoyo: true, repeat: -1, ease: 'Sine.easeInOut' });
    if (this.dirArrowTimer) this.dirArrowTimer.remove();
    this.dirArrowTimer = autoHide ? this.time.delayedCall(autoHide, () => this.hideDirArrow()) : null;
  }

  hideDirArrow() {
    if (!this.dirArrow) return;
    this.tweens.killTweensOf(this.dirArrow);
    this.dirArrow.setVisible(false);
  }

  bounceToken(p) {
    const t = this.tokens[p.id];
    this.tweens.killTweensOf(t);
    const { x, y } = this.tokenPos(p);
    t.setPosition(x, y);
    Object.assign(this.anchors[p.id], { x, y });
    this.tweens.add({ targets: t, y: y - HOP_IDLE, duration: 160, yoyo: true, repeat: 2, ease: 'Stepped', easeParams: [2] });
  }

  // 一格一格跳（steps 正的 = 順著自己的方向走，負的 = 往回退）
  async walk(p, steps) {
    const along = steps >= 0;
    const t = this.tokens[p.id];
    this.tweens.killTweensOf(t);
    this.followPlayer(p);
    let backPrev = null; // 方塊台北往回退：上一步（退的方向）從哪一格來
    for (let k = 0; k < Math.abs(steps); k++) {
      // 路網走一步：停在路口時選好的出口優先，其他照預設
      let nx;
      if (k === 0 && along && p.exit && p.exit.at === p.pos) {
        nx = p.exit.tile;
        p.dir = p.exit.dir;
      } else if (this.map3 && along) nx = this.defStep(p.pos, p.from);
      else if (this.map3) nx = this.defStep(p.pos, backPrev === null ? this.defStep(p.pos, p.from) : backPrev); // 往回退：轉身直走
      else nx = this.exits(p.pos, (along ? 1 : -1) * (p.dir || 1))[0];
      const via = this.viaCells(p.pos, nx);
      p.exit = null;
      backPrev = p.pos;
      p.from = p.pos;
      p.pos = nx;
      this.hud.showTile(p.pos, p);
      const { x, y } = this.tokenPos(p);
      // 方塊台北：經過轉角的話，沿著路（先到轉角再轉彎）走，不斜切
      const [sox, soy] = this.slotOffset(p.id);
      const pts = via.map(([c, r]) => { const q = this.iso(c, r); return { x: q.x + sox, y: q.y + soy }; });
      // 往左走時角色轉向
      t.setFlipX(x < t.x);
      Sfx.hop();
      t.shadow.setPosition(x, y).setDepth(y + 29);
      t.setDepth(Math.max(t.depth, y + 30));
      // 一個動畫同時算：定位點沿著路平滑前進（鏡頭跟著它）、角色在上面做拋物線彈跳
      const anchor = this.anchors[p.id];
      const sx = t.x;
      const sy = t.y;
      const prog = { v: 0 };
      const poly = [{ x: sx, y: sy }, ...pts, { x, y }];
      const segLen = poly.slice(1).map((q, j) => Math.hypot(q.x - poly[j].x, q.y - poly[j].y));
      const total = segLen.reduce((a, b) => a + b, 0) || 1;
      const at = (v) => { // 折線上走到 v（0～1）的位置
        let d = v * total;
        for (let j = 0; j < segLen.length; j++) {
          if (d <= segLen[j] || j === segLen.length - 1) { const f = segLen[j] ? Math.min(1, d / segLen[j]) : 1; return { x: poly[j].x + (poly[j + 1].x - poly[j].x) * f, y: poly[j].y + (poly[j + 1].y - poly[j].y) * f }; }
          d -= segLen[j];
        }
        return { x, y };
      };
      await this.tweenP({
        targets: prog, v: 1, duration: STEP_MS * (pts.length ? 1.3 : 1),
        onUpdate: () => {
          const v = prog.v;
          const q = at(v);
          anchor.x = q.x;
          anchor.y = q.y;
          t.setPosition(anchor.x, anchor.y - Math.sin(v * Math.PI) * HOP_WALK);
        },
      });
      anchor.x = x;
      anchor.y = y;
      t.setPosition(x, y);
      t.setDepth(y + 30);
      if (along && TILES[p.pos].type === 'go') {
        p.money += GAME_RULES.passGoBonus;
        this.floatText(x, y - 80, `+$${GAME_RULES.passGoBonus}`, '#ffec27');
        Sfx.coin();
        this.hud.refreshPanels();
      }
      // 經過（不是停在）自己的空地：可以付錢加蓋
      if (along && k < Math.abs(steps) - 1) await this.offerPassBuild(p, p.pos);
    }
    // 方塊台北往回退完：面對的方向還是原本往前的方向（背後＝退的方向再過去一格）
    if (this.map3 && !along && Math.abs(steps) > 0) p.from = this.defStep(p.pos, backPrev);
  }

  async offerPassBuild(p, i) {
    const t = TILES[i];
    const st = this.tileState[i];
    if (t.type !== 'property' || st.owner !== p.id || st.level >= GAME_RULES.maxLevel || p.bankrupt) return;
    const cost = this.upgradeCost(i);
    if (p.money < cost) return;
    const next = BUILD_STAGES[st.level + 1];
    this.hud.say(`${p.name} 經過自己的${this.tileName(i)}，\n要花 $${cost} 蓋成「${next}」嗎？${st.level === 2 ? '完工會變成地標！' : ''}`);
    const ans = await this.hud.choose([
      { label: `蓋！ $${cost}`, value: true, fill: 0x00e436 },
      { label: '繼續走', value: false, fill: 0xc2c3c7 },
    ], p, p.money - cost >= 400);
    if (ans) await this.build(p, i);
    else this.followPlayer(p);
  }

  async goTo(p, target) {
    await this.walk(p, this.stepsTo(p, target));
  }

  // 搭捷運：直接到另一個捷運站，下車後隨機換方向
  async rideMrt(p, target) {
    const t = this.tokens[p.id];
    this.tweens.killTweensOf(t);
    Sfx.tune([659, 784, 988, 1319], 0.06);
    await this.tweenP({ targets: [t, t.shadow], alpha: 0, duration: 260 });
    p.pos = target;
    const { x, y } = this.tokenPos(p);
    t.setPosition(x, y).setDepth(y + 30);
    t.shadow.setPosition(x, y).setDepth(y + 29);
    Object.assign(this.anchors[p.id], { x, y });
    this.followPlayer(p);
    this.hud.showTile(p.pos, p);
    await this.wait(350);
    await this.tweenP({ targets: [t, t.shadow], alpha: 1, duration: 260 });
    p.dir = Math.random() < 0.5 ? 1 : -1;
    p.from = null;
    p.exit = null;
    if (this.map3) { // 方塊台北：隨機挑一條路的反方向當「背後」，下車後往另一邊走
      const L = ACTIVE_MAP.links[target];
      p.from = L[Math.floor(Math.random() * L.length)][0];
      p.dir = 1;
    }
  }

  // ---------- 地標 ----------
  landmarkOf(i) {
    const st = this.tileState[i];
    if (TILES[i].type !== 'property' || st.level < 3 || !st.landmark) return null;
    return LANDMARKS[TILES[i].district].find((l) => l.key === st.landmark) || null;
  }

  effectOf(i) { const l = this.landmarkOf(i); return l ? l.effect : null; }

  // 這位玩家在這一區有沒有某種效果的地標
  hasEffectIn(ownerId, district, effect) {
    return TILES.some((t, i) => t.district === district && this.tileState[i].owner === ownerId && this.effectOf(i) === effect);
  }

  tileName(i) {
    const t = TILES[i];
    if (t.type !== 'property') return t.name;
    const l = this.landmarkOf(i);
    if (l) return l.name;
    const st = this.tileState[i];
    return st.owner === null ? `${t.district}空地` : `${t.district}${BUILD_STAGES[st.level]}`;
  }

  // 蓋到第 3 階段：從這一區的地標裡隨機抽一個（地圖上已經有的不再抽）
  // 開局：隨機挑幾塊空地（每區最多 1 塊）直接蓋好地標，沒有主人，誰先走到誰可以買
  placePrebuiltLandmarks() {
    // 測試用：網址加 ?allbuilt=1 → 空地一開始都是完工地標（看全部建築的樣子）
    //   新地圖只蓋「照真實位置指定好的地標」，還沒決定（未定）的空地維持空地，才不會同一區重複
    // 新台北地圖：照真實位置指定好的地標，開局全部已經蓋好（沒有主人，大家搶）；未定的空地維持空地
    let all = this.newMap && GAME_RULES.newMapAllBuilt;
    try { if (new URLSearchParams(window.location.search).has('allbuilt')) all = true; } catch (e) { /* 沒有就算了 */ }
    if (all) {
      TILES.forEach((t, i) => {
        if (t.type !== 'property' || (this.newMap && !t.landmark)) return;
        this.tileState[i].level = GAME_RULES.maxLevel;
        this.tileState[i].landmark = this.pickLandmark(i);
      });
      return;
    }
    const n = this.newMap ? GAME_RULES.prebuiltLandmarksNew : GAME_RULES.prebuiltLandmarks;
    const lots = Phaser.Utils.Array.Shuffle(TILES.map((t, i) => i).filter((i) => TILES[i].type === 'property'));
    const used = new Set();
    for (const i of lots) {
      if (used.size >= n) break;
      if (used.has(TILES[i].district)) continue;
      used.add(TILES[i].district);
      const st = this.tileState[i];
      st.level = GAME_RULES.maxLevel;
      st.landmark = this.pickLandmark(i);
    }
  }

  // 買下這塊地要花多少：空地＝價錢；已經蓋好的（開局的完工地標）＝價錢＋已蓋階段的建造費
  buyCost(i) { return TILES[i].price + this.tileState[i].level * this.upgradeCost(i); }

  pickLandmark(i) {
    const pool = LANDMARKS[TILES[i].district];
    // 新地圖：這格有指定的地標（照真實位置放），就固定蓋成它
    const fixed = TILES[i].landmark && pool.find((l) => l.key === TILES[i].landmark);
    if (fixed) return fixed.key;
    const used = new Set(this.tileState.map((s) => s.landmark).filter(Boolean));
    const free = pool.filter((l) => !used.has(l.key));
    return Phaser.Utils.Array.GetRandom(free.length ? free : pool).key;
  }

  // ---------- 錢 ----------
  // 過路費（錢）
  rentOf(i) {
    const t = TILES[i];
    const st = this.tileState[i];
    if (t.type === 'chief') return Math.round(t.price * GAME_RULES.chiefRentRate);
    let base = Math.round(t.price / 10);
    if (st.level === 0 && this.ownsDistrict(st.owner, t.district)) base *= 2;
    const mult = this.effectOf(i) === 'market' ? 1.5 : 1;
    return Math.round(base * GAME_RULES.rentMultiplier[st.level] * mult);
  }

  // 【B】對手踩到時，倒戈過來的支持者
  stealOf(i) {
    const t = TILES[i];
    const st = this.tileState[i];
    if (t.type === 'chief') return GAME_RULES.chiefSteal;
    return Math.round(t.price * GAME_RULES.landmarkStealRate * (st.level + 1) * (this.effectOf(i) === 'temple' ? 2 : 1));
  }

  // 【A】這格每回合帶給地主的支持者
  fansPerTurnOf(i) {
    const t = TILES[i];
    const st = this.tileState[i];
    if (t.type === 'chief') return GAME_RULES.chiefFansPerTurn;
    return Math.round(t.price * GAME_RULES.landmarkFansRate * (st.level + 1)) + (this.effectOf(i) === 'tourist' ? 50 : 0);
  }

  fansIncomeOf(p) {
    return this.tileState.reduce((n, s, i) => n + (s.owner === p.id ? this.fansPerTurnOf(i) : 0), 0) + this.districtBonusOf(p);
  }

  upgradeCost(i) { return Math.round(TILES[i].price / 2); }

  // 是否拿下整個行政區（這區的地標和里長全部都買下）
  ownsDistrict(owner, district) {
    return TILES.every((t, i) => t.district !== district || this.tileState[i].owner === owner);
  }

  assetsOf(p) {
    let total = p.money;
    this.tileState.forEach((s, i) => {
      if (s.owner === p.id) total += TILES[i].price + s.level * this.upgradeCost(i);
    });
    return total;
  }

  // 支持者增減：畫面上飄出藍色的「+300 支持」
  // raw = true：不套用選前衝刺倍數（倒戈的另一半，數字已經算過了）
  changeFans(p, amount, silent = false, raw = false) {
    if (!raw) amount = Math.round(amount * this.fansMult());
    const before = p.fans;
    p.fans = Math.max(0, p.fans + amount);
    const diff = p.fans - before;
    if (diff !== 0) {
      const { x, y } = this.tokenPos(p);
      this.floatText(x, y - 120, `${diff >= 0 ? '+' : '-'}${Math.abs(diff)} 支持`, diff >= 0 ? '#29adff' : '#ff77a8');
      if (!silent) { if (diff >= 0) Sfx.tune([784, 988, 1175], 0.06); else Sfx.tune([392, 330], 0.1); }
    }
    this.hud.refreshPanels();
    return diff;
  }

  changeMoney(p, amount) {
    p.money += amount;
    const { x, y } = this.tokenPos(p);
    this.floatText(x, y - 80, `${amount >= 0 ? '+' : '-'}$${Math.abs(amount)}`, amount >= 0 ? '#ffec27' : '#ff004d');
    if (amount >= 0) Sfx.coin(); else Sfx.pay();
    this.hud.refreshPanels();
  }

  // 付錢給某人（to = null 代表付給銀行）。付不出來就破產。
  async pay(p, amount, to = null) {
    if (p.money < amount) await this.sellToCover(p, amount);
    const paid = Math.min(amount, Math.max(p.money, 0));
    this.changeMoney(p, -amount);
    if (to) {
      to.money += paid;
      const { x, y } = this.tokenPos(to);
      this.floatText(x, y - 80, `+$${paid}`, '#ffec27');
      this.hud.refreshPanels();
    }
    if (p.money < 0) await this.goBankrupt(p);
  }

  // 錢不夠付：先把地盤半價賣回給銀行（便宜的先賣），還是不夠才破產
  async sellToCover(p, amount) {
    const value = (i) => Math.round((TILES[i].price + this.tileState[i].level * this.upgradeCost(i)) / 2);
    const mine = TILES.map((t, i) => i).filter((i) => this.tileState[i].owner === p.id).sort((a, b) => value(a) - value(b));
    const sold = [];
    for (const i of mine) {
      if (p.money >= amount) break;
      p.money += value(i);
      sold.push(TILES[i].name);
      this.loseTile(i);
    }
    if (!sold.length) return;
    this.hud.say(`${p.name} 錢不夠，\n半價變賣了 ${sold.join('、')}`);
    this.hud.refreshPanels();
    Sfx.bad();
    await this.wait(1300);
  }

  async goBankrupt(p) {
    p.bankrupt = true;
    p.money = 0;
    this.tileState.forEach((s, i) => {
      if (s.owner === p.id) this.loseTile(i);
      s.favor[p.id] = 0;
    });
    this.generals.release(p);
    this.tokens[p.id].setVisible(false);
    this.tokens[p.id].shadow.setVisible(false);
    Sfx.bad();
    this.hud.refreshPanels();
    this.hud.say(`${p.name} 選舉經費燒光了…\n宣布退出選戰！`);
    await this.wait(1800);
  }

  // 電腦：停在第 j 格大概是好事（正）還是壞事（負）
  cpuTileValue(p, j) {
    const t = TILES[j];
    const st = this.tileState[j];
    if (t.type === 'property' || t.type === 'chief') {
      if (st.owner === null) return p.money >= (t.type === 'property' ? this.buyCost(j) : t.price || 0) + 200 ? (st.level > 0 ? 150 : 60) : 0;
      if (st.owner === p.id) return t.type === 'property' && st.level < GAME_RULES.maxLevel ? 30 : 10;
      return -(this.rentOf(j) + this.stealOf(j));
    }
    return { chance: 40, fate: -30, tow: -GAME_RULES.towFine, jam: -80, talent: p.money >= 500 ? 30 : 0, quiz: 40, mrt: 0, go: 0 }[t.type] || 0;
  }

  // 電腦：從 pos 往 dir 方向擲 1、2、3 顆，平均會停在多好（或多壞）的格子
  cpuRollValue(p, pos, dir, first = null) {
    const ahead = this.aheadPath(pos, dir, 18, first, pos === p.pos ? p.from : null);
    const at = (k) => this.cpuTileValue(p, ahead[k - 1]);
    // 每種點數總和出現的機率：1 顆是 1/6，多顆就一顆一顆疊上去
    let dist = { 0: 1 };
    const out = [];
    for (let n = 1; n <= 3; n++) {
      const next = {};
      for (const [s, pr] of Object.entries(dist)) for (let f = 1; f <= 6; f++) next[+s + f] = (next[+s + f] || 0) + pr / 6;
      dist = next;
      out.push(Object.entries(dist).reduce((v, [s, pr]) => v + at(+s) * pr, 0));
    }
    return { one: out[0], two: out[1], three: out[2], best: Math.max(...out) };
  }

  // 電腦：看前面最多 18 格，選擲 1、2、3 顆裡最不會踩到對手地盤的（差不多時擲 2 顆）
  cpuDiceCount(p) {
    const v = this.cpuRollValue(p, p.pos, p.dir, p.exit && p.exit.at === p.pos ? p.exit : null);
    let n = 2;
    if (v.one > v.two + 1) n = 1;
    if (v.three > Math.max(v.one, v.two) + 1) n = 3;
    return n;
  }

  // ---------- 擲骰子前：造勢晚會、遠端派任務、辯論挑戰 ----------
  preRollActions(p) {
    const R = GAME_RULES;
    const acts = [];
    if (p.rallies < R.rallyMax && p.money >= R.rallyCost) {
      acts.push({ key: 'rally', label: `造勢晚會：花 $${R.rallyCost}，支持者 +${R.rallyFans}`, note: `每場 ${R.rallyMax} 次，還剩 ${R.rallyMax - p.rallies} 次` });
    }
    if (this.generals.canRemote(p)) {
      const here = this.generals.ownChiefs(p).includes(p.pos);
      acts.push(here
        ? { key: 'remote', label: '派戰將出任務', note: `你站在自己的${TILES[p.pos].district}里長格：派到這裡效果全額，派到別區 ×${GENERAL_RULES.remoteRate}` }
        : { key: 'remote', label: '遠端派戰將出任務', note: `不用走到里長格，效果 ×${GENERAL_RULES.remoteRate}` });
    }
    const leader = this.generals.debateTarget(p);
    if (leader) acts.push({ key: 'debate', label: `向 ${leader.name} 發起辯論挑戰`, note: `花 $${R.debateCost}，贏了 +${R.debateFans}、輸了 -${R.debateLoseFans} 位支持者，每場一次` });
    if (this.generals.wooTargets(p).length) acts.push({ key: 'woo', label: '派戰將去拉攏里長', note: `不用走到里長格，派戰將去拉攏（${GENERAL_RULES.wooTurns}～${GENERAL_RULES.wooTurns + 1} 回合）` });
    if (this.generals.canDark(p)) acts.push({ key: 'dark', label: '神秘的金援：派戰將去找金主', note: `${R.darkTurns} 回合後帶回 $${R.darkMoney}，人脈越高越容易成功；失敗會被檢調盯上，支持者 -${R.darkFans}。每 ${R.darkEvery} 回合一次` });
    if (this.canSponsor(p)) acts.push({ key: 'sponsor', label: `接受企業贊助：+$${R.sponsorMoney}`, note: `有完工的地標才能接。支持者 -${R.sponsorFans}（被罵財團走狗），每 ${R.sponsorEvery} 回合一次` });
    if (this.sellList(p).length) acts.push({ key: 'sell', label: '賣地換現金', note: '把自己的地半價賣回給銀行' });
    return acts;
  }

  cpuPreRoll(p) {
    const R = GAME_RULES;
    if (this.generals.cpuWantsDebate(p)) return 'debate';
    if (this.generals.cpuWoo(p)) return 'woo';
    if (this.generals.cpuWantsDark(p)) return 'dark';
    if (this.canSponsor(p) && p.money < 400) return 'sponsor';
    if (p.rallies < R.rallyMax && p.money >= 700 && this.round > R.maxRounds / 2) return 'rally';
    if (this.generals.cpuWantsRemote(p)) return 'remote';
    return null;
  }

  async preRoll(p, msg) {
    const done = new Set(); // 電腦：每種行動一回合最多一次
    for (;;) {
      const acts = this.preRollActions(p);
      this.hud.say(p.human
        ? `輪到 ${p.name}！${acts.length ? '先「行動」或' : '按'}「擲骰子」${msg}`
        : `輪到 ${p.name}（電腦）…${msg}`);
      msg = '';
      if (!acts.length) {
        await this.hud.choose([{ label: '擲骰子', value: 'roll', fill: 0xff004d }], p, 'roll');
        return;
      }
      let pick = null;
      if (!p.human) {
        const c = this.cpuPreRoll(p);
        if (c && !done.has(c) && acts.some((a) => a.key === c)) pick = c;
      }
      const v = await this.hud.choose([
        { label: '擲骰子', value: 'roll', fill: 0xff004d },
        { label: '行動…', value: 'act', fill: 0x00e436 },
      ], p, pick ? 'act' : 'roll');
      if (v === 'roll') return;
      if (p.human) {
        pick = await gvModal({
          title: '擲骰子前的行動', color: '#00e436', who: p,
          body: `<div class="gv-actions">${acts.map((a) => `<button type="button" data-v="${a.key}">${escapeHTML(a.label)}<small>${escapeHTML(a.note)}</small></button>`).join('')}</div>
            <button type="button" class="gv-skip" data-v="back">返回</button>`,
        });
        if (pick === 'back') continue;
      }
      done.add(pick);
      if (pick === 'rally') await this.rally(p);
      else if (pick === 'remote') await this.generals.remoteMission(p);
      else if (pick === 'debate') await this.generals.debate(p);
      else if (pick === 'woo') await this.generals.woo(p);
      else if (pick === 'dark') await this.generals.dark(p);
      else if (pick === 'sponsor') await this.sponsor(p);
      else if (pick === 'sell') await this.sellLand(p);
      if (p.bankrupt) return;
    }
  }

  // ---------- 企業贊助、賣地 ----------
  canSponsor(p) {
    return this.round >= p.sponsorAt + GAME_RULES.sponsorEvery
      && this.tileState.some((s, i) => s.owner === p.id && TILES[i].type === 'property' && s.level >= GAME_RULES.maxLevel);
  }

  async sponsor(p) {
    const R = GAME_RULES;
    p.sponsorAt = this.round;
    this.hud.say(`${p.name} 接受企業贊助！\n拿到 $${R.sponsorMoney}`);
    this.changeMoney(p, R.sponsorMoney);
    await this.wait(700);
    const lost = -this.changeFans(p, -R.sponsorFans);
    this.hud.say(`網友罵「財團走狗」…\n支持者 -${lost}`);
    await this.wait(1100);
  }

  sellValue(i) { return Math.round((TILES[i].price + this.tileState[i].level * this.upgradeCost(i)) * GAME_RULES.sellRate); }

  sellList(p) { return TILES.map((t, i) => i).filter((i) => this.tileState[i].owner === p.id); }

  async sellLand(p) {
    const list = this.sellList(p).sort((a, b) => this.sellValue(a) - this.sellValue(b));
    const lvl = (i) => (TILES[i].type === 'chief' ? '里長' : BUILD_STAGES[this.tileState[i].level]);
    const v = await gvModal({
      title: '賣地換現金', color: '#ffec27', who: p,
      body: `<p class="gv-tip">半價賣回給銀行，賣掉就不是你的了（支持者收入也沒了）。你有 $${p.money}。</p>
        <div class="gv-actions">${list.map((i) => `<button type="button" data-v="${i}">${escapeHTML(this.tileName(i))}：賣 $${this.sellValue(i)}<small>${escapeHTML(TILES[i].district || '')}・${lvl(i)}</small></button>`).join('')}</div>
        <button type="button" class="gv-skip" data-v="back">先不要</button>`,
    });
    if (v === 'back') return;
    const i = Number(v);
    const name = this.tileName(i);
    const got = this.sellValue(i);
    this.loseTile(i);
    this.changeMoney(p, got);
    this.hud.say(`${p.name} 把 ${name} 賣給銀行，\n拿到 $${got}`);
    await this.wait(1100);
  }

  async rally(p) {
    const R = GAME_RULES;
    p.rallies++;
    this.hud.say(`${p.name} 舉辦造勢晚會！\n花 $${R.rallyCost}`);
    this.changeMoney(p, -R.rallyCost);
    await this.wait(600);
    const got = this.changeFans(p, R.rallyFans);
    Sfx.tune([523, 659, 784, 1047], 0.08);
    this.hud.say(`造勢晚會人山人海！\n支持者 +${got}`);
    await this.wait(1000);
  }

  // ---------- 地標租金、里長經營費 ----------
  chiefFeeOf(i) { return Math.round(TILES[i].price * GAME_RULES.chiefFeeRate); }

  landmarkUpkeepOf(i) {
    return Math.round(TILES[i].price * GAME_RULES.landmarkUpkeepRate * (this.tileState[i].level + 1));
  }

  // 付不出來不會破產，而是失去那一格
  async payUpkeep(p) {
    const R = GAME_RULES;
    let paid = 0;
    let msg = '';
    const lost = [];
    // 里長：每擁有 3 回合付一次經營費
    for (const i of this.generals.ownChiefs(p)) {
      const held = this.round - this.tileState[i].since;
      if (held <= 0 || held % R.chiefFeeEvery !== 0) continue;
      if (this.hasEffectIn(p.id, TILES[i].district, 'gov')) continue;
      const fee = this.chiefFeeOf(i);
      if (p.money >= fee) { p.money -= fee; paid += fee; } else lost.push(i);
    }
    // 地標：每回合付租金（貴的先付）
    let rent = 0;
    const lands = TILES.map((t, i) => i).filter((i) => TILES[i].type === 'property' && this.tileState[i].owner === p.id)
      .sort((a, b) => this.landmarkUpkeepOf(b) - this.landmarkUpkeepOf(a));
    for (const i of lands) {
      const r = this.landmarkUpkeepOf(i);
      if (p.money >= r) { p.money -= r; rent += r; } else lost.push(i);
    }
    paid += rent;
    if (paid) msg += `，租金和經營費 -$${paid}`;
    if (paid) {
      const { x, y } = this.tokenPos(p);
      this.floatText(x, y - 80, `-$${paid}`, '#ff004d');
      Sfx.pay();
    }
    for (const i of lost) {
      this.loseTile(i);
      msg += `\n付不出錢，失去 ${TILES[i].name}！`;
    }
    if (lost.length) Sfx.bad();
    this.hud.refreshPanels();
    return msg;
  }

  loseTile(i) {
    Object.assign(this.tileState[i], { owner: null, level: 0, bonus: 0, favor: [0, 0, 0, 0], landmark: null });
    this.generals.guardBack(i);
    this.refreshTile(i);
  }

  // 整區加成：同一區（2 格以上）全部拿下
  // 整區加成：經典地圖每區 +100；新地圖 +150，格子分散在外圈和捷徑上的區 +200
  districtBonusValue(d) {
    if (!this.newMap) return GAME_RULES.districtBonus;
    const loops = new Set(TILES.filter((t) => t.district === d).map((t) => t.loop));
    return loops.size > 1 ? GAME_RULES.districtBonusHard : GAME_RULES.districtBonusNew;
  }

  districtBonusOf(p) {
    return DISTRICTS.filter((d) => TILES.filter((t) => t.district === d).length >= 2 && this.ownsDistrict(p.id, d))
      .reduce((n, d) => n + this.districtBonusValue(d), 0);
  }

  // 選前衝刺：最後幾回合支持者的增減越來越大
  fansMult() {
    const R = GAME_RULES;
    const n = Math.min(R.finalRounds, Math.ceil(R.maxRounds / 2));
    const k = Math.min(this.round, R.maxRounds) - (R.maxRounds - n);
    return k >= 1 ? Math.round((1 + R.finalStep * k * (R.finalRounds / n)) * 10) / 10 : 1;
  }

  // ---------- 走到格子上會發生的事 ----------
  async resolveTile(p) {
    const i = p.pos;
    const t = TILES[i];
    const st = this.tileState[i];

    switch (t.type) {
      case 'road':
        this.hud.say(`${p.name} 來到${t.name}，\n繼續拉票！`);
        await this.wait(700);
        break;
      case 'go':
        this.hud.say(`${p.name} 回到起點，\n繼續拉票！`);
        await this.wait(900);
        break;
      case 'property':
        if (st.owner === null) await this.offerBuy(p, i);
        else if (st.owner === p.id) await this.offerUpgrade(p, i);
        else await this.payRent(p, i);
        break;
      case 'chief':
        if (st.owner === null) await this.offerBuy(p, i);
        else if (st.owner === p.id) await this.generals.onOwnChief(p, i);
        else {
          await this.payRent(p, i);
          if (!p.bankrupt && !this.gameOver) await this.generals.onRivalChief(p, i);
        }
        break;
      case 'quiz':
        await this.doQuiz(p);
        break;
      case 'talent':
        await this.generals.onRecruit(p);
        break;
      case 'chance':
        await this.drawCard(p, 'chance');
        break;
      case 'fate':
        await this.drawCard(p, 'fate');
        break;
      case 'jam':
        this.hud.say(`${p.name} 遇到大塞車！\n下回合暫停一次`);
        p.skip = 1;
        Sfx.bad();
        this.hud.refreshPanels();
        await this.wait(1200);
        break;
      case 'mrt': {
        const others = TILES.map((x, j) => j).filter((j) => TILES[j].type === 'mrt' && j !== i);
        if (!others.length) break;
        const target = others[Math.floor(Math.random() * others.length)];
        this.hud.say(`${p.name} 來到捷運站！\n要搭捷運到${TILES[target].name}（另一站）嗎？下車後方向隨機`);
        let cpu = false;
        if (!p.human) {
          const best = (pos, dir) => this.cpuRollValue(p, pos, dir).best;
          cpu = (best(target, 1) + best(target, -1)) / 2 > best(i, p.dir) + 10;
        }
        const go = await this.hud.choose([
          { label: '搭捷運！', value: true, fill: 0x29adff },
          { label: '不用', value: false, fill: 0xc2c3c7 },
        ], p, cpu);
        if (!go) break;
        await this.rideMrt(p, target);
        this.hud.say(`${p.name} 搭捷運到另一站！\n接下來往${p.dir === 1 ? '原本的方向' : '反方向'}走（看箭頭）`);
        this.showDirArrow(p, 1800);
        await this.wait(1600);
        break;
      }
      case 'tow':
        this.hud.say(`${p.name} 的宣傳車被拖吊了！\n繳罰款 $${GAME_RULES.towFine}`);
        await this.wait(500);
        await this.pay(p, GAME_RULES.towFine);
        await this.wait(800);
        break;
      default:
        break;
    }
  }

  async offerBuy(p, i) {
    const t = TILES[i];
    if (t.type === 'chief') { await this.offerChief(p, i); return; }
    const st0 = this.tileState[i];
    const cost = this.buyCost(i);
    const built = st0.level > 0;
    const canBuy = p.money >= cost;
    const lm = built ? this.landmarkOf(i) : null;
    this.hud.say(built
      ? `${lm ? lm.name : this.tileName(i)}已經完工，還沒有人接手！\n要花 $${cost} 買下嗎？${canBuy ? '' : '\n（錢不夠…）'}`
      : `${t.district}有一塊空地！要花 $${cost} 買下嗎？\n之後可以慢慢蓋成${t.district}的地標${canBuy ? '' : '\n（錢不夠…）'}`);
    const autoBuy = canBuy && p.money - cost >= 200;
    const ans = await this.hud.choose([
      { label: `買下 $${cost}`, value: true, fill: 0x00e436, disabled: !canBuy },
      { label: '不買', value: false, fill: 0xc2c3c7 },
    ], p, autoBuy);
    if (ans) {
      p.money -= cost;
      this.tileState[i].owner = p.id;
      this.tileState[i].since = this.round;
      this.tileState[i].bonus = 0;
      this.refreshTile(i);
      this.hud.showTile(i, p);
      Sfx.buy();
      this.flashTile(i);
      // 買完工的地標：買地＋每個已蓋階段的支持者都算
      const fans = Math.round(t.price * GAME_RULES.buyFansRate) + st0.level * Math.round(t.price * GAME_RULES.buildFansRate);
      const gain = this.changeFans(p, t.type === 'chief' ? GAME_RULES.chiefBuyFans : fans, true);
      this.hud.say(t.type === 'chief'
        ? `${p.name} 拉攏了 ${t.name}！\n支持者 +${gain}，之後每回合 +${this.fansPerTurnOf(i)}`
        : built ? `${p.name} 拿下了 ${lm ? lm.name : this.tileName(i)}！\n支持者 +${gain}，過路費 $${this.rentOf(i)}`
          : `${p.name} 買下了${t.district}的空地！\n支持者 +${gain}，過路費 $${this.rentOf(i)}`);
      this.hud.refreshPanels();
      await this.wait(1000);
    } else {
      this.hud.say(`${p.name} 決定先不買。`);
      await this.wait(700);
    }
  }

  // 里長：要拜訪 2 次（每次付一半價錢）才拉攏得到，好感度是每個人自己的
  async offerChief(p, i) {
    const t = TILES[i];
    const st = this.tileState[i];
    const R = GAME_RULES;
    const need = R.chiefVisits;
    const cost = Math.round(t.price / need);
    const last = st.favor[p.id] + 1 >= need;
    const canPay = p.money >= cost;
    this.hud.say((last
      ? `${t.name} 跟你已經很熟了！\n再花 $${cost} 就能拉攏，要嗎？`
      : `${t.name} 還沒有人拉攏。花 $${cost} 拜訪建立好感？\n（好感 ${st.favor[p.id]}/${need}，滿了才拉攏得到）`) + (canPay ? '' : '\n（錢不夠…）'));
    const ans = await this.hud.choose([
      { label: `${last ? '拉攏' : '拜訪'} $${cost}`, value: true, fill: 0x00e436, disabled: !canPay },
      { label: '不要', value: false, fill: 0xc2c3c7 },
    ], p, canPay && p.money - cost >= 200);
    if (!ans) {
      this.hud.say(`${p.name} 決定先不要。`);
      await this.wait(700);
      return;
    }
    p.money -= cost;
    st.favor[p.id]++;
    if (!last) {
      this.refreshTile(i);
      Sfx.coin();
      this.hud.say(`${p.name} 拜訪了 ${t.name}，好感 ${st.favor[p.id]}/${need}。\n下次再來就能拉攏！`);
      this.hud.refreshPanels();
      await this.wait(1000);
      return;
    }
    await this.acquireChief(p, i);
  }

  async acquireChief(p, i) {
    const t = TILES[i];
    const st = this.tileState[i];
    const R = GAME_RULES;
    Object.assign(st, { owner: p.id, since: this.round, bonus: 0, favor: [0, 0, 0, 0] });
    this.refreshTile(i);
    this.hud.showTile(i, p);
    Sfx.buy();
    this.flashTile(i);
    const gain = this.changeFans(p, R.chiefBuyFans, true);
    this.hud.say(`${p.name} 拉攏了 ${t.name}！支持者 +${gain}\n之後每回合 +${this.fansPerTurnOf(i)}，每 ${R.chiefFeeEvery} 回合付經營費 $${this.chiefFeeOf(i)}`);
    this.hud.refreshPanels();
    await this.wait(1200);
  }

  // 回到自己的空地：可以蓋下一個階段（擲骰子前的「行動」也可以蓋）
  async offerUpgrade(p, i) {
    const t = TILES[i];
    const st = this.tileState[i];
    if (st.level >= GAME_RULES.maxLevel) {
      const l = this.landmarkOf(i);
      const fans = Math.round(t.price * GAME_RULES.ownLandmarkFansRate);
      this.hud.boxOn++;
      try {
        this.hud.say(`${p.name} 回到自己的${l ? l.name : t.name}，\n舉辦市民活動！支持者 +${fans}`);
        this.changeFans(p, fans);
        await this.wait(1300);
      } finally { this.hud.boxOn--; }
      return;
    }
    const cost = this.upgradeCost(i);
    const canBuild = p.money >= cost;
    const next = BUILD_STAGES[st.level + 1];
    this.hud.say(`回到自己的${this.tileName(i)}。\n要花 $${cost} 蓋成「${next}」嗎？${st.level === 2 ? '\n完工會隨機變成這區的地標！' : ''}`);
    const ans = await this.hud.choose([
      { label: `蓋！ $${cost}`, value: true, fill: 0x00e436, disabled: !canBuild },
      { label: '先不要', value: false, fill: 0xc2c3c7 },
    ], p, canBuild && p.money - cost >= 400);
    if (ans) await this.build(p, i);
  }

  async build(p, i, free = false) {
    const t = TILES[i];
    const st = this.tileState[i];
    if (!free) p.money -= this.upgradeCost(i);
    st.level++;
    if (st.level === 3) st.landmark = this.pickLandmark(i);
    this.refreshTile(i);
    this.hud.showTile(i, p);
    Sfx.buy();
    this.flashTile(i);
    const gain = this.changeFans(p, Math.round(t.price * GAME_RULES.buildFansRate), true);
    const l = this.landmarkOf(i);
    this.followTile(i);
    if (l) {
      const e = LANDMARK_EFFECTS[l.effect];
      Sfx.tune([523, 659, 784, 1047, 1319], 0.09);
      this.hud.say(`地標完工：${l.name}！支持者 +${gain}\n【${e.name}】${e.text}`);
      await this.wait(1800);
    } else {
      this.hud.say(`${t.district}的空地蓋成「${BUILD_STAGES[st.level]}」！\n支持者 +${gain}，過路費變成 $${this.rentOf(i)}`);
      await this.wait(1100);
    }
    this.followPlayer(p);
    this.hud.refreshPanels();
  }

  // 機會卡「都更計畫」：免費幫自己的一塊空地加蓋一個階段
  async freeBuild(p) {
    const list = TILES.map((t, i) => i).filter((i) => TILES[i].type === 'property' && this.tileState[i].owner === p.id && this.tileState[i].level < GAME_RULES.maxLevel);
    if (!list.length) {
      this.hud.say(`${p.name} 還沒有可以蓋的空地，\n改領補助 $100`);
      this.changeMoney(p, 100);
      await this.wait(1100);
      return;
    }
    let auto;
    if (!p.human) {
      // 電腦：先蓋快完工的、比較貴的
      auto = String([...list].sort((a, b) => (this.tileState[b].level - this.tileState[a].level) || (TILES[b].price - TILES[a].price))[0]);
    }
    const v = await gvModal({
      title: '都更計畫：免費蓋房子', color: '#00e436', who: p, autoValue: auto,
      body: `<p class="gv-tip">選一塊自己的空地，<b>免費</b>往上蓋一個階段：空地 → 工地 → 小建築 → <b>地標</b>（完工時隨機抽這一區的地標，有特殊效果）。</p>
        <div class="gv-actions">${list.map((i) => `<button type="button" data-v="${i}">${escapeHTML(this.tileName(i))} → ${BUILD_STAGES[this.tileState[i].level + 1]}<small>${TILES[i].district}・平常要 $${this.upgradeCost(i)}</small></button>`).join('')}</div>`,
    });
    await this.build(p, Number(v), true);
  }

  async payRent(p, i) {
    const owner = this.players[this.tileState[i].owner];
    const rent = this.rentOf(i);
    const steal = this.stealOf(i);
    this.hud.say(`${TILES[i].name} 是 ${owner.name} 的地盤！\n付過路費 $${rent}，支持者有 ${steal} 人倒戈`);
    await this.wait(600);
    await this.pay(p, rent, owner);
    if (!p.bankrupt) {
      const lost = -this.changeFans(p, -steal, true);
      this.changeFans(owner, lost, false, true);
    }
    await this.wait(900);
  }

  // ---------- 英文挑戰 ----------
  async doQuiz(p) {
    const level = QUIZ_LEVELS.find((lv) => lv.key === this.quizLevel) || QUIZ_LEVELS[1];
    this.hud.say(`${p.name} 遇到英文挑戰！\n答對：$${GAME_RULES.quizMoney}、支持者 +${GAME_RULES.quizFans}`);
    Sfx.tune([523, 659, 784], 0.08);
    await this.wait(700);
    const ok = await showQuiz(QuizDeck.draw(level.key), p, level.name);
    if (ok) {
      this.hud.say(`${p.name} 答對了！\n錢 +$${GAME_RULES.quizMoney}，支持者 +${GAME_RULES.quizFans}`);
      this.changeMoney(p, GAME_RULES.quizMoney);
      this.changeFans(p, GAME_RULES.quizFans, true);
    } else {
      this.hud.say(`${p.name} 答錯了…\n支持者 -${GAME_RULES.quizWrongFans}`);
      this.changeFans(p, -GAME_RULES.quizWrongFans);
    }
    await this.wait(1000);
  }

  // ---------- 機會 / 命運 ----------
  drawFromDeck(kind) {
    const deckKey = kind === 'chance' ? 'chanceDeck' : 'fateDeck';
    if (this[deckKey].length === 0) {
      let cards = [...(kind === 'chance' ? CHANCE_CARDS : FATE_CARDS)];
      // 新地圖沒有起點：「回到起點」換成街頭拜票
      if (this.newMap) cards = cards.map((c) => (c.goto === 'go' ? { text: '街頭拜票，鄉親熱情回應！\n支持者 +100', fans: 100 } : c));
      this[deckKey] = Phaser.Utils.Array.Shuffle(cards);
    }
    return this[deckKey].pop();
  }

  async drawCard(p, kind) {
    const card = this.drawFromDeck(kind);
    const isChance = kind === 'chance';
    this.hud.say(`${p.name} 抽到${isChance ? '機會' : '命運'}卡`);
    await this.hud.showCard(card, isChance, p);
    await this.applyCard(p, card);
  }

  async applyCard(p, card) {
    if (card.scandal) await this.generals.scandal(p);
    if (card.loyaltyAll) await this.generals.loyaltyAll(p, card.loyaltyAll);
    if (card.freeBuild) await this.freeBuild(p);
    if (card.fans) {
      this.changeFans(p, card.fans);
      await this.wait(500);
    }
    if (card.fansFromEach) {
      for (const o of this.players) {
        if (o.id === p.id || o.bankrupt) continue;
        const lost = -this.changeFans(o, -card.fansFromEach, true);
        this.changeFans(p, lost, false, true);
        await this.wait(300);
      }
    }
    if (card.money) {
      if (card.money > 0) this.changeMoney(p, card.money);
      else await this.pay(p, -card.money);
      await this.wait(700);
    }
    if (card.fromEach) {
      for (const o of this.players) {
        if (o.id === p.id || o.bankrupt) continue;
        await this.pay(o, card.fromEach, p);
        await this.wait(300);
      }
    }
    if (card.perLevel) {
      const levels = this.tileState.reduce((n, s) => n + (s.owner === p.id ? s.level : 0), 0);
      const fee = levels * card.perLevel;
      if (fee > 0) {
        this.hud.say(`${p.name} 有 ${levels} 層競選總部，\n共付 $${fee}`);
        await this.pay(p, fee);
      } else {
        this.hud.say(`${p.name} 還沒有競選總部，\n不用付錢！`);
      }
      await this.wait(1000);
    }
    if (card.jam) {
      if (this.newMap) await this.jumpTo(p, this.nearestOfType(p.pos, 'jam'));
      else await this.walk(p, this.stepsTo(p, TILES.findIndex((t) => t.type === 'jam')));
      p.skip = 1;
      this.hud.refreshPanels();
      this.hud.say(`${p.name} 卡在車陣裡，\n下回合暫停一次`);
      Sfx.bad();
      await this.wait(1000);
      return;
    }
    if (card.move) {
      await this.walk(p, card.move);
      await this.resolveTile(p);
      return;
    }
    if (card.goto !== undefined) {
      // 往前走到「下一個」這種格子
      if (this.newMap) {
        await this.jumpTo(p, this.nearestOfType(p.pos, card.goto));
      } else {
        let target = p.pos;
        const ahead = this.aheadPath(p.pos, p.dir, TILES.length, null, p.from);
        for (const j of ahead) if (TILES[j].type === card.goto) { target = j; break; }
        await this.goTo(p, target);
      }
      await this.resolveTile(p);
    }
  }

  // ---------- 點建築看資訊 ----------
  showTileInfo(i) {
    const t = TILES[i];
    const st = this.tileState[i];
    const owner = st.owner === null ? '還沒有人買' : `地主：${this.players[st.owner].name}`;
    const rent = this.rentOf(i);
    if (t.type === 'chief') {
      const favor = st.owner === null ? this.players.filter((q) => st.favor[q.id]).map((q) => `${q.name} ${st.favor[q.id]}/${GAME_RULES.chiefVisits}`).join('、') : '';
      this.hud.say(`【${t.name}】價格 $${t.price}（拜訪 ${GAME_RULES.chiefVisits} 次）\n${owner}${favor ? `・好感：${favor}` : ''}\n每回合支持者 +${this.fansPerTurnOf(i)}，過路費 $${rent}，每 ${GAME_RULES.chiefFeeEvery} 回合經營費 $${this.chiefFeeOf(i)}`);
      return;
    }
    const l = this.landmarkOf(i);
    const future = !l && t.type === 'property' && t.landmark ? LANDMARKS[t.district].find((x) => x.key === t.landmark) : null;
    const eff = l ? `\n${LANDMARK_EFFECTS[l.effect].name}：${LANDMARK_EFFECTS[l.effect].text}`
      : future ? `\n蓋完會變成：${future.name}（${LANDMARK_EFFECTS[future.effect].name}）` : '';
    this.hud.say(`【${this.tileName(i)}】$${t.price}・${owner}\n每回合 +${this.fansPerTurnOf(i)} 支持・過路費 $${rent}${eff}`);
  }

  // ---------- 遊戲結束 ----------
  checkEnd() {
    const alive = this.players.filter((p) => !p.bankrupt);
    const lastTurnOfRound = this.players.slice(this.current + 1).every((p) => p.bankrupt);
    if (alive.length <= 1 || (this.round >= GAME_RULES.maxRounds && lastTurnOfRound)) {
      this.gameOver = true;
      this.stopFollow();
      const win = [...alive].sort((a, b) => b.fans - a.fans)[0];
      track('game_end', {
        rounds: GAME_RULES.maxRounds, round_reached: Math.min(this.round, GAME_RULES.maxRounds), mode: this.mode,
        human_won: win && win.human ? 'yes' : 'no', winner: win ? win.name : '',
      });
      this.hud.showResults();
      return true;
    }
    return false;
  }
}
