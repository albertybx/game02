import json, math, sys
import numpy as np
from PIL import Image, ImageDraw
S='/tmp/claude-0/-home-user-game02/7485ad38-a617-5993-b9e6-778895c89475/scratchpad'
d=json.load(open(S+'/twwork/taipei.json'))
NAMES=['中正區','萬華區','大同區','中山區','士林區','北投區','內湖區','松山區','南港區','信義區','文山區','大安區']
k=math.cos(math.radians(25.08))
def polys(g): return [g['coordinates'][0]] if g['type']=='Polygon' else [p[0] for p in g['coordinates']]
allp=[(lo*k,la) for x in d for p in polys(x['geom']) for lo,la in p]
x0=min(p[0] for p in allp); x1=max(p[0] for p in allp); y0=min(p[1] for p in allp); y1=max(p[1] for p in allp)
def build(Wpx, mag=0.0):
    sc=Wpx/(x1-x0); Hpx=(y1-y0)*sc
    # 中心放大：讓市中心小區變大（mag>0）
    cx,cy=Wpx*0.47,Hpx*0.62
    R=max(Wpx,Hpx)
    def warp(x,y):
        dx,dy=x-cx,y-cy; r=math.hypot(dx,dy)/R
        f=1+mag*math.exp(-(r/0.28)**2)
        return cx+dx*f, cy+dy*f
    img=Image.new('L',(int(Wpx)+1,int(Hpx)+1),0); dr=ImageDraw.Draw(img)
    for x in d:
        n=NAMES.index(x['name'])+1
        for p in polys(x['geom']):
            dr.polygon([warp((lo*k-x0)*sc,(y1-la)*sc) for lo,la in p],fill=n)
    lab=np.asarray(img)
    cells={}
    for c in range(-80,160):
        for r in range(-80,160):
            sx=(c-r)*64; sy=(c+r)*32
            if 0<=sx<lab.shape[1] and 0<=sy<lab.shape[0] and lab[int(sy),int(sx)]:
                cells[(c,r)]=NAMES[lab[int(sy),int(sx)]-1]
    return cells
if __name__=='__main__':
    for W in (1600,1800,2000):
        for m in (0,0.5,0.9):
            c=build(W,m); from collections import Counter; ct=Counter(c.values())
            print(W,m,len(c),[ct[n] for n in NAMES])
