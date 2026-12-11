"""「口字型」草案預覽：每區四個邊都是路。python3 preview_box.py 輸出.png 字型.ttf"""
import sys, collections, os
K = int(os.environ.get('K', 4))   # 一個方塊單位幾格（使用者 2026-12-11 構想圖：每區都是整數個單位）
C = [i * K for i in range(7)]; R = [i * K for i in range(6)]
# 照草圖：北投、士林長條；內湖、南港上排；中山；松山（上）大安（下）；信義（只到松山的下緣）；
# 下排大同、中正、文山（文山是 L 形，從大安下面一路包到信義下面）；萬華在大同正下方。
DIST = {'北投區': [(C[0], C[1], R[0], R[3])], '士林區': [(C[1], C[2], R[0], R[3])], '內湖區': [(C[2], C[4], R[0], R[1])],
        '南港區': [(C[4], C[6], R[0], R[1])], '中山區': [(C[2], C[3], R[1], R[3])], '松山區': [(C[3], C[4], R[1], R[2])],
        '大安區': [(C[3], C[4], R[2], R[3])], '信義區': [(C[4], C[5], R[1], R[2])], '大同區': [(C[1], C[2], R[3], R[4])],
        '中正區': [(C[2], C[3], R[3], R[4])], '文山區': [(C[3], C[5], R[3], R[4]), (C[4], C[5], R[2], R[3])],
        '萬華區': [(C[1], C[2], R[4], R[5])]}
FEAT = {'北投區': '溫泉・陽明山', '士林區': '故宮・夜市', '內湖區': '科學園區', '南港區': '展覽館', '中山區': '美術館',
        '松山區': '機場', '大安區': '大安森林公園', '信義區': '101', '大同區': '迪化街', '中正區': '總統府',
        '文山區': '動物園・貓空', '萬華區': '龍山寺'}
region = {d: {(c, r) for c0, c1, r0, r1 in rs for c in range(c0, c1 + 1) for r in range(r0, r1 + 1)} for d, rs in DIST.items()}
road = set()
for d, cs in region.items():
    for (c, r) in cs:   # 這一區的外框：8 個鄰居有任何一個不在這區
        if any((c + a, r + b) not in cs for a in (-1, 0, 1) for b in (-1, 0, 1)): road.add((c, r))
nbr = lambda p: [(p[0]+a, p[1]+b) for a, b in [(1,0),(-1,0),(0,1),(0,-1)] if (p[0]+a, p[1]+b) in road]
deg = {p: len(nbr(p)) for p in road}
land = {}
for d, cs in region.items():
    for p in cs: land.setdefault(p, d)
