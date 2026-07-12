# -*- coding: utf-8 -*-
"""font_pak_rel(0x29f800) 4B 참조 4곳 정밀확인 + 주변구조."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
raw=open('gtactw_jp_KR_149on.nds','rb').read()
fat_off=struct.unpack_from('<I',raw,0x48)[0]
f194s=struct.unpack_from('<I',raw,fat_off+194*8)[0]
arm9_off=struct.unpack_from('<I',raw,0x20)[0]; arm9_sz=struct.unpack_from('<I',raw,0x2c)[0]
arm9_ram=struct.unpack_from('<I',raw,0x28)[0]
fpr=0x84ba00-f194s
print('font pak_rel = 0x%x'%fpr)
pat=struct.pack('<I',fpr)
hits=[]; q=0
while True:
    k=raw.find(pat,q)
    if k<0: break
    hits.append(k); q=k+1
print('4B 참조 %d곳: %s'%(len(hits),[hex(x) for x in hits]))
for h in hits:
    inA9=arm9_off<=h<arm9_off+arm9_sz
    ram=arm9_ram+(h-arm9_off) if inA9 else None
    print('\n0x%x %s%s align4=%s'%(h,'(ARM9 RAM0x%x)'%ram if ram else '(비ARM9)',
          '', h%4==0))
    print('  주변: %s [%s] %s'%(raw[h-12:h].hex(),raw[h:h+4].hex(),raw[h+4:h+16].hex()))
    # 앞뒤 4B 값들 (테이블이면 인접오프셋)
    vals=[struct.unpack_from('<I',raw,h+d)[0] for d in (-8,-4,0,4,8)]
    print('  인접LE32:', [hex(v) for v in vals])
    # 인접값이 다른 리소스 오프셋(컨테이너블록 0x234400 등)인가
    for v in vals:
        if v==0x234400: print('    -> 블록오프(0x234400) 인접!')
