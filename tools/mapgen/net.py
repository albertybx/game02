import json, collections
from PIL import Image, ImageDraw, ImageFont
S='/tmp/claude-0/-home-user-game02/7485ad38-a617-5993-b9e6-778895c89475/scratchpad'
cells={(c,r):v for c,r,v in json.load(open('cells1600.json'))}
# 萬華往左（畫面左邊＝ r 變大、c 變小）擴大，讓路線可以分開
for c in range(20,27):
    for r in range(22,27):
        if (c,r) not in cells and (c-r)>=-6: cells[(c,r)]='萬華區'
for c in range(19,22):
    for r in range(18,22):
        if (c,r) not in cells: cells[(c,r)]='萬華區' if r>=21 else '大同區'
# 補洞：從外面灌水，灌不到又不是陸地的格子 → 補成旁邊的區
cs=[c for c,r in cells]; rs=[r for c,r in cells]
c0,c1,r0,r1=min(cs)-1,max(cs)+1,min(rs)-1,max(rs)+1
out=set(); st=[(c0,r0)]
while st:
    c,r=st.pop()
    if c<c0 or c>c1 or r<r0 or r>r1 or (c,r) in out or (c,r) in cells: continue
    out.add((c,r)); st+= [(c+1,r),(c-1,r),(c,r+1),(c,r-1)]
for c in range(c0,c1+1):
    for r in range(r0,r1+1):
        if (c,r) not in cells and (c,r) not in out:
            nb=[cells[q] for q in [(c+1,r),(c-1,r),(c,r+1),(c,r-1)] if q in cells]
            cells[(c,r)]=nb[0] if nb else '中正區'
# 中正區往左（萬華那邊）多填幾格：萬華北半部改成中正
for (c,r),v in list(cells.items()):
    if v=='萬華區' and (r<=22 or (c>=24 and r<=23)) and c>=22: cells[(c,r)]='中正區'  # 道路左邊（c<22，靠大同那側）維持萬華
def L(a,b,cfirst=True):
    out=[]; c,r=a
    seq=[('c',b[0]),('r',b[1])] if cfirst else [('r',b[1]),('c',b[0])]
    for ax,t in seq:
        while (c if ax=='c' else r)!=t:
            out.append((c,r))
            if ax=='c': c+=1 if t>c else -1
            else: r+=1 if t>r else -1
    return out
def chain(pts,flags):
    p=[]
    for i in range(len(pts)-1): p+=L(pts[i],pts[i+1],flags[i])
    return p+[pts[-1]]
# 外圈：中正 → 萬華 → 大同 → 中山(路口A) → 士林 → 北投 → 士林東 → 內湖 → 南港 → 信義(路口B) → 文山 → 大安 → 中正
A=(19,12); B=(31,16)
outer1=chain([(26,21),(26,24),(21,24),(21,18),(20,18),(20,15),(19,15),A],[False,True,False,True,False,True,False])
outer2=chain([A,(16,12),(16,6),(11,6),(11,-2),(14,-2),(14,1),(17,1),(17,6),(22,6),(22,4),(27,4),(27,10),(31,10),B],[True,False,True,False,True,False,True,False,True,False,True,False,True,False])
outer3=chain([B,(31,19),(36,19),(36,24),(31,24),(31,21),(26,21)],[False,True,False,True,False,True])
# 市中心捷徑：中山(A) → 松山 → 信義(B)
short=chain([A,(23,12),(23,14),(28,14),(28,16),B],[True,False,True,False,True])
import os
if os.environ.get('BAL'):
    bw=json.load(open(os.environ['BAL']))
    st=(26,21)
    outer1=chain([st]+[tuple(p) for p in bw['w1']]+[A],bw.get('f1',[False,True,False,True,False,True,False]))
    outer2=chain([A]+[tuple(p) for p in bw['w2']]+[B],bw.get('f2',[True,False]*7))
    outer3=chain([B]+[tuple(p) for p in bw['w3']]+[st],bw.get('f3',[False,True,False,True,False,True]))
