import json,os,sys,random,math,collections
os.environ['BAL']='bal_1.json'
exec(open('net.py').read().split('# 畫')[0])
random.seed(int(sys.argv[1]))
st=(26,21); B=(31,16)
J=json.load(open('try.json'))
w=[[list(p) for p in J['w1']],[list(p) for p in J['w2']],[list(p) for p in J['w3']]]; f=[J['f1'],J['f2'],J['f3']]
w[1][3]=[10,-1]; w[1][4]=[16,-1]; w[1][5]=[16,4]
init=json.loads(json.dumps(w))
TGT={'中正區':8,'萬華區':8,'大同區':8,'中山區':8,'士林區':12,'北投區':12,'內湖區':9,'松山區':0,'南港區':10,'信義區':9,'文山區':9,'大安區':9}
def build():
    o1=chain([st]+[tuple(p) for p in w[0]]+[A],f[0]); o2=chain([A]+[tuple(p) for p in w[1]]+[B],f[1]); o3=chain([B]+[tuple(p) for p in w[2]]+[st],f[2])
    return o1,o2,o3
def cost():
    o1,o2,o3=build(); P=o1+o2[1:]+o3[1:-1]; n=len(P)
    s=sum(300 for p in P if p not in cells)+300*(n-len(set(P)))
    ct=collections.Counter(cells.get(p) for p in set(P))
    s+=sum((ct[d]-t)**2*4 for d,t in TGT.items())
    for i in range(n):
        for j in range(i+3,n):
            if j-i>n-3: continue
            dd=abs(P[i][0]-P[j][0])+abs(P[i][1]-P[j][1])
            if dd<=1: s+=400
            elif dd==2 and j-i>3: s+=25
    # 保持使用者要的樣子：不要離初始轉折點太遠
    for g in range(3):
        for i,p in enumerate(w[g]): s+=2*(abs(p[0]-init[g][i][0])+abs(p[1]-init[g][i][1]))
    return s
cur=cost(); best=(cur,json.dumps(w)); T=40
for it in range(30000):
    g=random.randrange(3); i=random.randrange(len(w[g])); k=random.randrange(2); old=w[g][i][k]
    w[g][i][k]+=random.choice((-1,1)); c=cost()
    if c<=cur or random.random()<math.exp((cur-c)/T): cur=c
    else: w[g][i][k]=old
    if cur<best[0]: best=(cur,json.dumps(w))
    T=max(0.3,T*0.9997)
w=json.loads(best[1]); o1,o2,o3=build(); P=o1+o2[1:]+o3[1:-1]
ct=collections.Counter(cells.get(p) for p in set(P))
print('cost',best[0],'len',len(P),{d[:-1]:ct[d] for d in TGT})
json.dump({'w1':w[0],'w2':w[1],'w3':w[2],'f1':f[0],'f2':f[1],'f3':f[2]},open(f'b2_{sys.argv[1]}.json','w'))
