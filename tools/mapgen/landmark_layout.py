#!/usr/bin/env python3
"""新台北地圖：照真實位置，把每區 5 個地標排到最近的格子（提案）。
1. 用 12 區的「真實中心經緯度」和「地圖上各區格子的中心」算出換算公式（最小平方法的仿射轉換）。
2. 每個地標的經緯度換算成地圖格子座標。
3. 每區從可以改成地標格的格子（不是里長、捷運、塞車、拖吊、橋、路口）裡，挑 5 格，讓「地標到格子的距離總和」最小。
輸出 tools/mapgen/landmark_layout.json。用法：python3 tools/mapgen/landmark_layout.py
"""
import itertools, json, math, os, re
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
src = open(os.path.join(ROOT, 'src/newmap.js'), encoding='utf-8').read()
M = json.loads(re.search(r'const NEW_MAP = (\{.*\});', src, re.S).group(1))

# 各區大約的中心（經度, 緯度）
CENTER = {
    '中正區': (121.519, 25.032), '萬華區': (121.497, 25.028), '大同區': (121.513, 25.063), '中山區': (121.533, 25.069),
    '士林區': (121.548, 25.125), '北投區': (121.510, 25.148), '內湖區': (121.590, 25.083), '松山區': (121.558, 25.055),
    '南港區': (121.607, 25.038), '信義區': (121.570, 25.031), '文山區': (121.570, 24.989), '大安區': (121.543, 25.026),
}
# 每區地標：前 3 個是遊戲現有的（key 對應 data.js 的 LANDMARKS）。後 2 個是之前的提案，使用者決定先「未定」，程式不會用到
LANDMARKS = {
    '中正區': [('station', '台北車站', 121.5170, 25.0478), ('presidential', '總統府', 121.5119, 25.0400), ('cks', '中正紀念堂', 121.5218, 25.0350),
             ('botanical', '植物園', 121.5094, 25.0320, True), ('huashan', '華山文創園區', 121.5294, 25.0441, True)],
    '萬華區': [('longshan', '龍山寺', 121.4999, 25.0372), ('redhouse', '西門紅樓', 121.5068, 25.0422), ('bopiliao', '剝皮寮', 121.5013, 25.0365),
             ('huaxi', '華西街夜市', 121.4980, 25.0375, True), ('youthpark', '青年公園', 121.5050, 25.0220, True)],
    '大同區': [('dihua', '迪化街', 121.5100, 25.0560), ('xiahai', '霞海城隍廟', 121.5100, 25.0558), ('dadaocheng', '大稻埕碼頭', 121.5080, 25.0563),
             ('ningxia', '寧夏夜市', 121.5155, 25.0560, True), ('confucius', '台北孔廟', 121.5163, 25.0729, True)],
    '中山區': [('grandhotel', '圓山大飯店', 121.5263, 25.0786), ('xingtian', '行天宮', 121.5338, 25.0630), ('artmuseum', '台北市立美術館', 121.5246, 25.0724),
             ('expopark', '花博公園', 121.5223, 25.0700, True), ('zhongshanst', '中山商圈', 121.5205, 25.0525, True)],
    '士林區': [('palace', '故宮博物院', 121.5485, 25.1024), ('nightmarket', '士林夜市', 121.5241, 25.0880), ('shilinresidence', '士林官邸', 121.5308, 25.0941),
             ('astronomy', '天文館', 121.5188, 25.0955, True), ('qingtiangang', '擎天崗', 121.5740, 25.1670, True)],
    '北投區': [('beitou', '北投溫泉博物館', 121.5075, 25.1365), ('beitoulibrary', '北投圖書館', 121.5068, 25.1360), ('guandu', '關渡宮', 121.4637, 25.1170),
             ('thermal', '地熱谷', 121.5115, 25.1380, True), ('zhuzihu', '竹子湖', 121.5350, 25.1760, True)],
    '內湖區': [('ferriswheel', '美麗華摩天輪', 121.5575, 25.0838), ('sciencepark', '內湖科學園區', 121.5770, 25.0800), ('bishan', '碧山巖', 121.5920, 25.0998),
             ('dahu', '大湖公園', 121.6020, 25.0840, True), ('baishihu', '白石湖吊橋', 121.5990, 25.1060, True)],
    '松山區': [('arena', '台北小巨蛋', 121.5498, 25.0517), ('raohe', '饒河夜市', 121.5770, 25.0504), ('airport', '松山機場', 121.5520, 25.0690),
             ('minsheng', '民生社區', 121.5630, 25.0590, True), ('ciyou', '松山慈祐宮', 121.5778, 25.0510, True)],
    '南港區': [('nangangexpo', '南港展覽館', 121.6170, 25.0560), ('sinica', '中央研究院', 121.6141, 25.0436), ('nangangstation', '南港車站', 121.6070, 25.0530),
             ('nanganpark', '南港公園', 121.5900, 25.0430, True), ('teafactory', '南港茶葉製造示範場', 121.6290, 25.0230, True)],
    '信義區': [('taipei101', '台北101', 121.5645, 25.0340), ('sunyatsen', '國父紀念館', 121.5600, 25.0400), ('cityhall', '台北市政府', 121.5645, 25.0375),
             ('elephant', '象山步道', 121.5760, 25.0270, True), ('songshancp', '松山文創園區', 121.5606, 25.0440, True)],
    '文山區': [('zoo', '台北市立動物園', 121.5810, 24.9984), ('maokong', '貓空纜車', 121.5880, 24.9690), ('nccu', '政治大學', 121.5770, 24.9870),
             ('jingmei', '景美夜市', 121.5410, 24.9920, True), ('zhinan', '指南宮', 121.5880, 24.9800, True)],
    '大安區': [('daanpark', '大安森林公園', 121.5355, 25.0300), ('ntu', '台灣大學', 121.5400, 25.0174), ('shida', '師大夜市', 121.5290, 25.0240),
             ('yongkang', '永康街', 121.5297, 25.0330, True), ('eastdistrict', '東區商圈', 121.5440, 25.0415, True)],
}

