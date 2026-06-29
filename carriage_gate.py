#!/usr/bin/env python3
"""인코딩 운반 게이트 (METHODOLOGY §7-3, §5 '인코딩 운반').

새 한글 코드를 cmap에 신설할 때 다음과 충돌하지 않는지 정적으로 확인한다:
  - 개행 newline = 0x000a
  - 제어코드 control = 0xFFxx
  - 엔진 마스크: 런타임 룩업은 table[code & 0x3FFF] 이므로 0xFFxx 는 0x3Fxx 로 alias.

산출:
  (A) cmap 점유도: 0..0x3FFF 중 점유/빈 슬롯 수 = 신설 가능 예산.
  (B) 위험구역 점검: newline(0x000a), control alias(0x3F00..0x3FFF) 슬롯 상태.
  (C) 라이브 코퍼스 심볼 분포: 실제 GXT가 쓰는 코드 집합 — 신설 코드가 라이브 코드를
      덮어쓰지 않도록. 0xFFxx / 0x000a 사용 빈도도 집계.
  (D) 권고 신설 영역: 비어 있고(=JP 글리프 미사용) 위험구역 밖이며 라이브 코퍼스 미사용.
"""
import struct
from fontlib import load, toc_info
from gxt_roundtrip import gxt_decode, MAGIC

MASK = 0x3FFF
NEWLINE = 0x000a


def load_cmap():
    data = open('cmap_full.bin', 'rb').read()
    n = len(data) // 4
    recs = struct.unpack('<%dI' % n, data)
    return recs  # recs[code & 0x3FFF] = (offset<<16)|(flags<<8)|width


def corpus_symbols():
    """전 DS_GXT 서브파일의 모든 심볼 카운트."""
    rom, toc, wad, fat, nf, sto = load()
    hist = {}
    n_str = n_sub = 0
    for i in range(nf):
        try:
            off, size = toc_info(toc, sto, i)
        except struct.error:
            continue
        if off < 0 or off + size > len(wad) or size < 8:
            continue
        b = wad[off:off + size]
        if b[:6] != MAGIC:
            continue
        n_sub += 1
        strings, _, _ = gxt_decode(b)
        for s in strings:
            n_str += 1
            for sym in s:
                hist[sym] = hist.get(sym, 0) + 1
    return hist, n_sub, n_str


def main():
    recs = load_cmap()
    n = len(recs)
    occupied = [c for c in range(n) if recs[c]]
    free = [c for c in range(n) if not recs[c]]
    print('=== (A) cmap 점유도 (table[code & 0x3FFF], %d 슬롯) ===' % n)
    print('  점유(JP 글리프 매핑): %d' % len(occupied))
    print('  빈 슬롯(신설 가능 후보): %d' % len(free))

    print('\n=== (B) 위험구역 점검 ===')
    print('  newline 0x%04X -> slot 0x%04X : %s' % (
        NEWLINE, NEWLINE & MASK, 'OCCUPIED' if recs[NEWLINE & MASK] else 'free'))
    ctrl_alias = range(0xFF00 & MASK, (0xFFFF & MASK) + 1)  # 0x3F00..0x3FFF
    ctrl_occ = sum(1 for c in ctrl_alias if recs[c])
    print('  control 0xFF00..0xFFFF -> alias slots 0x%04X..0x%04X : %d/%d 점유'
          % (0xFF00 & MASK, 0xFFFF & MASK, ctrl_occ, len(list(ctrl_alias))))

    hist, n_sub, n_str = corpus_symbols()
    print('\n=== (C) 라이브 코퍼스 심볼 분포 (%d 서브파일, %d 문자열) ===' % (n_sub, n_str))
    used = set(hist)
    print('  고유 심볼 수: %d' % len(used))
    print('  심볼 코드 범위: 0x%04X .. 0x%04X' % (min(used), max(used)))
    nl = hist.get(NEWLINE, 0)
    ctrl_used = {c: hist[c] for c in hist if (c & 0xFF00) == 0xFF00}
    print('  newline 0x000a 등장: %d 회' % nl)
    print('  0xFFxx 제어코드 등장: %d 종 / %d 회  %s' % (
        len(ctrl_used), sum(ctrl_used.values()),
        '예: ' + ' '.join('0x%04X(%d)' % (c, ctrl_used[c]) for c in sorted(ctrl_used)[:8]) if ctrl_used else ''))
    # 코퍼스 코드가 마스크 충돌하는지 (서로 다른 두 코드가 같은 슬롯에 alias 되는가)
    slot_to_codes = {}
    for c in used:
        slot_to_codes.setdefault(c & MASK, set()).add(c)
    aliased = {s: cs for s, cs in slot_to_codes.items() if len(cs) > 1}
    print('  마스크 alias 충돌(같은 슬롯에 2+ 라이브 코드): %d 슬롯' % len(aliased))
    for s, cs in sorted(aliased.items())[:8]:
        print('     slot 0x%04X <- %s' % (s, ' '.join('0x%04X' % c for c in sorted(cs))))

    print('\n=== (D) 신설 권고 영역 ===')
    live_slots = {c & MASK for c in used}
    # 빈 cmap 슬롯 && 위험구역 밖 && 라이브 코퍼스 미사용
    danger = set(ctrl_alias) | {NEWLINE & MASK}
    safe = [c for c in free if c not in danger and c not in live_slots]
    print('  빈 && 위험구역밖 && 코퍼스미사용 슬롯: %d 개' % len(safe))
    if safe:
        # 연속 구간으로 요약
        runs = []
        a = safe[0]; p = safe[0]
        for c in safe[1:]:
            if c == p + 1:
                p = c
            else:
                runs.append((a, p)); a = c; p = c
        runs.append((a, p))
        big = sorted(runs, key=lambda r: r[1] - r[0], reverse=True)[:6]
        print('  최대 연속 구간(상위 6):')
        for a, b in big:
            print('     0x%04X..0x%04X (%d 슬롯)' % (a, b, b - a + 1))
        # 한글 KS X 1001 상용 2350자 수용 가능?
        print('  -> 총 안전 예산 %d 슬롯, KSX1001 상용 2350자 수용: %s'
              % (len(safe), 'OK' if len(safe) >= 2350 else 'FULL 한글엔 부족'))


if __name__ == '__main__':
    main()
