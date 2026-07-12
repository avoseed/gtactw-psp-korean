# -*- coding: utf-8 -*-
"""파일#194 내부 리소스 오프셋 테이블 탐색. 블록·문자맵 오프셋을 담은 위치.
+ 0x234400 정확위치 + DS_GXT 코드참조 + 폰트 시작."""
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
first=allc[0]
n=struct.unpack_from('<H',raw,allc[-1]+6)[0]; p=allc[-1]+8
for _ in range(n):
    ln=struct.unpack_from('<H',raw,p)[0]; p+=2+2*ln
block_end=p
fat_off=struct.unpack_from('<I',raw,0x48)[0]
f194s=struct.unpack_from('<I',raw,fat_off+194*8)[0]
f194e=struct.unpack_from('<I',raw,fat_off+194*8+4)[0]
arm9_off=struct.unpack_from('<I',raw,0x20)[0]
arm9_sz=struct.unpack_from('<I',raw,0x2c)[0]

# 알려진 파일내 오프셋
blk_fo=first-f194s
map_fo=0x84ba01-f194s
print('블록 파일내오프 0x%x, 문자맵 파일내오프 0x%x'%(blk_fo,map_fo))

def find_all(val,lo=0,hi=None,align=None):
    hi=hi if hi else len(raw)
    pat=struct.pack('<I',val&0xffffffff); out=[]; q=lo
    while q<hi:
        k=raw.find(pat,q)
        if k<0 or k>=hi: break
        if align is None or k%align==0: out.append(k)
        q=k+1
    return out

# 0x234400(블록오프) 전체위치
print('\n0x%x(블록오프) 4B정렬 전체위치:'%blk_fo, [hex(x) for x in find_all(blk_fo,align=4)][:12])
# 0x29f801은 홀수라 4B정렬 아님. 문자맵은 짝수단어? map_fo 확인
print('문자맵오프 0x%x (align4=%s)'%(map_fo,map_fo%4==0))
print('0x%x(문자맵오프) 전체위치:'%map_fo, [hex(x) for x in find_all(map_fo)][:12])

# 리소스테이블 후보: 블록오프와 문자맵오프가 가까이(수백B내) 함께 있는곳
blkpos=find_all(blk_fo,align=4)
for bp in blkpos:
    near=find_all(map_fo,bp-0x400,bp+0x400)
    if near:
        print('  리소스테이블후보 0x%x 근처에 문자맵오프도: %s'%(bp,[hex(x) for x in near]))
        print('    주변 64B: %s'%raw[bp-16:bp+48].hex())

# DS_GXT 매직이 코드(ARM9)나 파일#194헤더영역에 참조되나
gxt_all=[]; q=0
while True:
    k=raw.find(b'DS_GXT',q)
    if k<0: break
    gxt_all.append(k); q=k+1
in_a9=[h for h in gxt_all if arm9_off<=h<arm9_off+arm9_sz]
in_hdr=[h for h in gxt_all if f194s<=h<first]
print('\nDS_GXT 총 %d곳, ARM9내 %d, 파일194헤더영역(블록전) %d'%(len(gxt_all),len(in_a9),len(in_hdr)))
if in_a9: print('  ARM9내 DS_GXT:', [hex(x) for x in in_a9])

# "GXT" 부분문자열 코드참조 (파서가 매직확인)
gxt3=[]; q=arm9_off
while q<arm9_off+arm9_sz:
    k=raw.find(b'GXT',q)
    if k<0 or k>=arm9_off+arm9_sz: break
    gxt3.append(k); q=k+1
print('ARM9내 "GXT" 문자열:', [hex(x) for x in gxt3][:8])

# 블록~문자맵 사이(폰트 등) 구조: 블록끝 뒤 문자맵까지 뭐가 있나
print('\n블록끝 0x%x ~ 문자맵 0x84ba01 사이 %d바이트'%(block_end,0x84ba01-block_end))
