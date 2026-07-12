# -*- coding: utf-8 -*-
"""사망/체포 오버레이 원어 복원 (2026-07-12 사용자 요청): 사망!→WASTED!, 체포!→BUSTED!.
c149는 repack SKIP 컨테이너라 정본 in-place 재작성(용량 여유 8KB+ 확인).
슬롯: nds73(<ff03>사망!)→WASTED!, nds74/75(<ff09>체포!)→BUSTED!."""
import struct, json, io, sys
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
ROM='gtactw_jp_KR_149on.nds'
cmap=json.load(open('nds_container_map.json',encoding='utf-8'))
off=int(cmap['149']['nds_off']); ns=int(cmap['149']['nstr'])
raw=bytearray(open(ROM,'rb').read())
cap=raw.find(b'DS_GXT',off+1)-off
p=off+8; strs=[]
for i in range(ns):
    ln=struct.unpack_from('<H',raw,p)[0]; p+=2
    strs.append(list(struct.unpack_from('<%dH'%ln,raw,p))); p+=2*ln
old_end=p
def enc(prefix,word):
    return [prefix]+[ord(c) for c in word]
assert strs[73][:1]==[0xff03] and strs[74][:1]==[0xff09], (strs[73],strs[74])
strs[73]=enc(0xff03,'WASTED!')
strs[74]=enc(0xff09,'BUSTED!')
strs[75]=enc(0xff09,'BUSTED!')
buf=bytearray(b'DS_GXT'); buf+=struct.pack('<H',ns)
for s in strs:
    buf+=struct.pack('<H',len(s)); buf+=struct.pack('<%dH'%len(s),*s)
assert len(buf)<=cap, '용량 초과 %d>%d'%(len(buf),cap)
raw[off:off+len(buf)]=buf
for k in range(off+len(buf), off+cap): raw[k]=0
open(ROM,'wb').write(bytes(raw))
print('c149 in-place 재작성: %dB→%dB (cap %d), WASTED!/BUSTED! 반영'%(old_end-off,len(buf),cap))

tr=json.load(open('translations.json',encoding='utf-8'))
tr['149']['135']='<ff03>WASTED!'
tr['149']['136']='<ff09>BUSTED!'
json.dump(tr,open('translations.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('translations.json c149[135/136] 동기화')
