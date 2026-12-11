"""使用者構想圖（docs/images/第三張地圖-使用者構想圖.jpg）的橢圓＝一格。
把每個橢圓對到 K=4 的路上（使用者畫的橢圓都在路線的「上方」一點點，往回移 0.85 格），
路口另外加一格。python3 dots.py 輸出.png 字型.ttf"""
import json, sys, collections, os
os.environ.setdefault('K', '4')
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'preview_box.py'), encoding='utf-8').read()
exec(src.split('import json, math, os')[0])          # 只拿區的方塊、路、陸地
PAL = {'萬華區': (85,148,64), '信義區': (115,158,209), '文山區': (119,194,167), '中正區': (172,206,93), '內湖區': (173,211,239),
       '南港區': (191,149,196), '大安區': (198,220,152), '大同區': (236,150,74), '北投區': (241,172,146), '士林區': (244,195,117),
       '中山區': (244,221,81), '松山區': (252,233,151)}
dots = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'user_dots.json')))
stop = {}
junc = {p for p in road if deg[p] >= 3}
# 轉角（路在這裡轉彎）一律灰色、不放格子（使用者 2026-12-11）
corner = {p for p in road if deg[p] == 2 and len({q[0] for q in nbr(p)}) == 2 and len({q[1] for q in nbr(p)}) == 2}
print('可放格子', len(road) - len(junc) - len(corner), '轉角', len(corner))
for cx, cy, col, c, r in sorted(dots, key=lambda t: (t[3], t[4])):
    d = min(PAL, key=lambda k: sum((a - b) ** 2 for a, b in zip(PAL[k], col)))
    c, r = (c + 0.85) * K / 4, (r + 0.85) * K / 4
    onc = abs(c - round(c / K) * K) < abs(r - round(r / K) * K)
    # 同一條路線上、離橢圓最近的空格（不能是路口、不能重疊）
    line = [p for p in road if (p[0] == round(c / K) * K if onc else p[1] == round(r / K) * K) and p not in junc and p not in corner and p not in stop and d in [k for k, cs in region.items() if p in cs]]
    p = min(line, key=lambda p: abs(p[0] - c) + abs(p[1] - r))
    if abs(p[0] - c) + abs(p[1] - r) > 2.5: print('離太遠', d, (c, r), p)
    stop[p] = d
junc = {p for p in road if deg[p] >= 3}
print('橢圓', len(stop), '路口', len(junc), '共', len(stop) + len(junc), collections.Counter(stop.values()))

if len(sys.argv) > 1:
    from PIL import Image, ImageDraw, ImageFont
    font = sys.argv[2]
    f = ImageFont.truetype(font, 18); fb = ImageFont.truetype(font, 40)
    W2, H2 = 60, 30
    mix = lambda col, a: tuple(int(v * a + 255 * (1 - a)) for v in col)
    allp = list(land) + list(outside)
    xs = [(c-r)*W2 for c, r in allp]; ys = [(c+r)*H2 for c, r in allp]
    ox = -min(xs)+60; oy = -min(ys)+60
    im = Image.new('RGB', (max(xs)-min(xs)+120, max(ys)-min(ys)+120), (60,120,190)); d = ImageDraw.Draw(im)
    xy = lambda c, r: ((c-r)*W2+ox, (c+r)*H2+oy)
    def dia(c, r, fill, line=None, w=1):
        x, y = xy(c, r); d.polygon([(x,y-H2),(x+W2,y),(x,y+H2),(x-W2,y)], fill=fill, outline=line, width=w)
    for c, r in sorted(outside, key=lambda t: t[0]+t[1]): dia(c, r, (120,160,110))
    for (c, r), v in sorted(land.items(), key=lambda t: t[0][0]+t[0][1]): dia(c, r, mix(PAL[v], 0.35))
    for p in road: dia(*p, (205,205,205))           # 路（不是格子，只是走過去）
    for p in road:
        for q in nbr(p): d.line([xy(*p), xy(*q)], fill=(150,150,150), width=4)
    n = 0
    for p in sorted(road, key=lambda t: t[0]+t[1]):
        if p in stop:
            dia(*p, PAL[stop[p]], (30,30,30), 2)
        elif p in junc:
            dia(*p, (255,255,255), (30,30,30), 3); d.text(xy(*p), '路口', font=f, fill=(0,0,0), anchor='mm')
    for dname, rs in DIST.items():
        c0, c1, r0, r1 = rs[0]; cx, cy = xy((c0+c1)/2, (r0+r1)/2)
        d.text((cx, cy), f'{dname}\n{sum(1 for v in stop.values() if v == dname)} 格', font=fb, fill=(20,20,20), anchor='mm', align='center', stroke_width=4, stroke_fill=(255,255,255))
    im.save(sys.argv[1]); print('畫好', im.size)
