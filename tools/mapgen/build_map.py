# 新地圖（真實台北＋岔路）：把草圖排成正式的格子資料
# 用法：cd tools/mapgen && python3 build_map.py
# 讀 net.py（BAL=b2_1.json 的路線）→ 輸出 new_map.json 和預覽圖 new_map_preview.png
# 規則依據：docs/新地圖-規則決定.md
import json, os, collections, subprocess
os.environ['BAL'] = 'b3_1.json'  # 2026-12-01：內湖路線改到基隆河北邊（原本 b2_1.json）
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
src = open('net.py').read().split('# 畫')[0]   # 只要地形和路線，不要畫圖
g = {}; exec(src, g)
cells = g['cells']; A, B, C, D = g['A'], g['B'], g['C'], g['Dj']
# ---- 2026-12-01 使用者要求的地形修改 ----
# 1) 社子島（士林）和大同西邊補幾塊陸地（基隆河改道後，原本河口的地也補回來）
for p in [(12, 13), (14, 13), (15, 13), (13, 14), (14, 14), (15, 14), (16, 14), (17, 13)]: cells[p] = '士林區'
# 2) 萬華、大同西邊：離路 2 格以上、在路左邊（畫面左側）的多餘陸地拿掉，外面直接是淡水河
_route = set(g['outer1'] + g['outer2'] + g['outer3'])
for (c, r), v in list(cells.items()):
    if v in ('萬華區', '大同區'):
        near = min(_route, key=lambda q: abs(q[0] - c) + abs(q[1] - r))
        if abs(near[0] - c) + abs(near[1] - r) >= 2 and (c - r) < (near[0] - near[1]):
            del cells[(c, r)]
# 大同西邊補的幾塊（在拿掉多餘陸地之後才補，才不會又被刪掉）
for p in [(17, 14), (16, 15), (17, 15), (17, 16), (18, 15)]: cells[p] = '大同區'
outer = g['outer1'] + g['outer2'][1:] + g['outer3'][1:-1]       # 外圈，0＝原起點
short1 = g['short'][1:-1]                                          # A→B 捷徑中間 15 格（中山→松山→信義）
short2 = g['short2'][1:-1]                                         # C→D 捷徑中間 5 格（信義→大安）
assert len(set(outer)) == len(outer)
NO = len(outer)  # 外圈格數
# 2026-12-01 使用者要求：中山區中下半段加一條路接到中正（路口 F 在外圈中正、路口 E 在 A→B 捷徑上）
Fj, Ej = (22, 21), (24, 14)
short3 = g['chain']([Fj, (24, 21), Ej], [True, False])[1:-1]       # F→E 捷徑中間（中正→中山中下半段）
pos = outer + short1 + short2 + short3
idx = {p: i for i, p in enumerate(pos)}
assert len(idx) == len(pos), '路線有重疊'
N = len(pos)
jx = {'A': idx[A], 'B': idx[B], 'C': idx[C], 'D': idx[D], 'E': idx[Ej], 'F': idx[Fj]}

# ---------- 河 ----------
road = set(pos)
NORTH = {'北投區', '士林區', '內湖區'}
SOUTH = {'大同區', '中山區', '松山區', '南港區'}
nb4 = lambda c, r: [(c+1, r), (c-1, r), (c, r+1), (c, r-1)]
# 基隆河：從西邊（士林、大同之間的海岸）流到東邊（內湖、南港之間的海岸），
# 找一條「盡量貼著南北區界、盡量少穿過道路」的一格寬水道。穿過道路的地方就是橋。
import heapq
def near_border(p):
    v = cells.get(p)
    grp = NORTH if v in NORTH else SOUTH if v in SOUTH else None
    if grp is None: return 9
    other = SOUTH if grp is NORTH else NORTH
    best = 9
    for dc in range(-2, 3):
        for dr in range(-2, 3):
            if cells.get((p[0]+dc, p[1]+dr)) in other: best = min(best, abs(dc)+abs(dr))
    return best
def cost(p):
    if p not in cells or cells[p] not in NORTH | SOUTH: return None
    k = 1 + {1: 0, 2: 1}.get(near_border(p), 6)
    if p in road: k += 60
    if any(q in road for q in nb4(*p)) and p not in road: k += 1   # 少貼著路
    return k
coast = lambda p: any(q not in cells for q in nb4(*p))
band = [p for p in cells if cells[p] in NORTH | SOUTH and near_border(p) <= 1 and coast(p)]
west = min(band, key=lambda p: p[0] - p[1]); east = max(band, key=lambda p: p[0] - p[1])
dist0 = {west: 0}; back = {}; pq = [(0, west)]
while pq:
    dd, p = heapq.heappop(pq)
    if p == east: break
    if dd > dist0[p]: continue
    for q in nb4(*p):
        k = cost(q)
        if k is None: continue
        if dd + k < dist0.get(q, 1e9): dist0[q] = dd + k; back[q] = p; heapq.heappush(pq, (dd + k, q))
