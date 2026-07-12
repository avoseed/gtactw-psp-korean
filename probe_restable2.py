# -*- coding: utf-8 -*-
"""0x170d3bc(블록오프 참조) 주변 = 리소스 오프셋 테이블인지. 블록/문자맵/폰트 오프셋 배열."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
raw = open('gtactw_jp_KR_149on.nds', 'rb').read()
fat_off=struct.unpack_from('<I',raw,0x48)[0]
f194s=struct.unpack_from('<I',raw,fat_off+194*8)[0]
f194e=struct.unpack_from('<I',raw,fat_off+194*8+4)[0]

loc=0x170d3bc
print('참조위치 0x%x 주변 128B:'%loc)
for r in range(loc-48,loc+80,16):
    marks=''
    print('  0x%x: %s'%(r,raw[r:r+16].hex()))
# 이 위치를 32비트 배열로 해석
print('\n0x%x부터 24개 LE32:'%(loc-32))
vals=struct.unpack_from('<24I',raw,loc-32)
for i,v in enumerate(vals):
    fo=v  # 파일내 오프셋으로 가정
    abss=f194s+v
    tag=''
    if v==0x234400: tag='<= 블록오프!'
    if 0<v<(f194e-f194s): tag+=' (파일194내 유효, 절대0x%x)'%abss
    print('  [%2d] +0x%x = 0x%08x %s'%(i,(loc-32)+i*4-loc,v,tag))

# 블록오프(0x234400)와 문자맵절대(0x84ba01)의 파일내오프(0x29f801) 사이 관계
# 문자맵 파일내오프가 이 테이블에 있나 (정렬 무관 근처검색)
mapfo=0x84ba01-f194s
print('\n문자맵 파일내오프 0x%x, 블록끝 파일내오프 0x%x'%(mapfo,0x84b8d6-f194s))
# 테이블 근처(±256B)에서 문자맵오프 검색
for delta in range(-256,256):
    a=loc+delta
    if a<0 or a+4>len(raw): continue
    v=struct.unpack_from('<I',raw,a)[0]
    if v==mapfo: print('  문자맵오프 발견 @0x%x (테이블+0x%x)'%(a,delta))
    if abs(v-mapfo)<0x2000 and v>0x234400 and v<(f194e-f194s):
        pass  # 근처값
# 이 참조가 코드 상수인지 데이터 테이블인지: 앞뒤가 다른 유효오프셋들인가
