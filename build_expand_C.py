# -*- coding: utf-8 -*-
"""검증C: 컨테이너는 전부 원위치, 폰트(문자맵)만 0x200 밀기.
정상=폰트 순차/자동(컨테이너밀림이 B의 원인), hang=폰트 절대오프셋참조."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
raw0=bytearray(open('gtactw_jp_KR_149on.nds','rb').read())
CART=len(raw0)
fat_off=struct.unpack_from('<I',raw0,0x48)[0]
nfiles=struct.unpack_from('<I',raw0,0x4c)[0]//8

def insert(raw,P,data):
    N=len(data)
    new=bytearray(raw[:P])+bytes(data)+bytearray(raw[P:])
    for f in range(nfiles):
        so=fat_off+f*8; eo=so+4
        s=struct.unpack_from('<I',new,so)[0]; e=struct.unpack_from('<I',new,eo)[0]
        if s>=P: struct.pack_into('<I',new,so,s+N)
        if e>=P: struct.pack_into('<I',new,eo,e+N)
    struct.pack_into('<I',new,0x80,struct.unpack_from('<I',new,0x80)[0]+N)
    if all(b in (0x00,0xff) for b in new[CART:CART+N]): new=new[:CART]
    return new

# 폰트(문자맵) 시작 = 0x84ba00 (0x200정렬 확인)
P=0x84ba00
assert P%0x200==0, 'not aligned'
# 확인: P앞은 컨테이너블록(불변), P부터 폰트
allc=[]; pos=0
while True:
    i=raw0.find(b'DS_GXT',pos)
    if i<0: break
    pos=i+1
    if 0<struct.unpack_from('<H',raw0,i+6)[0]<=4000: allc.append(i)
allc=sorted(set(allc))
print('마지막 컨테이너 0x%x, 폰트삽입점 P=0x%x'%(allc[-1],P))
print('P 주변: %s | %s'%(raw0[P-8:P].hex(),raw0[P:P+8].hex()))
C=insert(raw0,P,b'\x00'*0x200)
open('gtactw_expC.nds','wb').write(bytes(C))
# 컨테이너 위치 불변 확인
lastc_new=C.rfind(b'DS_GXT', 0, allc[-1]+0x100)
print('마지막 컨테이너 위치 불변: %s (0x%x)'%(lastc_new==allc[-1],lastc_new))
print('폰트 0x%x → 0x%x (+0x200)'%(P,P+0x200))
print('gtactw_expC.nds 생성: 컨테이너 원위치, 폰트만 0x200 밀기')
