#!/usr/bin/env python3
"""PSP TOC 해독: {u32 idhash, u32 off, u32 size} × 2925. 이름해시로 폰트/텍스트 특정."""
import struct

toc = open('psp/ROM.TOC', 'rb').read()
wad = open('psp/ROM.WAD', 'rb').read()
assert len(toc) % 12 == 0, len(toc)
N = len(toc) // 12
ent = [struct.unpack_from('<III', toc, i * 12) for i in range(N)]
print('TOC entries: %d' % N)

# 검증: offset이 WAD 범위 내 & 정렬, DS_GXT 매칭 수
valid = [(h, o, s) for h, o, s in ent if 0 < o < len(wad) and 0 < s and o + s <= len(wad)]
gxt = sum(1 for h, o, s in valid if wad[o:o+6] == b'DS_GXT')
print('valid entries: %d   that point to DS_GXT: %d' % (len(valid), gxt))
print('sample entries:')
for h, o, s in ent[:6]:
    print('  hash=0x%08x off=0x%08x size=0x%-8x magic=%r' % (h, o, s, wad[o:o+6]))


def jk(s):
    if isinstance(s, str): s = s.encode()
    h = 0
    for c in s.upper():
        h = (h + c) & 0xFFFFFFFF; h = (h + (h << 10)) & 0xFFFFFFFF; h ^= (h >> 6)
    h = (h + (h << 3)) & 0xFFFFFFFF; h ^= (h >> 11); h = (h + (h << 15)) & 0xFFFFFFFF
    return h & 0xFFFFFFFF

hashmap = {}
for h, o, s in ent:
    hashmap.setdefault(h, []).append((o, s))
hashmap24 = {}
for h, o, s in ent:
    hashmap24.setdefault(h & 0xFFFFFF, []).append((o, s))

cands = ['gtafontjp', 'gtafonteu', 'gtafont', 'gtafonteng', 'font', 'fonteu', 'fontjp',
         'helv_16x16', 'helv', 'gtafont_eu', 'gtafonteur', 'dialogue', 'gxt', 'american',
         'english', 'fonts', 'gamefont', 'mainfont', 'gtafontfr', 'gtafontde']
print('\n이름 해시 매칭:')
for name in cands:
    h32 = jk(name)
    hit = hashmap.get(h32) or hashmap24.get(h32 & 0xFFFFFF)
    if hit:
        for o, s in hit:
            t, ng = struct.unpack_from('<HH', wad, o) if s >= 4 else (0, 0)
            print('  %-12s hash=0x%06x -> off=0x%x size=%d  (type=%d ng=%d magic=%r)' % (
                name, h32 & 0xFFFFFF, o, s, t, ng, wad[o:o+6]))

# 폰트류(type 1/2/3, 적당한 ng) 서브파일 전수 (TOC 기준, 신뢰도 높음)
print('\nTOC 기반 폰트형 서브파일 (type∈{1,2,3}, 50<=ng<=4000, size 합리적):')
fcount = 0
for h, o, s in valid:
    if s < 8 or s > 2_000_000:
        continue
    t, ng = struct.unpack_from('<HH', wad, o)
    if t in (1, 2, 3) and 50 <= ng <= 4000:
        # 레코드 영역이 size 안에 들어가는지(진짜 폰트면 4+ng*4 < size)
        if 4 + ng * 4 < s:
            fcount += 1
            if fcount <= 25:
                print('  hash=0x%08x off=0x%x size=%d type=%d ng=%d' % (h, o, s, t, ng))
print('  (%d font-like)' % fcount)
