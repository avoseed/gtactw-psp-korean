# -*- coding: utf-8 -*-
"""ROM에 데이터삽입 + FAT재빌드. 검증A(끝패딩)·검증B(첫컨테이너 0x200확장).
부팅으로 순차스캔 여부 판별."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
SRC='gtactw_jp_KR_149on.nds'
raw0=bytearray(open(SRC,'rb').read())
CART=len(raw0)
fat_off=struct.unpack_from('<I',raw0,0x48)[0]
fat_size=struct.unpack_from('<I',raw0,0x4c)[0]
nfiles=fat_size//8
rsu=struct.unpack_from('<I',raw0,0x80)[0]
print('ROM 0x%x, rom_size_used 0x%x, files %d'%(CART,rsu,nfiles))

def insert(raw, P, data):
    N=len(data)
    new=bytearray(raw[:P])+bytes(data)+bytearray(raw[P:])
    for f in range(nfiles):
        so=fat_off+f*8; eo=so+4
        s=struct.unpack_from('<I',new,so)[0]
        e=struct.unpack_from('<I',new,eo)[0]
        if s>=P: struct.pack_into('<I',new,so,s+N)
        if e>=P: struct.pack_into('<I',new,eo,e+N)
    struct.pack_into('<I',new,0x80,struct.unpack_from('<I',new,0x80)[0]+N)
    tail=new[CART:CART+N]
    if all(b in (0x00,0xff) for b in tail):
        new=new[:CART]
    else:
        print('  warn: trim area not padding, file grows to 0x%x'%len(new))
    return new

allc=[]; pos=0
while True:
    i=raw0.find(b'DS_GXT',pos)
    if i<0: break
    pos=i+1
    if 0<struct.unpack_from('<H',raw0,i+6)[0]<=4000: allc.append(i)
allc=sorted(set(allc))
f194e=struct.unpack_from('<I',raw0,fat_off+194*8+4)[0]

# 검증A
A=insert(raw0, f194e, b'\x00'*0x200)
open('gtactw_expA.nds','wb').write(bytes(A))
na0=struct.unpack_from('<I',A,fat_off+194*8)[0]
na1=struct.unpack_from('<I',A,fat_off+194*8+4)[0]
print('\n[A] 194 FAT 0x%x~0x%x (expect end 0x%x %s)'%(na0,na1,f194e+0x200,'OK' if na1==f194e+0x200 else 'X'))
gxtA=A.find(b'DS_GXT')
print('    first DS_GXT 0x%x (orig 0x%x %s)'%(gxtA,allc[0],'unchanged' if gxtA==allc[0] else 'MOVED'))

# 검증B
raw=bytearray(raw0)
c0=allc[0]
n0=struct.unpack_from('<H',raw,c0+6)[0]
p=c0+8; laststart=None
for _ in range(n0):
    laststart=p; ln=struct.unpack_from('<H',raw,p)[0]; p+=2+2*ln
c0end=p
lastlen=struct.unpack_from('<H',raw,laststart)[0]
ADD=256
struct.pack_into('<H',raw,laststart,lastlen+ADD)
B=insert(raw, c0end, struct.pack('<%dH'%ADD,*([0x20]*ADD)))
open('gtactw_expB.nds','wb').write(bytes(B))
c2_old=allc[1]; c2_new=B.find(b'DS_GXT',c0+1)
print('\n[B] c0 last-string len %d->%d (+512B)'%(lastlen,lastlen+ADD))
print('    2nd DS_GXT 0x%x -> 0x%x (expect 0x%x %s)'%(c2_old,c2_new,c2_old+0x200,'OK' if c2_new==c2_old+0x200 else 'X'))
print('    2nd 0x200-aligned: %s'%('OK' if c2_new%0x200==0 else 'no'))
print('    194 end 0x%x (orig+0x200=0x%x)'%(struct.unpack_from('<I',B,fat_off+194*8+4)[0],f194e+0x200))
print('\nbuilt: gtactw_expA.nds, gtactw_expB.nds')
