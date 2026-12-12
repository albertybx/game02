"""第三張地圖畫風測試：把「區的地面」（Codex 整塊畫的，1024×1024、27×27 小格的 2:1 大菱形）疊上地標，
並把兩區接在一起。使用者 2026-12-11 定案的比例：地標地基＝4 小格寬（約 1.3 格），道路約同寬，鋪面冷灰色。
用法（repo 根目錄）：python3 tools/mapgen3/compose_blocks.py 輸出資料夾
需要：pip install pillow numpy scipy"""
import os, sys, json
import numpy as np
from PIL import Image, ImageChops
from scipy import ndimage

N = 27; CW = 996 / N; TOP = (512, 263); PADW = 4 * CW; ROOM = 276   # ROOM＝上方留給高樓的空間
pt = lambda c, r: (TOP[0] + (c - r) * CW / 2, TOP[1] + (c + r) * CW / 4)
# 地標：圖檔、底座左右兩角在圖片高度的比例（anchor）
L2 = 'assets/test_xinyi/landmarks2x2/'
DA = json.load(open('assets/test_daan/anchors.json')) if os.path.exists('assets/test_daan/anchors.json') else {'ntu': 0.642, 'shida': 0.549, 'daanpark': 0.554}
BLD = {'taipei101': (L2 + 'taipei101.png', 0.892), 'cityhall': (L2 + 'cityhall.png', 0.697), 'dome': (L2 + 'dome.png', 0.583),
       'ntu': ('assets/test_daan/ntu.png', DA['ntu']), 'shida': ('assets/test_daan/shida.png', DA['shida']),
       'daanpark': ('assets/test_daan/daanpark.png', DA['daanpark'])}
# 每區：地面圖、底圖上 3 塊地基（小格座標 c0,r0,c1,r1）、放哪 3 個地標
BLOCKS = {
    '信義區': ('assets/test_xinyi/wide/ground_2.png', [(2, 9, 6, 13), (10, 3, 14, 7), (16, 17, 20, 21)], ['cityhall', 'dome', 'taipei101']),
    '大安區': ('assets/test_daan/ground_2.png', [(21, 9, 25, 13), (13, 3, 17, 7), (3, 20, 7, 24)], ['shida', 'ntu', 'daanpark']),
}

def block(name):
    ground, pads, names = BLOCKS[name]
    g = Image.open(ground).convert('RGBA'); a = np.array(g.convert('RGB')).astype(int)
    # Codex 畫的地基位置會偏一點：找淺灰色的平地，取最接近底圖位置的那塊
    m = (a.max(2) - a.min(2) < 14) & (a.min(2) > 170) & (a.min(2) < 236)
    lab, _ = ndimage.label(m); found = []
    for i, s in enumerate(ndimage.find_objects(lab)):
        w = s[1].stop - s[1].start
        if (lab[s] == i + 1).sum() > 3000 and 100 < w < 220: found.append(((s[1].start + s[1].stop) / 2, (s[0].start + s[0].stop) / 2))
    use = []
    for px, py in [pt((c0 + c1) / 2, (r0 + r1) / 2) for c0, r0, c1, r1 in pads]:
        near = [p for p in found if abs(p[0] - px) + abs(p[1] - py) < 50]
        use.append(min(near, key=lambda p: abs(p[0] - px) + abs(p[1] - py)) if near else (px, py))
    big = Image.new('RGBA', (1024, 1024 + ROOM), (0, 0, 0, 0)); big.alpha_composite(g, (0, ROOM))
    arr = np.array(big); arr[arr[..., :3].min(-1) >= 245, 3] = 0; big = Image.fromarray(arr)   # 白底變透明
    for (x, y), n in sorted(zip(use, names), key=lambda t: t[0][1]):   # 後面的先畫
        path, an = BLD[n]; im = Image.open(path).convert('RGBA'); w = PADW * 0.98
        im = im.resize((round(w), round(im.height * w / im.width)), Image.LANCZOS)
        big.alpha_composite(im, (round(x - w / 2), round(y + ROOM - im.height * an)))
    return big

def join(a, b):
    """b 接在 a 的右下邊（b 的左上邊對 a 的右下邊，也就是 col 方向 +27 小格）"""
    off = (round(N * CW / 2), round(N * CW / 4))
    can = Image.new('RGBA', (a.width + off[0], a.height + off[1]), (255, 255, 255, 255))
    can.alpha_composite(a, (0, 0)); can.alpha_composite(b, off); can = can.convert('RGB')
    box = ImageChops.difference(can, Image.new('RGB', can.size, 'white')).getbbox()
    return can.crop((box[0] - 20, box[1] - 20, box[2] + 20, box[3] + 20))

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    os.makedirs(out, exist_ok=True)
    for n in BLOCKS:
        b = block(n); bg = Image.new('RGBA', b.size, (255, 255, 255, 255)); bg.alpha_composite(b)
        bg.convert('RGB').save(os.path.join(out, f'{n}.png'))
    join(block('大安區'), block('信義區')).save(os.path.join(out, '大安接信義.png'))
    print('畫好了：', out)
