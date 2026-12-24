"""24 種街區素材。用法：python3 tiles.py 輸出資料夾 [名稱 ...]"""
import sys, os
import numpy as np
from vox import Vox, T, rgb

INK = int(os.environ.get('INK', '1'))  # 0＝柔和，1＝漫畫細黑線
ASPH, ASPH2, LINE = '#6f6c70', '#66636a', '#d9d3c0'
WALK, WALK2, CURB = '#c9bda6', '#bcae97', '#dcd3bf'
GRASS = ['#8fae5c', '#86a555', '#9ab868']
LEAF = [['#a5c95a', '#79a845', '#547f3c'], ['#8fbf62', '#62994a', '#41723f'], ['#b9cc5e', '#8fa845', '#66803a']]
PINK = ['#f8c4cf', '#ea9db2', '#c97493']
GLASS, GLASS2 = '#7fb0bd', '#5d8a9b'
WALLS = ['#e6d3b0', '#d9b48c', '#cf8f72', '#ddd6c6', '#c9cdb8', '#e3bf9f', '#b9c6c9', '#d7a58a', '#efe2c6']
TIN = ['#5f9a92', '#c4694c', '#6d8fae', '#a3a79f', '#83a06a']
AWN = ['#d9563f', '#e59a3c', '#4f9a8b', '#4f7fb0', '#d9b23f', '#b95c7a']


def dk(c, k):
    c = rgb(c) if isinstance(c, str) else c
    return tuple(int(max(0, min(255, v * k))) for v in c)


def ground(v, inner='walk', road=6):
    S = v.S
    v.box(0, 0, 0, S, S, 1, ASPH)
    v.speck(0, 0, S, S, 0, [ASPH2, '#77747a'], .10)
    a = S - 2 * road
    if inner == 'grass':
        v.box(road, road, 0, a, a, 2, CURB)
        v.box(road + 2, road + 2, 0, a - 4, a - 4, 2, GRASS[0]); v.speck(road + 2, road + 2, a - 4, a - 4, 1, GRASS + ['#b4c873'], .3)
    else:
        v.box(road, road, 0, a, a, 2, WALK)
        for i in range(road, S - road, 6):
            v.box(i, road, 1, 1, a, 1, WALK2); v.box(road, i, 1, a, 1, 1, WALK2)
        for q in (road, S - road - 1):
            v.box(q, road, 1, 1, a, 1, CURB); v.box(road, q, 1, a, 1, 1, CURB)


def crosswalk(v):
    for i in range(10, 26, 4):
        v.box(v.S - 6, i, 0, 6, 2, 1, LINE); v.box(i, v.S - 6, 0, 2, 6, 1, LINE)


def tree(v, x, y, s=1.0, cols=None, h=6):
    cols = cols or LEAF[v.r.integers(3)]
    v.box(x, y, 1, 2, 2, h + 3, '#7d5a3e')
    r = 6 * s
    v.blob(x + 1, y + 1, h + 1 + r * .8, r, r * .9, cols)


def bush(v, x, y, s=1.0):
    v.blob(x, y, 3, 3 * s, 2.5, LEAF[1])


def scooter(v, x, y, c=None):
    c = c or ['#c8473b', '#3f76a8', '#e8e4da', '#4b4b52', '#e0a93a'][v.r.integers(5)]
    v.box(x, y, 2, 2, 5, 1, '#38363c'); v.box(x, y + 1, 3, 2, 3, 1, c); v.box(x, y + 4, 3, 2, 1, 3, c)


def car(v, x, y, c, along='y', z=1):
    w, d = (5, 10) if along == 'y' else (10, 5)
    v.box(x, y, z, w, d, 1, '#2f2d33'); v.box(x, y, z + 1, w, d, 2, c)
    if along == 'y':
        v.box(x, y + 2, z + 3, w, 6, 2, GLASS2); v.box(x, y + 3, z + 5, w, 4, 1, c)
    else:
        v.box(x + 2, y, z + 3, 6, d, 2, GLASS2); v.box(x + 3, y, z + 5, 4, d, 1, c)


def bus(v, x, y, c, along='y', z=1):
    w, d = (7, 20) if along == 'y' else (20, 7)
    v.box(x, y, z, w, d, 1, '#2f2d33'); v.box(x, y, z + 1, w, d, 8, c); v.box(x, y, z + 2, w, d, 1, '#f1e9d8')
    v.box(x, y, z + 5, w, d, 3, GLASS2)
    n = d if along == 'y' else w
    for i in range(0, n, 5):
        v.box(*((x, y + i) if along == 'y' else (x + i, y)), z + 5, *((w, 1) if along == 'y' else (1, d)), 3, c)


def person(v, x, y, z=2):
    v.box(x, y, z, 1, 1, 2, '#3f4660'); v.box(x, y, z + 2, 2, 1, 2, ['#d9563f', '#4f7fb0', '#efe2c6', '#e0a93a'][v.r.integers(4)]); v.box(x, y, z + 4, 1, 1, 1, '#e9bd94')


def tank(v, x, y, z):
    v.box(x, y, z, 5, 5, 1, '#6d6a68'); v.disc(x + 2.5, y + 2.5, 2.8, z + 1, 6, '#c5ccd0'); v.disc(x + 2.5, y + 2.5, 2.8, z + 3, 1, '#a4adb3'); v.disc(x + 2.5, y + 2.5, 1.5, z + 7, 1, '#dfe4e6')