inner = {p: d for d, cs in region.items() for p in cs if p not in road}
outside = set()
for (c, r) in list(land):
    for dc in range(-4, 5):
        for dr in range(-4, 5):
            q = (c+dc, r+dr)
            if q not in land and abs(dc)+abs(dr) <= (hash((q[0]//3, q[1]//3, 11)) % 4) + 1: outside.add(q)
import json, math, os
LM = json.load(open(os.environ.get('LM_JSON', 'lm.json')))
junc = {p for p in road if deg[p] >= 3}
cand = {p: [d for d, cs in region.items() if p in cs] for p in road}
owner, label, kind = {}, {}, {}
center = {d: (sum(c for c, r in cs) / len(cs), sum(r for c, r in cs) / len(cs)) for d, cs in region.items()}
free = lambda d: [p for p in road if d in cand[p] and p not in junc and p not in owner]
# 每區 6 格（5 地標＋1 里長），沿著口字型四邊平均分散；能挑的格子少的區先挑
for d in sorted(region, key=lambda d: len(free(d))):
    ring = sorted(free(d), key=lambda p: math.atan2(p[1] - center[d][1], p[0] - center[d][0]))
    pick = [ring[round(k * len(ring) / 6) % len(ring)] for k in range(6)]
    names = (LM[d] + ['未定'] * 5)[:5]
    for k, p in enumerate(pick):
        owner[p] = d; kind[p] = 'chief' if k == 3 else 'property'
        label[p] = '里長' if k == 3 else names[k if k < 3 else k - 1]
# 其他格子：屬於旁邊最近的同區地盤
area = {}
for p in road:
    if p in junc: continue
    if p in owner: area[p] = owner[p]; continue
    area[p] = min(cand[p], key=lambda d: min(abs(q[0]-p[0]) + abs(q[1]-p[1]) for q in owner if owner[q] == d))
def jdist(p): return min(abs(p[0]-q[0]) + abs(p[1]-q[1]) for q in junc)
def place(k, targets, mind=3):
    for t in targets:
        best = min((p for p in road if p not in junc and p not in kind and jdist(p) >= mind), key=lambda p: abs(p[0]-t[0]) + abs(p[1]-t[1]))
        kind[best] = k; label[best] = {'mrt': '捷運', 'jam': '塞車', 'tow': '拖吊', 'talent': '招募'}[k]
place('mrt', [(C[0], R[0]), (C[6], R[1]), (C[5], R[4]), (C[1], R[5])])
place('jam', [(C[0], R[3] - 2), (C[6] - 3, R[0])])
place('tow', [(C[5], R[3]), (C[3], R[1])], 2)
place('talent', [(C[1] + 2, R[0]), (C[4], R[0] + 1), (C[6], R[0] + 2), (C[3] + 1, R[4]), (C[1], R[4] + 2), (C[2], R[2]), (C[4] + 2, R[2])], 2)
k = 0
for p in sorted(road, key=lambda p: (p[0] + p[1], p[0])):
    if p not in kind: kind[p] = 'chance' if k % 2 == 0 else 'fate'; label.setdefault(p, '機會' if k % 2 == 0 else '命運'); k += 1
for p in junc: label[p] = ('T 路口' if deg[p] == 3 else '十字路口')
from PIL import Image, ImageDraw, ImageFont
font = sys.argv[2]
f = ImageFont.truetype(font, 16); fb = ImageFont.truetype(font, 40); fm = ImageFont.truetype(font, 26)
COL = {'中正區': (141,198,63), '萬華區': (90,140,60), '大同區': (247,148,29), '中山區': (247,204,29), '士林區': (245,190,100),
       '北投區': (237,148,113), '內湖區': (170,210,240), '松山區': (240,230,90), '南港區': (150,135,210), '信義區': (125,167,216),
       '文山區': (95,175,150), '大安區': (172,211,115)}
mix = lambda col, a: tuple(int(v * a + 255 * (1 - a)) for v in col)
W2, H2 = 60, 30
allp = list(land) + list(outside)
xs = [(c-r)*W2 for c, r in allp]; ys = [(c+r)*H2 for c, r in allp]
ox = -min(xs)+60; oy = -min(ys)+60
im = Image.new('RGB', (max(xs)-min(xs)+120, max(ys)-min(ys)+120), (60,120,190)); d = ImageDraw.Draw(im)
xy = lambda c, r: ((c-r)*W2+ox, (c+r)*H2+oy)
def dia(c, r, fill, line=None, w=1):
    x, y = xy(c, r); d.polygon([(x,y-H2),(x+W2,y),(x,y+H2),(x-W2,y)], fill=fill, outline=line, width=w)
for c, r in sorted(outside, key=lambda t: t[0]+t[1]): dia(c, r, (120,160,110))
for (c, r), v in sorted(land.items(), key=lambda t: t[0][0]+t[0][1]): dia(c, r, mix(COL[v], 0.3))
for p in road:
    for q in nbr(p): d.line([xy(*p), xy(*q)], fill=(60,60,60), width=10)
EV = {'chance': (200,120,0), 'fate': (120,60,200), 'talent': (0,130,160), 'mrt': (30,70,200), 'jam': (200,30,30), 'tow': (60,60,60),
      'property': (20,20,20), 'chief': (190,30,30)}
spot = {}   # 地標畫在路旁邊、自己那一區裡面的空地
for p in owner:
    ins = [q for q in [(p[0]+1,p[1]),(p[0]-1,p[1]),(p[0],p[1]+1),(p[0],p[1]-1)] if q in region[owner[p]] and q not in road and q not in spot.values()]
    if ins: spot[p] = ins[0]
for p in road:
    if p in junc:
        dia(*p, (255,255,255), (30,30,30), 3); d.text(xy(*p), label[p], font=f, fill=(0,0,0), anchor='mm'); continue
    dia(*p, mix(COL[area[p]], 0.45), (90,90,90), 1)
    if p not in owner: d.text(xy(*p), label[p], font=f, fill=EV[kind[p]], anchor='mm')
for p, q in spot.items():
    x, y = xy(*q); col = COL[owner[p]]
    d.line([xy(*p), (x, y)], fill=col, width=6)
    d.ellipse((x-W2*0.8, y-H2*0.8, x+W2*0.8, y+H2*0.8), fill=col, outline=(40,40,40), width=2)
    lab = label[p] if len(label[p]) <= 5 else label[p][:4] + '…'
    d.text((x, y), lab, font=f, fill=(0,0,0) if kind[p] == 'property' else (170,0,0), anchor='mm', stroke_width=2, stroke_fill=(255,255,255))
for dname, rs in DIST.items():
    c0, c1, r0, r1 = rs[0]; cx, cy = xy((c0+c1)/2, (r0+r1)/2)
    d.text((cx, cy-12), dname, font=fb, fill=(20,20,20), anchor='mm', stroke_width=4, stroke_fill=(255,255,255))
    d.text((cx, cy+16), '★' + FEAT[dname], font=fm, fill=(140,20,20), anchor='mm', stroke_width=3, stroke_fill=(255,255,255))
im.save(sys.argv[1])
print({d: sum(1 for p in area if area[p] == d) for d in region}); print(len(road), '格', collections.Counter(deg.values()), '區中間的空地', collections.Counter(inner.values()))
