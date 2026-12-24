"""漫畫粗黑線版地標（試畫）。用法：python3 landmarks.py 輸出資料夾。底座 134×134 方塊＝背景一格的 1.4 倍，像素大小跟背景一樣。"""
import sys, os
import numpy as np
from vox import Vox, rgb
from tiles import tree, bush, person, car, bus, dk, WALK, GRASS, LEAF, PINK

N = 1.4


def base(v, col='#e3dccb', line='#cfc6b2'):
    S = v.S
    v.box(0, 0, 0, S, S, 2, '#d8d0bd'); v.box(2, 2, 1, S - 4, S - 4, 1, col)
    for i in range(2, S - 2, 8): v.box(i, 2, 1, 1, S - 4, 1, line); v.box(2, i, 1, S - 4, 1, 1, line)


def octa(v, cx, cy, r, z, h, col):
    X, Y = v.xy(); a, b = np.abs(X - cx + .5), np.abs(Y - cy + .5)
    v.mask((np.maximum(a, b) <= r) & (a + b <= r * 1.42), z, h, col)


def cks(v):
    base(v, '#e9e6de', '#d3cfc4')
    v.box(4, 4, 1, 126, 126, 1, GRASS[0]); v.speck(4, 4, 126, 126, 1, GRASS, .3)
    v.box(46, 80, 1, 36, 54, 1, '#e9e6de'); v.box(14, 14, 1, 100, 84, 1, '#e9e6de')
    for k, (m, h) in enumerate(((16, 6), (22, 12), (27, 18))):       # 三層台基
        v.box(m, m - 4, 2, 128 - 2 * m, 128 - 2 * m - 26, h, '#f7f5ee' if k % 2 == 0 else '#e4e6ea')
        v.box(m, m - 4, h, 128 - 2 * m, 128 - 2 * m - 26, 1, '#ffffff')
    cx, cy = 64, 50
    for k in range(17): v.box(51, 80 + k * 2, 2, 26, 2, 18 - k, '#ffffff' if k % 2 else '#cfd6e2')   # 大階梯
    for k in range(17): v.box(61, 80 + k * 2, 2, 6, 2, 18 - k, '#7fa6d6' if k % 2 else '#a9c4e6')
    v.box(cx - 25, cy - 25, 20, 50, 50, 34, '#fbfaf5')                # 白牆
    v.box(cx - 26, cy - 26, 20, 52, 52, 3, '#d9dde6'); v.box(cx - 26, cy - 26, 49, 52, 52, 3, '#3f6fc0')
    for z in range(23, 44):                                          # 拱門
        w = 9 if z < 37 else int(np.sqrt(max(0, 81 - (z - 37) ** 2 * 1.7)))
        v.box(cx - w, cy + 23, z, 2 * w, 2, 1, '#2b3f78'); v.box(cx + 23, cy - w, z, 2, 2 * w, 1, '#2b3f78')
    for z in range(23, 36): v.box(cx - 5, cy + 23, z, 10, 1, 1, '#d8a13a')
    B = ['#4a80d8', '#548ae0', '#3560b4']
    def roof(z, r0, r1, h):
        for k in range(h):
            t = k / (h - 1); r = r1 + (r0 - r1) * (1 - t) ** 1.7
            octa(v, cx, cy, r, z + k, 1, B[2] if k == 0 or k % 4 == 3 else B[k % 2])
        octa(v, cx, cy, r0 + 1, z - 1, 1, '#f0b93c')
    octa(v, cx, cy, 27, 52, 4, '#fbfaf5'); roof(55, 38, 20, 16)
    octa(v, cx, cy, 20, 70, 9, '#fbfaf5'); octa(v, cx, cy, 20.5, 73, 3, '#d8493a'); roof(80, 29, 2, 26)
    v.disc(cx, cy, 3, 104, 5, '#f0b93c'); v.disc(cx, cy, 1.5, 109, 6, '#f6cf5c')
    for p in ((10, 104), (24, 114), (38, 122), (94, 122), (108, 112), (118, 98), (122, 20), (122, 44), (122, 70), (8, 122), (120, 122)): tree(v, *p, 1.1)
    for x in (43, 84):
        for y in (100, 112, 124): bush(v, x, y, 1.1)
    for p in ((58, 120), (70, 126), (62, 108), (74, 116)): person(v, *p)


