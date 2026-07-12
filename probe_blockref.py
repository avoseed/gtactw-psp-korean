# -*- coding: utf-8 -*-
"""컨테이너 블록 위치/크기 참조를 ROM 전체·ARM9·오버레이에서 검색.
찾으면 블록을 이동/확장하고 참조를 갱신 가능."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
raw = open('gtactw_jp_KR_149on.nds', 'rb').read()

allc=[]; pos=0
while True:
    i=raw.find(b'DS_GXT',pos)
    if i<0: break
    pos=i+1
    if 0<struct.unpack_from('<H',raw,i+6)[0]<=4000: allc.append(i)
allc=sorted(set(allc))
first,last=allc[0],allc[-1]
# 마지막 컨테이너 끝
n=struct.unpack_from('<H',raw,last+6)[0]; p=last+8
for _ in range(n):
    ln=struct.unpack_from('<H',raw,p)[0]; p+=2+2*ln
block_end=p
print('블록 절대 0x%x~0x%x, 크기 0x%x'%(first,block_end,block_end-first))

# NDS 헤더
fat_off=struct.unpack_from('<I',raw,0x48)[0]
arm9_off=struct.unpack_from('<I',raw,0x20)[0]
arm9_ent=struct.unpack_from('<I',raw,0x24)[0]
arm9_ram=struct.unpack_from('<I',raw,0x28)[0]
arm9_sz=struct.unpack_from('<I',raw,0x2c)[0]
arm7_off=struct.unpack_from('<I',raw,0x30)[0]
ov9_off=struct.unpack_from('<I',raw,0x50)[0]
ov9_sz=struct.unpack_from('<I',raw,0x54)[0]
print('ARM9 파일 0x%x~0x%x, RAM 0x%x, 진입 0x%x'%(arm9_off,arm9_off+arm9_sz,arm9_ram,arm9_ent))
print('OV9 테이블 0x%x (%d바이트, %d오버레이)'%(ov9_off,ov9_sz,ov9_sz//32))

# 파일#194 정보
f194s=struct.unpack_from('<I',raw,fat_off+194*8)[0]
f194e=struct.unpack_from('<I',raw,fat_off+194*8+4)[0]
blk_in194=first-f194s
print('파일#194 0x%x~0x%x, 블록은 파일내오프 0x%x'%(f194s,f194e,blk_in194))

# 검색 대상값들 (블록위치/크기, 파일내오프셋, RAM추정)
targets={}
targets['블록절대off(0x%x)'%first]=first
targets['블록파일내off(0x%x)'%blk_in194]=blk_in194
targets['파일194절대(0x%x)'%f194s]=f194s
targets['블록크기(0x%x)'%(block_end-first)]=block_end-first
targets['블록크기올림0x200(0x%x)'%(((block_end-first+0x1ff)//0x200)*0x200)]=((block_end-first+0x1ff)//0x200)*0x200
# RAM 로드 추정: 파일#194가 RAM 어디 로드되는지 모름. 컨테이너수도
targets['컨테이너수(%d)'%len(allc)]=len(allc)

def search(val, label):
    pat4=struct.pack('<I',val&0xffffffff)
    pat2=struct.pack('<H',val&0xffff)
    hits4=[]; p=0
    while True:
        k=raw.find(pat4,p)
        if k<0: break
        if k%4==0: hits4.append(k)
        p=k+1
    # ARM9 영역 내 히트만 관심
    a9=[h for h in hits4 if arm9_off<=h<arm9_off+arm9_sz]
    ov=[h for h in hits4 if ov9_off<=h<ov9_off+ov9_sz]
    print('  %-28s 4B전체%d (ARM9내%d, OV9테이블내%d)'%(label,len(hits4),len(a9),len(ov)))
    if a9[:6]: print('      ARM9히트:', [hex(x) for x in a9[:6]])

print('\n블록 위치/크기 참조 검색:')
for label,val in targets.items():
    search(val,label)

# 오버레이 테이블에서 파일#194 관련 오버레이 찾기 (fileId==194?)
print('\n오버레이 테이블 스캔(파일ID 참조):')
nov=ov9_sz//32
for k in range(nov):
    e=ov9_off+k*32
    ovid=struct.unpack_from('<I',raw,e)[0]
    ram=struct.unpack_from('<I',raw,e+4)[0]
    sz=struct.unpack_from('<I',raw,e+8)[0]
    fid=struct.unpack_from('<I',raw,e+24)[0]
    if fid==194 or ovid==194:
        print('  OV%d: RAM0x%x sz0x%x fileId%d'%(ovid,ram,sz,fid))
print('(파일#194=대형데이터, 오버레이 아닐 가능성 높음. FAT직접로드 추정)')
