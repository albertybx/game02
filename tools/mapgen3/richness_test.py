"""地圖豐富性測試（使用者 2026-12-11）：模擬一個區（信義區）的口字型方塊。
最外圈＝道路；往內一圈 12 格＝隨機地標建築；中間 2×2＝隨機的信義區特色地貌。
用遊戲裡的素材合成（地標底座對齊地磚，跟遊戲裡的對齊方式一樣），畫幾種隨機組合比較。
用法：python3 richness_test.py 輸出.png [組數] [亂數種子]"""
import sys, os, random, re
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
A = lambda p: os.path.join(ROOT, p)
S = 2                       # 放大 2 倍畫，比較清楚
TW, TH = 128 * S, 64 * S    # 一格的寬高
style = open(A('src/style.js'), encoding='utf-8').read()
anch = dict((k, float(v)) for k, v in re.findall(r'(\w+): ([0-9.]+)', style.split('const STYLE8_ANCHORS = {')[1].split('};')[0]))
squash = dict((k, float(v)) for k, v in re.findall(r'(\w+): ([0-9.]+)', style.split('const STYLE8_SQUASH = {')[1].split('};')[0]))
manch = dict((k, float(v)) for k, v in re.findall(r'(\w+): ([0-9.]+)', style.split('const MOUNTAIN_ANCHORS = {')[1].split('};')[0]))
LANDMARKS = [k for k in anch if k not in ('chief', 'office', 'site')]
img = lambda p: Image.open(A(p)).convert('RGBA')
tile = lambda name: img(f'assets/style6/ground/{name}.png').resize((TW, TH), Image.NEAREST)
GRASS, ROAD, PLAZA = tile('iso_grass'), tile('iso_road'), tile('iso_plaza')

def iso(c, r, ox, oy): return ox + (c - r) * TW // 2, oy + (c + r) * TH // 2

def put(canvas, im, x, y, width, anchor, sq=1.0):
    """把圖片寬度縮成 width，(anchor 那一排) 對準 (x, y)"""
    k = width / im.width
    im2 = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k * sq))), Image.LANCZOS)
    canvas.alpha_composite(im2, (round(x - im2.width / 2), round(y - im2.height * anchor)))

# 信義區的特色地貌（中間 2×2 用）：一格一種，或一整塊 2×2
FEATURES_1 = {
    '象山步道': lambda cv, x, y: put(cv, img('assets/mountains/hill_1.png'), x, y + TH * 0.1, TW * 1.15, manch['hill_1']),
    '台北101': lambda cv, x, y: put(cv, img('assets/style8/buildings/taipei101.png'), x, y, TW, anch['taipei101'], squash['taipei101']),
    '信義商圈': lambda cv, x, y: [put(cv, img(f'assets/style8/buildings/{b}.png'), x + dx * S, y + dy * S, TW * 0.55, anch[b], squash[b]) for b, dx, dy in (('skm', -20, -6), ('lalaport', 22, 4))],
    '四四南村': lambda cv, x, y: put(cv, img('assets/style8/buildings/bopiliao.png'), x, y, TW, anch['bopiliao'], squash['bopiliao']),
    '公園噴水池': lambda cv, x, y: put(cv, img('assets/style6/ground/fountain.png'), x, y, TW * 0.95, 0.5),
    '櫻花林': lambda cv, x, y: [put(cv, img(f'assets/style7/trees/{t}.png'), x + dx * S, y + dy * S, 40 * S, 0.92) for t, dx, dy in (('tree_sakura', -24, -6), ('tree_sakura', 22, -4), ('tree_round', 0, 10))],
}
FEATURES_4 = {
    '象山（整塊）': lambda cv, x, y: put(cv, img('assets/mountains/hill_2.png'), x, y + TH * 0.15, TW * 2.1, manch['hill_2']),
    '大公園＋101': lambda cv, x, y: (put(cv, img('assets/style6/ground/fountain.png'), x - TW * 0.3, y + TH * 0.1, TW * 1.2, 0.5),
                                   put(cv, img('assets/style8/buildings/taipei101.png'), x + TW * 0.5, y, TW, anch['taipei101'], squash['taipei101'])),
}

# 新圖模式（使用者 2026-12-11：除了 101、市政府，其他都用 Codex 新畫的）：NEW_ART=去背後的資料夾（含 anchors.json）
NEW = os.environ.get('NEW_ART')
if NEW:
    import json as _j
    NA = _j.load(open(os.path.join(NEW, 'anchors.json')))
    nimg = lambda n: Image.open(os.path.join(NEW, n + '.png')).convert('RGBA')
    OLD = {'taipei101': 'assets/style8/buildings/taipei101.png', 'cityhall': 'assets/style8/buildings/cityhall.png'}
    LANDMARKS = [k for k in NA if k.startswith('b_')] + list(OLD)
    def draw_lm(cv, b, x, y):
        if b in OLD: put(cv, img(OLD[b]), x, y, TW, anch[b], squash.get(b, 1))
        else: put(cv, nimg(b), x, y, TW, NA[b])
    NAMES = {'f_xiangshan': '象山步道', 'f_44village': '四四南村', 'f_skybridge': '信義商圈空橋', 'f_park': '城市公園'}
    FEATURES_1 = {NAMES[k]: (lambda k: lambda cv, x, y: put(cv, nimg(k), x, y, TW, NA[k]))(k) for k in NAMES}
    FEATURES_4 = {'象山（整塊）': lambda cv, x, y: put(cv, nimg('f_xiangshan_big'), x, y, TW * 2, NA['f_xiangshan_big'])}
