# -*- coding: utf-8 -*-
"""파일#194 헤더의 4050개 2바이트 인덱스 정체 규명. 전체 문자열수와 비교, 값 분포."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
raw = open('gtactw_jp_KR_149on.nds', 'rb').read()

allc=[]; pos=0
while True:
    i=raw.find(b'DS_GXT',pos)
    if i<0: break
    pos=i+1
    if 0<struct.unpack_from('<H',raw,i+6)[0]<=4000: allc.append(i)
allc=sorted(set(allc))
# 전체 문자열 수 합
tot_str=0; per=[]
for c in allc:
    n=struct.unpack_from('<H',raw,c+6)[0]
    tot_str+=n; per.append(n)
print('컨테이너 %d개, 전체 문자열수 합 %d'%(len(allc),tot_str))

fat_off=struct.unpack_from('<I',raw,0x48)[0]
f194s=struct.unpack_from('<I',raw,fat_off+194*8)[0]
w=struct.unpack_from('<4I',raw,f194s)
cnt1,cnt2,z,hdrsz=w
print('헤더: cnt1=%d(0x%x), cnt2=%d(0x%x), z=%d, hdrsz=%d(0x%x)'%(cnt1,cnt1,cnt2,cnt2,z,hdrsz,hdrsz))
print('16 + cnt1*2 = %d, hdrsz=%d %s'%(16+cnt1*2,hdrsz,'일치' if 16+cnt1*2==hdrsz else '불일치'))
print('cnt1(%d) vs 전체문자열(%d): 차 %d'%(cnt1,tot_str,cnt1-tot_str))

# 인덱스 배열 읽기
idx=list(struct.unpack_from('<%dH'%cnt1,raw,f194s+16))
print('인덱스 min %d max %d'%(min(idx),max(idx)))
# 값 분포 상위
from collections import Counter
cc=Counter(idx)
print('인덱스 값 상위:', cc.most_common(8))
# 인덱스가 증가하는 오프셋(누적)인가? 첫 30개
print('첫 30 인덱스:', idx[:30])
# 누적합이 뭔가와 맞나
print('인덱스 합 %d, 평균 %.1f'%(sum(idx),sum(idx)/len(idx)))
# hdrsz(0x1fb4) 이후가 문자맵? 그 위치
print('\n헤더끝(0x%x) 이후 데이터:'%(f194s+hdrsz))
print(raw[f194s+hdrsz:f194s+hdrsz+48].hex())
# cnt2(0x7c8=1992) 관련: 문자맵 글자수?
print('\n블록 뒤 문자맵 첫 몇개(0x84ba01):')
mp=struct.unpack_from('<24H',raw,0x84ba01)
print([hex(x) for x in mp])
