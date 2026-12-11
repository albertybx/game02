"""產生第三張地圖資料 tools/mapgen3/map3.json，並畫預覽圖。
用法：python3 build_map3.py [預覽.png] [字型.ttf]"""
import json, sys, collections, os
from layout import *
HERE = os.path.dirname(os.path.abspath(__file__))

def seg(a, b):
    (c0, r0), (c1, r1) = a, b
    n = max(abs(c1 - c0), abs(r1 - r0)); dc = (c1 > c0) - (c1 < c0); dr = (r1 > r0) - (r1 < r0)
    return [(c0 + dc * k, r0 + dr * k) for k in range(n + 1)]
def poly(pts, closed=False):
    out = []
    for a, b in zip(pts, pts[1:] + ([pts[0]] if closed else [])):
        s = seg(a, b); out += s if not out else s[1:]
    if closed: out = out[:-1]
    return out

outer = poly(OUTER, True)
cells = list(outer); idx = {p: i for i, p in enumerate(cells)}
loop = ['outer'] * len(cells)
nxt = {i: [(i + 1) % len(outer)] for i in range(len(outer))}
prv = {i: [(i - 1) % len(outer)] for i in range(len(outer))}
junction_cells = []
for name, pts in SHORTS:
    path = poly(pts)
    a, b = path[0], path[-1]
    assert a in idx and b in idx, (name, a, b)
    mid = path[1:-1]
    ids = []
    for p in mid:
        assert p not in idx, (name, p, '十字路口')
        idx[p] = len(cells); cells.append(p); loop.append(name); ids.append(idx[p])
    for k, i in enumerate(ids):
        nxt[i] = [ids[k + 1] if k + 1 < len(ids) else idx[b]]
        prv[i] = [ids[k - 1] if k else idx[a]]
    nxt[idx[a]].append(ids[0]); prv[idx[b]].append(ids[-1])
    junction_cells += [idx[a], idx[b]]

# 每格旁邊是哪幾區
def dist_of(c, r):
    out = []
    for d, (c0, c1, r0, r1) in DIST.items():
        if c0 <= c <= c1 and r0 <= r <= r1: out.append(d)
    return out
N = len(cells)
nb = [dist_of(*p) for p in cells]
front = collections.Counter(d for ds in nb for d in ds)
if __name__ == '__main__':
    print('總格數', N, '外圈', len(outer), {n: sum(1 for l in loop if l == n) for n in set(loop)})
    print('路口', sorted(junction_cells))
    for d in DIST: print(d, '臨路格', front[d])

# ---------- 排格子種類 ----------
PROPS = {'中正區': 7, '萬華區': 5, '大同區': 5, '中山區': 5, '士林區': 7, '北投區': 6, '內湖區': 5,
         '松山區': 5, '南港區': 6, '信義區': 6, '大安區': 5, '文山區': 7}   # 跟新台北地圖一樣多的地標格
LETTERS = {}
for k, (name, pts) in enumerate(sorted(SHORTS)):
    path = poly(pts); LETTERS[idx[path[0]]] = 'ABCDEFGH'[2 * k]; LETTERS[idx[path[-1]]] = 'ABCDEFGH'[2 * k + 1]
adj = collections.defaultdict(set)
for i in range(N):
    for j in nxt[i] + prv[i]: adj[i].add(j); adj[j].add(i)
def dist_from(srcs):
    d = {s: 0 for s in srcs}; q = list(srcs)
    for i in q:
        for j in adj[i]:
            if j not in d: d[j] = d[i] + 1; q.append(j)
    return d