else:
    def draw_lm(cv, b, x, y): put(cv, img(f'assets/style8/buildings/{b}.png'), x, y, TW, anch[b], squash.get(b, 1))

def block(rnd, keep=None, big_force=None):
    N = 6
    W = N * TW + TW; H = N * TH + 520 * S // 2
    cv = Image.new('RGBA', (W, H), (74, 127, 181, 255))
    ox, oy = W // 2, 300 * S // 2
    picks = rnd.sample(LANDMARKS, 12)
    ring = [(c, r) for c in range(1, 5) for r in range(1, 5) if c in (1, 4) or r in (1, 4)]
    center = [(2, 2), (3, 2), (2, 3), (3, 3)]
    big = rnd.random() < 0.35 if big_force is None else big_force
    feats = {}
    if big: big_name = rnd.choice(list(FEATURES_4))
    else:
        for p in center: feats[p] = rnd.choice(list(FEATURES_1))
    # 地面
    for c in range(N):
        for r in range(N):
            x, y = iso(c, r, ox, oy)
            road = c in (0, N - 1) or r in (0, N - 1)
            g = ROAD if road else GRASS
            cv.alpha_composite(g, (x - TW // 2, y - TH // 2))
    # 東西（從後面往前畫）
    lm = dict(zip(ring, picks))
    if keep is not None: lm = {p: b for p, b in lm.items() if p in keep}   # 只放幾棟，其他留空地（草地＋小樹）
    order = sorted([(c, r) for c in range(N) for r in range(N)], key=lambda p: (p[0] + p[1], p[0]))
    for (c, r) in order:
        x, y = iso(c, r, ox, oy)
        if (c, r) in ring and (c, r) not in lm and keep is not None:
            if rnd.random() < 0.6: put(cv, img('assets/style7/trees/' + rnd.choice(['tree_round', 'tree_bush', 'tree_flower']) + '.png'), x + rnd.randint(-20, 20) * S, y, 34 * S, 0.92)
        elif (c, r) in lm:
            draw_lm(cv, lm[(c, r)], x, y)
        elif (c, r) in feats:
            FEATURES_1[feats[(c, r)]](cv, x, y)
        elif big and (c, r) == (3, 3):
            FEATURES_4[big_name](cv, *iso(2.5, 2.5, ox, oy))
    names = big_name if big else '、'.join(dict.fromkeys(feats.values()))
    bg = Image.new('RGBA', cv.size, (74, 127, 181, 255))
    from PIL import ImageChops
    box = ImageChops.difference(cv.convert('RGB'), bg.convert('RGB')).getbbox()
    cv = cv.crop((box[0] - 20, box[1] - 20, box[2] + 20, box[3] + 20))
    return cv, names

def main():
    out = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 3; seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    rnd = random.Random(seed)
    font = ImageFont.truetype(sys.argv[4] if len(sys.argv) > 4 else '/tmp/cubic.ttf', 30 * S)
    mode = os.environ.get('DENSITY')
    ring = [(c, r) for c in range(1, 5) for r in range(1, 5) if c in (1, 4) or r in (1, 4)]
    PAT = {'6': [(1, 1), (3, 1), (4, 2), (4, 4), (2, 4), (1, 3)],          # 隔一格放一棟
           '4': [(2, 1), (4, 2), (3, 4), (1, 3)],                          # 每邊中間一棟
           '4c': [(1, 1), (4, 1), (4, 4), (1, 4)]}                          # 四個角各一棟
    if mode: imgs = [block(rnd, PAT[m], True) for m in mode.split(',')]
    else: imgs = [block(rnd) for _ in range(n)]
    W = sum(i.width for i, _ in imgs); H = max(i.height for i, _ in imgs) + 60 * S
    sheet = Image.new('RGBA', (W, H), (40, 50, 70, 255)); d = ImageDraw.Draw(sheet); x = 0
    for k, (im, names) in enumerate(imgs):
        sheet.alpha_composite(im, (x, 0))
        d.text((x + im.width // 2, im.height + 30 * S), (f'{len(PAT[mode.split(",")[k]])} 棟地標＋中間{names}' if mode else f'信義區 {k + 1}：中間＝{names}'), font=font, fill=(255, 255, 255), anchor='mm')
        x += im.width
    sheet = sheet.convert('RGB')
    sheet.thumbnail((3600, 3600))
    sheet.save(out); print('畫好', out, sheet.size)
main()
