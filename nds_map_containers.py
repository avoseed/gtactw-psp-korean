# -*- coding: utf-8 -*-
"""매핑 v4 최종: 앵커→gap(15%)→gap(40%) 컨테이너 매핑 + 컨테이너 내 문자열 길이수열 LCS 정렬.
출력: nds_container_map.json { ji: {nds_off,nds_end,nstr,strmap:{nds_si:json_si}} }"""
import struct, json
raw=open(r'E:\claude session\gtactw_jp.nds','rb').read()
jp=json.load(open(r'E:\claude session\gxt_JP.json',encoding='utf-8'))
def parse(i):
    nstr=struct.unpack_from('<H',raw,i+6)[0]
    if nstr==0 or nstr>4000: return None
    p=i+8; ss=[]
    for _ in range(nstr):
        if p+2>len(raw): return None
        L=struct.unpack_from('<H',raw,p)[0]; p+=2
        if L>2000 or p+L*2>len(raw): return None
        ss.append(list(struct.unpack_from('<%dH'%L,raw,p))); p+=L*2
    return i,nstr,ss,p
nds=[]; pos=0
while True:
    i=raw.find(b'DS_GXT',pos)
    if i<0: break
    pos=i+1
    r=parse(i)
    if r: nds.append(r)
J=[c['nstr'] for c in jp]; N=[c[1] for c in nds]
n,m=len(J),len(N)

# 1) nstr LCS anchors
dp=[[0]*(m+1) for _ in range(n+1)]
for a in range(n-1,-1,-1):
    for b in range(m-1,-1,-1):
        dp[a][b]=dp[a+1][b+1]+1 if J[a]==N[b] else max(dp[a+1][b],dp[a][b+1])
mp={}; a=b=0
while a<n and b<m:
    if J[a]==N[b]: mp[a]=b; a+=1; b+=1
    elif dp[a+1][b]>=dp[a][b+1]: a+=1
    else: b+=1

def gaps(mp):
    anchors=sorted(mp.items()); segs=[]
    pj,pn=-1,-1
    for ji,ni in anchors+[(n,m)]:
        gj=[x for x in range(pj+1,ji) if x not in mp]
        gn=[x for x in range(pn+1,ni) if x not in mp.values()]
        if gj and gn: segs.append((gj,gn))
        pj,pn=ji,ni
    return segs

def align_seq(A,B,limf,skip=5):
    la,lb=len(A),len(B); INF=10**9
    cost=[[INF]*(lb+1) for _ in range(la+1)]
    back=[[None]*(lb+1) for _ in range(la+1)]
    cost[0][0]=0
    def c(x,y):
        d=abs(A[x]-B[y]); lim=max(2,int(limf*max(A[x],B[y],1)))
        return d if d<=lim else INF
    for x in range(la+1):
        for y in range(lb+1):
            if cost[x][y]==INF: continue
            if x<la and y<lb:
                cc=c(x,y)
                if cc<INF and cost[x][y]+cc<cost[x+1][y+1]:
                    cost[x+1][y+1]=cost[x][y]+cc; back[x+1][y+1]=('m',x,y)
            if x<la and cost[x][y]+skip<cost[x+1][y]:
                cost[x+1][y]=cost[x][y]+skip; back[x+1][y]=('a',x,y)
            if y<lb and cost[x][y]+skip<cost[x][y+1]:
                cost[x][y+1]=cost[x][y]+skip; back[x][y+1]=('b',x,y)
    pairs={}
    x,y=la,lb
    while (x>0 or y>0) and back[x][y]:
        t,px,py=back[x][y]
        if t=='m': pairs[px]=py
        x,y=px,py
    return pairs

for limf in (0.15,0.45):
    for gj,gn in gaps(mp):
        A=[J[x] for x in gj]; B=[N[x] for x in gn]
        r=align_seq(A,B,limf)
        for px,py in r.items(): mp[gj[px]]=gn[py]
# 강제 order-based: 남은 gap의 json/nds를 순서대로 1:1 (nds 전부 매칭 보장)
for gj,gn in gaps(mp):
    for k in range(min(len(gj),len(gn))):
        mp[gj[k]]=gn[k]
# 최종 폴백: 남은 미매핑 nds를 순서상 남은 json에 nstr근접 매칭
rem_n=[i for i in range(m) if i not in mp.values()]
rem_j=[i for i in range(n) if i not in mp]
for ni in rem_n:
    if not rem_j: break
    ji=min(rem_j,key=lambda x:abs(J[x]-N[ni]))
    mp[ji]=ni; rem_j.remove(ji)
print('total container matches:',len(mp))
um_n=[i for i in range(m) if i not in mp.values()]
print('unmatched nds:',[(hex(nds[i][0]),N[i]) for i in um_n])
print('unmatched json:',[(i,J[i]) for i in range(n) if i not in mp])

# 2) per-string alignment within each container (length-sequence)
out={}
tot_str=0; mapped_str=0
for ji,ni in sorted(mp.items()):
    jl=[len(s) for s in jp[ji]['strings']]
    nl=[len(s) for s in nds[ni][2]]
    if jl==nl:
        strmap={si:si for si in range(len(nl))}
    else:
        pairs=align_seq(jl,nl,0.35,skip=3)  # jsonidx->ndsidx
        strmap={}
        inv={py:px for px,py in pairs.items()}
        # fill: unmatched nds strings -> nearest anchor interpolation
        anchors=sorted(inv.items())
        for si in range(len(nl)):
            if si in inv: strmap[si]=inv[si]
            else:
                # linear guess from nearest anchors
                lo=[(a,b) for a,b in anchors if a<si]
                hi=[(a,b) for a,b in anchors if a>si]
                if lo and hi:
                    a0,b0=lo[-1]; a1,b1=hi[0]
                    t=(si-a0)/(a1-a0); guess=round(b0+t*(b1-b0))
                elif lo: guess=lo[-1][1]+(si-lo[-1][0])
                elif hi: guess=hi[0][1]-(hi[0][0]-si)
                else: guess=si
                strmap[si]=max(0,min(len(jl)-1,guess))
    tot_str+=len(nl); mapped_str+=sum(1 for a in strmap)
    out[str(ji)]={'nds_off':nds[ni][0],'nds_end':nds[ni][3],'nstr':nds[ni][1],
                  'nstr_json':jp[ji]['nstr'],
                  'strmap':{str(k):v for k,v in strmap.items()}}
print('containers saved:',len(out),' nds strings covered:',tot_str)
json.dump(out,open(r'E:\claude session\nds_container_map.json','w'))
