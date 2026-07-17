# -*- coding: utf-8 -*-
"""game.pak TOC(#193) 파싱 → title폰트(pak-rel 0x1f7000) 담은 서브컨테이너 식별.
그 컨테이너의 RAM base 역산(rec테이블 RAM 0x023adb20 기준)."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

raw = open('gtactw_jp_KR_149on.nds', 'rb').read()
fat_off = struct.unpack_from('<I', raw, 0x48)[0]
f193s, f193e = struct.unpack_from('<II', raw, fat_off + 193*8)
f194s, f194e = struct.unpack_from('<II', raw, fat_off + 194*8)
toc = raw[f193s:f193e]
FONT_PAKREL = 0x1f7000          # title폰트 rec = pak-rel
FONT2_PAKREL = 0x29f800
RAM_REC = 0x023adb20

fat = struct.unpack_from('<I', toc, 0)[0]
nf = fat // 8
sto = fat + 8
nslots = (len(toc) - sto) // 4
print('game.pak: file[0x%x..0x%x] size=0x%x' % (f194s, f194e, f194e - f194s))
print('TOC(#193): %d엔트리, size테이블 %d슬롯 (sto=0x%x)' % (nf, nslots, sto))

conts = []
for i in range(nf):
    eo = 4 + i*8
    off = (struct.unpack_from('<I', toc, eo+3)[0] & 0xFFFFFF) << 8
    sp  = struct.unpack_from('<H', toc, eo+6)[0]
    size = struct.unpack_from('<I', toc, sto + (sp << 2))[0] if sp < nslots else 0
    conts.append((i, off, sp, size))

def find_cont(pakrel, label):
    print('\n=== %s (pak-rel 0x%x) 담은 컨테이너 ===' % (label, pakrel))
    hit = None
    for (i, off, sp, size) in conts:
        if off <= pakrel < off + size:
            hit = (i, off, sp, size); break
    if hit is None:
        # size=0인 엔트리도 많음 → off만으로 근사(가장 가까운 이전 off)
        cand = [(off, i, sp, size) for (i, off, sp, size) in conts if off <= pakrel]
        cand.sort()
        print('  정확매칭 없음. 직전 off 컨테이너들(끝5):')
        for off, i, sp, size in cand[-5:]:
            print('    #%d off=0x%x sp=%d size=0x%x  (rel이 이 안이면 wrap=0x%x)' % (i, off, sp, size, pakrel-off))
        return
    i, off, sp, size = hit
    rel_in_cont = pakrel - off
    print('  컨테이너 #%d: pak-off=0x%x size=0x%x sp=%d' % (i, off, size, sp))
    print('  컨테이너 내 오프셋 = 0x%x' % rel_in_cont)
    print('  파일오프 [0x%x..0x%x]' % (f194s+off, f194s+off+size))
    base = RAM_REC - rel_in_cont
    print('  => 컨테이너 RAM base = 0x%08x (끝 0x%08x, RAM크기 0x%x)' % (base, base+size, size))
    print('     매직: %s' % raw[f194s+off:f194s+off+16].hex())

find_cont(FONT_PAKREL, 'title폰트 rec')
find_cont(FONT2_PAKREL, '폰트2(0x84ba00)')

# title폰트 컨테이너 주변 매직 힌트: rec테이블 시작 원바이트
print('\nrec테이블 파일 0x%x 첫32B: %s' % (0x7a3200, raw[0x7a3200:0x7a3220].hex()))
