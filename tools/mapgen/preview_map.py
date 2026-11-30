# 畫 new_map.json 的預覽圖：python3 preview_map.py 輸出.png
import json, sys
from PIL import Image, ImageDraw, ImageFont
m = json.load(open('new_map.json'))
FONT = sys.argv[2] if len(sys.argv) > 2 else 'cubic.ttf'
f = ImageFont.truetype(FONT, 15); fb = ImageFont.truetype(FONT, 30); fl = ImageFont.truetype(FONT, 22)
COL = {'中正區': (141,198,63), '萬華區': (90,140,60), '大同區': (247,148,29), '中山區': (247,204,29), '士林區': (245,190,145),
       '北投區': (237,148,113), '內湖區': (197,240,90), '松山區': (240,230,90), '南港區': (70,120,170), '信義區': (125,167,216),
       '文山區': (60,90,150), '大安區': (172,211,115)}
TC = {'road': ((150,150,150), ''), 'property': ((255,255,255), '空地'), 'chief': ((255,120,120), '里長'), 'chance': ((255,190,60), '機會'),
      'fate': ((180,120,255), '命運'), 'talent': ((90,210,230), '招募'), 'mrt': ((40,90,220), '捷運'), 'jam': ((230,60,60), '塞車'),
      'tow': ((90,90,90), '拖吊')}
W2, H2 = 40, 20
allp = [(c, r) for c, r, _ in m['land']] + [tuple(p) for v in m['rivers'].values() for p in v]
xs = [(c-r)*W2 for c, r in allp]; ys = [(c+r)*H2 for c, r in allp]
ox = -min(xs)+80; oy = -min(ys)+80
im = Image.new('RGB', (max(xs)-min(xs)+160, max(ys)-min(ys)+200), (70,120,160)); d = ImageDraw.Draw(im)
def xy(c, r): return (c-r)*W2+ox, (c+r)*H2+oy
def dia(c, r, fill, line=None, w=1):
    x, y = xy(c, r); d.polygon([(x,y-H2),(x+W2,y),(x,y+H2),(x-W2,y)], fill=fill, outline=line, width=w)
for c, r, v in sorted(m['land'], key=lambda t: t[0]+t[1]): dia(c, r, COL[v])
for name, v in m['rivers'].items():
    for c, r in v: dia(c, r, (60,150,220) if name == '基隆河' else (50,130,200))
for t in m['tiles']:
    fill, lab = TC[t['type']]
    if t.get('bridge'): fill, lab = (160,110,70), '橋'
    dia(t['col'], t['row'], fill, (30,30,30), 2 if t.get('junction') else 1)
    x, y = xy(t['col'], t['row'])
    if t.get('junction'): lab = '路口' + t['junction']
    if t['id'] in m['spawn']: lab = '出生'
    d.text((x, y), lab, font=f, fill=(255,255,255) if t['type'] in ('mrt','fate','tow') else (0,0,0), anchor='mm')
    if t.get('quizSlot'): d.ellipse((x+12,y-14,x+22,y-4), fill=(255,0,0))
import collections
acc = collections.defaultdict(list)
for c, r, v in m['land']: acc[v].append(xy(c, r))
for v, pts in acc.items():
    mx = sum(p[0] for p in pts)/len(pts); my = sum(p[1] for p in pts)/len(pts)
    d.text((mx, my-30), v, font=fb, fill=(20,20,20), anchor='mm', stroke_width=4, stroke_fill=(255,255,255))
for name, v in m['rivers'].items():
    c, r = v[len(v)//2]; x, y = xy(c, r)
    d.text((x, y), name, font=fl, fill=(255,255,255), anchor='mm', stroke_width=3, stroke_fill=(20,60,120))
im.save(sys.argv[1]); print(im.size)
