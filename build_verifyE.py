# -*- coding: utf-8 -*-
"""검증E: 컨테이너 하나를 game.pak 끝으로 재배치(내용동일) + TOC 오프셋 in-place 갱신.
정상부팅=TOC가 유일참조(재배치자유→확장가능), hang=다른참조존재."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import ndspy.rom
SRC='gtactw_jp_KR_149on.nds'
rom=ndspy.rom.NintendoDSRom.fromFile(SRC)
toc=bytes(rom.files[193]); wad=bytes(rom.files[194])
fat=struct.unpack_from('<I',toc,0)[0]; nf=fat//8; sto=fat+8

res=[]
for i in range(nf):
    eo=4+i*8
    off=(struct.unpack_from('<I',toc,eo+3)[0]&0xFFFFFF)<<8
    sp=struct.unpack_from('<H',toc,eo+6)[0]
    size=struct.unpack_from('<I',toc,sto+(sp<<2))[0]
    res.append((i,off,sp,size))
from collections import Counter
spc=Counter(r[2] for r in res)
# DS_GXT + sp전용 컨테이너 하나 선택 (중간크기)
cand=[r for r in res if wad[r[1]:r[1]+6]==b'DS_GXT' and spc[r[2]]==1]
cand.sort(key=lambda r:r[3])
tgt=cand[len(cand)//2]  # 중간
i,off,sp,size=tgt
print('선택 컨테이너 i=%d off=0x%x size=0x%x sp=%d(전용)'%(i,off,size,sp))
cdata=wad[off:off+size]

# raw in-place: wad(#194) 끝에 컨테이너 추가 + TOC 오프셋 갱신
raw=bytearray(open(SRC,'rb').read())
CART=len(raw)
fat_off=struct.unpack_from('<I',raw,0x48)[0]
nfiles=struct.unpack_from('<I',raw,0x4c)[0]//8
f194s,f194e=struct.unpack_from('<II',raw,fat_off+194*8)
new_off_in_wad=(len(wad)+0x1ff)&~0x1ff  # wad끝 0x200정렬
add=new_off_in_wad+((len(cdata)+0x1ff)&~0x1ff) - len(wad)  # wad 증가분(0x200배수)
# wad 끝(f194 end)에 add바이트 삽입
P=f194e
ins=bytearray(add)
ins[new_off_in_wad-len(wad):new_off_in_wad-len(wad)+len(cdata)]=cdata
raw[P:P]=bytes(ins)
# FAT: 194.end +=add, off>=P 파일 +=add
for f in range(nfiles):
    s,e=struct.unpack_from('<II',raw,fat_off+f*8)
    if f==194: e+=add
    else:
        if s>=P: s+=add
        if e>=P: e+=add
    struct.pack_into('<II',raw,fat_off+f*8,s,e)
struct.pack_into('<I',raw,0x80,struct.unpack_from('<I',raw,0x80)[0]+add)
# TOC(#193) 엔트리 i 오프셋 갱신 (in-place, raw 내 TOC 위치)
t193s=struct.unpack_from('<I',raw,fat_off+193*8)[0]
eo=t193s+4+i*8
no=new_off_in_wad>>8
raw[eo+3]=no&0xff; raw[eo+4]=(no>>8)&0xff; raw[eo+5]=(no>>16)&0xff
# 카트리지 크기 유지 트림
if len(raw)>CART and all(b in (0,0xff) for b in raw[CART:]): raw=raw[:CART]
open('gtactw_verifyE.nds','wb').write(bytes(raw))
print('컨테이너 i=%d를 wad 0x%x→0x%x로 재배치, wad +0x%x, TOC오프갱신, 저장'%(i,off,new_off_in_wad,add))
print('부팅정상=TOC유일참조(확장가능!), hang=다른참조')
