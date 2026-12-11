"""「口字型」草案預覽：每區四個邊都是路。python3 preview_box.py 輸出.png 字型.ttf"""
import sys, collections
C = [0, 4, 7, 10, 13, 17, 22]; R = [0, 4, 7, 10, 14, 18]
# 照草圖：北投、士林長條；內湖、南港上排；中山；松山（上）大安（下）；信義（只到松山的下緣）；
# 下排大同、中正、文山（文山是 L 形，從大安下面一路包到信義下面）；萬華在大同正下方。
DIST = {'北投區': [(C[0], C[1], R[0], R[3])], '士林區': [(C[1], C[2], R[0], R[3])], '內湖區': [(C[2], C[4], R[0], R[1])],
        '南港區': [(C[4], C[6], R[0], R[1])], '中山區': [(C[2], C[3], R[1], R[3])], '松山區': [(C[3], C[4], R[1], R[2])],
        '大安區': [(C[3], C[4], R[2], R[3])], '信義區': [(C[4], C[5], R[1], R[2])], '大同區': [(C[1], C[2], R[3], R[4])],
        '中正區': [(C[2], C[3], R[3], R[4])], '文山區': [(C[3], C[5], R[3], R[4]), (C[4], C[5], R[2], R[3])],
        '萬華區': [(C[1], C[2], R[4], R[5])]}
FEAT = {'北投區': '溫泉・陽明山', '士林區': '故宮・夜市', '內湖區': '科學園區', '南港區': '展覽館', '中山區': '美術館',
        '松山區': '機場', '大安區': '大安森林公園', '信義區': '101', '大同區': '迪化街', '中正區': '總統府',
        '文山區': '動物園・貓空', '萬華區': '龍山寺'}
region = {d: {(c, r) for c0, c1, r0, r1 in rs for c in range(c0, c1 + 1) for r in range(r0, r1 + 1)} for d, rs in DIST.items()}
road = set()
for d, cs in region.items():
    for (c, r) in cs:   # 這一區的外框：8 個鄰居有任何一個不在這區
        if any((c + a, r + b) not in cs for a in (-1, 0, 1) for b in (-1, 0, 1)): road.add((c, r))
nbr = lambda p: [(p[0]+a, p[1]+b) for a, b in [(1,0),(-1,0),(0,1),(0,-1)] if (p[0]+a, p[1]+b) in road]
deg = {p: len(nbr(p)) for p in road}
land = {}
for d, cs in region.items():
    for p in cs: land.setdefault(p, d)
inner = {p: d for d, cs in region.items() for p in cs if p not in road}
outside = set()
for (c, r) in list(land):
    for dc in range(-4, 5):
        for dr in range(-4, 5):
            q = (c+dc, r+dr)
            if q not in land and abs(dc)+abs(dr) <= (hash((q[0]//3, q[1]//3, 11)) % 4) + 1: outside.add(q)
from PIL import Image, ImageDraw, ImageFont
font = sys.argv[2]
f = ImageFont.truetype(font, 14); fb = ImageFont.truetype(font, 26); fm = ImageFont.truetype(font, 18)
COL = {'中正區': (141,198,63), '萬華區': (90,140,60), '大同區': (247,148,29), '中山區': (247,204,29), '士林區': (245,190,145),
       '北投區': (237,148,113), '內湖區': (197,240,90), '松山區': (240,230,90), '南港區': (150,135,210), '信義區': (125,167,216),
       '文山區': (95,175,150), '大安區': (172,211,115)}
W2, H2 = 40, 20
allp = list(land) + list(outside)
xs = [(c-r)*W2 for c, r in allp]; ys = [(c+r)*H2 for c, r in allp]
ox = -min(xs)+60; oy = -min(ys)+60
im = Image.new('RGB', (max(xs)-min(xs)+120, max(ys)-min(ys)+120), (60,120,190)); d = ImageDraw.Draw(im)
xy = lambda c, r: ((c-r)*W2+ox, (c+r)*H2+oy)
def dia(c, r, fill, line=None, w=1):
    x, y = xy(c, r); d.polygon([(x,y-H2),(x+W2,y),(x,y+H2),(x-W2,y)], fill=fill, outline=line, width=w)
for c, r in sorted(outside, key=lambda t: t[0]+t[1]): dia(c, r, (120,160,110))
for (c, r), v in sorted(land.items(), key=lambda t: t[0][0]+t[0][1]): dia(c, r, COL[v])
for p in road:
    for q in nbr(p): d.line([xy(*p), xy(*q)], fill=(60,60,60), width=8)
for p in road:
    j = deg[p] >= 3
    dia(*p, (255,255,255) if not j else ((255,190,60) if deg[p] == 3 else (240,90,90)), (30,30,30), 3 if j else 1)
    if j: d.text(xy(*p), 'T' if deg[p] == 3 else '十', font=f, fill=(0,0,0), anchor='mm')
for dname, rs in DIST.items():
    c0, c1, r0, r1 = rs[0]; cx, cy = xy((c0+c1)/2, (r0+r1)/2)
    d.text((cx, cy-12), dname, font=fb, fill=(20,20,20), anchor='mm', stroke_width=4, stroke_fill=(255,255,255))
    d.text((cx, cy+16), '★' + FEAT[dname], font=fm, fill=(140,20,20), anchor='mm', stroke_width=3, stroke_fill=(255,255,255))
im.save(sys.argv[1])
print(len(road), '格', collections.Counter(deg.values()), '區中間的空地', collections.Counter(inner.values()))
