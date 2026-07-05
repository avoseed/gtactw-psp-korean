# -*- coding: utf-8 -*-
import sys,io,zstandard
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
F=r"C:\Users\Shin\Documents\PPSSPP\PSP\PPSSPP_STATE\ULJM05604_1.01_0.ppst"
d=open(F,"rb").read()
comp=d[176:]
dctx=zstandard.ZstdDecompressor()
try:
    raw=dctx.decompress(comp)
except Exception as e:
    # 스트리밍(크기미지정)
    raw=dctx.stream_reader(io.BytesIO(comp)).read()
print("압축해제 크기=%d (%.1fMB)"%(len(raw),len(raw)/1e6))
out=r"C:\Users\Shin\AppData\Local\Temp\claude\E--claude-session\59cae3bc-6439-4587-bb80-4dbe0c210404\scratchpad\state_raw.bin"
open(out,"wb").write(raw)
print("saved",out)
# PSP 메인RAM(32MB=0x2000000) 청크 위치 추정: 32MB 연속 블록
import struct
# CChunkFileReader: 섹션들. 큰 32MB 블록 찾기 = RAM
N=len(raw); target=0x2000000
print("32MB 청크 후보(섹션헤더 'Memory'/'RAM' 문자열 근처):")
for kw in [b'Memory',b'RAM',b'main',b'Ram']:
    i=raw.find(kw)
    if 0<=i: print("  %r @%#x"%(kw,i))
