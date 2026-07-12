# -*- coding: utf-8 -*-
"""ARM9 리소스 오프셋 테이블(0x16c07 근처) 전체 구조. game.pak상대 오프셋 배열 추출."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
raw=open('gtactw_jp_KR_149on.nds','rb').read()
fat_off=struct.unpack_from('<I',raw,0x48)[0]
f194s=struct.unpack_from('<I',raw,fat_off+194*8)[0]
f194e=struct.unpack_from('<I',raw,fat_off+194*8+4)[0]
paksz=f194e-f194s
arm9_ram=struct.unpack_from('<I',raw,0x28)[0]; arm9_off=struct.unpack_from('<I',raw,0x20)[0]

# 0x16c00 주변 넓게 LE32 배열 (4B정렬 기준 여러 시작offset 시도)
print('paksz=0x%x. 0x16b80~0x16d00 영역 LE32(4정렬):'%paksz)
for base in range(0x16b80,0x16d00,4):
    v=struct.unpack_from('<I',raw,base)[0]
    tag=''
    if 0<v<paksz: tag='<pak내 오프셋'
    if v==0x29f800: tag+=' ★폰트'
    if v==0x234400: tag+=' ★컨테이너블록'
    print('  0x%x: 0x%08x %s'%(base,v,tag))
