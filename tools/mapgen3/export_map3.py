"""第三張地圖（方塊台北）：從 dots.py 的格子位置產生遊戲資料 src/map3.js（K=3）。
用法：python3 tools/mapgen3/export_map3.py [預覽.png 字型.ttf]
- 格子＝使用者構想圖的橢圓（加上大同 2 格）＋路口；灰色的路（轉角等）只是通道，不算步數。
- 路網沒有固定方向：棋子「順著來的方向直走」，轉角跟著轉，T 字路口從中間那條來的話預設右轉；
  剛好停在路口才能選方向。每格的 links＝[下一格, 出發方向 dc, dr, 中間經過的灰色路格]。"""
import os, sys, json, math, collections
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
os.environ['K'] = '3'
argv = sys.argv; sys.argv = [argv[0]]
__file__ = os.path.join(HERE, 'dots.py')
exec(open(__file__, encoding='utf-8').read())
sys.argv = argv

tiles_cells = sorted(set(stop) | junc, key=lambda p: (p[0] + p[1], p[0]))
tid = {p: i for i, p in enumerate(tiles_cells)}
N = len(tiles_cells)
# 1) 連線：沿著路一格一格走，走到下一個格子為止
links = []
for p in tiles_cells:
    out = []
    for q in nbr(p):
        first = (q[0] - p[0], q[1] - p[1]); via = []; prev, cur = p, q
        while cur not in tid:
            via.append(cur)
            nxt = [x for x in nbr(cur) if x != prev]
            assert len(nxt) == 1, ('灰色路不能分岔', cur)
            prev, cur = cur, nxt[0]
        out.append([tid[cur], first[0], first[1], [list(v) for v in via]])
    links.append(out)
# 2) 格子種類
LM = json.load(open(os.path.join(HERE, 'landmarks.json'), encoding='utf-8'))
typ = [None] * N; dist = [None] * N; mark = [None] * N
for p in junc: typ[tid[p]] = 'junction'
for p, d in stop.items(): dist[tid[p]] = d
cen = {d: (sum(c for c, r in cs) / len(cs), sum(r for c, r in cs) / len(cs)) for d, cs in region.items()}
for d in region:
    mine = sorted([tid[p] for p, dd in stop.items() if dd == d], key=lambda i: math.atan2(tiles_cells[i][1] - cen[d][1], tiles_cells[i][0] - cen[d][0]))
    pick = [mine[round(k * len(mine) / 6) % len(mine)] for k in range(6)]
    assert len(set(pick)) == 6, d
    keys = [k for k, _ in LM[d]][:5] + [None] * 5
    for k, i in enumerate(pick):
        typ[i] = 'chief' if k == 3 else 'property'
        if k != 3: mark[i] = keys[k if k < 3 else k - 1]
free = lambda: [i for i in range(N) if typ[i] is None]
def place(kind, targets):
    for t in targets:
        i = min(free(), key=lambda i: abs(tiles_cells[i][0] - t[0]) + abs(tiles_cells[i][1] - t[1]))
        typ[i] = kind
place('mrt', [(0, 4), (18, 2), (12, 15), (3, 14)])
place('jam', [(0, 8), (14, 0)])
place('tow', [(15, 8), (7, 0)])
place('talent', [(4, 0), (9, 4), (8, 9), (9, 15), (6, 13), (17, 6)])
k = 0
for i in range(N):
    if typ[i] in (None, 'junction'):
        area = dist[i]
        typ[i] = 'chance' if k % 2 == 0 else 'fate'; k += 1
quiz = [i for i in range(N) if typ[i] in ('chance', 'fate') and tiles_cells[i] not in junc][:6:2]
# 路口、特殊格的「所在區」：旁邊最近的格子的區（顯示名字用）
for i in range(N):
    if dist[i] is None:
        c, r = tiles_cells[i]
        dist[i] = min((d for d, cs in region.items() if (c, r) in cs), key=lambda d: abs(cen[d][0] - c) + abs(cen[d][1] - r))
