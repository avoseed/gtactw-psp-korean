# -*- coding: utf-8 -*-
import io,sys,struct
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
WAD=open(r"E:\claude session\jp\ROM.WAD","rb").read()
toc=open(r"E:\claude session\jp\ROM.TOC","rb").read()
recs=[struct.unpack_from('<III',toc,i*12) for i in range(len(toc)//12)]
target=0x6e8a00
cont=None
for h,o,s in recs:
    if o<=target<o+s: cont=(h,o,s); break
print("0x6e8a00 포함 컨테이너: hash=%#x off=%#x size=%#x end=%#x"%(cont[0],cont[1],cont[2],cont[1]+cont[2]))
h,o,s=cont
blob=WAD[o:o+s]
print("컨테이너 첫 64B:",blob[:64].hex())
print("0x6e8a00은 컨테이너내 오프셋 %#x"%(target-o))
# 이 .bin 내부 구조 파싱: 메트릭스 헤더
mo=target-o
ng,hgt=struct.unpack_from("<HH",blob,mo)
print("메트릭스 @내부%#x: ng=%d hgt=%d"%(mo,ng,hgt))
metend=mo+4+ng*6
print("메트릭스 끝 내부오프=%#x, 이후 32B:",metend, blob[metend:metend+32].hex())
# 컨테이너 시작(0)~메트릭스(mo) 사이 = 헤더/다른데이터?
print("\n컨테이너 헤더영역(0~%#x) 첫부분:"%mo)
for r in range(0,min(mo,96),16):
    print("  +%04x: %s"%(r,blob[r:r+16].hex()))
# 컨테이너가 여러 .bin(위 파일명들)을 담는 아카이브인지 확인: 서브헤더 스캔
print("\n서브리소스 탐색: u16 ng 후보(500~2000)와 hgt(8~40)")
import struct as st
for p in range(0,min(s,0x400000),4):
    a,b=st.unpack_from("<HH",blob,p)
    if 500<=a<=2000 and b in (8,10,12,14,15,16,19,20,25,30):
        # 첫 엔트리가 (w,x,y) 형태로 그럴듯한지
        w,x,y=st.unpack_from("<HHH",blob,p+4)
        if w<64 and x<2048 and y<2048:
            print("  후보 @내부%#x (abs %#x): ng=%d hgt=%d 첫=(w%d,x%d,y%d)"%(p,o+p,a,b,w,x,y))
