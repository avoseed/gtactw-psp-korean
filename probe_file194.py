# -*- coding: utf-8 -*-
"""컨테이너 참조 구조 정밀 리버싱: 파일#194 헤더 + 컨테이너 오프셋 참조 위치.
목적: 확장 시 갱신해야 할 오프셋 참조(테이블/코드)를 찾는다."""
import struct, sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
raw = open('gtactw_jp_KR_149on.nds', 'rb').read()

# 컨테이너 목록
allc = []; pos = 0
while True:
    i = raw.find(b'DS_GXT', pos)
    if i < 0: break
    pos = i+1
    if 0 < struct.unpack_from('<H', raw, i+6)[0] <= 4000: allc.append(i)
allc = sorted(set(allc))
first, last = allc[0], allc[-1]
print('컨테이너 %d개, 0x%x~0x%x' % (len(allc), first, last))

# 파일 #194 (컨테이너 블록 포함)
fat_off = struct.unpack_from('<I', raw, 0x48)[0]
f194s = struct.unpack_from('<I', raw, fat_off+194*8)[0]
f194e = struct.unpack_from('<I', raw, fat_off+194*8+4)[0]
print('파일#194: 0x%x~0x%x (%d바이트)' % (f194s, f194e, f194e-f194s))
print('컨테이너 블록은 파일#194 내 오프셋 0x%x부터' % (first-f194s))

# 파일#194 헤더(첫 256바이트) — 인덱스 테이블 후보
print('\n파일#194 헤더 0x%x (첫 64바이트):' % f194s)
print(raw[f194s:f194s+64].hex())
# 헤더에 컨테이너 상대오프셋(off-first or off-f194s) 배열이 있나
allset = set(allc)
for basename, base in [('first', first), ('f194s', f194s)]:
    rels = [c-base for c in allc[:8]]
    for width in (4, 2):
        pat = b''.join(struct.pack('<I' if width == 4 else '<H', r & (0xffffffff if width==4 else 0xffff)) for r in rels)
        j = raw.find(pat)
        print('  %s상대 %dB배열: %s' % (basename, width, hex(j) if j >= 0 else '없음'))

# 컨테이너 오프셋 참조(절대 파일오프 + RAM추정) 정밀 검색
print('\n각 컨테이너 오프셋 절대참조(4B정렬) 분포:')
ref_locs = {}
for off in allc:
    for enc_name, val in [('file', off)]:
        pat = struct.pack('<I', val)
        p = 0
        while True:
            k = raw.find(pat, p)
            if k < 0: break
            if k % 4 == 0 and not (first <= k <= last):  # 컨테이너 블록 밖 참조만
                ref_locs.setdefault(off, []).append(k)
            p = k+1
cnt = sum(1 for o in allc if o in ref_locs)
print('  블록밖 4B정렬 참조되는 컨테이너: %d/%d' % (cnt, len(allc)))
# 참조 위치 클러스터
alll = sorted(set(l for ls in ref_locs.values() for l in ls))
if alll:
    print('  참조위치 범위 0x%x~0x%x, %d곳' % (alll[0], alll[-1], len(alll)))
    # 근접 클러스터(테이블 후보)
    clusters = []
    cur = [alll[0]]
    for x in alll[1:]:
        if x - cur[-1] <= 16: cur.append(x)
        else:
            if len(cur) >= 4: clusters.append((cur[0], cur[-1], len(cur)))
            cur = [x]
    if len(cur) >= 4: clusters.append((cur[0], cur[-1], len(cur)))
    print('  근접클러스터(>=4, 테이블후보):', [('0x%x-0x%x' % (a, b), n) for a, b, n in clusters[:8]])