keelung = [east]
while keelung[-1] != west: keelung.append(back[keelung[-1]])
keelung = set(keelung)
# 2026-12-01 起河道固定（keelung.json＝使用者看過、確認的位置），路線再改也不會跟著跑掉
keelung = {tuple(p) for p in json.load(open('keelung.json'))}
# 基隆河改從北投西邊的角（關渡）流進淡水河：河南邊原本算北投的格子改成士林（社子）
for (c, r), v in list(cells.items()):
    if v == '北投區' and r >= 11: cells[(c, r)] = '士林區'
# 使用者指定（2026-11-30）：大直橋（成功橋）以東的河道往上移，改成畫面上比較水平的走向
# （每往右一格就往上一格，畫面上看起來是水平的），一路流到內湖東邊的海岸
keelung = {p for p in keelung if not (p[0] >= 22 and p[1] == 8)}
c, r = 22, 8
while (c, r) in cells:
    keelung.add((c, r))
    if (c + 1, r) not in cells: break
    keelung.add((c + 1, r))
    c, r = c + 1, r - 1
# 基隆河南岸原本算內湖的格子：改成南港（東邊）和松山（西邊），內湖只在河的北邊（2026-12-01 使用者決定）
for (c, r), v in list(cells.items()):
    if v == '內湖區' and c + r >= 32:
        cells[(c, r)] = '南港區' if c >= 28 else '松山區'
bridges = sorted(keelung & road, key=lambda p: idx[p])
keelung -= road          # 路經過的地方是橋（一般路格），其他是河水
# 淡水河：萬華、大同、士林、北投西邊（畫面左邊）外面的兩排水
WEST = {'萬華區', '大同區', '士林區', '北投區'}
tamsui = set()
for (c, r), v in cells.items():
    if v in WEST:
        for k in (1, 2):
            for q in [(c - k, r), (c, r + k), (c - 1, r + 1)]:   # 畫面左邊（col 變小或 row 變大）
                if q not in cells: tamsui.add(q)
tamsui -= road

# ---------- 每格的區 ----------
dist = [cells[p] for p in pos]
loop = ['outer'] * NO + ['short1'] * len(short1) + ['short2'] * len(short2) + ['short3'] * len(short3)

# ---------- 下一格（順向）／上一格（逆向）----------
nxt = [[] for _ in range(N)]; prv = [[] for _ in range(N)]
def link(a, b): nxt[a].append(b); prv[b].append(a)
for i in range(NO): link(i, (i + 1) % NO)
def chain(ids, s, e):
    seq = [s] + ids + [e]
    for a, b in zip(seq, seq[1:]): link(a, b)
chain([idx[p] for p in short1], jx['A'], jx['B'])
chain([idx[p] for p in short2], jx['C'], jx['D'])
chain([idx[p] for p in short3], jx['F'], jx['E'])
# 第一個是預設方向（外圈繼續外圈）

# ---------- 格子種類 ----------
typ = [None] * N
typ[0] = 'road'                       # 原起點：一般格
for p in bridges: typ[idx[p]] = 'road'  # 橋：一般格
JUNC = set(jx.values())
for d, j in zip(['chance', 'fate', 'chance', 'fate', 'fate', 'chance'], ['A', 'B', 'C', 'D', 'E', 'F']): typ[jx[j]] = d

def far_pick(cands, k, fixed=()):
    """在 cands 裡挑 k 個，彼此（和 fixed）在路線上盡量離遠一點"""
    order = {i: n for n, i in enumerate(cands)}
    best = None
    import itertools
    for comb in itertools.combinations(cands, k):
        sel = sorted(list(comb) + list(fixed), key=lambda i: order.get(i, -1))
        gaps = [abs(order.get(b, 0) - order.get(a, 0)) for a, b in zip(sel, sel[1:])] or [99]
        sc = (min(gaps), -abs(order[comb[0]] - 1))
        if best is None or sc > best[0]: best = (sc, comb)
    return list(best[1])

# 每區 3 塊空地＋1 位里長，平均分散在那一區的路上
for d in sorted(set(dist)):
    if d == '松山區': continue
    ids = [i for i in range(N) if dist[i] == d and typ[i] is None and loop[i] in (('outer', 'short3') if d == '中山區' else ('outer',))]
    # 中山：外圈的放在前面、新路（short3）的放在後面 → 里長在外圈，2 塊空地在中山中下半段的新路上
    n = len(ids)
    # 均勻取 4 格：第 1、3 格當里長以外……直接照位置等分
    picks = [ids[round((k + 0.5) * n / 4 - 0.5)] for k in range(4)]
    for k, i in enumerate(picks): typ[i] = 'chief' if k == 1 else 'property'
