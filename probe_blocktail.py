# -*- coding: utf-8 -*-
"""블록 뒤 데이터 성격 + 파일#194 헤더 + 0x234400 위치. 블록 확장 안전성 판단."""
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
last=allc[-1]
n=struct.unpack_from('<H',raw,last+6)[0]; p=last+8
for _ in range(n):
    ln=struct.unpack_from('<H',raw,p)[0]; p+=2+2*ln
block_end=p
fat_off=struct.unpack_from('<I',raw,0x48)[0]
f194s=struct.unpack_from('<I',raw,fat_off+194*8)[0]
f194e=struct.unpack_from('<I',raw,fat_off+194*8+4)[0]

# 블록 뒤 데이터: 패딩 얼마, 그 다음 뭐가 오나
z=block_end
while z<len(raw) and raw[z] in (0x00,0xff): z+=1
print('블록끝 0x%x, 패딩 0x%x까지(%d바이트), 다음 데이터 시작 0x%x'%(block_end,z,z-block_end,z))
print('다음 데이터 64B: %s'%raw[z:z+64].hex())
# 다음 데이터가 또 DS_GXT? 다른 매직? ASCII?
nb=raw[z:z+16]
print('다음 데이터 ASCII: %r'%bytes(c if 32<=c<127 else 46 for c in nb))

# 파일#194 헤더 상세 파싱
print('\n파일#194 헤더 0x%x 첫 128B:'%f194s)
h=raw[f194s:f194s+128]
for r in range(0,128,16):
    print('  +0x%03x: %s'%(r,h[r:r+16].hex()))
# 첫 3개 워드를 여러 해석
w=struct.unpack_from('<8I',raw,f194s)
print('첫 8워드(LE32):', [hex(x) for x in w])

# 0x234400(블록의 파일내오프)이 파일#194 헤더영역에 있나
blk_in194=allc[0]-f194s
pat=struct.pack('<I',blk_in194)
hits=[]; q=f194s
while q<f194s+0x234400:
    k=raw.find(pat,q)
    if k<0 or k>=allc[0]: break
    hits.append(k); q=k+1
print('\n블록파일내오프 0x%x 를 파일#194 헤더영역에서 검색: %s'%(blk_in194,[hex(x) for x in hits[:10]]))
# 블록 절대오프(0x7e0600)도
pat2=struct.pack('<I',allc[0])
hits2=[]; q=f194s
while q<allc[0]:
    k=raw.find(pat2,q)
    if k<0 or k>=allc[0]: break
    hits2.append(k); q=k+1
print('블록절대오프 0x%x 를 파일#194 헤더영역에서 검색: %s'%(allc[0],[hex(x) for x in hits2[:10]]))

# 블록 직전 256B (블록 헤더 후보)
print('\n블록 직전 64B (0x%x~):'%(allc[0]-64))
print('  ',raw[allc[0]-64:allc[0]].hex())
