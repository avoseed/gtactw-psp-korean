# -*- coding: utf-8 -*-
import struct, sys, io, json, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import ndspy.rom
a=json.load(open('kr_assign.json',encoding='utf-8')); rev={v:k for k,v in a.items()}
tr=json.load(open('translations.json',encoding='utf-8'))
cmap=json.load(open('nds_container_map.json',encoding='utf-8'))
slot_ov=json.load(open('nds_slot_override.json',encoding='utf-8'))
def dec(s):
    o=[]
    for c in s:
        if c==0x0a:o.append('\\n')
        elif c==0x20:o.append(' ')
        elif 0x21<=c<0x7f:o.append(chr(c))
        elif c in rev:o.append(rev[c])
        elif 0xa8<=c<=0xc3:o.append('■')
        else:o.append('<%04x>'%c)
    return ''.join(o)
def want(ji,nsi):
    if ji in slot_ov and str(nsi) in slot_ov[ji]: return slot_ov[ji][str(nsi)]
    sm=cmap[ji].get('strmap',{}); jsi=str(sm.get(str(nsi),nsi))
    return tr[ji].get(jsi,'')

base=ndspy.rom.NintendoDSRom.fromFile('gtactw_jp_KR_149on.nds')
btoc=bytes(base.files[193]); fat=struct.unpack_from('<I',btoc,0)[0]; nf=fat//8
raw=open('gtactw_jp_KR_149on.nds','rb').read()
f194s=struct.unpack_from('<I',raw,struct.unpack_from('<I',raw,0x48)[0]+194*8)[0]
off2ji={int(v['nds_off']):ji for ji,v in cmap.items()}
# c98의 리소스 i
for i in range(nf):
    eo=4+i*8; off=(struct.unpack_from('<I',btoc,eo+3)[0]&0xFFFFFF)<<8
    if off2ji.get(f194s+off)=='98':
        print('c98 = 리소스 i=%d, 원위치 wad off=0x%x'%(i,off)); c98i=i; break

ex=ndspy.rom.NintendoDSRom.fromFile('gtactw_jp_KR_149on_expand.nds')
etoc=bytes(ex.files[193]); ewad=bytes(ex.files[194])
efat=struct.unpack_from('<I',etoc,0)[0]; esto=efat+8
eo=4+c98i*8
eoff=(struct.unpack_from('<I',etoc,eo+3)[0]&0xFFFFFF)<<8
esp=struct.unpack_from('<H',etoc,eo+6)[0]<<2
esz=struct.unpack_from('<I',etoc,esto+esp)[0]
print('확장ROM c98: TOC off=0x%x size=0x%x (원위치0x%x면 미이동, wad끝이면 이동)'%(eoff,esz,off))
b=ewad[eoff:eoff+esz+4096]
print('magic=%r'%b[:6])
nstr=struct.unpack_from('<H',b,6)[0]; p=8
print('nstr=%d'%nstr)
for si in range(min(nstr,3)):
    ln=struct.unpack_from('<H',b,p)[0]; p+=2
    s=dec(list(struct.unpack_from('<%dH'%ln,b,p))); p+=2*ln
    print(' [%d] 롬: %r'%(si,s[:70]))
    print('      기대: %r'%want('98',si)[:70])
