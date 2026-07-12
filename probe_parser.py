# -*- coding: utf-8 -*-
"""DS_GXT 매직 리터럴을 참조하는 파서코드 역추적. RAM포인터 검색 → 파싱루프 분석."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
raw = open('gtactw_jp_KR_149on.nds', 'rb').read()
arm9_off=struct.unpack_from('<I',raw,0x20)[0]
arm9_ram=struct.unpack_from('<I',raw,0x28)[0]
arm9_sz=struct.unpack_from('<I',raw,0x2c)[0]
print('ARM9 파일0x%x RAM0x%x sz0x%x'%(arm9_off,arm9_ram,arm9_sz))
def f2r(fo): return arm9_ram+(fo-arm9_off)

lit=0x15eb48
lit_ram=f2r(lit)
print('DS_GXT 리터럴 파일0x%x = RAM0x%x'%(lit,lit_ram))
def find_ptr(val):
    pat=struct.pack('<I',val); out=[]; q=arm9_off
    while q<arm9_off+arm9_sz:
        k=raw.find(pat,q)
        if k<0 or k>=arm9_off+arm9_sz: break
        if k%4==0: out.append(k)
        q=k+1
    return out
for off in range(0,8):
    ptrs=find_ptr(lit_ram-off)
    if ptrs:
        print('RAM0x%x(리터럴-%d) 참조 @파일:'%(lit_ram-off,off),[hex(x) for x in ptrs][:8])

print('\nDS_GXT 리터럴 주변 0x%x:'%lit)
print(' ',raw[lit-16:lit+32].hex())
print('  ASCII:',bytes(c if 32<=c<127 else 46 for c in raw[lit-8:lit+24]))

# 리터럴이 arm9 압축영역 밖 문자열풀인지, arm9_sz 재확인. 0x15eb48<0x17de18?
print('\n리터럴 0x%x < arm9끝 0x%x : %s'%(lit,arm9_off+arm9_sz,lit<arm9_off+arm9_sz))
# 0x200 정렬 상수(0xfffffe00 = ~0x1ff)가 arm9에 있나(정렬 마스크)
for name,val in [('~0x1ff마스크',0xfffffe00),('0x200',0x200)]:
    p=find_ptr(val)
    print('%s 상수 @arm9:'%name,[hex(x) for x in p][:6])
