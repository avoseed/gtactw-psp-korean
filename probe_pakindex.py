# -*- coding: utf-8 -*-
"""game.pak(파일#194) 내부 파일 오프셋 테이블 탐색.
196개 컨테이너 파일내오프(0x200정렬)가 어디 나열됐나. 찾으면 확장시 갱신대상."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
raw = open('gtactw_jp_KR_149on.nds', 'rb').read()
fat_off=struct.unpack_from('<I',raw,0x48)[0]
f194s=struct.unpack_from('<I',raw,fat_off+194*8)[0]
f194e=struct.unpack_from('<I',raw,fat_off+194*8+4)[0]

allc=[]; pos=0
while True:
    i=raw.find(b'DS_GXT',pos)
    if i<0: break
    pos=i+1
    if 0<struct.unpack_from('<H',raw,i+6)[0]<=4000: allc.append(i)
allc=sorted(set(allc))
# 파일내 오프셋들
cfo=[c-f194s for c in allc]
print('컨테이너 파일내오프 첫5:', [hex(x) for x in cfo[:5]], '... 총%d'%len(cfo))

# 각 컨테이너 파일내오프를 game.pak 앞부분(헤더영역 0~첫컨테이너)에서 검색
hdr_end=cfo[0]  # 0x234400
found={}
for k,fo in enumerate(cfo):
    pat=struct.pack('<I',fo)
    q=f194s
    while q<f194s+hdr_end:
        j=raw.find(pat,q)
        if j<0 or j>=f194s+hdr_end: break
        found.setdefault(k,[]).append(j-f194s)  # game.pak내 상대위치
        q=j+1
print('헤더영역서 오프셋발견된 컨테이너: %d/%d'%(len(found),len(cfo)))
# 발견 위치들이 한 테이블에 모여있나
locs=sorted(set(l for ls in found.values() for l in ls))
if locs:
    print('발견위치 범위 0x%x~0x%x, %d곳'%(locs[0],locs[-1],len(locs)))
    print('첫 20 위치:', [hex(x) for x in locs[:20]])

# 대안: 컨테이너 오프셋이 >>9(0x200단위) 인덱스로 저장? (fo/0x200)
print('\n0x200단위 인덱스로 검색:')
found2={}
for k,fo in enumerate(cfo):
    blk=fo>>9
    for width in (4,2):
        pat=struct.pack('<I' if width==4 else '<H', blk & (0xffffffff if width==4 else 0xffff))
        q=f194s
        while q<f194s+hdr_end:
            j=raw.find(pat,q)
            if j<0 or j>=f194s+hdr_end: break
            found2.setdefault((k,width),[]).append(j-f194s)
            q=j+1
    # 너무 흔하면(작은값) skip
cnt4=len(set(k for (k,w) in found2 if w==4))
cnt2=len(set(k for (k,w) in found2 if w==2))
print('0x200인덱스 4B발견 컨테이너 %d, 2B발견 %d'%(cnt4,cnt2))

# game.pak 헤더 레코드영역(헤더끝 이후) 구조 재확인 + 첫컨테이너 근처 game.pak내 배열
# 첫 컨테이너 직전에 아카이브 파일엔트리?
print('\n헤더끝(0x1fb4) 이후 레코드 32B×4:')
base=f194s+0x1fb4
for r in range(4):
    print('  +0x%x: %s'%(0x1fb4+r*16, raw[base+r*16:base+r*16+16].hex()))
# 이 레코드에서 4바이트값들이 0x200단위 증가하는 오프셋인가
recs=struct.unpack_from('<32I',raw,base)
print('레코드 LE32 첫16:', [hex(x) for x in recs[:16]])
