# -*- coding: utf-8 -*-
"""game.pak 확장 리패커. TOC(파일193) + wad(파일194) 재빌드.
무손실모드(--verify): 내용불변 재조립. 확장모드: 컨테이너 full번역 반영."""
import struct, sys, io, json, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import ndspy.rom

SRC='gtactw_jp_KR_149on.nds'
MODE='verify' if '--verify' in sys.argv else 'expand'
OUT=sys.argv[sys.argv.index('--out')+1] if '--out' in sys.argv else ('gtactw_pak_verify.nds' if MODE=='verify' else 'gtactw_pak_expand.nds')

rom=ndspy.rom.NintendoDSRom.fromFile(SRC)
toc=bytearray(rom.files[193]); wad=bytes(rom.files[194])
fat=struct.unpack_from('<I',toc,0)[0]; nf=fat//8; sto=fat+8

# TOC 파싱
res=[]
for i in range(nf):
    eo=4+i*8
    nh=struct.unpack_from('<I',toc,eo)[0]&0xFFFFFF
    off=(struct.unpack_from('<I',toc,eo+3)[0]&0xFFFFFF)<<8
    sp=struct.unpack_from('<H',toc,eo+6)[0]<<2
    size=struct.unpack_from('<I',toc,sto+sp)[0]
    res.append([i,nh,off,sp,size])
data={r[0]: bytearray(wad[r[2]:r[2]+r[4]]) for r in res}
print('리소스 %d, DS_GXT %d, MODE=%s'%(nf,sum(1 for r in res if data[r[0]][:6]==b'DS_GXT'),MODE))

changed=0
if MODE=='expand':
    # 컨테이너 full 번역 인코딩 반영
    from repack_lib import build_container_full, f194_base
    f194s=f194_base(rom)
    cmap=json.load(open('nds_container_map.json',encoding='utf-8'))
    # 절대오프 → ji 매핑
    off2ji={int(v['nds_off']): ji for ji,v in cmap.items()}
    for r in res:
        i,nh,off,sp,size=r
        if data[i][:6]!=b'DS_GXT': continue
        absoff=f194s+off
        ji=off2ji.get(absoff)
        if ji is None or ji=='149': continue  # 149 SKIP
        newd=build_container_full(ji,cmap[ji],data[i])
        if newd is not None and bytes(newd)!=bytes(data[i]):
            data[i]=bytearray(newd); changed+=1
    print('확장반영 컨테이너 %d개'%changed)

# 오프셋순 재배치 (0x200 정렬)
byoff=sorted(res,key=lambda r:r[2])
new_off={}; cur=0
for r in byoff:
    new_off[r[0]]=cur
    cur=(cur+len(data[r[0]])+0x1ff)&~0x1ff
# 끝 정렬(원본 wad 끝 0x1d4 패딩 유사)
wadlen=(cur+0x1ff)&~0x1ff
new_wad=bytearray(wadlen)
for r in byoff:
    i=r[0]; o=new_off[i]; d=data[i]
    new_wad[o:o+len(d)]=d

# TOC 재조립: 엔트리 오프셋 갱신 + size table 재구성(고유 sp)
new_toc=bytearray(toc[:sto])
size_tbl=bytearray()
for i in range(nf):
    eo=4+i*8
    no=new_off[i]>>8  # 24bit
    new_toc[eo+3]=no&0xff; new_toc[eo+4]=(no>>8)&0xff; new_toc[eo+5]=(no>>16)&0xff
    newsp=len(size_tbl)>>2
    struct.pack_into('<H',new_toc,eo+6,newsp)
    size_tbl+=struct.pack('<I',len(data[i]))
new_toc=new_toc[:sto]+size_tbl

# --- raw in-place 저장 (ndspy save는 secure area 손상 → 부팅 hang). 검증A 방식 ---
raw=bytearray(open(SRC,'rb').read())
CART=len(raw)
fat_off=struct.unpack_from('<I',raw,0x48)[0]
nfiles=struct.unpack_from('<I',raw,0x4c)[0]//8
def getfat(f): return (struct.unpack_from('<I',raw,fat_off+f*8)[0], struct.unpack_from('<I',raw,fat_off+f*8+4)[0])
def setfat(f,s,e): struct.pack_into('<II',raw,fat_off+f*8,s,e)

def replace_file(fidx, newdata):
    s,e=getfat(fidx)
    starts=sorted(getfat(f)[0] for f in range(nfiles))
    ns=min([st for st in starts if st>s], default=len(raw))  # 오프셋상 다음파일 시작=슬롯끝
    newpad=bytes(newdata)+b'\x00'*((-len(newdata))%0x200)
    diff=len(newpad)-(ns-s)
    raw[s:ns]=newpad
    for f in range(nfiles):
        fs,fe=getfat(f)
        if f==fidx:
            setfat(f, s, s+len(newdata))
        else:
            nfs=fs+diff if fs>=ns else fs
            nfe=fe+diff if fe>=ns else fe
            setfat(f,nfs,nfe)
    struct.pack_into('<I',raw,0x80,struct.unpack_from('<I',raw,0x80)[0]+diff)
    return diff

# 오프셋 뒤(194)부터 교체해야 앞(193) 위치 불변
d194=replace_file(194, new_wad)
d193=replace_file(193, new_toc)
# 카트리지 크기 유지: 뒤 패딩 트림(패딩이면)
if len(raw)>CART and all(b in (0,0xff) for b in raw[CART:]): raw=raw[:CART]
open(OUT,'wb').write(bytes(raw))
print('wad 0x%x→0x%x, TOC %d→%d, diff194=%d diff193=%d, ROM 0x%x→0x%x, 저장 %s'%(
    len(wad),len(new_wad),len(toc),len(new_toc),d194,d193,CART,len(raw),OUT))

# 무손실 검증: raw에서 재파싱
if MODE=='verify':
    t2s=getfat(193)[0]; t2=bytes(raw[t2s:t2s+len(new_toc)])
    w2s=getfat(194)[0]; w2=bytes(raw[w2s:w2s+len(new_wad)])
    fat2=struct.unpack_from('<I',t2,0)[0]; sto2=fat2+8
    ok=bad=0
    for i in range(nf):
        eo=4+i*8
        off2=(struct.unpack_from('<I',t2,eo+3)[0]&0xFFFFFF)<<8
        sp2=struct.unpack_from('<H',t2,eo+6)[0]<<2
        sz2=struct.unpack_from('<I',t2,sto2+sp2)[0]
        if bytes(w2[off2:off2+sz2])==bytes(data[i]): ok+=1
        else: bad+=1
    print('무손실 재파싱(raw): OK %d, 불일치 %d'%(ok,bad))
