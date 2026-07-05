# -*- coding: utf-8 -*-
import io,sys,struct
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
WAD=open(r"E:\claude session\jp\ROM.WAD","rb").read()
o=0x6e8a00
ng,hgt=struct.unpack_from("<HH",WAD,o)
M=[struct.unpack_from("<HHH",WAD,o+4+i*6) for i in range(ng)]
xs=[m[1] for m in M]; ys=[m[2] for m in M]; ws=[m[0] for m in M]
maxxw=max(m[1]+m[0] for m in M); maxyh=max(m[2]+hgt for m in M)
print("ng=%d hgt=%d"%(ng,hgt))
print("x범위 %d..%d, y범위 %d..%d"%(min(xs),max(xs),min(ys),max(ys)))
print("소스시트 최소치수: W>=%d H>=%d"%(maxxw,maxyh))
print("y값 고유:",sorted(set(ys))[:40])
# y가 hgt(12) 배수인 '행' 구조인지
import collections
yc=collections.Counter(ys)
print("y별 글리프수(상위):",yc.most_common(8))
# 시트 후보크기: W=512, H=? 총 글리프폭 합 / 512
tot=sum(ws)
print("총 글리프폭합=%d -> 512폭이면 %d행분"%(tot,tot//512))
# 512x512 4bpp=131072, 512x512 8bpp=262144, 1bpp=32768
for W,name in [(512,"512"),(256,"256"),(1024,"1024")]:
    H=maxyh
    for bpp in [1,4,8]:
        print("  시트 %dx%d %dbpp = %d bytes"%(W,H,bpp,W*H*bpp//8))
