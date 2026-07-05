#!/usr/bin/env python3
"""PSP판 ROM.WAD/ROM.TOC 구조 검증 — NDS 도구 이식 가능성 + 텍스트/폰트 존재 확인."""
import struct, collections

toc = open('psp/ROM.TOC', 'rb').read()
wad = open('psp/ROM.WAD', 'rb').read()
print('ROM.TOC %d bytes, ROM.WAD %d bytes' % (len(toc), len(wad)))

fat = struct.unpack_from('<I', toc, 0)[0]
nf = fat // 8
sto = fat + 8
print('fat=0x%x  nf(subfiles)=%d  sto=0x%x' % (fat, nf, sto))


def toc_info(i):
    eo = 4 + i * 8
    off = (struct.unpack_from('<I', toc, eo + 3)[0] & 0xFFFFFF) << 8
    sp = struct.unpack_from('<H', toc, eo + 6)[0] << 2
    if sto + sp + 4 > len(toc):
        return None
    size = struct.unpack_from('<I', toc, sto + sp)[0]
    return off, size


magics = collections.Counter()
gxt = []
fonts = []
samples = []
ok = 0
for i in range(nf):
    ti = toc_info(i)
    if not ti:
        continue
    off, size = ti
    if off < 0 or size <= 0 or off + size > len(wad) or size > len(wad):
        continue
    ok += 1
    b = wad[off:off + 16]
    m = b[:6]
    if b[:6] == b'DS_GXT':
        gxt.append((i, off, size))
    # 폰트 헤더 후보: u16 type, u16 numGlyphs (NDS gtafontjp = type2)
    if size >= 8:
        t, ng = struct.unpack_from('<HH', b, 0)
        if t in (1, 2, 3) and 50 <= ng <= 5000:
            fonts.append((i, off, size, t, ng))
    # 매직 통계(앞 4바이트 프린터블/공통)
    tag = bytes(c if 32 <= c < 127 else 0x2e for c in b[:4])
    magics[tag] += 1
    if len(samples) < 20:
        samples.append((i, off, size, b[:8].hex()))

print('\nvalid subfiles=%d' % ok)
print('DS_GXT subfiles=%d' % len(gxt))
for i, off, size in gxt[:8]:
    nstr = struct.unpack_from('<H', wad, off + 6)[0]
    print('   sub[%d] off=0x%x size=%d nstr=%d' % (i, off, size, nstr))
print('... (%d total DS_GXT)' % len(gxt))

print('\nfont-header candidates (type,numGlyphs)=%d' % len(fonts))
for i, off, size, t, ng in fonts[:15]:
    print('   sub[%d] off=0x%x size=%d type=%d nGlyphs=%d' % (i, off, size, t, ng))

print('\ntop 4-byte tags:')
for tag, c in magics.most_common(15):
    print('   %r : %d' % (tag, c))
