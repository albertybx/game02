import json,os,sys,collections
os.environ['BAL']='bal_1.json'
src=open('net.py').read().split('# 畫')[0]
exec(src)
st=(26,21)
def run(w1,f1,w2,f2,w3,f3,draw=None):
    global outer1,outer2,outer3
    outer1=chain([st]+w1+[A],f1); outer2=chain([A]+w2+[B],f2); outer3=chain([B]+w3+[st],f3)
    P=outer1+outer2[1:]+outer3[1:-1]
    ct=collections.Counter(cells.get(p) for p in dict.fromkeys(P))
    n=len(P); bad=[(P[i],P[j]) for i in range(n) for j in range(i+3,n) if (j-i)<n-3 and abs(P[i][0]-P[j][0])+abs(P[i][1]-P[j][1])<=1]
    near=[(P[i],P[j]) for i in range(n) for j in range(i+4,n) if (j-i)<n-4 and abs(P[i][0]-P[j][0])+abs(P[i][1]-P[j][1])==2]
    print('len',n,'off',[p for p in P if p not in cells],'dup',n-len(set(P)),'貼在一起',bad[:6],'只隔一格',len(near))
    print({k[:-1]:ct[k] for k in ['中正區','萬華區','大同區','中山區','士林區','北投區','內湖區','松山區','南港區','信義區','文山區','大安區']})
    return outer1,outer2,outer3
B=(31,16)
w1=[tuple(p) for p in [[24,25],[23,20],[20,20],[20,15],[19,14],[19,14]]]; f1=[False,True,False,True,False,True,False]
# 北投／士林：往上繞到北投頂端再下來
w2=[(14,12),(14,6),(10,6),(10,-2),(17,-2),(17,4),(23,4),(23,7),(29,7),(29,13),(36,13),(36,16)]
f2=[True,False,True,False,True,False,True,False,True,False,True,False,True]
w3=[(31,19),(37,19),(37,24),(33,24),(33,22),(29,22),(29,21)]
f3=[False,True,False,True,False,True,False,True]
run(w1,f1,w2,f2,w3,f3)
json.dump({'w1':w1,'w2':w2,'w3':w3,'f1':f1,'f2':f2,'f3':f3},open('try.json','w'))