def t101(v):
    base(v)
    v.box(6, 6, 2, 122, 122, 1, '#cfc6b2')
    G = ['#2f9c98', '#38b0a8', '#1f7d80']; c = 56
    v.box(78, 14, 2, 44, 74, 20, '#7fc4c0'); v.box(78, 14, 22, 44, 74, 3, '#dfe8e4')
    for z in range(5, 20, 5): v.box(121, 16, z, 1, 70, 3, '#f7d98a', True); v.box(80, 87, z, 40, 1, 3, '#f7d98a', True)
    v.box(88, 28, 25, 24, 46, 6, '#2f9c98'); v.box(91, 31, 31, 18, 40, 4, '#8fd8d0')
    for k in range(34):                                              # 底部斜收
        r = 29 - k * .27; v.box(c - r, c - r, 3 + k, 2 * r, 2 * r, 1, G[1] if k % 4 else '#cfeee6')
    r = 19
    z = 37
    for s in range(8):                                               # 八節
        for k in range(17):
            q = r - 4 + k * .32
            v.box(c - q, c - q, z + k, 2 * q, 2 * q, 1, G[0] if k % 4 else '#bfe9e0')
            for d in (-.45, .45): v.box(c + q * d, c + q - 1, z + k, 1, 1, 1, G[2]); v.box(c + q - 1, c + q * d, z + k, 1, 1, 1, G[2])
        v.box(c - r - 1, c - r - 1, z + 16, 2 * r + 2, 2 * r + 2, 2, '#e9f6ee')
        for (a, b) in ((c - 2, c + r), (c + r, c - 2)): v.box(a, b, z + 13, 4 if b > a else 2, 2 if b > a else 4, 4, '#f0b93c')
        z += 18
    for q, h in ((12, 7), (9, 7), (6, 8), (3.5, 8)): v.box(c - q, c - q, z, 2 * q, 2 * q, h, G[1]); v.box(c - q, c - q, z + h - 1, 2 * q, 2 * q, 1, '#e9f6ee'); z += h
    v.box(c - 1.5, c - 1.5, z, 3, 3, 24, '#dfe8e4'); v.box(c - .5, c - .5, z + 24, 1, 1, 8, '#d8493a')
    for p in ((12, 104), (28, 112), (46, 118), (66, 118), (104, 104), (118, 104), (12, 14), (104, 120)): tree(v, *p, 1.1)
    for p in ((30, 98), (54, 100), (84, 102), (90, 118)): person(v, *p, 3)
    v.box(74, 100, 3, 9, 9, 3, '#d8493a'); v.box(77, 103, 6, 3, 3, 9, '#f0b93c')


def palace(v):
    base(v); S = v.S
    v.box(4, 84, 1, 126, 46, 1, GRASS[0]); v.speck(4, 84, 126, 46, 1, GRASS, .3); v.box(54, 84, 1, 24, 48, 1, '#e3dccb'); v.box(4, 100, 1, 126, 8, 1, '#8b868a')
    R, W, G = '#c4503a', '#f7ecd6', '#4f9a80'
    def wing(x, y, w, d, h, roof=True):
        v.box(x, y, 2, w, d, h, R); v.box(x, y, 2, w, d, 4, '#d9cdb4')
        for z in range(13, h, 10): v.box(x, y, z, w, d, 2, W)
        for z in range(7, h - 4, 10):
            for q in range(3, d - 4, 7): v.box(x + w - 1, y + q, z, 1, 4, 5, '#5b7f9a', True); v.box(x + w - 1, y + q, z + 5, 1, 4, 1, W)
            for q in range(3, w - 4, 7): v.box(x + q, y + d - 1, z, 4, 1, 5, '#5b7f9a', True); v.box(x + q, y + d - 1, z + 5, 4, 1, 1, W)
        v.box(x - 1, y - 1, h + 2, w + 2, d + 2, 2, W)
        if roof:
            for k in range(min(w, d) // 2 - 1):
                if k > 7: break
                v.box(x + k, y + k, h + 4 + k, w - 2 * k, d - 2 * k, 1, G if k % 3 else '#6fb898')
    wing(12, 12, 108, 20, 32); wing(12, 30, 20, 30, 32); wing(100, 30, 20, 30, 32); wing(12, 58, 108, 20, 32)
    for x in (8, 104):                                               # 兩側角樓
        wing(x, 62, 22, 22, 40, False)
        for k in range(12): v.box(x + k, 62 + k, 44 + k, 22 - 2 * k, 22 - 2 * k, 1, G if k % 3 else '#6fb898')
    wing(50, 62, 32, 22, 42, False)
    for k in range(12): v.box(50 + k, 83, 44 + k, 32 - 2 * k, 1, 1, W)
    v.box(50, 62, 44, 32, 20, 2, W)
    v.box(57, 62, 44, 18, 18, 52, R)                                 # 中央塔
    for z in (52, 62, 72, 82, 92): v.box(57, 62, z, 18, 18, 2, W)
    for z in (55, 65, 75, 85): v.box(64, 79, z, 4, 1, 6, '#5b7f9a', True); v.box(74, 69, z, 1, 4, 6, '#5b7f9a', True)
    for a in (57, 72): v.box(a, 77, 44, 3, 3, 52, W)
    v.box(72, 62, 44, 3, 3, 52, W); v.box(55, 60, 96, 22, 22, 3, W)
    for k in range(11): v.box(57 + k * .8, 62 + k * .8, 99 + k, 18 - 1.6 * k, 18 - 1.6 * k, 1, G if k % 3 else '#6fb898')
    v.box(66, 71, 110, 1, 1, 16, '#dfe8e4')
    v.box(54, 84, 2, 24, 7, 10, W); v.box(58, 90, 2, 5, 1, 7, '#5b4a48'); v.box(69, 90, 2, 5, 1, 7, '#5b4a48'); v.box(52, 83, 12, 28, 10, 2, '#fff8e6')
    for x in (10, 24, 38, 90, 104, 118): tree(v, x, 92, .95); tree(v, x, 118, 1.15)
    for x in (46, 84):
        for y in (112, 124): bush(v, x, y, 1.2)
    car(v, 20, 101, '#d8493a', 'x'); bus(v, 86, 100, '#f0b93c', 'x'); person(v, 60, 112); person(v, 68, 120)


D = {'cks': (cks, 118), 'taipei101': (t101, 246), 'presidential': (palace, 130)}
if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for k in sys.argv[2:] or D:
        f, h = D[k]; v = Vox(N, h, 5); f(v); i = v.render(ink=2); print(k, i.size, h)
        i.resize((i.width * 2, i.height * 2), 0).save(f'{out}/{k}.png', optimize=True)
