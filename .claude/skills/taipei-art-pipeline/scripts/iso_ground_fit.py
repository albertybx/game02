#!/usr/bin/env python3
"""把 AI 畫的「地面層」（平的菱形廣場，上面有車道、車、樹、飛機…）精準貼到 2:1 基準菱形上。

地面是平的，所以量出它的左、下、右三個角，用一個仿射變換（整張同一個公式）對到基準菱形，
保證地面邊緣剛好是 26.57°。白色背景會變透明。

基準菱形（1024 畫布）：左 (14,750)、上 (512,503)、右 (1010,750)、下 (512,997)。

用法：python3 iso_ground_fit.py 地面.png 輸出.png [--building 校正好的建築.png --at X Y --scale S] [--grid 檢查圖.png]
  --building：再把建築（已用 iso_fix.py 校正、去背）疊上去，左上角放在 (X,Y)、縮放 S
"""
import argparse
import numpy as np
from PIL import Image, ImageDraw

GUIDE = [(14, 750), (512, 997), (1010, 750)]  # 左、下、右


def corners(img):
    a = np.asarray(img.convert('RGB')).astype(int)
    m = a.min(-1) < 238
    W = m.shape[1]
    low = np.array([np.where(m[:, x])[0].max() if m[:, x].any() else -1 for x in range(W)])
    xv = np.where(low >= 0)[0]; xl, xr = xv.min(), xv.max()
    bx = int(np.argmax(low)); xs = np.arange(W)
    Lm = (xs > xl + 20) & (xs < bx - 20); Rm = (xs > bx + 20) & (xs < xr - 20)
    pl = np.polyfit(xs[Lm], low[Lm], 1); pr = np.polyfit(xs[Rm], low[Rm], 1)
    Bx = (pr[1] - pl[1]) / (pl[0] - pr[0])
    return [(xl, pl[0] * xl + pl[1]), (Bx, pl[0] * Bx + pl[1]), (xr, pr[0] * xr + pr[1])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('dst')
    ap.add_argument('--building'); ap.add_argument('--at', nargs=2, type=float); ap.add_argument('--scale', type=float, default=1)
    ap.add_argument('--grid')
    o = ap.parse_args()
    g = Image.open(o.src).convert('RGBA')
    src = corners(g)
    print('地面三個角（左、下、右）：', [(round(x), round(y)) for x, y in src])
    S = np.array([[x, y, 1] for x, y in src]); D = np.array(GUIDE, float)
    M = np.linalg.solve(S, D); A = np.vstack([M.T, [0, 0, 1]]); Ai = np.linalg.inv(A)
    arr = np.array(g); arr[arr[..., :3].min(-1) >= 238, 3] = 0; g = Image.fromarray(arr)
    gw = g.transform((1024, 1024), Image.AFFINE, tuple(Ai[0]) + tuple(Ai[1]), resample=Image.BICUBIC)
    out = Image.new('RGBA', (1024, 1024), (0, 0, 0, 0)); out.alpha_composite(gw)
    if o.building:
        b = Image.open(o.building).convert('RGBA')
        b = b.resize((round(b.width * o.scale), round(b.height * o.scale)), Image.LANCZOS)
        out.alpha_composite(b, (round(o.at[0]), round(o.at[1])))
    out.save(o.dst)
    if o.grid:
        c = Image.new('RGB', out.size, 'white'); c.paste(out, mask=out); d = ImageDraw.Draw(c)
        for t in range(-1200, 1800, 62):
            d.line([(0, t + 6), (1024, t + 6 + 512)], fill=(255, 0, 0)); d.line([(0, t + 6), (1024, t + 6 - 512)], fill=(0, 0, 255))
        d.polygon([(14, 750), (512, 503), (1010, 750), (512, 997)], outline=(255, 0, 0), width=3)
        c.save(o.grid)


if __name__ == '__main__':
    main()
