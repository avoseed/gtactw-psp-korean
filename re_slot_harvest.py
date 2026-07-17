# -*- coding: utf-8 -*-
"""(1) 컨테이너 #663 rec테이블 실제 크기 M 추정(off 단조성 붕괴점 = glyph영역 시작).
(2) 현재 KR 빌드의 모든 DS_GXT 문자열이 실제 참조하는 title-font 슬롯 집계.
(3) rec범위 내 '미사용 슬롯' = 한글 확장에 쓸 수 있는 free 용량 산출."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
ROM = sys.argv[1] if len(sys.argv) > 1 else 'gtactw_jp_KR_149on.nds'
raw = open(ROM, 'rb').read()
TCB = 0x7a3200
CONT_END = 0x7a7ece
def xs(w): return 3 if w >= 16 else 0

# --- (1) rec테이블 실제 크기: off가 대체로 단조증가하다 급락/이상해지는 지점 ---
prev = -1; M = 0; breaks = 0
maxslot = (CONT_END - TCB)//4
for s in range(maxslot):
    w, fl, off = struct.unpack_from('<BBH', raw, TCB + s*4)
    # 유효 rec 휴리스틱: w in 1..17, fl==2(관측), off 증가추세
    if not (1 <= w <= 17):
        M = s; reason = 'w=%d @s%d' % (w, s); break
    if off < prev - 4:   # 큰 하락 = 테이블 끝(glyph데이터 오독 시작)
        M = s; reason = 'off하락 0x%x<0x%x @s%d' % (off, prev, s); break
    prev = off
else:
    M = maxslot; reason = '컨끝'
print('rec테이블 추정 크기 M = %d 슬롯 (중단: %s)' % (M, reason))
w0, fl0, off0 = struct.unpack_from('<BBH', raw, TCB + (M-1)*4)
print('  마지막 rec[%d]: w%d off0x%x -> glyph영역은 대략 0x%x부터' % (M-1, w0, off0, off0))
# glyph영역 시작 = 최소 gaddr (slot>0)
gmin = min(struct.unpack_from('<BBH', raw, TCB+s*4)[2] - xs(struct.unpack_from('<BBH', raw, TCB+s*4)[0]) for s in range(1, M))
print('  slot1~%d 최소 gaddr=0x%x (=glyph영역 시작 추정, rec테이블끝 M*4=0x%x)' % (M-1, gmin, M*4))

# --- (2) 문자열이 참조하는 슬롯 집계 ---
used = set(); pos = 0; ncont = 0
while True:
    i = raw.find(b'DS_GXT', pos)
    if i < 0: break
    pos = i + 1
    n = struct.unpack_from('<H', raw, i+6)[0]
    if not (0 < n <= 4000): continue
    p = i + 8; ok = True; local = set()
    for _ in range(n):
        if p+2 > len(raw): ok = False; break
        ln = struct.unpack_from('<H', raw, p)[0]; p += 2
        if ln > 3000 or p+ln*2 > len(raw): ok = False; break
        for k in range(ln):
            c = struct.unpack_from('<H', raw, p+2*k)[0]
            if c & 0x4000:
                slot = (c & 0x3fff) - 0x23
                if 0 <= slot < M: local.add(slot)
        p += ln*2
    if ok:
        used |= local; ncont += 1
print('\nDS_GXT 컨테이너 %d개 스캔, 참조된 title슬롯 %d개' % (ncont, len(used)))
if used:
    print('  참조 슬롯 범위: %d ~ %d' % (min(used), max(used)))

# --- (3) 미사용 슬롯 = free ---
allslots = set(range(M))
free = sorted(allslots - used)
# slot0(space/특수) 제외
free = [s for s in free if s != 0]
print('\nrec범위(0~%d) 미사용 슬롯 = %d개 (한글 확장 가용 용량 후보)' % (M-1, len(free)))
# 구간별 분포
import itertools
def runs(xs):
    out=[];
    for k,g in itertools.groupby(enumerate(xs), lambda t:t[1]-t[0]):
        g=list(g); out.append((g[0][1], g[-1][1]))
    return out
r = runs(free)
print('  free 연속구간 %d개, 큰 구간 top8:' % len(r))
for a,b in sorted(r, key=lambda t:-(t[1]-t[0]))[:8]:
    print('    slot %d~%d (%d개, 코드 0x%x~0x%x)' % (a, b, b-a+1, 0x4023+a, 0x4023+b))
print('\n현재 valid_codes(300~603, 304개) 대비 추가 확보 가능 슬롯 = %d개' % (len([s for s in free if not (300<=s<=603)])))