# 松山：外圈 1 塊空地，捷徑上 2 塊空地＋里長（中間至少隔 1 格）
so = [i for i in range(NO) if dist[i] == '松山區']
typ[so[0]] = 'property'
ss = [i for i in range(NO, N) if dist[i] == '松山區' and typ[i] is None]
n = len(ss); picks = [ss[round((k + 0.5) * n / 3 - 0.5)] for k in range(3)]
for k, i in enumerate(picks): typ[i] = 'chief' if k == 1 else 'property'

# 其他格：捷運站 4、塞車 2、拖吊 2、招募站 12，剩下機會／命運輪流
rest = [i for i in range(N) if typ[i] is None]
def nearest_free(target, avoid=()):
    cand = [i for i in rest if typ[i] is None and i not in JUNC and i < NO and
            all(abs(i - a) > 2 and abs(i - a) < NO - 2 for a in JUNC) and i not in avoid]
    return min(cand, key=lambda i: min(abs(i - target), NO - abs(i - target)))
specials = []
for t, at in [('mrt', 14), ('mrt', 41), ('mrt', 68), ('mrt', 95),   # 大同、北投、南港、大安一帶
              ('jam', 30), ('jam', 88), ('tow', 56), ('tow', 104)]:
    i = nearest_free(round(at * NO / 108)); typ[i] = t; specials.append(i)
