import struct, json
raw=open(r'E:\claude session\gtactw_jp.nds','rb').read()
jp=json.load(open(r'E:\claude session\gxt_JP.json',encoding='utf-8'))
def parse(i):
    nstr=struct.unpack_from('<H',raw,i+6)[0]
    if nstr==0 or nstr>4000: return None
    p=i+8; strings=[]
    for _ in range(nstr):
        if p+2>len(raw): return None
        L=struct.unpack_from('<H',raw,p)[0]; p+=2
        if L>2000 or p+L*2>len(raw): return None
        strings.append(list(struct.unpack_from('<%dH'%L,raw,p))); p+=L*2
    return i,nstr,strings,p
nds=[]; pos=0
while True:
    i=raw.find(b'DS_GXT',pos)
    if i<0: break
    pos=i+1
    r=parse(i)
    if r: nds.append(r)

J=[c['nstr'] for c in jp]
N=[c[1] for c in nds]
n,m=len(J),len(N)
dp=[[0]*(m+1) for _ in range(n+1)]
for a in range(n-1,-1,-1):
    for b in range(m-1,-1,-1):
        dp[a][b]=dp[a+1][b+1]+1 if J[a]==N[b] else max(dp[a+1][b],dp[a][b+1])
mapping={}; a=b=0
while a<n and b<m:
    if J[a]==N[b]: mapping[a]=b; a+=1; b+=1
    elif dp[a+1][b]>=dp[a][b+1]: a+=1
    else: b+=1
print('nstr-LCS matches:',len(mapping),'of',n)
unm=[i for i in range(n) if i not in mapping]
print('unmatched json:',len(unm),unm[:30])
# verify intro
print('json36 -> nds',mapping.get(36),'off',hex(nds[mapping[36]][0]) if 36 in mapping else None,
      'nstr',nds[mapping[36]][1] if 36 in mapping else None)
# check string-length consistency within matched containers
mismatch_len=0; total_str=0; match_str=0
for ji,ni in mapping.items():
    js=jp[ji]['strings']; ns=nds[ni][2]
    for si in range(min(len(js),len(ns))):
        total_str+=1
        if len(js[si])==len(ns[si]): match_str+=1
        else: mismatch_len+=1
print('within matched: strings=%d samelen=%d difflen=%d'%(total_str,match_str,mismatch_len))
out={str(ji):{'nds_off':nds[ni][0],'nds_end':nds[ni][3],'nstr':nds[ni][1]} for ji,ni in mapping.items()}
json.dump(out, open(r'E:\claude session\nds_container_map.json','w'))
print('saved map with',len(out),'entries; intro nstr89 ok=',36 in mapping and nds[mapping[36]][1]==89)
