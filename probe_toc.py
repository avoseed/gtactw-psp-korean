# -*- coding: utf-8 -*-
"""파일#193 TOC(리소스 디렉터리) 정밀분석. 컨테이너/폰트 오프셋 포함 여부 + 엔트리구조."""
import struct, sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
raw=open('gtactw_jp_KR_149on.nds','rb').read()
fat_off=struct.unpack_from('<I',raw,0x48)[0]
f193s=struct.unpack_from('<I',raw,fat_off+193*8)[0]
f193e=struct.unpack_from('<I',raw,fat_off+193*8+4)[0]
f194s=struct.unpack_from('<I',raw,fat_off+194*8)[0]
f194e=struct.unpack_from('<I',raw,fat_off+194*8+4)[0]
paksz=f194e-f194s
tocsz=f193e-f193s
print('파일#193 TOC 0x%x~0x%x (%d), 파일#194 0x%x paksz0x%x'%(f193s,f193e,tocsz,f194s,paksz))

# 컨테이너 목록 (game.pak상대)
allc=[]; pos=0
while True:
    i=raw.find(b'DS_GXT',pos)
    if i<0: break
    pos=i+1
    if 0<struct.unpack_from('<H',raw,i+6)[0]<=4000: allc.append(i)
allc=sorted(set(allc))
crel=set(c-f194s for c in allc)
font_rel=0x84ba00-f194s

# 8B 엔트리 파싱
n=tocsz//8
entries=[]
for i in range(n):
    off,b=struct.unpack_from('<II',raw,f193s+i*8)
    entries.append((off,b))
print('엔트리 %d개 (8B)'%n)
# 오프셋 정렬돼있나
offs=[e[0] for e in entries]
print('오프셋 단조증가: %s'%all(offs[i]<=offs[i+1] for i in range(len(offs)-1)))
print('첫 10 엔트리: ')
for i in range(10):
    off,b=entries[i]
    print('  [%d] off=0x%x b=0x%x (b=크기?다음-현재=0x%x)'%(i,off,b,offs[i+1]-off if i+1<n else 0))

# 컨테이너 블록 오프셋(0x234400)이 TOC에 있나
print('\n컨테이너블록 0x234400 in TOC:', 0x234400 in set(offs))
print('폰트 0x%x in TOC:'%font_rel, font_rel in set(offs))
# 각 컨테이너 오프셋이 TOC에 몇개 매칭
match=sum(1 for c in crel if c in set(offs))
print('컨테이너 오프셋 TOC매칭: %d/%d'%(match,len(crel)))
# 컨테이너블록 근처 엔트리
for i,(off,b) in enumerate(entries):
    if 0x234000<=off<=0x236000:
        print('  블록근처[%d] off=0x%x b=0x%x'%(i,off,b))
# 폰트 근처
for i,(off,b) in enumerate(entries):
    if abs(off-font_rel)<0x2000:
        print('  폰트근처[%d] off=0x%x b=0x%x'%(i,off,b))