rest = [i for i in range(N) if typ[i] is None]
for k, i in enumerate(rest[::max(1, len(rest) // 12)][:12]): typ[i] = 'talent'
rest = [i for i in range(N) if typ[i] is None]
for k, i in enumerate(rest): typ[i] = 'chance' if k % 2 == 0 else 'fate'
# 英文挑戰（首頁勾選時）：取代 1 格機會、2 格命運，分散在三個方向
quiz = []
for at, want in [(30, 'chance'), (62, 'fate'), (96, 'fate')]:
    c = [i for i in range(NO) if typ[i] == want and i not in JUNC]
    quiz.append(min(c, key=lambda i: abs(i - at)))

# 出生位置：原起點附近錯開（避開路口）
spawn = [0, 1, NO - 1, 2]

NAMES = {'road': '一般路', 'property': '空地', 'chief': '里長', 'chance': '機會', 'fate': '命運', 'talent': '戰將招募站',
         'mrt': '捷運站', 'jam': '塞車', 'tow': '拖吊場'}
# ---------- 2026-12-04：每區 5 個地標格＋1 位里長（規則對話串的決定）----------
# 1) 路穿過區界造成「同區只有 1 格」的地方，改成跟前後格同一區（那一格陸地的顏色也一起改）
def fix_single(i):
    a, b = dist[prv[i][0]], dist[nxt[i][0]]
    if a == b: new = a
    else:  # 前後不同區：看周圍陸地哪一區多
        cnt = collections.Counter(cells.get(q) for q in nb4(*pos[i]) if cells.get(q) in (a, b))
        new = cnt.most_common(1)[0][0] if cnt else a
    dist[i] = new; cells[pos[i]] = new
for i in [20, 90, 101, 117, 100]:
    if dist[prv[i][0]] != dist[i] and dist[nxt[i][0]] != dist[i]: fix_single(i)
# 2) 地標格照 landmark_layout.json：每區 lots 的 5 格是空地（landmark＝地標 key，null＝未定）；
#    里長照 chief；原本是空地／里長但不在名單裡的格子改成機會、命運（輪流）
LAYOUT = json.load(open('landmark_layout.json'))['districts']
landmark = {}
chiefs = set()
for d, v in LAYOUT.items():
    for l in v['lots']: landmark[l['tile']] = l['key']
    chiefs |= set(v['chief'])
flip = 0
for i in range(N):
    if i in landmark: typ[i] = 'property'
    elif i in chiefs: typ[i] = 'chief'
    elif typ[i] in ('property', 'chief'):
        typ[i] = 'chance' if flip % 2 == 0 else 'fate'; flip += 1
quiz = []  # 英文挑戰重選：1 格機會、2 格命運，分散在外圈三個方向（避開路口）
for at, want in [(30, 'chance'), (62, 'fate'), (96, 'fate')]:
    c = [i for i in range(NO) if typ[i] == want and i not in JUNC and i not in quiz]
    quiz.append(min(c, key=lambda i: abs(i - round(at * NO / 108))))

tiles = []
for i, p in enumerate(pos):
    t = {'id': i, 'col': p[0], 'row': p[1], 'type': typ[i], 'district': dist[i], 'loop': loop[i],
         'next': nxt[i], 'prev': prv[i]}
    if p in bridges: t['bridge'] = '基隆河'
    for k, v in jx.items():
        if v == i: t['junction'] = k
    if i in quiz: t['quizSlot'] = True
    if i in landmark: t['landmark'] = landmark[i]
    tiles.append(t)
land = sorted([c, r, v] for (c, r), v in cells.items() if (c, r) not in keelung)

# ---------- 台北市外面：新北的陸地、淡水河（新店溪）、基隆河往外流的部分（2026-12-01 使用者要求）----------
# 不是海了：台北市四周都是新北的陸地（同樣的綠色），只用市界線分開。河是陸地中間的水道。
TP = {(c, r) for c, r, v in land}
M = 8                                                   # 台北市外面要鋪幾格新北
cmin = min(c for c, r in TP) - M; cmax = max(c for c, r in TP) + M
rmin = min(r for c, r in TP) - M; rmax = max(r for c, r in TP) + M
world = {(c, r) for c in range(cmin, cmax + 1) for r in range(rmin, rmax + 1)}
sx = lambda p: p[0] - p[1]; sy = lambda p: p[0] + p[1]   # 畫面上的左右、上下
# 每一個畫面高度，台北市最左邊在哪裡
left = {}
for p in TP: left[sy(p)] = min(left.get(sy(p), 99), sx(p))
# 離台北市 1～2 格、又在台北市左邊的格子 → 淡水河（新店溪）的河道
dd = {p: 0 for p in TP}; fr = list(TP)
for d in (1, 2):
    nxt_ = []
    for p in fr:
        for q in nb4(*p):
            if q not in dd: dd[q] = d; nxt_.append(q)
    fr = nxt_
KUANDU = (10, 10)                                       # 關渡：基隆河流進淡水河的地方
tam = {q for q, d in dd.items() if d in (1, 2) and q not in keelung and sy(KUANDU) - 1 <= sy(q) <= max(left)
       and sx(q) < min([left.get(sy(q) + k, 99) for k in (-1, 0, 1)])}
# 從關渡往左上流出去（淡水河出海口方向），2 格寬
c, r = KUANDU
while (c, r) in world:
    tam |= {(c, r), (c, r + 1)}; c -= 1
# 從最下面（文山西南邊）往畫面下方流進新北（新店溪上游），2 格寬
low = max(tam, key=lambda p: (sy(p), -sx(p)))
c, r = low
while (c, r) in world:
    tam |= {(c, r), (c - 1, r)}; c, r = (c + 1, r) if (c + r) % 2 == 0 else (c, r + 1)
tam -= TP
# 基隆河東邊往右流出台北市（汐止方向）：每往右一格就往上一格（畫面上是水平的）
kext = set()
c, r = max(keelung, key=lambda p: sx(p))
while (c, r) in world:
    if (c, r) not in TP: kext.add((c, r))
    c += 1
    if (c, r) in world and (c, r) not in TP: kext.add((c, r))
    r -= 1
tamsui = tam
outside = sorted(map(list, world - TP - tam - kext - keelung))
out = {
    'about': '新台北岔路地圖。col/row 是斜角地圖的格子座標（畫面 x=(col-row)*64, y=(col+row)*32）。'
             'next＝順向的下一格、prev＝逆向的下一格；路口有兩個，第一個是預設（外圈繼續外圈）。'
             f'loop：outer 外圈 {NO} 格（id 0～{NO-1} 照順序）、short1 路口A→B 捷徑、short2 路口C→D 捷徑、short3 路口F→E 捷徑（中正→中山）。'
             'type 的 road 是一般路格（原起點、橋）。quizSlot＝勾選英文挑戰時換成英文挑戰的格子。'
             'land＝台北市的陸地格子（含區），outside＝外面新北的陸地，rivers＝河水格子（不能走）。',
    'junctions': jx, 'spawn': spawn, 'tiles': tiles,
    'rivers': {'基隆河': sorted(map(list, keelung | kext)), '淡水河': sorted(map(list, tamsui))},
    'land': land,
    'outside': outside,  # 台北市外面的新北陸地（沒有區、不能走，只是畫面）
}
json.dump(out, open('new_map.json', 'w'), ensure_ascii=False, separators=(',', ':'))
cnt = collections.Counter(typ)
print('總格數', N, dict(cnt))
print('路口', jx, '橋', [idx[p] for p in bridges])
per = collections.defaultdict(collections.Counter)
for i in range(N): per[dist[i]][typ[i]] += 1
for d, c in per.items(): print(d, dict(c))
print('英文挑戰', quiz, '特殊', [(i, typ[i], dist[i]) for i in specials])
