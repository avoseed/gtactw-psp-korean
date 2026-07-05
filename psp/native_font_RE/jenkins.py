# -*- coding: utf-8 -*-
import io,sys,struct
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
def jen(s):  # one-at-a-time
    h=0
    for c in s:
        h=(h+c)&0xffffffff; h=(h+(h<<10))&0xffffffff; h^=(h>>6)
    h=(h+(h<<3))&0xffffffff; h^=(h>>11); h=(h+(h<<15))&0xffffffff
    return h
def jen_lower(s): return jen(s.lower().encode())
toc=open(r"E:\claude session\jp\ROM.TOC","rb").read()
recs={}
for i in range(len(toc)//12):
    h,o,s=struct.unpack_from('<III',toc,i*12); recs[h]=(o,s)
names=["PSP_Hel12x12.bin","IPhone_Hel_16x16.bin","IPhone_Osaka_25x25.bin","Icons_font.bin","Osaka_30x30.bin"]
for nm in names:
    for variant,label in [(nm,"asis"),(nm.lower(),"lower"),(nm.upper(),"upper")]:
        h=jen(variant.encode())
        if h in recs:
            o,s=recs[h]; print("MATCH %-22s(%s) hash=%#010x off=%#x size=%#x"%(nm,label,h,o,s)); break
    else:
        print("no-match %-22s (asis hash=%#010x)"%(nm,jen(nm.encode())))
# 참조: 0x379d4db0 컨테이너가 무슨 이름인지 (역): 그냥 크기 표시
print("\n0x6e8a00 컨테이너 hash=0x379d4db0 -> off/size:",recs.get(0x379d4db0))
