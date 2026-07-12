# -*- coding: utf-8 -*-
"""size table 사용현황 + 확장컨테이너 sp 전용성 + game.pak 끝 여유.
TOC 크기유지 + game.pak끝 확장 전략 설계용."""
import struct, sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import ndspy.rom
rom=ndspy.rom.NintendoDSRom.fromFile('gtactw_jp_KR_149on.nds')
toc=bytes(rom.files[193]); wad=bytes(rom.files[194])
fat=struct.unpack_from('<I',toc,0)[0]; nf=fat//8; sto=fat+8
raw=open('gtactw_jp_KR_149on.nds','rb').read()
fat_off=struct.unpack_from('<I',raw,0x48)[0]
f194s=struct.unpack_from('<I',raw,fat_off+194*8)[0]

res=[]
for i in range(nf):
    eo=4+i*8
    nh=struct.unpack_from('<I',toc,eo)[0]&0xFFFFFF
    off=(struct.unpack_from('<I',toc,eo+3)[0]&0xFFFFFF)<<8
    sp=struct.unpack_from('<H',toc,eo+6)[0]  # 슬롯 인덱스(<<2 전)
    size=struct.unpack_from('<I',toc,sto+(sp<<2))[0]
    res.append((i,nh,off,sp,size))

# size table 슬롯 수, 사용 현황
nslots=(len(toc)-sto)//4
used=set(r[3] for r in res)
print('size table: sto=0x%x, 슬롯 %d개, 사용 %d, 미사용 %d'%(sto,nslots,len(used),nslots-len(used)))
free=[s for s in range(nslots) if s not in used]
print('미사용 슬롯 %d개: %s%s'%(len(free),free[:20],'...' if len(free)>20 else ''))

# sp 공유 현황: 각 슬롯을 몇 리소스가 쓰나
from collections import Counter
spcount=Counter(r[3] for r in res)
shared=sum(1 for s,c in spcount.items() if c>1)
print('공유 슬롯(2+ 리소스) %d개, 전용 슬롯 %d개'%(shared,sum(1 for c in spcount.values() if c==1)))

# 컨테이너(DS_GXT) 중 크기별. 각 컨테이너 sp 전용성
cmap=json.load(open('nds_container_map.json',encoding='utf-8'))
off2ji={int(v['nds_off']): ji for ji,v in cmap.items()}
gxt=[r for r in res if wad[r[2]:r[2]+6]==b'DS_GXT']
print('\n컨테이너 %d개. sp 전용(1리소스만)인 것: %d'%(len(gxt),sum(1 for r in gxt if spcount[r[3]]==1)))
# 확장대상(34개 부족)의 sp 전용성 — off2ji로 매칭
exp=0; exp_dedicated=0
for r in gxt:
    ji=off2ji.get(f194s+r[2])
    if ji:
        pass
# game.pak 끝 여유(마지막 리소스 뒤 ~ wad끝)
maxend=max(r[2]+r[4] for r in res)
print('\ngame.pak: 마지막리소스끝 0x%x, wad크기 0x%x, 여유 0x%x'%(maxend,len(wad),len(wad)-maxend))
# game.pak 뒤 파일(192,195) 밀기는 검증A에서 OK. 확장분 = wad 끝에 추가.
print('=> 전략: 확장컨테이너를 wad끝(0x%x~)에 추가배치, TOC 오프셋/size in-place 갱신'%maxend)
print('   미사용 size슬롯 %d개로 확장컨테이너(34개) size 갱신 가능: %s'%(len(free),'OK' if len(free)>=34 else '부족→슬롯재활용필요'))