jd = dist_from(list(LETTERS))
typ = [None] * N; owner = [None] * N
for i in LETTERS: typ[i] = 'chance' if len(LETTERS) and ord(LETTERS[i]) % 2 else 'fate'
# 1) 每區的地盤格（地標格＋里長）：臨路、不是路口；小的區先挑；同一條路上平均分散
order = sorted(DIST, key=lambda d: front[d] - PROPS[d])
for d in order:
    need = PROPS[d] + 1
    cand = [i for i in range(N) if d in nb[i] and typ[i] is None]
    solo = [i for i in cand if len(nb[i]) == 1]
    pool = solo if len(solo) >= need else cand
    pool.sort(key=lambda i: (loop[i] != 'outer', i))
    pick = [pool[round(k * (len(pool) - 1) / (need - 1))] for k in range(need)] if need > 1 else pool[:1]
    pick = sorted(set(pick))
    for i in pool:
        if len(pick) >= need: break
        if i not in pick: pick.append(i)
    chief = pick[len(pick) // 2]
    for i in pick: typ[i] = 'chief' if i == chief else 'property'; owner[i] = d
# 2) 特殊格
def place(kind, wanted_cells, mind=3):
    for p in wanted_cells:
        best = min((i for i in range(N) if typ[i] is None and jd.get(i, 99) >= mind),
                   key=lambda i: abs(cells[i][0] - p[0]) + abs(cells[i][1] - p[1]))
        typ[best] = kind
place('mrt', [(C[0], R[0]), (C[6], R[1]), (WE, WB), (WC, R[5])])           # 四個角：北投、南港、文山、萬華
place('jam', [(C[0], R[3] - 2), (C[6] - 3, R[0])])
place('tow', [(WE, R[3] + 3), (C[3] + 4, R[1])], 2)
place('talent', [(C[1] + 2, R[0]), (C[4], R[0]), (C[5], R[2]), (C[3] + 2, WB), (C[1], R[4] + 2), (C[3] - 1, R[3]), (C[2], R[2])], 2)
spawn = []
for p in [(C[2] + 1, R[4]), (C[2] + 2, R[4]), (C[2] + 3, R[4]), (C[2] + 4, R[4])]:
    spawn.append(idx[p])
# 3) 其餘：機會／命運輪流
k = 0
for i in range(N):
    if typ[i] is None: typ[i] = 'chance' if k % 2 == 0 else 'fate'; k += 1
counts = collections.Counter(typ)
if __name__ == '__main__':
    print(counts)
    for d in DIST: print(d, sum(1 for i in range(N) if owner[i] == d), 'need', PROPS[d] + 1)

# ---------- 陸地、外面的新北（不規則海岸） ----------
import random
rnd = random.Random(7)
land = {}
for d, (c0, c1, r0, r1) in DIST.items():
    for c in range(c0, c1 + 1):
        for r in range(r0, r1 + 1):
            land.setdefault((c, r), d)
for i, p in enumerate(cells): land[p] = owner[i] or land.get(p) or nb[i][0]
# 外面一圈：每個方向隨機 1～4 格厚
outside = set()
for (c, r) in list(land):
    for dc in range(-4, 5):
        for dr in range(-4, 5):
            q = (c + dc, r + dr)
            if q in land: continue
            h = (hash((q[0] // 3, q[1] // 3, 11)) % 4) + 1
            if abs(dc) + abs(dr) <= h: outside.add(q)

def render(out, font):
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(font, 14); fb = ImageFont.truetype(font, 30); fl = ImageFont.truetype(font, 18)
    COL = {'中正區': (141,198,63), '萬華區': (90,140,60), '大同區': (247,148,29), '中山區': (247,204,29), '士林區': (245,190,145),
           '北投區': (237,148,113), '內湖區': (197,240,90), '松山區': (240,230,90), '南港區': (150,135,210), '信義區': (125,167,216),
           '文山區': (95,175,150), '大安區': (172,211,115)}
    TC = {'property': ((255,255,255), '空地'), 'chief': ((255,120,120), '里長'), 'chance': ((255,190,60), '機會'),
          'fate': ((180,120,255), '命運'), 'talent': ((90,210,230), '招募'), 'mrt': ((40,90,220), '捷運'), 'jam': ((230,60,60), '塞車'),
          'tow': ((90,90,90), '拖吊')}
    W2, H2 = 40, 20
    allp = list(land) + list(outside)
    xs = [(c-r)*W2 for c, r in allp]; ys = [(c+r)*H2 for c, r in allp]
    ox = -min(xs)+60; oy = -min(ys)+60
    im = Image.new('RGB', (max(xs)-min(xs)+120, max(ys)-min(ys)+120), (60,120,190)); d = ImageDraw.Draw(im)
    def xy(c, r): return (c-r)*W2+ox, (c+r)*H2+oy
    def dia(c, r, fill, line=None, w=1):
        x, y = xy(c, r); d.polygon([(x,y-H2),(x+W2,y),(x,y+H2),(x-W2,y)], fill=fill, outline=line, width=w)
    for c, r in sorted(outside, key=lambda t: t[0]+t[1]): dia(c, r, (120,160,110))
    for (c, r), v in sorted(land.items(), key=lambda t: t[0][0]+t[0][1]): dia(c, r, COL[v])
    # 路線（灰色細線連起來）
    for i in range(N):
        for j in nxt[i]:
            d.line([xy(*cells[i]), xy(*cells[j])], fill=(60,60,60), width=8)
    for i, (c, r) in enumerate(cells):
        fill, lab = TC[typ[i]]
        if typ[i] in ('property', 'chief'): fill = tuple(min(255, int(v*0.35 + 255*0.65)) for v in COL[owner[i]]) if typ[i] == 'property' else fill
        dia(c, r, fill, (30,30,30), 3 if i in LETTERS else 1)
        x, y = xy(c, r)
        if i in LETTERS: lab = '路口' + LETTERS[i]
        if i in spawn: lab = '出生'
        d.text((x, y), lab, font=f, fill=(255,255,255) if typ[i] in ('mrt','fate','tow') else (0,0,0), anchor='mm')
    acc = collections.defaultdict(list)
    for (c, r), v in land.items(): acc[v].append(xy(c, r))
    for v, pts in acc.items():
        mx = sum(p[0] for p in pts)/len(pts); my = sum(p[1] for p in pts)/len(pts)
        d.text((mx, my), v, font=fb, fill=(20,20,20), anchor='mm', stroke_width=4, stroke_fill=(255,255,255))
    im.save(out); print('畫好', out, im.size)

if __name__ == '__main__' and len(sys.argv) > 1:
    render(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'cubic.ttf')
