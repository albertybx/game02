#!/usr/bin/env python3
"""把 AI 畫的斜角建築圖「整張一起」校正成遊戲用的 2:1 斜度（26.57°）。

AI 畫圖時，往右上和往右下的兩組斜線常常角度不一樣（例如 25° 和 23°），也不是 26.57°。
這個工具：
1. 用邊緣偵測＋霍夫直線，量出兩組斜線各自的主要角度（只用夠長的線）。
2. 算出一個「整張一起」的變形：x 不動（垂直線還是垂直），y' = k*y + s*x
   （k＝上下縮放、s＝上下傾斜），讓兩組斜線剛好都變成斜率 ±0.5。
   這是整張圖同一個公式，不會有局部扭曲。
3. 印出校正前後的角度和每組線的分散程度（分散大＝AI 自己畫得不一致，要重畫）。

用法：python3 iso_fix.py 輸入.png 輸出.png [--grid 檢查圖.png] [--min-len 100]
"""
import argparse
import numpy as np
from PIL import Image, ImageDraw

try:
    import cv2
except ImportError:
    raise SystemExit('需要 opencv：pip install opencv-python-headless')


def lines(img, min_len):
    g = cv2.cvtColor(np.asarray(img.convert('RGB')), cv2.COLOR_RGB2GRAY)
    e = cv2.Canny(g, 60, 160)
    L = cv2.HoughLinesP(e, 1, np.pi / 720, 80, minLineLength=min_len, maxLineGap=4)
    up, down = [], []
    for x1, y1, x2, y2 in (L.reshape(-1, 4) if L is not None else []):
        x1, y1, x2, y2 = map(int, (x1, y1, x2, y2))
        if x2 == x1:
            continue
        q = (y2 - y1) / (x2 - x1)           # 畫面斜率（y 往下為正）
        ln = np.hypot(x2 - x1, y2 - y1)
        if -1.2 < q < -0.2: up.append((q, ln))      # 往右上的線
        if 0.2 < q < 1.2: down.append((q, ln))      # 往右下的線
    return up, down


def stat(v):
    a = np.array(v)
    med = float(np.median(a[:, 0]))
    deg = np.degrees(np.arctan(np.abs(a[:, 0])))
    return med, float(np.degrees(np.arctan(abs(med)))), float(np.std(deg)), len(v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('dst')
    ap.add_argument('--grid'); ap.add_argument('--min-len', type=int, default=100)
    o = ap.parse_args()
    im = Image.open(o.src).convert('RGBA')
    up, down = lines(im, o.min_len)
    if len(up) < 3 or len(down) < 3:
        # 只有一個方向的線（例如牌坊這種長條物件）：上下不縮放，只用上下傾斜把那組線轉到 ±26.57°
        one = up if len(up) >= len(down) else down
        q, a1, s1, n1 = stat(one)
        target = -0.5 if one is up else 0.5
        print(f'只量到一個方向：{"往右上" if one is up else "往右下"} {a1:.1f}°（{n1} 條，分散 {s1:.1f}°）')
        k = 1.0; s = target - q; su = sd = s1
    else:
        qu, au, su, nu = stat(up); qd, ad, sd, nd = stat(down)
        print(f'校正前：往右上 {au:.1f}°（{nu} 條，分散 {su:.1f}°）、往右下 {ad:.1f}°（{nd} 條，分散 {sd:.1f}°）')
        # 解 k*qu + s = -0.5、k*qd + s = 0.5
        k = 1.0 / (qd - qu); s = 0.5 - k * qd
    W, H = im.size
    ys = [0, H]; xs = [0, W]
    corners = [k * y + s * x for x in xs for y in ys]
    off = -min(corners); NH = int(np.ceil(max(corners) + off))
    # PIL 的 affine 是「輸出座標 → 輸入座標」：y = (y' - s*x - off)/k
    out = im.transform((W, NH), Image.AFFINE, (1, 0, 0, -s / k, 1 / k, -off / k), resample=Image.BICUBIC,
                       fillcolor=(255, 255, 255, 0))
    out.save(o.dst)
    up2, down2 = lines(out, o.min_len)
    print(f'變形：上下縮放 {k:.3f}、上下傾斜 {s:+.3f}')
    msg = []
    if len(up2) >= 3: msg.append(f'往右上 {stat(up2)[1]:.1f}°')
    if len(down2) >= 3: msg.append(f'往右下 {stat(down2)[1]:.1f}°')
    print('校正後：' + '、'.join(msg) + '（目標 26.6°）')
    if max(su, sd) > 2.5:
        print('注意：原圖同一組線的角度很分散，AI 畫得不一致，校正後局部仍會歪，建議重畫')
    if o.grid:
        c = out.convert('RGB'); d = ImageDraw.Draw(c)
        for t in range(-2 * NH, 3 * NH, 60):
            d.line([(0, t), (W, t + W / 2)], fill=(255, 0, 0), width=1)
            d.line([(0, t), (W, t - W / 2)], fill=(0, 0, 255), width=1)
        c.save(o.grid)


if __name__ == '__main__':
    main()
