import json, sys, math
from PIL import Image, ImageDraw, ImageFont
S='/tmp/claude-0/-home-user-game02/7485ad38-a617-5993-b9e6-778895c89475/scratchpad'
R=json.load(open(sys.argv[1])); out=sys.argv[2]
seqd=json.load(open(S+'/twwork/seq.json')); seq=seqd['seq']; types=seqd['types']
cells={(c,r):v for c,r,v in R['cells']}; path=[tuple(p) for p in R['path']]
COL={'中正區':(141,198,63),'萬華區':(90,140,60),'大同區':(247,148,29),'中山區':(247,204,29),'士林區':(245,190,145),'北投區':(237,148,113),'內湖區':(197,240,90),'松山區':(240,230,90),'南港區':(70,120,170),'信義區':(125,167,216),'文山區':(60,90,150),'大安區':(172,211,115)}
f=ImageFont.truetype(S+'/cubic.ttf',26); fs=ImageFont.truetype(S+'/cubic.ttf',16)
xs=[(c-r)*32 for c,r in cells]; ys=[(c+r)*16 for c,r in cells]
ox=-min(xs)+60; oy=-min(ys)+60
W=max(xs)-min(xs)+120; H=max(ys)-min(ys)+120
im=Image.new('RGB',(int(W),int(H)),(90,150,200)); d=ImageDraw.Draw(im)
def dia(c,r,fill,outline=None):
    x=(c-r)*32+ox; y=(c+r)*16+oy
    d.polygon([(x,y-16),(x+32,y),(x,y+16),(x-32,y)],fill=fill,outline=outline)
for (c,r),v in sorted(cells.items(),key=lambda t:t[0][0]+t[0][1]): dia(c,r,COL[v],(0,0,0) if False else None)
# 路線
onp=set(path); taken=set(path); lots={}
for i,(c,r) in enumerate(path):
    dia(c,r,(70,70,80))
    if types[i] in ('property','chief'):
        for q in [(c-1,r),(c,r-1),(c+1,r),(c,r+1)]:
            if q in cells and q not in taken: taken.add(q); lots[i]=q; break
for i,q in lots.items(): dia(*q,(230,215,180) if types[i]=='property' else (240,240,240))
miss=[i for i in range(len(path)) if types[i] in('property','chief') and i not in lots]
for i,(c,r) in enumerate(path):
    x=(c-r)*32+ox; y=(c+r)*16+oy
    col=(255,255,255) if cells.get((c,r))==seq[i] else (255,90,90)
    d.text((x,y),str(i),fill=col,font=fs,anchor='mm')
# 區名
import collections
acc=collections.defaultdict(list)
for (c,r),v in cells.items(): acc[v].append(((c-r)*32+ox,(c+r)*16+oy))
for v,pts in acc.items():
    mx=sum(p[0] for p in pts)/len(pts); my=sum(p[1] for p in pts)/len(pts)
    d.text((mx,my),v[:-1],fill=(20,20,20),font=f,anchor='mm',stroke_width=3,stroke_fill=(255,255,255))
im.save(out); print('size',im.size,'lots missing',miss,'cells',len(cells))
