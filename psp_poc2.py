#!/usr/bin/env python3
"""PSP 블록 PoC: 글자영역 글리프(idx 8..LAST)를 폭8 '가'로 재배치 덮어쓰기 → ISO 패치.
cmap 불필요: 영문 글자들이 화면에서 '가'로 바뀌면 한글 렌더링 확인(=PoC PASS)."""
import struct, shutil, sys
from dalmoori_extract import cols_of, measure_cell

ISO = 'Grand Theft Auto - Chinatown Wars (Europe) (PSP) (PSN).iso'
OUT = 'gtactw_psp_KRPOC.iso'
WAD_ISO = 0x19e40000
FONT = 0x423200
FONT_SIZE = 19247
LO, HI = 8, 220        # 덮을 글리프 인덱스 범위
NEWW = 8
CH = '가'

wad = open('psp/ROM.WAD', 'rb').read()
ng = struct.unpack_from('<H', wad, FONT + 2)[0]
off8 = struct.unpack_from('<BBH', wad, FONT + 4 + LO * 4)[2]
t, h = measure_cell()
ga = cols_of(CH, NEWW, t, h)[:NEWW]
print("'%s' cols:" % CH, ' '.join('%02x' % b for b in ga))

# 새 레이아웃: idx LO..HI-1, 각 폭8, off = off8 + 8*(idx-LO)
patches = []   # (wad_rel_offset, bytes)
for idx in range(LO, HI):
    noff = off8 + NEWW * (idx - LO)
    if FONT + noff + NEWW > FONT + FONT_SIZE:
        print('stop at idx %d (data full)' % idx); HI = idx; break
    # record {w, fl, off_lo, off_hi}
    patches.append((FONT + 4 + idx * 4, bytes([NEWW, 0x02, noff & 0xff, (noff >> 8) & 0xff])))
    # glyph data
    patches.append((FONT + noff, bytes(ga)))

print('patches: %d (idx %d..%d), data span 0x%x..0x%x' % (len(patches), LO, HI-1, off8, off8 + NEWW*(HI-LO)))

if sys.argv[1:2] == ['build']:
    print('copying %s -> %s (904MB)...' % (ISO, OUT))
    shutil.copyfile(ISO, OUT)
    f = open(OUT, 'r+b')
    for rel, data in patches:
        f.seek(WAD_ISO + rel); f.write(data)
    f.flush()
    # verify: re-read record[8] and its glyph
    f.seek(WAD_ISO + FONT + 4 + LO * 4); r = f.read(4)
    noff = r[2] | (r[3] << 8)
    f.seek(WAD_ISO + FONT + noff); g = list(f.read(NEWW))
    f.close()
    ok = (r[0] == NEWW and g == list(ga))
    print('verify idx%d: w=%d off=0x%x glyph=%s -> %s' % (LO, r[0], noff, ' '.join('%02x'%b for b in g), 'OK' if ok else 'FAIL'))
    print('wrote', OUT)
else:
    print('(dry run; add "build" to write ISO)')
