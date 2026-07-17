# -*- coding: utf-8 -*-
"""title폰트(파일오프 0x7a3200)를 담은 FAT 컨테이너 식별 + RAM base 역산.
RAM rec테이블 = 0x023adb20 (지난세션 GDB find 확정).
컨테이너-상대 오프셋 = 0x7a3200 - 컨테이너시작.  RAM base = 0x023adb20 - (그 상대오프).
"""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

raw = open('gtactw_jp_KR_149on.nds', 'rb').read()
TCB_FILE = 0x7a3200
FONT2     = 0x84ba00   # probe_fontref 대상(대사/다른폰트)
RAM_REC   = 0x023adb20 # GDB find 확정

# --- NDS 헤더 ---
arm9_off = struct.unpack_from('<I', raw, 0x20)[0]
arm9_ram = struct.unpack_from('<I', raw, 0x28)[0]
arm9_sz  = struct.unpack_from('<I', raw, 0x2c)[0]
arm7_off = struct.unpack_from('<I', raw, 0x30)[0]
fnt_off  = struct.unpack_from('<I', raw, 0x40)[0]
fnt_sz   = struct.unpack_from('<I', raw, 0x44)[0]
fat_off  = struct.unpack_from('<I', raw, 0x48)[0]
fat_sz   = struct.unpack_from('<I', raw, 0x4c)[0]
nfiles   = fat_sz // 8
print('ARM9: file 0x%x ram 0x%x sz 0x%x' % (arm9_off, arm9_ram, arm9_sz))
print('FAT: off 0x%x sz 0x%x (%d files)' % (fat_off, fat_sz, nfiles))

def container_of(target):
    for i in range(nfiles):
        s = struct.unpack_from('<I', raw, fat_off + i*8)[0]
        e = struct.unpack_from('<I', raw, fat_off + i*8 + 4)[0]
        if s <= target < e:
            return i, s, e
    return None, None, None

for name, tgt in (('title폰트 rec', TCB_FILE), ('폰트2(0x84ba00)', FONT2)):
    i, s, e = container_of(tgt)
    if i is None:
        print('\n%s (0x%x): FAT 파일 밖(ARM9/overlay/헤더 영역일 수 있음)' % (name, tgt))
        # ARM9 내부인가?
        if arm9_off <= tgt < arm9_off + arm9_sz:
            print('   -> ARM9 내부! RAM=0x%x' % (arm9_ram + (tgt - arm9_off)))
        continue
    rel = tgt - s
    print('\n%s (0x%x):' % (name, tgt))
    print('   FAT#%d  file[0x%x..0x%x] size=0x%x' % (i, s, e, e - s))
    print('   컨테이너-상대오프 = 0x%x' % rel)
    if tgt == TCB_FILE:
        base = RAM_REC - rel
        print('   => 이 컨테이너 RAM base 추정 = 0x%08x  (= RAM_REC 0x%x - rel 0x%x)' % (base, RAM_REC, rel))
        print('      (컨테이너 끝 RAM = 0x%08x)' % (base + (e - s)))