C=(34,20); Dj=(32,24)
short2=chain([C,(34,22),(32,22),Dj],[False,True,False])
segs={'信義—大安捷徑':short2,'外圈 中正→中山':outer1,'外圈 中山→北投→內湖→信義':outer2,'外圈 信義→文山→大安→中正':outer3,'市中心捷徑 中山→松山→信義':short}
for k,v in segs.items(): print(k,len(v)-1,'格', 'offland',sum(p not in cells for p in v))
allp=outer1+outer2[1:]+outer3[1:]
import itertools
P=allp
bad=[(P[i],P[j]) for i in range(len(P)) for j in range(i+4,len(P)) if abs(P[i][0]-P[j][0])+abs(P[i][1]-P[j][1])<=2 and not (i<3 and j>len(P)-4)]
print('太靠近的地方',bad[:10])
print('外圈總長',len(set(allp)),'重複',len(allp)-len(set(allp)),'捷徑走法總長',len(set(outer1+short[1:]+outer3[1:])))
json.dump({k:v for k,v in segs.items()},open('net.json','w'))
# 畫
COL={'中正區':(141,198,63),'萬華區':(90,140,60),'大同區':(247,148,29),'中山區':(247,204,29),'士林區':(245,190,145),'北投區':(237,148,113),'內湖區':(197,240,90),'松山區':(240,230,90),'南港區':(70,120,170),'信義區':(125,167,216),'文山區':(60,90,150),'大安區':(172,211,115)}
f=ImageFont.truetype(S+'/cubic.ttf',26); fs=ImageFont.truetype(S+'/cubic.ttf',20)
xs=[(c-r)*32 for c,r in cells]; ys=[(c+r)*16 for c,r in cells]; ox=-min(xs)+60; oy=-min(ys)+60
im=Image.new('RGB',(max(xs)-min(xs)+120,max(ys)-min(ys)+120),(90,150,200)); d=ImageDraw.Draw(im)
def dia(c,r,fill):
    x=(c-r)*32+ox; y=(c+r)*16+oy; d.polygon([(x,y-16),(x+32,y),(x,y+16),(x-32,y)],fill=fill)
for (c,r),v in sorted(cells.items(),key=lambda t:sum(t[0])): dia(c,r,COL[v])
for p in set(outer1+outer2+outer3): dia(*p,(70,70,80))
for p in set(short): dia(*p,(150,60,60))
for p in set(short2): dia(*p,(150,60,60))
for p in [A,B,C,Dj]: dia(*p,(255,230,0))
start=(26,21); dia(*start,(255,255,255))
acc=collections.defaultdict(list)
for (c,r),v in cells.items(): acc[v].append(((c-r)*32+ox,(c+r)*16+oy))
for v,pts in acc.items():
    mx=sum(p[0] for p in pts)/len(pts); my=sum(p[1] for p in pts)/len(pts)
    d.text((mx,my),v[:-1],fill=(20,20,20),font=f,anchor='mm',stroke_width=3,stroke_fill=(255,255,255))
for p,t in [(A,'路口A'),(B,'路口B'),(C,'路口C'),(Dj,'路口D'),(start,'起點')]:
    x=(p[0]-p[1])*32+ox; y=(p[0]+p[1])*16+oy; d.text((x,y-30),t,fill=(0,0,0),font=fs,anchor='mm',stroke_width=3,stroke_fill=(255,255,0))
im.save(S+'/net_draft.png'); print(im.size)

def count(segs_list):
    seen=set(); ct=collections.Counter()
    for seg in segs_list:
        for p in seg:
            if p in seen: continue
            seen.add(p); ct[cells.get(p,'?')]+=1
    return ct
co=count([outer1,outer2,outer3]); cs=count([short])
print('外圈每區格數', {k[:-1]:co[k] for k in ['中正區','萬華區','大同區','中山區','士林區','北投區','內湖區','松山區','南港區','信義區','文山區','大安區']})
print('捷徑每區格數', {k[:-1]:v for k,v in cs.items()})