def windows(v, x, y, z, w, d, fl, fh, kind):
    """在 +x、+y 兩面牆開窗；z 是第一層窗所在樓層的底"""
    for f in range(fl):
        zz = z + f * fh
        for side in (0, 1):
            L = d if side == 0 else w
            step = 7 if kind != 'strip' else 5
            n = max(1, (L - 2) // step); off = (L - (n * step - 2)) // 2
            for i in range(n):
                p = off + i * step
                g = GLASS if v.r.random() < .7 else (GLASS2 if v.r.random() < .75 else '#f3d58a')
                a = (x + w - 1, y + p, zz + 3, 1, 5, 4) if side == 0 else (x + p, y + d - 1, zz + 3, 5, 1, 4)
                v.box(*a, g, True)
                fr = (x + w - 1, y + p + 2, zz + 3, 1, 1, 4) if side == 0 else (x + p + 2, y + d - 1, zz + 3, 1, 1, 4)
                v.box(*fr, '#f0ebe0')
                if kind == 'old' and v.r.random() < .33:   # 鐵窗、花台
                    b = (x + w, y + p, zz + 2, 2, 5, 2) if side == 0 else (x + p, y + d, zz + 2, 5, 2, 2)
                    v.box(*b, ['#8d9698', '#6f9a55', '#6f9a55', '#a8745a'][v.r.integers(4)])
                elif kind == 'old' and v.r.random() < .25:  # 冷氣
                    b = (x + w, y + p + 1, zz + 1, 2, 3, 2) if side == 0 else (x + p + 1, y + d, zz + 1, 3, 2, 2)
                    v.box(*b, '#e4e2da')
                elif kind == 'balc':
                    b = (x + w, y + p - 1, zz + 1, 2, 7, 2) if side == 0 else (x + p - 1, y + d, zz + 1, 7, 2, 2)
                    v.box(*b, '#f2ead9')


def awning(v, x, y, w, d, z, c, side):
    n = d if side == 0 else w
    for i in range(n):
        cc = c if (i // 2) % 2 == 0 else '#f4ead6'
        for k in range(4):
            if side == 0: v.box(x + w + k, y + i, z - k // 2, 1, 1, 1, cc)
            else: v.box(x + i, y + d + k, z - k // 2, 1, 1, 1, cc)


def house(v, x, y, w, d, fl, wall=None, roof=None, shop=False, kind='old', fh=9):
    wall = wall or WALLS[v.r.integers(len(WALLS))]
    z, h = 2, fl * fh
    v.box(x, y, z, w, d, h, wall)
    for f in range(1, fl):   # 樓層線
        v.box(x, y, z + f * fh, w, d, 1, dk(wall, .88))
    if shop:
        for side in (0, 1):
            L = d if side == 0 else w
            v.box(*((x + w - 1, y + 2, z, 1, L - 4, 6) if side == 0 else (x + 2, y + d - 1, z, L - 4, 1, 6)), ['#f0c878', '#7d6a5c', '#8fb0b0'][v.r.integers(3)], True)
            awning(v, x, y, w, d, z + 7, AWN[v.r.integers(len(AWN))], side)
            # 招牌（沒有字）
            if v.r.random() < .7:
                c = AWN[v.r.integers(len(AWN))]
                v.box(*((x + w, y + L - 3, z + 10, 3, 2, 9) if side == 0 else (x + L - 3, y + d, z + 10, 2, 3, 9)), c)
                v.box(*((x + w + 1, y + L - 3, z + 12, 1, 2, 5) if side == 0 else (x + L - 3, y + d + 1, z + 12, 2, 1, 5)), '#fbf1d8')
        windows(v, x, y, z + fh, w, d, fl - 1, fh, kind)
    else:
        v.box(x + w - 1, y + 3, z, 1, 4, 6, '#8a5b43'); v.box(x + w // 2, y + d - 1, z, 4, 1, 6, '#6d7f86')
        windows(v, x, y, z + fh, w, d, fl - 1, fh, kind)
        windows(v, x, y + 0, z, w, d, 0, fh, kind)
    t = z + h
    roof = roof or ['flat', 'flat', 'tin', 'garden', 'tile'][v.r.integers(5)]
    if roof == 'tile':
        c = ['#c4694c', '#b5583f', '#7f8f96'][v.r.integers(3)]
        for k in range(min(w, d) // 2 + 1):
            if k > 7: break
            v.box(x - 1, y - 1 + k * d / 16, t + k, w + 2, d + 2 - k * d / 8, 1, c if k % 2 else dk(c, .88))
        return t + 7
    v.box(x, y, t, w, d, 2, dk(wall, 1.05)); v.clear(x + 1, y + 1, t + 1, w - 2, d - 2, 1)
    v.box(x + 1, y + 1, t, w - 2, d - 2, 1, '#b9ae9e')
    if roof == 'tin':
        c = TIN[v.r.integers(len(TIN))]; a = int(w * .62)
        v.box(x + 1, y + 1, t + 1, a, d - 2, 6, '#d8d2c4'); v.box(x + 1 + a - 1, y + 4, t + 3, 1, d - 8, 2, GLASS2)
        for i in range(a + 2):
            v.box(x + i, y, t + 7, 1, d, 1, c if i % 3 else dk(c, .82))
        if w - a > 8: tank(v, x + a + 3, y + 3, t + 1)
    elif roof == 'garden':
        v.box(x + 2, y + 2, t + 1, w - 4, d - 4, 1, '#a88b69')
        for _ in range(7): bv = (x + v.r.integers(4, max(5, w - 3)), y + v.r.integers(4, max(5, d - 3))); v.blob(*bv, t + 3, 2.4, 2.2, LEAF[v.r.integers(3)])
        tank(v, x + 2, y + 2, t + 1)
    else:
        tank(v, x + 2, y + 2, t + 1); v.box(x + w - 9, y + 2, t + 1, 7, 7, 6, dk(wall, .95)); v.box(x + w - 10, y + 1, t + 7, 9, 9, 1, '#9a8f82')
        if v.r.random() < .5: tank(v, x + 9, y + d - 8, t + 1)
    return t


def street_bits(v, trees=2, scoot=4):
    S = v.S
    for i in range(trees):
        p = 14 + i * (S - 28) / max(1, trees - 1) if trees > 1 else S / 2
        tree(v, S - 11, p, .8)
    for i in range(scoot):
        scooter(v, 14 + i * 4, S - 12)


# ---- 住宅、商店 ----
def blockA(v, hs=(4, 3, 3, 5, 3, 4), shop=True):
    ground(v); crosswalk(v)
    k = 0
    for (x, y, w, d) in [(9, 9, 24, 22), (36, 9, 20, 24), (60, 10, 22, 22), (9, 38, 22, 24), (36, 40, 24, 20), (64, 38, 18, 24), (9, 66, 26, 18), (40, 66, 20, 18)]:
        house(v, x, y, w, d, hs[k % len(hs)], shop=shop and (y > 60 or x > 58)); k += 1
    tree(v, 72, 74, 1.1); tree(v, 64, 68, .8); scooter(v, 80, 68); scooter(v, 76, 84); person(v, 38, 87); person(v, 86, 50)


def shops(v, hs=(3, 4, 3, 4)):
    ground(v); crosswalk(v)
    for i, x in enumerate((9, 28, 47, 66)):
        house(v, x, 58, 18, 22, hs[i], shop=True)
    for i, y in enumerate((9, 32)):
        house(v, 60, y, 20, 20, [4, 3][i], shop=True)
    house(v, 9, 9, 24, 40, 5); house(v, 37, 12, 18, 30, 3)
    for i in range(5): scooter(v, 14 + i * 12, 87)
    for i in range(4): person(v, 20 + i * 17, 86)


def tower(v):
    ground(v)
    v.box(8, 8, 1, 80, 80, 1, '#a9bf76'); v.speck(8, 8, 80, 80, 1, GRASS, .4)
    for (x, y, w, d, f, c) in [(10, 10, 30, 26, 7, '#efe2cc'), (54, 10, 28, 28, 6, '#dcb79a')]:
        house(v, x, y, w, d, f, wall=c, roof='garden', kind='balc')
    house(v, 10, 56, 26, 24, 5, wall='#d9d6cb', roof='flat', kind='balc')
    v.box(42, 40, 1, 40, 42, 1, '#d8c5a2'); v.disc(62, 62, 12, 1, 2, '#e6dcc6'); v.disc(62, 62, 10, 2, 1, '#6fb7c4'); v.clear(0, 0, 90, 1, 1, 1)
    for p in ((44, 78), (80, 46), (80, 78), (46, 46)): tree(v, *p, .9)
    for p in ((62, 80), (80, 62)): bush(v, *p, 1.2)


def office(v):
    ground(v); crosswalk(v)
    for (x, y, w, d, h, c, g) in [(10, 10, 32, 30, 62, '#8fb6c2', '#5f8ea3'), (50, 10, 32, 28, 46, '#d9cfc0', '#6b97a8'), (10, 48, 30, 34, 50, '#b9c7c4', '#588396')]:
        v.box(x, y, 2, w, d, h, c)
        for z in range(9, h - 2, 6):
            v.box(x + w - 1, y + 2, z, 1, d - 4, 4, g, True); v.box(x + 2, y + d - 1, z, w - 4, 1, 4, g, True)
        for q in range(5, d - 2, 6): v.box(x + w - 1, y + q, 9, 1, 1, h - 9, c)
        for q in range(5, w - 2, 6): v.box(x + q, y + d - 1, 9, 1, 1, h - 9, c)
        v.box(x + w - 1, y + 4, 2, 1, d - 8, 6, '#f0d79a', True); v.box(x + 4, y + d - 1, 2, w - 8, 1, 6, '#f0d79a', True)
        v.box(x + 6, y + 6, h + 2, 12, 10, 5, '#a8a49c'); v.box(x + 20, y + 8, h + 2, 6, 6, 3, '#d9d6cd')
    v.box(48, 46, 1, 40, 42, 1, '#cfc4ae')
    for p in ((50, 80), (80, 50), (80, 80), (52, 56)): tree(v, *p, .85)
    v.box(62, 62, 2, 10, 10, 2, '#b98a60'); v.blob(67, 67, 6, 5, 3, PINK)


def market(v):
    ground(v); crosswalk(v)
    house(v, 9, 9, 26, 22, 3); house(v, 38, 9, 22, 20, 4); house(v, 64, 9, 18, 22, 3, shop=True)
    r = v.r
    for i, y in enumerate((37, 54, 71)):
        for j, x in enumerate((10, 30, 50, 70)):
            c = AWN[(i * 2 + j) % 6]
            for a, b in ((0, 0), (15, 0), (0, 10), (15, 10)): v.box(x + a, y + b, 2, 1, 1, 11, '#8a7a68')
            for q in range(5): v.box(x + 1 + q * 3, y + 8, 2, 3, 4, 4, ['#d9563f', '#8fae4a', '#e59a3c', '#c9a26d', '#f0d060'][r.integers(5)])
            for k in range(16): v.box(x + k, y - 1, 12 + min(k, 15 - k) // 3, 1, 13, 1, c if (k // 2) % 2 == 0 else '#f6ecd8')
    for _ in range(8): person(v, r.integers(12, 84), [50, 67, 84][r.integers(3)])


# ---- 公共設施 ----
def court(v, x, y, w, d, c, c2):
    v.box(x, y, 1, w, d, 1, c); v.box(x + 2, y + 2, 1, w - 4, d - 4, 1, LINE); v.box(x + 3, y + 3, 1, w - 6, d - 6, 1, c2)
    v.box(x + 2, y + d // 2, 1, w - 4, 1, 1, LINE)
    X, Y = v.xy(); R = np.hypot(X - x - w / 2, Y - y - d / 2)
    v.mask((R < 6) & (R > 4.6), 1, 1, LINE)


def courts(v):
    ground(v, 'grass')
    court(v, 10, 12, 34, 62, '#4f8f86', '#c9674c'); court(v, 50, 12, 34, 62, '#c9674c', '#4f8f86')
    for x in (26, 66):
        for y in (13, 71): v.box(x, y, 2, 1, 1, 13, '#7a7a80'); v.box(x - 3, y, 12, 7, 1, 5, '#f6f0e2'); v.box(x - 1, y + (1 if y < 40 else -2), 12, 3, 2, 1, '#e5762f')
    for i in range(5): tree(v, 12 + i * 17, 82, .8)
    for p in ((20, 30), (32, 48), (60, 40), (72, 58), (28, 24)): person(v, *p)
    for y in range(20, 70, 12): v.box(46, y, 2, 2, 8, 2, '#b98a60')


def park(v):
    ground(v, 'grass')
    X, Y = v.xy()
    v.mask((abs(X - Y) < 4) & (X > 8) & (X < 87) & (Y > 8) & (Y < 87), 1, 1, '#dcc9a0')
    v.disc(60, 34, 19, 1, 1, '#e8cf95'); v.speck(40, 14, 40, 40, 1, ['#dfc288'], .05)
    # 溜滑梯、鞦韆
    v.box(56, 22, 2, 8, 8, 10, '#e0a93a'); v.box(57, 23, 2, 6, 6, 8, '#c8473b'); v.box(55, 21, 12, 10, 10, 1, '#4f7fb0')
    for k in range(5): v.box(55 + k, 21 + k, 13 + k, 10 - 2 * k, 10 - 2 * k, 1, '#4f7fb0')
    for k in range(12): v.box(57, 30 + k, 2, 6, 1, max(1, 9 - int(k * .75)), '#e85f48' if k % 6 else '#f0d060')
    for y in (18, 34): v.box(74, y, 2, 1, 1, 12, '#4f9a8b')
    v.box(74, 18, 14, 1, 17, 1, '#4f9a8b')
    for y in (22, 28): v.box(74, y, 5, 1, 1, 9, '#8d9698'); v.box(73, y - 1, 5, 3, 4, 1, '#c8473b')
    for p in ((14, 12), (28, 12), (14, 40), (12, 62), (30, 60), (48, 80), (66, 78), (82, 62), (82, 80)): tree(v, *p, 1.0 + v.r.random() * .35)
    tree(v, 24, 78, 1.5, PINK, 7)
    for p in ((40, 50), (52, 62)): v.box(*p, 2, 7, 3, 2, '#a8744c')
    for p in ((50, 44), (68, 42), (36, 30), (70, 66)): person(v, *p)


def pond(v):
    ground(v, 'grass')
    v.disc(46, 48, 30, 1, 1, '#cbbd9d', 27); v.disc(46, 48, 28, 0, 1, '#5fa9b8', 25)
    X, Y = v.xy(); m = ((X - 46) / 28) ** 2 + ((Y - 48) / 25) ** 2 <= 1
    v.o[:, :, 1][m] = False
    for _ in range(26):
        a, b = v.r.integers(22, 70), v.r.integers(28, 68); v.box(a, b, 0, 5, 1, 1, '#8fcad2')
    for _ in range(9):
        a, b = v.r.integers(26, 66), v.r.integers(32, 64); v.box(a, b, 1, 3, 3, 1, '#7fa84f')
        if v.r.random() < .5: v.box(a + 1, b + 1, 2, 1, 1, 2, '#f3a9bd')
    # 九曲橋、涼亭
    v.box(44, 20, 1, 5, 30, 3, '#b5583f'); v.box(45, 20, 3, 3, 30, 1, '#d9b48c'); v.clear(45, 20, 4, 3, 30, 2)
    v.box(36, 42, 1, 20, 20, 3, '#cbbd9d')
    for a in (38, 52):
        for b in (44, 58): v.box(a, b, 4, 2, 2, 12, '#b5402f')
    for k in range(9): v.box(34 + k * 1.3, 40 + k * 1.3, 16 + k, 24 - 2.6 * k, 24 - 2.6 * k, 1, '#c98a3a' if k % 2 else '#b87830')
    v.box(45, 51, 25, 2, 2, 3, '#e0b04a')
    for p in ((12, 12), (28, 10), (62, 10), (80, 14), (82, 36), (10, 34), (10, 74), (24, 82), (82, 82), (70, 80), (50, 82)): tree(v, *p, .9 + v.r.random() * .4)
    for p in ((82, 60), (38, 80)): bush(v, *p, 1.3)


def forest(v):
    ground(v, 'grass')
    v.box(9, 42, 1, 78, 6, 1, '#d6c196')
    for x in range(14, 86, 13):
        for y in (13, 27, 58, 72, 84):
            if v.r.random() < .85: tree(v, x + v.r.integers(-3, 4), y + v.r.integers(-3, 3), 1.0 + v.r.random() * .5, PINK if v.r.random() < .1 else None)
    v.box(56, 38, 2, 8, 3, 4, '#a8744c'); person(v, 30, 45); person(v, 70, 45)


def flowers(v):
    ground(v, 'grass')
    cs = ['#e58aa5', '#f0c94f', '#c9a0d8', '#f4efe2', '#e5764f']
    for i, y in enumerate(range(12, 84, 12)):
        c = cs[i % 5]
        v.box(10, y, 1, 76, 8, 1, '#7a9a4c')
        for x in range(10, 86):
            for yy in range(y, y + 8):
                if v.r.random() < .55: v.box(x, yy, 2, 1, 1, 1 + v.r.integers(2), c if v.r.random() < .85 else '#86a555')
    v.clear(44, 9, 2, 8, 78, 4); v.box(44, 9, 1, 8, 78, 1, '#dcc9a0')
    for p in ((14, 10), (80, 10), (12, 84), (82, 84)): tree(v, *p, 1.0)
    for p in ((46, 30), (48, 60), (47, 74)): person(v, *p)


def farm(v):
    ground(v, 'grass')
    v.box(9, 9, 1, 78, 78, 1, '#9a7650'); v.speck(9, 9, 78, 78, 1, ['#8b6846', '#a8845c'], .3)
    for i, x in enumerate(range(34, 86, 9)):
        for y in range(12, 84, 5):
            v.blob(x + 2, y + 2, 3, 2.6, 2.4, [['#a5c95a', '#79a845', '#547f3c'], ['#c4d86a', '#a3bf4e', '#7c9a3d'], ['#8fbf8a', '#5f9a68', '#417050']][i % 3])
            if i % 3 == 1: v.box(x + 3, y + 3, 4, 1, 1, 1, '#d9563f')
    house(v, 11, 12, 18, 18, 1, wall='#c9a57a', roof='tile')
    for y in (40, 52, 64): v.box(12, y, 2, 16, 8, 4, '#b98a60'); [v.blob(15 + k * 5, y + 4, 7, 2.6, 2.2, LEAF[k % 3]) for k in range(3)]
    person(v, 31, 40); person(v, 31, 70); tree(v, 14, 82, 1)


def gas(v):
    ground(v); crosswalk(v)
    v.box(8, 8, 1, 80, 80, 1, '#a7a39c'); v.speck(8, 8, 80, 80, 1, ['#9c9891'], .15)
    house(v, 10, 12, 24, 50, 2, wall='#efe6d2', roof='flat')
    for y in (30, 60):
        v.box(44, y, 2, 30, 6, 2, '#e8c24a')
        for x in (48, 66): v.box(x, y + 1, 4, 4, 4, 8, '#f1ece0'); v.box(x + 3, y + 1, 8, 1, 4, 3, '#4f7fb0')
        for x in (45, 72): v.box(x, y + 2, 4, 2, 2, 24, '#d8d4ca')
    v.box(40, 22, 28, 40, 52, 5, '#f2ede0'); v.box(40, 22, 29, 40, 52, 2, '#d9563f'); v.box(42, 24, 33, 36, 48, 1, '#e4dccb'); v.box(56, 40, 33, 8, 12, 3, '#b9b4aa')
    car(v, 55, 42, '#3f76a8', 'x', 2); car(v, 52, 71, '#c8473b', 'x', 2); v.box(80, 80, 2, 4, 3, 22, '#e6e1d5'); v.box(78, 79, 18, 8, 5, 10, '#d9563f'); v.box(80, 83, 20, 4, 1, 5, '#f8ecd0')
    tree(v, 14, 72, 1); tree(v, 24, 80, .9)


def hospital(v):
    ground(v); crosswalk(v)
    for (x, y, w, d, f) in [(10, 10, 72, 26, 5), (10, 36, 28, 34, 4)]:
        house(v, x, y, w, d, f, wall='#f2efe6', roof='none', kind='strip'); v.box(x, y, 2 + 9 * f - 1, w, d, 1, '#6fb0a5')
    for z, c in ((0, 0),):
        v.box(82, 18, 31, 1, 10, 10, '#f8f6ef'); v.box(82, 21, 32, 1, 4, 8, '#d23f3a'); v.box(82, 19, 34, 1, 8, 4, '#d23f3a')
        v.box(20, 70, 22, 12, 1, 12, '#f8f6ef'); v.box(24, 70, 23, 4, 1, 10, '#d23f3a'); v.box(21, 70, 26, 10, 1, 4, '#d23f3a')
    v.box(46, 36, 13, 24, 12, 2, '#6fb0a5')
    for x in (47, 68): v.box(x, 46, 2, 1, 1, 11, '#d8d4ca')
    v.box(40, 48, 1, 48, 38, 1, '#a7a39c')
    for i in range(4): v.box(44 + i * 10, 74, 1, 1, 12, 1, LINE)
    car(v, 56, 74, '#e0a93a'); car(v, 66, 74, '#4f7fb0')
    v.box(50, 54, 2, 16, 7, 8, '#f7f3ea'); v.box(50, 54, 5, 16, 7, 1, '#d23f3a'); v.box(62, 54, 6, 4, 7, 3, GLASS2); v.box(54, 57, 10, 3, 2, 1, '#d23f3a', True)
    for p in ((82, 82), (82, 42), (14, 80), (28, 80)): tree(v, *p, .9)


def fire(v):
    ground(v); crosswalk(v)
    house(v, 10, 10, 56, 36, 3, wall='#d9826a', roof='flat')
    v.box(10, 45, 2, 56, 2, 13, '#efe2cc')
    for i in range(3):
        v.box(13 + i * 18, 46, 2, 15, 1, 11, '#c8382f')
        for z in range(4, 13, 3): v.box(13 + i * 18, 46, z, 15, 1, 1, '#e8685a')
    v.box(68, 12, 2, 14, 14, 50, '#e6c4a8'); v.box(66, 10, 52, 18, 18, 2, '#c8382f')
    for z in (14, 26, 38): v.box(81, 16, z, 1, 6, 6, GLASS, True); v.box(72, 25, z, 6, 1, 6, GLASS, True)
    v.box(8, 48, 1, 80, 40, 1, '#a7a39c')
    for (x, y) in ((16, 54), (44, 56)):
        v.box(x, y, 2, 9, 24, 2, '#2f2d33'); v.box(x, y, 4, 9, 24, 7, '#cf3a30'); v.box(x, y + 17, 8, 9, 6, 3, GLASS2); v.box(x, y, 6, 9, 24, 1, '#f6f0e2'); v.box(x + 3, y + 1, 11, 3, 20, 2, '#d9dcdc'); v.box(x + 2, y + 19, 11, 5, 2, 2, '#4f7fd0', True)
    person(v, 34, 70); person(v, 62, 72); tree(v, 80, 40, 1); tree(v, 80, 82, 1); v.box(74, 60, 2, 1, 1, 26, '#d8d4ca'); v.box(75, 60, 21, 8, 1, 6, '#e0a93a')


def busstation(v):
    ground(v); crosswalk(v)
    v.box(8, 8, 1, 80, 80, 1, ASPH); v.speck(8, 8, 80, 80, 1, [ASPH2], .1)
    house(v, 9, 9, 76, 18, 2, wall='#e3d8c2', roof='flat', shop=True)
    for i, x in enumerate((14, 38, 62)):
        v.box(x, 36, 2, 8, 46, 1, CURB)
        for y in (40, 58, 76): v.box(x + 3, y, 3, 2, 2, 14, '#8d9698')
        v.box(x - 1, 34, 17, 10, 50, 1, ['#4f9a8b', '#d9563f', '#4f7fb0'][i]); v.box(x + 1, 36, 18, 6, 46, 1, '#f1e9d8')
        for y in (48, 66): v.box(x + 2, y, 3, 4, 6, 2, '#b98a60'); person(v, x + 6, y - 4, 3)
        bus(v, x + 11, [44, 38, 58][i], ['#e0a93a', '#6fa0c4', '#7fae5c'][i], z=2)


def construction(v):
    ground(v)
    v.box(8, 8, 1, 80, 80, 1, '#b8966a'); v.speck(8, 8, 80, 80, 1, ['#a58458', '#c7a77c'], .3)
    for z in range(2, 44, 12):
        if z > 2: v.box(14, 14, z, 40, 40, 2, '#b9b4aa')
        for x in (14, 32, 51):
            for y in (14, 32, 51): v.box(x, y, z, 3, 3, 12, '#a29d94')
    for z in range(2, 46, 7):   # 鷹架
        v.box(56, 12, z, 1, 44, 1, '#e59a3c'); v.box(12, 56, z, 44, 1, 1, '#e59a3c')
    for q in range(12, 58, 8): v.box(56, q, 2, 1, 1, 44, '#4f9a8b'); v.box(q, 56, 2, 1, 1, 44, '#4f9a8b')
    v.box(56, 12, 16, 1, 22, 14, '#6fb0a5')
    v.box(70, 22, 2, 5, 5, 72, '#e8b93a')
    for z in range(4, 72, 6): v.box(74, 23, z, 1, 3, 3, '#a8822a'); v.box(71, 26, z, 3, 1, 3, '#a8822a')
    v.box(71, 6, 70, 3, 78, 3, '#e8b93a'); v.box(70, 6, 66, 5, 8, 5, '#8d9698'); v.box(72, 72, 46, 1, 1, 24, '#4b4b52'); v.box(69, 68, 42, 7, 9, 3, '#c4694c'); v.box(69, 27, 64, 6, 6, 6, '#f1ece0')
    for k in range(7): v.disc(24, 74, 11 - k * 1.5, 2 + k, 1, '#a07a4c')
    v.box(48, 68, 3, 9, 12, 5, '#e8b93a'); v.box(50, 70, 8, 5, 6, 5, '#e8b93a'); v.box(54, 71, 9, 1, 4, 3, GLASS2); v.box(47, 67, 2, 11, 14, 2, '#3a383e')
    v.box(87, 8, 2, 1, 80, 7, '#e7dcc4'); v.box(8, 87, 2, 60, 1, 7, '#e7dcc4')
    for q in range(8, 88, 6): v.box(87, q, 4, 1, 3, 3, '#d9563f')
    for q in range(8, 66, 6): v.box(q, 87, 4, 3, 1, 3, '#d9563f')


def church(v):
    ground(v, 'grass')
    v.box(46, 50, 1, 12, 38, 1, '#dccfb2')
    v.box(34, 12, 2, 36, 40, 22, '#f0e4cc')
    for k in range(18): v.box(33 + k, 11, 24 + k, 38 - 2 * k, 42, 1, '#a8523d' if k % 2 else '#95462f')
    for k in range(17): v.box(35 + k, 51, 23 + k, 34 - 2 * k, 1, 1, '#f0e4cc')
    v.box(44, 48, 2, 16, 14, 44, '#f5ecd8')
    for k in range(9): v.box(43 + k, 47 + k * .9, 46 + 2 * k, 18 - 2 * k, 16 - 1.8 * k, 2, '#a8523d')
    v.box(51, 54, 64, 2, 2, 12, '#e8c96a'); v.box(49, 54, 70, 6, 2, 2, '#e8c96a')
    v.box(49, 61, 2, 6, 1, 11, '#8a5b43'); v.box(49, 61, 20, 6, 1, 8, '#6fa0c4', True); v.box(59, 52, 20, 1, 6, 8, '#6fa0c4', True); v.box(50, 61, 34, 4, 1, 5, '#5b4a40')
    for y in (18, 28, 38): v.box(69, y, 8, 1, 5, 10, ['#e59a3c', '#6fa0c4', '#c9688a'][y // 10 - 1], True)
    for p in ((12, 14), (20, 34), (14, 56), (22, 78), (78, 14), (80, 62), (76, 80), (38, 80)): tree(v, *p, 1 + v.r.random() * .3)
    for y in (66, 74, 82): bush(v, 42, y, .8); bush(v, 62, y, .8)


def parking(v):
    ground(v); crosswalk(v)
    v.box(8, 8, 1, 80, 80, 1, ASPH2)
    cs = ['#c8473b', '#f1ece0', '#3f76a8', '#e0a93a', '#8d9698', '#4f9a8b', '#4b4b52']
    for x in (12, 42, 70):
        for i, y in enumerate(range(11, 84, 8)):
            v.box(x - 2, y - 1, 1, 14, 1, 1, LINE)
            if y < 78 and v.r.random() < .8: car(v, x, y + 1, cs[v.r.integers(7)], 'x', 2)
    v.box(28, 10, 2, 6, 76, 1, CURB)
    for y in (16, 34, 52, 70): tree(v, 30, y, .85)


def library(v):
    ground(v); crosswalk(v)
    v.box(10, 10, 2, 60, 44, 28, '#c98a68')
    for q in range(14, 68, 7): v.box(q, 53, 6, 4, 1, 20, GLASS, True); v.box(q + 4, 54, 2, 1, 1, 26, '#efe2cc')
    for q in range(14, 50, 7): v.box(69, q, 6, 1, 4, 20, GLASS, True); v.box(70, q + 4, 2, 1, 1, 26, '#efe2cc')
    for z in (15, 16): v.box(10, 53, z, 60, 1, 1, '#efe2cc'); v.box(69, 10, z, 1, 44, 1, '#efe2cc')
    v.box(7, 7, 30, 67, 51, 3, '#efe2cc'); v.box(12, 12, 33, 56, 40, 1, '#8fae5c'); v.speck(12, 12, 56, 40, 33, GRASS, .5)
    v.box(26, 18, 34, 26, 22, 8, '#e6d3b0'); v.box(28, 39, 36, 22, 1, 4, GLASS2); v.box(51, 20, 36, 1, 18, 4, GLASS2)
    for k in range(3): v.box(26 - k * 2, 54, 2, 28 + k * 4, 4 + k * 3, 3 - k, '#d8cdb8')
    v.box(8, 64, 1, 80, 24, 1, '#dccfb2')
    for x in range(12, 86, 14): tree(v, x, 80, .9)
    for p in ((30, 70), (48, 72), (62, 68), (78, 60)): person(v, *p)
    v.disc(80, 34, 5, 2, 2, '#b98a60'); v.blob(80, 34, 6, 5, 4, PINK)


def riverside(v):
    ground(v, 'grass', road=0)
    v.box(0, 0, 1, 96, 96, 1, GRASS[0]); v.speck(0, 0, 96, 96, 1, GRASS + ['#b4c873'], .3)
    for (a, b) in ((40, 0), (0, 40)):
        pass
    v.box(40, 0, 1, 14, 96, 1, '#c4775c'); v.box(0, 40, 1, 96, 14, 1, '#c4775c')
    for q in range(0, 96, 8): v.box(46, q, 1, 1, 4, 1, LINE); v.box(q, 46, 1, 4, 1, 1, LINE)
    for p in ((10, 10), (26, 16), (12, 28), (66, 12), (84, 24), (70, 28), (12, 66), (26, 80), (10, 84), (66, 66), (84, 70), (72, 86)): tree(v, *p, .9 + v.r.random() * .4, PINK if v.r.random() < .15 else None)
    for p in ((58, 20), (58, 74)): v.box(*p, 2, 3, 9, 2, '#a8744c')
    for (x, y, c) in ((48, 24, '#d9563f'), (43, 66, '#4f7fb0')):
        v.box(x, y, 2, 1, 6, 1, '#38363c'); v.box(x, y, 2, 1, 2, 2, '#38363c'); v.box(x, y + 5, 2, 1, 2, 2, '#38363c'); v.box(x, y + 2, 4, 1, 2, 4, c); v.box(x, y + 2, 8, 1, 1, 1, '#e9bd94')


# ---- 2×2 大塊 ----
def school(v):
    ground(v); S = 192
    # ㄇ字型校舍
    for (x, y, w, d) in [(10, 10, 170, 26), (10, 36, 26, 66)]:
        house(v, x, y, w, d, 4, wall='#e8c9a0', roof='none', kind='strip', fh=10)
        v.box(x, y, 41, w, d, 3, '#c4694c')
        for f in range(1, 4): v.box(x, y, 1 + f * 10, w + 2, d + 2, 2, '#f5ead2')
    v.box(84, 34, 2, 24, 8, 50, '#f3e6cb'); v.box(82, 32, 52, 28, 12, 3, '#c4694c'); v.disc(0, 0, 0.1, 0, 1, WALK)
    X, _, Zz = np.mgrid[0:192, 0:1, 0:v.H]; m = (np.hypot(X[:, 0] - 96, Zz[:, 0] - 42) < 6)
    v.o[:, 42, :] |= m; v.c[:, 42, :][m] = rgb('#fbf6ea'); v.box(96, 42, 42, 1, 1, 4, '#3a383e'); v.box(96, 42, 42, 4, 1, 1, '#3a383e')
    # 跑道操場
    X, Y = v.xy()
    def oval(r, c, z=1):
        dx = np.clip(np.abs(X - 108) - 24, 0, None); v.mask(np.hypot(dx, Y - 114) <= r, z, 1, c)
    v.box(40, 46, 1, 146, 140, 1, '#d8c5a2'); oval(40, '#c4664a')
    for r in (37, 33, 29): oval(r + .7, LINE); oval(r - .4, '#c4664a')
    oval(25, '#8fae5c'); v.speck(60, 85, 110, 66, 1, GRASS, 0)
    v.box(108, 90, 1, 1, 49, 1, LINE)
    for y in (0,):
        for x0 in (82, 134): v.box(x0, 106, 2, 1, 1, 8, '#fbf6ea'); v.box(x0, 122, 2, 1, 1, 8, '#fbf6ea'); v.box(x0, 106, 10, 1, 17, 1, '#fbf6ea')
    v.box(120, 60, 1, 60, 10, 1, '#8fae5c')
    v.box(60, 52, 2, 1, 1, 40, '#d8d4ca'); v.box(61, 52, 35, 10, 1, 7, '#4f9a8b'); v.box(61, 52, 37, 10, 1, 2, '#f0d060')
    court(v, 14, 110, 24, 44, '#4f8f86', '#c9674c')
    for x in range(12, 186, 15): tree(v, x, 176, 1 + v.r.random() * .3)
    for y in range(52, 170, 16): tree(v, 178, y, 1 + v.r.random() * .2)
    for _ in range(14): person(v, v.r.integers(66, 150), v.r.integers(84, 146))


def baseball(v):
    ground(v, 'grass')
    X, Y = v.xy()
    a, b = X - 24, Y - 24; R = np.hypot(a, b); q = (a >= 0) & (b >= 0)
    v.mask(q & (R < 150), 1, 1, '#c08a5c'); v.mask(q & (R < 142), 1, 1, '#8fae5c'); v.mask(q & (R < 142) & ((R // 12) % 2 == 0), 1, 1, '#9ab868')
    v.mask(q & (R < 78), 1, 1, '#c99566'); v.mask((a > 8) & (a < 50) & (b > 8) & (b < 50), 1, 1, '#9ab868'); v.disc(53, 53, 6, 1, 2, '#c08a5c')
    v.box(24, 24, 1, 1, 142, 1, '#fbf6ea'); v.box(24, 24, 1, 142, 1, 1, '#fbf6ea')
    for p in ((24, 24), (74, 24), (24, 74), (74, 74)): v.box(*p, 2, 3, 3, 1, '#fbf6ea')
    v.mask(q & (R >= 150) & (R < 152), 2, 7, '#4f7f6b')
    # 看台
    for k in range(5): v.box(8, 8, 2, 12 - k * 2, 100, 4 + k * 4, ['#4f7fb0', '#d9563f'][k % 2]); v.box(8, 8, 2, 100, 12 - k * 2, 4 + k * 4, ['#4f7fb0', '#d9563f'][k % 2])
    for (x, y) in ((8, 120), (120, 8), (30, 180), (180, 30)): v.box(x, y, 2, 2, 2, 60, '#a4adb3'); v.box(x - 3, y - 3, 60, 8, 8, 6, '#f6f0c8', True)
    for p in ((50, 40), (90, 30), (34, 92), (110, 90), (84, 76), (53, 53), (130, 50)): person(v, *p)
    for p in ((170, 170), (150, 178), (178, 150), (160, 156), (130, 182), (182, 128), (180, 178)): tree(v, *p, 1.3)


def bigpark(v):
    ground(v, 'grass')
    X, Y = v.xy()
    for k in (0, 1):
        A, B = (X, Y) if k == 0 else (Y, X)
        v.mask((np.abs(B - 96 - 16 * np.sin(A / 26)) < 5) & (A > 8) & (A < 184), 1, 1, '#dcc9a0')
    v.disc(96, 96, 26, 1, 1, '#d9c7a4'); v.disc(96, 96, 15, 2, 3, '#e6dcc6'); v.disc(96, 96, 13, 4, 1, '#6fb7c4'); v.disc(96, 96, 4, 4, 8, '#e6dcc6')
    v.blob(96, 96, 16, 4, 5, ['#eef8fa', '#c9e6ec', '#a4d2dc'])
    m = ((X - 144) / 30) ** 2 + ((Y - 46) / 24) ** 2 <= 1; m2 = ((X - 144) / 33) ** 2 + ((Y - 46) / 27) ** 2 <= 1
    v.mask(m2, 1, 1, '#cbbd9d'); v.o[:, :, 1][m] = False; v.mask(m, 0, 1, '#5fa9b8')
    for _ in range(20): v.box(v.r.integers(122, 162), v.r.integers(30, 62), 0, 6, 1, 1, '#8fcad2')
    for p in ((138, 40), (152, 50)): v.box(*p, 1, 4, 3, 2, '#f7f3ea'); v.box(p[0] + 3, p[1] + 1, 3, 1, 1, 3, '#f7f3ea')
    v.box(30, 130, 1, 44, 40, 1, '#e8cf95'); v.box(36, 138, 2, 9, 9, 14, '#4f9a8b')
    for k in range(5): v.box(35 + k, 137 + k, 16 + k, 11 - 2 * k, 11 - 2 * k, 1, '#e59a3c')
    for k in range(14): v.box(45 + k, 139, 2, 1, 6, max(1, 11 - int(k * .8)), '#d9563f')
    for k in range(6): v.box(36 + k * 5, 158, 2, 3, 3, 2 + k, AWN[k])
    for (cx, cy, c) in ((130, 130, PINK), (150, 150, None), (118, 158, None)): tree(v, cx, cy, 1.8, c, 8)
    r = v.r; pts = []
    for _ in range(300):
        x, y = r.integers(14, 180), r.integers(14, 180)
        if v.o[x, y, 2] or tuple(v.c[x, y, 1]) not in [rgb(g) for g in GRASS + ['#b4c873']]: continue
        if any((x - a) ** 2 + (y - b) ** 2 < 260 for a, b in pts) or (26 < x < 78 and 126 < y < 174) or np.hypot(x - 96, y - 96) < 32 or (108 < x < 180 and y < 76 and x > 112): continue
        pts.append((x, y)); tree(v, x, y, .95 + r.random() * .5, PINK if r.random() < .12 else None)
    for _ in range(12):
        x, y = r.integers(74, 118), r.integers(74, 118)
        if np.hypot(x - 96, y - 96) > 17: person(v, x, y)


def grove(v, trees, bench=True):
    """沒有地面的一小群樹（放在河邊草地上）；影子用半透明的深綠色"""
    v.shadow = True
    for (x, y, k, c) in trees: tree(v, x, y, k, c)
    if bench: v.box(50, 62, 1, 3, 10, 3, '#a8744c'); person(v, 60, 60, 1)


D = {
    'grove1': (grove, 1, 40, 81, dict(trees=[(20, 24, 1.3, None), (40, 14, 1.0, None), (70, 30, 1.4, None), (30, 66, 1.1, PINK), (74, 72, 1.2, None), (52, 40, .8, None)])),
    'grove2': (grove, 1, 40, 82, dict(trees=[(16, 50, 1.4, None), (34, 30, 1.2, None), (60, 20, 1.5, None), (80, 48, 1.0, None), (44, 78, 1.3, None), (66, 80, .9, None)], bench=False)),
    'grove3': (grove, 1, 40, 83, dict(trees=[(26, 26, 1.0, None), (72, 22, 1.2, PINK), (22, 74, 1.3, None), (78, 78, 1.0, None)])),
    'homes1': (blockA, 1, 84, 3, {}), 'homes2': (blockA, 1, 84, 11, dict(hs=(3, 2, 4, 3, 5, 2))), 'homes3': (blockA, 1, 84, 27, dict(hs=(5, 4, 3, 4, 2, 3), shop=False)),
    'homes4': (blockA, 1, 84, 41, dict(hs=(4, 5, 2, 3, 3, 4))), 'homes5': (blockA, 1, 84, 52, dict(hs=(2, 3, 4, 2, 4, 3), shop=False)), 'homes6': (blockA, 1, 84, 66, dict(hs=(3, 4, 4, 5, 3, 2))),
    'shops2': (shops, 1, 84, 73, dict(hs=(2, 3, 4, 3))),
    'shops': (shops, 1, 84, 5, {}), 'tower': (tower, 1, 100, 6, {}), 'office': (office, 1, 84, 7, {}), 'market': (market, 1, 60, 8, {}),
    'courts': (courts, 1, 40, 9, {}), 'park': (park, 1, 44, 10, {}), 'pond': (pond, 1, 44, 12, {}), 'forest': (forest, 1, 44, 13, {}), 'flowers': (flowers, 1, 36, 14, {}), 'farm': (farm, 1, 36, 15, {}),
    'gas': (gas, 1, 44, 16, {}), 'hospital': (hospital, 1, 60, 17, {}), 'fire': (fire, 1, 60, 18, {}), 'busstation': (busstation, 1, 44, 19, {}), 'construction': (construction, 1, 84, 20, {}),
    'church': (church, 1, 84, 21, {}), 'parking': (parking, 1, 30, 22, {}), 'library': (library, 1, 50, 23, {}), 'riverside': (riverside, 1, 36, 24, {}),
    'school': (school, 2, 64, 25, {}), 'baseball': (baseball, 2, 70, 26, {}), 'bigpark': (bigpark, 2, 44, 28, {}),
}


def make(a):
    k, out = a
    f, n, h, s, kw = D[k]
    v = Vox(n, h, s); f(v, **kw)
    i = v.render(shadow=getattr(v, 'shadow', False), ink=INK); i.resize((i.width * 2, i.height * 2), 0).save(os.path.join(out, k + '.png'), optimize=True); return k


if __name__ == '__main__':
    from multiprocessing import Pool
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    ks = sys.argv[2:] or list(D)
    with Pool(min(4, os.cpu_count() or 1)) as p:
        for k in p.imap_unordered(make, [(k, out) for k in ks]): print(k, end=' ', flush=True)
