# -*- coding: utf-8 -*-
"""진짜 용량 계산: idx(메인폰트 rec-index) ↔ title슬롯(idx-0x23) 커플링 반영.
- idx<0x80 = ASCII 예약(메인폰트 파괴) → 사용불가
- title슬롯은 0..603만 존재(rec 604엔트리)
=> 실제 가용 title슬롯 = (free or 현재우리것) AND idx>=0x80 AND slot<604"""
import struct, sys, io, json, itertools
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, '.')
from nds_full_kr import font_base, BIAS

ROM = 'gtactw_jp_KR_149on.nds'
raw = open(ROM, 'rb').read()
fa = font_base(raw); cmapbase = fa + BIAS
n_recs = struct.unpack_from('<H', raw, fa+2)[0]
def rec(idx): return struct.unpack_from('<BBH', raw, cmapbase + idx*4)
print('메인폰트: font_base=0x%x cmapbase=0x%x n_recs=%d' % (fa, cmapbase, n_recs))

reserved = set(range(0, 0x80)) | {0xff00 & 0x3fff, 0xff0c & 0x3fff}
pool = [i for i in range(n_recs) if i not in reserved and rec(i)[0] == 10]
print('메인폰트 width10 pool(idx>=0x80): %d개  (idx %d~%d)' % (len(pool), min(pool), max(pool)))

# title 슬롯 사용현황 (문자열 참조) 재계산
TCB = 0x7a3200; N = 604
used = set(); pos = 0
while True:
    i = raw.find(b'DS_GXT', pos)
    if i < 0: break
    pos = i + 1
    n = struct.unpack_from('<H', raw, i+6)[0]
    if not (0 < n <= 4000): continue
    p = i + 8; ok = True; loc = set()
    for _ in range(n):
        if p+2 > len(raw): ok = False; break
        ln = struct.unpack_from('<H', raw, p)[0]; p += 2
        if ln > 3000 or p+ln*2 > len(raw): ok = False; break
        for k in range(ln):
            c = struct.unpack_from('<H', raw, p+2*k)[0]
            if c & 0x4000:
                s = (c & 0x3fff) - 0x23
                if 0 <= s < N: loc.add(s)
        p += ln*2
    if ok: used |= loc

valid = set(json.load(open('title_valid_codes.json')))
valid_slots = set((c & 0x3fff) - 0x23 for c in valid)
kr_slots = used & valid_slots          # 현재 한글이 점유(우리것 → 재사용 가능)
orig_slots = used - valid_slots        # 원본 글리프가 문자열에서 실사용 → 건드리면 안됨
free_slots = set(range(1, N)) - used

def idx_of(s): return s + 0x23
usable = lambda S: {s for s in S if idx_of(s) >= 0x80}

print('\n--- title 슬롯(0~603) 현황 ---')
print('문자열 참조 %d / 미참조(free) %d / slot0 제외' % (len(used), len(free_slots)))
print('  우리 한글 점유(valid&used): %d' % len(kr_slots))
print('  원본 글리프 실사용(건들면 안됨): %d' % len(orig_slots))
print('  free: %d' % len(free_slots))
print('\n--- idx>=0x80(ASCII 예약 회피) 필터 적용 ---')
print('  free 중 사용가능: %d  (idx<0x80로 버려짐: %d)' % (len(usable(free_slots)), len(free_slots)-len(usable(free_slots))))
print('  우리 한글 중 사용가능: %d' % len(usable(kr_slots)))
avail = usable(free_slots | kr_slots)
print('\n=> 실제 가용 title슬롯 총계 = %d' % len(avail))

need = 294 + 183   # 현 title_syllables 294 + 신규 183
print('   필요 = %d (현 294 + 신규 183)' % need)
print('   부족 = %d 슬롯' % (need - len(avail)))
print('\n(참고) free지만 ASCII예약이라 못쓰는 title슬롯 = %s ...' % sorted(s for s in free_slots if idx_of(s) < 0x80)[:12])
# 확장(경로B)시 필요한 신규 title슬롯 수 + 그 idx가 메인폰트에 있는지
short = need - len(avail)
print('\n[경로B] 신규 title슬롯 %d개 필요 → title rec를 604→%d 확장' % (short, 604 + short))
newidx = [604 + k + 0x23 for k in range(short)]
print('   신규 idx %d~%d, 메인폰트 n_recs=%d → %s' % (newidx[0], newidx[-1], n_recs,
      '메인폰트에 존재 OK' if newidx[-1] < n_recs else '★메인폰트 rec도 부족!'))
inpool = [i for i in newidx if i in set(pool)]
print('   그 중 메인 width10 pool 소속: %d개' % len(inpool))
