# -*- coding: utf-8 -*-
"""rec끝(0x970) ~ 첫글리프(0x1358) 사이 2536B 정체 규명.
가설1: 미사용 패딩/구 글리프 잔재 → rec 확장에 사용 가능
가설2: 부-폰트 rec테이블(off 단조증가) → 사용 불가
판정: BBH 단조성, off가 이 구간을 가리키는 자기완결성, 바이트 엔트로피."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
raw = open('gtactw_jp_KR_149on.nds', 'rb').read()
TCB = 0x7a3200
GAP_LO, GAP_HI = 0x970, 0x1358
g = raw[TCB+GAP_LO: TCB+GAP_HI]
print('gap [0x%x..0x%x) = %d bytes' % (GAP_LO, GAP_HI, len(g)))

# BBH로 읽어 단조성/자기참조 검사
ents = []
for i in range(0, len(g)-3, 4):
    w, fl, off = struct.unpack_from('<BBH', g, i)
    ents.append((GAP_LO + i, w, fl, off))
mono = sum(1 for a, b in zip(ents, ents[1:]) if b[3] >= a[3])
print('BBH 엔트리 %d개 중 off 비감소 %d개 (%.1f%%)' % (len(ents), mono, 100*mono/max(1,len(ents)-1)))
wok = sum(1 for _, w, fl, _ in ents if 1 <= w <= 17)
flok = sum(1 for _, w, fl, _ in ents if fl == 2)
print('  w가 1~17 범위: %d (%.1f%%) / fl==2: %d (%.1f%%)' % (wok, 100*wok/len(ents), flok, 100*flok/len(ents)))
# off들이 이 gap 내부를 가리키나? (자기완결 부-폰트라면 off ∈ [GAP_LO, GAP_HI))
ing = sum(1 for _, _, _, off in ents if GAP_LO <= off < GAP_HI)
print('  off가 gap 내부(0x%x~0x%x)를 가리킴: %d / %d' % (GAP_LO, GAP_HI, ing, len(ents)))
print('  off 범위: 0x%x ~ 0x%x' % (min(e[3] for e in ents), max(e[3] for e in ents)))
print('  처음 8엔트리:', [('0x%x' % a, 'w%d' % w, 'fl%d' % fl, 'off0x%x' % o) for a, w, fl, o in ents[:8]])
print('  마지막 8엔트리:', [('0x%x' % a, 'w%d' % w, 'fl%d' % fl, 'off0x%x' % o) for a, w, fl, o in ents[-8:]])

# 엔트로피/0 비율 — 패딩이면 0 많음
zeros = g.count(0)
print('\n0바이트 비율: %d/%d = %.1f%%' % (zeros, len(g), 100*zeros/len(g)))
import collections
c = collections.Counter(g)
print('고유바이트 %d종, 최빈 5: %s' % (len(c), c.most_common(5)))

# 이 gap을 가리키는 rec(0~603)가 정말 없나 재확인 + 슬롯0
def xs(w): return 3 if w >= 16 else 0
ref = []
for s in range(604):
    w, fl, off = struct.unpack_from('<BBH', raw, TCB + s*4)
    ga = off - xs(w)
    if GAP_LO <= ga < GAP_HI: ref.append((s, w, off))
print('\n604 rec 중 glyph가 gap을 가리키는 슬롯: %d개 %s' % (len(ref), ref[:8]))