# 1. 地圖上各區的中心
grid = {}
for c, r, d in M['land']:
    grid.setdefault(d, []).append((c, r))
gc = {d: (np.mean([p[0] for p in v]), np.mean([p[1] for p in v])) for d, v in grid.items()}
k = math.cos(math.radians(25.05))
A = np.array([[CENTER[d][0] * k, CENTER[d][1], 1] for d in CENTER])
B = np.array([gc[d] for d in CENTER])
T, *_ = np.linalg.lstsq(A, B, rcond=None)  # (經度, 緯度, 1) → (col, row)
to_grid = lambda lon, lat: tuple(np.array([lon * k, lat, 1]) @ T)
err = [math.dist(to_grid(*CENTER[d]), gc[d]) for d in CENTER]
print('各區中心換算誤差（格）：', ', '.join(f'{d[:2]}{e:.1f}' for d, e in zip(CENTER, err)))

# 2、3. 每區挑 5 格
BAD = {'chief', 'mrt', 'jam', 'tow', 'road'}
UNDECIDED = 2  # 每區另外 2 格地標還沒決定
MIN_SEG = 3    # 同一區的路段至少要連續 3 格，地標格才放在那裡（零星的 1～2 格不放）

# 同一區的路格連成幾段：每一格所在的那一段有多長
def _segments():
    adj = lambda i: M['tiles'][i]['next'] + M['tiles'][i]['prev']
    length = {}
    for i, t in enumerate(M['tiles']):
        if i in length:
            continue
        seg, q = {i}, [i]
        while q:
            x = q.pop()
            for j in adj(x):
                if j not in seg and M['tiles'][j]['district'] == t['district']:
                    seg.add(j); q.append(j)
        for x in seg:
            length[x] = len(seg)
    return length
SEG_LEN = _segments()
seg_len = lambda i: SEG_LEN[i]
result = {'about': '每區 5 個地標格的提案：tile＝格子編號，key／name＝地標，new＝新提案的地標，grid＝地標真實位置換算的格子座標', 'districts': {}}
for d, lms in LANDMARKS.items():
    cands = [i for i, t in enumerate(M['tiles']) if t['district'] == d and t['type'] not in BAD and not t.get('junction') and seg_len(i) >= MIN_SEG]
    lms = [l for l in lms if len(l) == 4]  # 只排現有的 3 個；另外 2 格「未定」
    pts = [to_grid(l[2], l[3]) for l in lms]
    best = None
    for combo in itertools.permutations(cands, len(lms)):
        cost = sum(math.dist(pts[j], (M['tiles'][i]['col'], M['tiles'][i]['row'])) for j, i in enumerate(combo))
        if best is None or cost < best[0]:
            best = (cost, combo)
    picks = []
    for j, i in enumerate(best[1]):
        l = lms[j]
        picks.append({'tile': i, 'key': l[0], 'name': l[1], 'new': len(l) > 4, 'was': M['tiles'][i]['type'], 'grid': [round(pts[j][0], 1), round(pts[j][1], 1)]})
    # 另外 2 格未定：從剩下的格子挑「離其他地標格最遠」的，讓地標格分散
    pos = lambda i: (M['tiles'][i]['col'], M['tiles'][i]['row'])
    chosen = [p['tile'] for p in picks]
    for n in range(UNDECIDED):
        rest = [i for i in cands if i not in chosen]
        i = max(rest, key=lambda i: min(math.dist(pos(i), pos(j)) for j in chosen))
        chosen.append(i)
        picks.append({'tile': i, 'key': None, 'name': '未定', 'new': True, 'was': M['tiles'][i]['type'], 'grid': None})
    result['districts'][d] = {'chief': [i for i, t in enumerate(M['tiles']) if t['district'] == d and t['type'] == 'chief'], 'lots': sorted(picks, key=lambda x: x['tile'])}
    print(d, '候選', len(cands), '格 →', '、'.join(f"{p['tile']}{p['name']}" for p in picks))
json.dump(result, open(os.path.join(ROOT, 'tools/mapgen/landmark_layout.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
