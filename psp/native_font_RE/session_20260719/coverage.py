# -*- coding: utf-8 -*-
# 전블록 vs GAME.PAK 평문 대조 + 타입/크기 통계
import sys,io,struct,json,zlib,collections
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
D=r"C:\Users\Shin\AppData\Local\Temp\claude\E--claude-session\63c83177-8043-4b57-a449-adf9605705ff\scratchpad"
pak=open(r"E:\claude session\psp\GAME.PAK","rb").read()
blob=open(D+r"\allblocks.bin","rb").read()
idx=json.load(open(D+r"\allblocks_idx.json"))
# PAK 내 10SA 평문 인덱스: (comp,dec,first32) -> [offsets]
pi=collections.defaultdict(list)
p=0
while True:
    i=pak.find(b'10SA',p)
    if i<0: break
    p=i+4
    c,d=struct.unpack_from('<II',pak,i+4)
    if 0<c<0x100000 and 0<d<0x1000000:
        pi[(c,d,pak[i+12:i+44])].append(i)
print("PAK 평문 10SA 인덱스:",sum(len(v) for v in pi.values()))
stats=collections.Counter(); found=0; miss=[]
tcnt=collections.Counter(); compsum=collections.Counter(); pakoffs={}
for ch,ptr,f4,fc,off,comp,dec in idx:
    if off<0: stats['dumpfail']+=1; continue
    b=blob[off:off+12+comp]
    key=(comp,dec,b[12:44])
    hit=pi.get(key)
    # 타입 판정
    try: raw=zlib.decompress(b[12:])
    except: raw=b''
    t='?'
    if len(raw)>=16:
        u32=struct.unpack_from('<I',raw,0)[0]
        if u32==4: t='bmp4'
        elif raw[8:20]==bytes.fromhex('000018000000000000000000') or (len(raw)>=12 and struct.unpack_from('<H',raw,10)[0] in (8,0x18,0x1a) and struct.unpack_from('<H',raw,0)[0]<0x20): t='vec'
        else: t='etc'
    tcnt[t]+=1
    if hit:
        found+=1; stats['found_'+t]+=1; pakoffs[ch]=hit[0]
    else:
        miss.append((ch,t,comp,dec)); stats['miss_'+t]+=1
print("PAK 평문 발견: %d / %d"%(found,len([1 for r in idx if r[4]>=0])))
print(dict(stats))
print("타입 분포:",dict(tcnt))
# 한자권(비 ASCII/기호) 중 found 비율과 comp 크기 분포
kj=[(ch,pakoffs.get(ch)) for ch,ptr,f4,fc,off,comp,dec in idx if off>=0 and ch>=0x600 and ch<0x10000]
kjf=[1 for _,o in kj if o is not None]
print("한자권(0x600~) %d개 중 PAK발견 %d"%(len(kj),len(kjf)))
comps=[comp for ch,ptr,f4,fc,off,comp,dec in idx if off>=0 and ch>=0x600 and ch<0x10000 and pakoffs.get(ch) is not None]
import numpy as np
a=np.array(comps)
if len(a): print("발견 한자권 comp: min=%d p25=%d med=%d p75=%d max=%d, >=400B: %d개, >=600B: %d개"%(a.min(),np.percentile(a,25),np.percentile(a,50),np.percentile(a,75),a.max(),(a>=400).sum(),(a>=600).sum()))
json.dump({hex(k):v for k,v in pakoffs.items()},open(D+r"\pakoffs.json","w"))
# 미발견 상세
mt=collections.Counter(t for _,t,_,_ in miss)
print("미발견 타입:",dict(mt),"예:",[(hex(c),t) for c,t,_,_ in miss[:10]])
