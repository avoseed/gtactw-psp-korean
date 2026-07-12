# -*- coding: utf-8 -*-
"""ARM9 코드 리터럴풀에서 game.pak 리소스 오프셋(>>8) 수집.
폰트(0x29f8) 및 그 이후(>=0x29f8) 리터럴 = 확장시 갱신대상."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
raw=open('gtactw_jp_KR_149on.nds','rb').read()
fat_off=struct.unpack_from('<I',raw,0x48)[0]
f194s=struct.unpack_from('<I',raw,fat_off+194*8)[0]
f194e=struct.unpack_from('<I',raw,fat_off+194*8+4)[0]
paksz=f194e-f194s
arm9_off=struct.unpack_from('<I',raw,0x20)[0]; arm9_sz=struct.unpack_from('<I',raw,0x2c)[0]

# 컨테이너블록 오프셋(>>8)
blk_rel=0x7e0600-f194s  # 0x234400
blk_sh=blk_rel>>8       # 0x2344
font_sh=(0x84ba00-f194s)>>8  # 0x29f8
print('블록>>8=0x%x, 폰트>>8=0x%x, paksz>>8=0x%x'%(blk_sh,font_sh,paksz>>8))

# ARM9에서 4B값이 (>>8 오프셋으로) game.pak 0x100정렬 유효범위인 것 수집
# 실제오프셋 = v<<8, 0<=<paksz, 상위16비트=0 (즉 v<=0xffff)
from collections import Counter
lits={}  # value>>8 -> [위치들]
for a in range(arm9_off, arm9_off+arm9_sz-4, 4):
    v=struct.unpack_from('<I',raw,a)[0]
    if 0x2000<=v<=0x4900:  # 대략 game.pak 리소스 >>8 범위
        real=v<<8
        if real<paksz:
            lits.setdefault(v,[]).append(a)
# 값별 빈도
print('\n리소스오프셋(>>8) 후보 값별 (ARM9 리터럴):')
for v in sorted(lits):
    real=v<<8
    absx=f194s+real
    mark=''
    if v==blk_sh: mark='★블록'
    if v==font_sh: mark='★폰트'
    tag='>=폰트' if v>=font_sh else ''
    print('  0x%04x (실제0x%x 절대0x%x) x%d %s %s'%(v,real,absx,len(lits[v]),mark,tag))
# 폰트 이후(>=font_sh) 갱신대상 개수
upd=[v for v in lits if v>=font_sh]
updlocs=sum(len(lits[v]) for v in upd)
print('\n폰트이후(>=0x%x) 갱신대상: 값 %d종, 위치 %d곳'%(font_sh,len(upd),updlocs))
