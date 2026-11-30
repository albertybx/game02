import json, math, random, sys
import numpy as np
sys.path.insert(0,'/tmp/claude-0/-home-user-game02/7485ad38-a617-5993-b9e6-778895c89475/scratchpad/twwork')
from raster import build, NAMES
S='/tmp/claude-0/-home-user-game02/7485ad38-a617-5993-b9e6-778895c89475/scratchpad'
W=float(sys.argv[1]); MAG=float(sys.argv[2]); SEED=int(sys.argv[3]); WMIS=float(sys.argv[4]) if len(sys.argv)>4 else 10
cells=build(W,MAG); land=set(cells)
seq=json.load(open(S+'/twwork/seq.json'))['seq']; types=json.load(open(S+'/twwork/seq.json'))['types']
N=len(seq)
byd={n:[c for c,v in cells.items() if v==n] for n in NAMES}
cent={n:(np.mean([c for c,_ in byd[n]]),np.mean([r for _,r in byd[n]])) for n in NAMES}
random.seed(SEED)
# 每區 2 個轉折點，初始放在區中心附近
order=['中正區','萬華區','大同區','中山區','士林區','北投區','內湖區','松山區','南港區','信義區','文山區','大安區']
wps=[]
for n in order:
    pts=sorted(byd[n],key=lambda p:(p[0]-cent[n][0])**2+(p[1]-cent[n][1])**2)[:max(3,len(byd[n])//3)]
    for _ in range(2): wps.append(list(random.choice(pts)))
flags=[random.random()<0.5 for _ in wps]
def path_of(wps,flags):
    path=[]
    for i in range(len(wps)):
        a=wps[i]; b=wps[(i+1)%len(wps)]
        c,r=a
        if flags[i]:
            while c!=b[0]: path.append((c,r)); c+=1 if b[0]>c else -1
            while r!=b[1]: path.append((c,r)); r+=1 if b[1]>r else -1
        else:
            while r!=b[1]: path.append((c,r)); r+=1 if b[1]>r else -1
            while c!=b[0]: path.append((c,r)); c+=1 if b[0]>c else -1
    return path
def cost(path):
    L=len(path); s=abs(L-N)*60
    if L==0: return 1e9
    if len(set(path))<L: s+=300*(L-len(set(path)))
    s+=sum(150 for p in path if p not in land)
    P=np.array(path); D=np.abs(P[:,None,:]-P[None,:,:]).sum(2)
    idx=np.arange(L); gap=np.abs(idx[:,None]-idx[None,:]); gap=np.minimum(gap,L-gap)
    far=gap>3
    s+=((D<2)&far).sum()*60 + ((D==2)&far).sum()*6
    # 區對不上
    for i in range(min(L,N)):
        if cells.get(path[i])!=seq[i]: s+=WMIS
    taken=set(path); miss=0
    for i,(c,r) in enumerate(path[:N]):
        if types[i] in ('property','chief'):
            q=next((q for q in [(c-1,r),(c,r-1),(c+1,r),(c,r+1)] if q in land and q not in taken),None)
            if q is None: miss+=1
            else: taken.add(q)
    s+=miss*80
    return s
cur=path_of(wps,flags); cc=cost(cur); best=(cc,[w[:] for w in wps],flags[:])
T=200.0
for it in range(90000):
    i=random.randrange(len(wps)); old=(wps[i][:],flags[i])
    m=random.random()
    if m<0.8:
        wps[i][random.randrange(2)]+=random.choice((-1,1))
        if cells.get(tuple(wps[i]))!=order[i//2]: wps[i],flags[i]=old; continue
    else: flags[i]=not flags[i]
    p=path_of(wps,flags); c2=cost(p)
    if c2<=cc or random.random()<math.exp((cc-c2)/T): cc=c2
    else: wps[i],flags[i]=old
    if cc<best[0]: best=(cc,[w[:] for w in wps],flags[:])
    T=max(0.5,T*0.99985)
cc,wps,flags=best; path=path_of(wps,flags)
print('cost',cc,'len',len(path),'offland',sum(p not in land for p in path),'mismatch',sum(cells.get(path[i])!=seq[i] for i in range(min(len(path),N))))
json.dump({'W':W,'MAG':MAG,'path':path,'wps':wps,'flags':flags,'cells':[[c,r,v] for (c,r),v in cells.items()]},open(f'{S}/twwork/route3_{SEED}_{int(W)}_{int(MAG*10)}.json','w'))
