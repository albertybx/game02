# 範例：松山機場的組裝（2026-12-05）。建築圖先用 iso_fix.py 校正、量出牆腳三個角，再放到程式鋪的 2:1 地面上，最後擺小物件。
# 路徑是當時暫存資料夾的相對路徑，新建築照這個寫法改：地面格子用 assets/style6/ground 的地磚、P(u,v) 換算格子座標。
import json, numpy as np
from PIL import Image, ImageDraw
G='/home/user/game02/assets/style6/ground/'
grass=Image.open(G+'iso_grass.png').convert('RGBA'); road=Image.open(G+'iso_road.png').convert('RGBA'); plaza=Image.open(G+'iso_plaza.png').convert('RGBA')
N=8; L=np.array([14.,750.]); du=np.array([62.25,30.875]); dv=np.array([62.25,-30.875])
P=lambda u,v: L+u*du+v*dv
W,H=1024,1024
cv=Image.new('RGBA',(W,H),(0,0,0,0))
cw,ch=126,64
def tile(u,v,tex):
    c=P(u+0.5,v+0.5); t=tex.resize((cw,ch),Image.LANCZOS); cv.alpha_composite(t,(int(round(c[0]-cw/2)),int(round(c[1]-ch/2))))
u0,u1,v0=0.5,7.5,2.3
for s in range(0,2*N-1):
  for u in range(N):
    v=s-u if False else None
cells=[(u,v) for u in range(N) for v in range(N)]
cells.sort(key=lambda t:(t[0]-t[1], t[0]))   # 由後往前（畫面上到下）
for u,v in cells:
    if v>=5: tex=road            # 停機坪
    elif v>=2: tex=plaza if 1<=u<=7 else grass   # 建築底下的人行磚
    elif v>=1: tex=road          # 車道
    else: tex=plaza if 1<=u<=6 else grass        # 停車場
    if u==0 or u==N-1:
        if v<5: tex=grass
    tile(u,v,tex)
# 建築
b=Image.open('comp/bld_fix.png').convert('RGBA'); f=np.load('comp/foot.npy')
le=f[0:2]; bc=f[2:4]
s=(u1-u0)*np.hypot(*du)/np.hypot(*(bc-le))
bs=b.resize((round(b.width*s),round(b.height*s)),Image.LANCZOS)
tgt=P(u1,v0); off=tgt-bc*s
props=Image.open('comp/props_cut.png').convert('RGBA'); boxes=json.load(open('comp/props.json'))
def prop(i,w):
    y,x,ww,hh=boxes[i]; im=props.crop((x,y,x+ww,y+hh)); k=w/ww; return im.resize((max(1,round(ww*k)),max(1,round(hh*k))),Image.LANCZOS)
items=[]  # (sort_y, image, (u,v) 底部中心)
def put(i,w,u,v,layer):
    im=prop(i,w); items.append((layer,P(u,v)[1],im,P(u,v)))
# 停機坪的飛機（建築後面）
put(0,165,3.0,7.0,0); put(1,165,5.6,6.9,0)
# 車道上的計程車、巴士
put(2,52,2.2,1.6,2); put(3,52,3.3,1.6,2); put(5,74,4.8,1.6,2); put(4,52,6.3,1.4,2)
# 停車場的車
for k,(i,u) in enumerate([(6,1.7),(9,2.5),(10,3.3),(11,4.1),(6,4.9),(10,5.7)]): put(i,46,u+0.3,0.55,2)
# 樹、路燈、公車亭
for (u,v) in [(0.4,0.4),(0.45,1.5),(7.5,0.4),(7.7,1.4),(7.85,4.6),(7.85,3.6)]: put(7 if u<4 else 12,58,u,v,2 if v<v0 else 1)
put(14,24,1.5,0.95,2); put(15,24,6.5,0.95,2); put(16,60,6.9,1.1,2)
items.sort(key=lambda t:(t[0],t[1]))
def draw(im,p):
    cv.alpha_composite(im,(int(round(p[0]-im.width/2)),int(round(p[1]-im.height+3))))
for layer,y,im,p in items:
    if layer==0: draw(im,p)
cv.alpha_composite(bs,(int(round(off[0])),int(round(off[1]))))
for layer,y,im,p in items:
    if layer>0: draw(im,p)
cv.save('comp/airport_composed.png')
w=Image.new('RGBA',(W,H),(255,255,255,255)); w.alpha_composite(cv); w.convert('RGB').save('comp/airport_composed_white.png')
c=w.convert('RGB'); d=ImageDraw.Draw(c); d.polygon([(14,750),(512,503),(1010,750),(512,997)],outline=(255,0,0),width=3)
c.save('comp/airport_composed_guide.png'); print('ok', off, s)
