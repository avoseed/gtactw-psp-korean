# -*- coding: utf-8 -*-
"""game.pak(파일193 TOC + 파일194 데이터) 완전 파싱. 리소스 레이아웃·정렬·컨테이너 매칭.
무손실 재조립 가능성 검증 → 확장 리패커 기반."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import ndspy.rom
ROM='gtactw_jp_KR_149on.nds'
rom=ndspy.rom.NintendoDSRom.fromFile(ROM)
toc=bytes(rom.files[193]); wad=bytes(rom.files[194])
fat=struct.unpack_from('<I',toc,0)[0]; nf=fat//8; sto=fat+8
print('TOC크기 %d, fat=0x%x, 리소스수 nf=%d, sto=0x%x, wad크기 0x%x'%(len(toc),fat,nf,sto,len(wad)))

def toc_info(i):
    eo=4+i*8
    namehash=struct.unpack_from('<I',toc,eo)[0]&0xFFFFFF
    off=(struct.unpack_from('<I',toc,eo+3)[0]&0xFFFFFF)<<8
    sp=struct.unpack_from('<H',toc,eo+6)[0]<<2
    size=struct.unpack_from('<I',toc,sto+sp)[0]
    return namehash,off,sp,size

res=[]
for i in range(nf):
    nh,off,sp,size=toc_info(i)
    res.append((i,nh,off,sp,size))
# 오프셋순 정렬
byoff=sorted(res,key=lambda r:r[2])
print('\n오프셋순 첫 8 리소스:')
for i,nh,off,sp,size in byoff[:8]:
    magic=wad[off:off+6]
    print('  i=%d hash=0x%06x off=0x%x size=0x%x sp=0x%x magic=%r'%(i,nh,off,size,sp,magic[:6]))

# 컨테이너(DS_GXT) 개수 + 오프셋이 TOC와 매칭되나
gxt=[r for r in res if wad[r[2]:r[2]+6]==b'DS_GXT']
print('\nDS_GXT 리소스: %d개'%len(gxt))
# off 정렬 단위
al={}
for i,nh,off,sp,size in res:
    for a in (0x800,0x400,0x200,0x100):
        if off%a==0: al[a]=al.get(a,0)+1; break
print('오프셋 정렬분포:',{hex(k):v for k,v in sorted(al.items(),reverse=True)})

# 리소스간 갭(오프셋순): size와 다음off 차이
gaps=[]
for k in range(len(byoff)-1):
    _,_,off,_,size=byoff[k]
    noff=byoff[k+1][2]
    gaps.append(noff-(off+size))
neg=sum(1 for g in gaps if g<0)
print('리소스 갭: min%d max%d, 음수(겹침)%d'%(min(gaps),max(gaps),neg))

# 무손실 재조립 테스트: 리소스를 오프셋순으로, 각 size만큼, 사이 갭은 원본 패딩 유지
# (재배치 없이 원본 그대로 재조립하면 wad와 동일해야)
rebuilt=bytearray(wad)  # 원본복사(패딩포함) → 당연히 동일. 대신 구조검증만.
print('\n최대 오프셋 리소스 끝:', hex(max(off+size for _,_,off,_,size in res)), 'wad크기', hex(len(wad)))
# size table 위치/구조
maxsp=max(r[3] for r in res)
print('size table: sto=0x%x ~ 0x%x (최대sp=0x%x), TOC크기0x%x'%(sto,sto+maxsp+4,maxsp,len(toc)))
