# -*- coding: utf-8 -*-
import io,sys,struct
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
import numpy as np
D="C:/Users/Shin/AppData/Local/Temp/claude/E--claude-session/59cae3bc-6439-4587-bb80-4dbe0c210404/scratchpad"
raw=open(D+"/vec_I.bin","rb").read()
print("len=%d 헤더16=%s"%(len(raw),raw[:16].hex()))
h=struct.unpack_from("<HHHHHHHH",raw,0)
print("u16헤더:",[hex(x) for x in h])
# 전체를 float로 보고 분포
body=raw[12:]
nf=len(body)//4
fl=np.frombuffer(body[:nf*4],dtype=np.float32)
print("float 개수=%d"%nf)
print("  범위 min=%.3f max=%.3f mean=%.3f"%(fl.min(),fl.max(),fl.mean()))
print("  [0,5]내 비율=%.2f, [-1,10]내=%.2f, NaN/inf=%d"%(((fl>=0)&(fl<=5)).mean(),((fl>=-1)&(fl<=10)).mean(),(~np.isfinite(fl)).sum()))
# 처음 40개 float
print("  처음 40 float:", " ".join("%.2f"%x for x in fl[:40]))
# 구조: 2개씩(x,y) 쌍인지, 값이 단조/반복인지
# 정수부 히스토그램
finite=fl[np.isfinite(fl)]
import collections
print("  정수부 분포:",collections.Counter(np.floor(np.clip(finite,-2,20)).astype(int)).most_common(8))
# 혹시 앞부분 float(좌표) 후 뒷부분 다른 데이터? 구간별 float유효율
for s in range(0,nf,nf//8 if nf>=8 else 1):
    seg=fl[s:s+200]
    print("  @float%d: min=%.2f max=%.2f valid[0,5]=%.2f"%(s,seg.min(),seg.max(),((seg>=0)&(seg<=5)).mean()))