letters = {}
for n_, p in enumerate(sorted(junc, key=lambda p: (p[0] + p[1], p[0]))): letters[tid[p]] = 'ABCDEFGHIJKLMNOP'[n_]
# 3) 地標建築的空地：路格旁邊、自己那一區方塊裡面的空地；不夠就用旁邊其他空地
taken = set(road)
lots = [None] * N
order = sorted([i for i in range(N) if typ[i] in ('property', 'chief')], key=lambda i: (typ[i] != 'chief', i))
inner = {p for cs in region.values() for p in cs if p not in road}
for i in order:
    c, r = tiles_cells[i]; d = dist[i]
    cands = [(c + a, r + b) for a, b in [(-1, 0), (0, -1), (1, 0), (0, 1)]]
    pick = next((q for q in cands if q in region[d] and q in inner and q not in taken), None) \
        or next((q for q in cands if (q in inner or q in outside) and q not in taken), None) \
        or next((q for q in [(c + a, r + b) for a in (-1, 1) for b in (-1, 1)] + [(c + a, r + b) for a, b in [(-2, 0), (0, -2), (2, 0), (0, 2)]]
                 if (q in inner or q in outside) and q not in taken), None)
    if pick: taken.add(pick); lots[i] = list(pick)
# 4) 出生位置：中正、大安一帶，往前走的方向（from＝背後那一格）
sp = sorted([i for i in range(N) if typ[i] not in ('mrt', 'jam', 'tow') and i not in letters],
            key=lambda i: abs(tiles_cells[i][0] - 7.5) + abs(tiles_cells[i][1] - 12))[:4]
spawn = sp; spawnFrom = [links[i][0][0] for i in sp]
# 河流到海邊就停（使用者把西北、東北塗成海了）：兩端往外延伸的部分只留在陸地上
def clip_river(pts):
    world = set(outside) | {p for cs in region.values() for p in cs}
    dense = []
    for a, b in zip(pts, pts[1:]):
        n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) * 4) or 1
        dense += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    dense.append(pts[-1])
    onland = [(round(c), round(r)) in world for c, r in dense]
    i0 = next(i for i, v in enumerate(onland) if v); i1 = len(onland) - 1 - next(i for i, v in enumerate(reversed(onland)) if v)
    keep = [q for q in pts if q in dense[i0:i1 + 1]]
    return [list(dense[i0])] + [list(q) for q in keep if q not in (dense[i0], dense[i1])] + [list(dense[i1])]
# 5) 輸出
TILES = []
for i, p in enumerate(tiles_cells):
    t = {'col': p[0], 'row': p[1], 'type': typ[i], 'district': dist[i], 'loop': 'grid',
         'next': [l[0] for l in links[i]], 'prev': [l[0] for l in links[i]]}
    if i in letters: t['junction'] = letters[i]
    if i in quiz: t['quiz'] = True
    if p in bridge: t['bridge'] = True
    if typ[i] == 'property': t['landmark'] = mark[i]
    TILES.append(t)
roads = sorted([list(p) for p in road if p not in tid])
out = {'junctions': {letters[i]: i for i in letters}, 'spawn': spawn, 'spawnFrom': spawnFrom, 'tiles': TILES,
       'links': [[l[:3] + [l[3]] for l in ls] for ls in links], 'lots': lots, 'roads': roads,
       'land': sorted([[c, r, d] for d, cs in region.items() for (c, r) in cs if (c, r) not in tid] + [[p[0], p[1], dist[tid[p]]] for p in tid]),
       'rivers': {}, 'riverLines': [clip_river(RIVER_PTS)], 'outside': sorted([list(p) for p in outside])}
# land 不要重複
seen = set(); out['land'] = [x for x in out['land'] if not ((x[0], x[1]) in seen or seen.add((x[0], x[1])))]
json.dump(out, open(os.path.join(HERE, 'map3.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
with open(os.path.join(ROOT, 'src/map3.js'), 'w', encoding='utf-8') as f:
    f.write('// 第三張地圖「方塊台北」（自動產生，不要手改）：python3 tools/mapgen3/export_map3.py\n')
    f.write('// 格子之間的灰色路不算步數；links[i]＝[下一格, 出發方向 dc, dr, 中間經過的路格]，棋子順著來的方向直走\n')
    f.write('const MAP3 = ' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n')
print('輸出', N, '格', collections.Counter(typ), '沒有空地的地標', [i for i in order if not lots[i]], '出生', spawn)
