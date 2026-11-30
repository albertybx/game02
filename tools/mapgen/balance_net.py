import json, random, math, collections, sys
exec(open('net.py').read().split('# 畫')[0].split("for k,v in segs.items()")[0])  # 取得 cells、L、chain、A、B 等
random.seed(int(sys.argv[1]))
D=['中正區','萬華區','大同區','中山區','士林區','北投區','內湖區','松山區','南港區','信義區','文山區','大安區']
start=(26,21)
# 外圈轉折點（不含固定的起點、A、B）
w1=[[26,24],[21,24],[21,18],[20,18],[20,15],[19,15]]
w2=[[16,12],[16,6],[11,6],[11,-2],[14,-2],[14,1],[17,1],[17,6],[22,6],[22,4],[27,4],[27,10],[31,10]]
w3=[[31,19],[36,19],[36,24],[31,24],[31,21]]
f1=[False,True,False,True,False,True,False]; f2=[True,False]*7; f3=[False,True,False,True,False,True]
ws=[w1,w2,w3]; fs=[f1,f2,f3]
def build_path():
    o1=chain([start]+[tuple(p) for p in w1]+[A],f1)
    o2=chain([A]+[tuple(p) for p in w2]+[B],f2)
    o3=chain([B]+[tuple(p) for p in w3]+[start],f3)
    return o1,o2,o3
def cost():
    o1,o2,o3=build_path(); P=o1+o2[1:]+o3[1:-1]
    s=0; s+=sum(200 for p in P if p not in cells)
    s+=200*(len(P)-len(set(P)))
    ct=collections.Counter(cells.get(p) for p in set(P))
    short_ct=collections.Counter(cells.get(p) for p in short)
    for d in D:
        n=ct[d]+ (short_ct[d] if d=='松山區' else 0)
        s+=(n-9)**2*4
    s+=abs(len(P)-110)*3
    n=len(P)
    for i in range(n):
        for j in range(i+4,n):
            if j-i>n-4: continue
            dd=abs(P[i][0]-P[j][0])+abs(P[i][1]-P[j][1])
            if dd<=1: s+=300
            elif dd==2: s+=15
    return s
cur=cost(); best=(cur,json.dumps(ws)); T=50
for it in range(40000):
    g=random.randrange(3); i=random.randrange(len(ws[g])); k=random.randrange(2); old=ws[g][i][k]
    ws[g][i][k]+=random.choice((-1,1))
    c=cost()
    if c<=cur or random.random()<math.exp((cur-c)/T): cur=c
    else: ws[g][i][k]=old
    if cur<best[0]: best=(cur,json.dumps(ws))
    T=max(0.3,T*0.9998)
ws=json.loads(best[1]); w1,w2,w3=ws
o1,o2,o3=build_path(); P=o1+o2[1:]+o3[1:-1]
ct=collections.Counter(cells.get(p) for p in set(P))
print('cost',best[0],'len',len(P),{d[:-1]:ct[d] for d in D})
json.dump({'w1':w1,'w2':w2,'w3':w3},open(f'bal_{sys.argv[1]}.json','w'))
