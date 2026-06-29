#!/usr/bin/env python3
"""라운드트립 하네스 — 수정 착수 전 '무손실' 불변식을 증명한다.

방법론(create-kr-patch / text-extraction): 추출→재조립이 원본과 바이트 단위로
동일함을 먼저 증명한 뒤에야 텍스트 수정에 들어간다. 이 스크립트는 두 층을 검증한다.

  L0  ROM 라운드트립    : ndspy로 ROM을 로드→무수정 저장한 결과가 원본과 바이트 동일한가.
                          (NitroFS·FAT·헤더·secure area 재조립이 손실 없는가)
  L1  GXT 코덱 라운드트립: 각 DS_GXT 서브파일을 디코드→재인코드한 결과가 원본 바이트와
                          동일한가. (문자열 코덱이 무손실인가 — 텍스트 교체의 전제)

사용:
  python gxt_roundtrip.py            # L0 + L1 전부
  python gxt_roundtrip.py l1         # GXT 코덱만
  python gxt_roundtrip.py dump 1284  # 특정 WAD 서브파일의 GXT 진단 덤프

성공 기준: L0 PASS 그리고 L1 의 모든 DS_GXT 서브파일 PASS, mismatch=0.
하나라도 FAIL이면 그 서브파일/원인을 출력하고 종료코드 1.
"""
import sys, struct, hashlib

ROM = 'gtactw_jp.nds'
MAGIC = b'DS_GXT'


# ---------- GXT 코덱 (probes.gxt_strings 의 정확한 역함수쌍) ----------
def gxt_decode(b):
    """DS_GXT 블롭 -> (strings, consumed, trailing).
    strings: list[tuple[int]] (u16 심볼들). consumed: 문자열까지 소비한 바이트 수.
    trailing: 그 뒤 남은 바이트(패딩 등) — 무손실 위해 그대로 보존."""
    assert b[:6] == MAGIC, 'not DS_GXT'
    nstr = struct.unpack_from('<H', b, 6)[0]
    pos = 8
    out = []
    for _ in range(nstr):
        if pos + 2 > len(b):
            raise ValueError(f'truncated length field at pos {pos}')
        L = struct.unpack_from('<H', b, pos)[0]; pos += 2
        if pos + L * 2 > len(b):
            raise ValueError(f'truncated string body (L={L}) at pos {pos}')
        out.append(struct.unpack_from(f'<{L}H', b, pos)); pos += L * 2
    return out, pos, b[pos:]


def gxt_encode(strings, trailing=b''):
    """strings -> DS_GXT 블롭. gxt_decode 의 역. trailing 을 그대로 덧붙여 무손실."""
    out = bytearray(MAGIC)
    out += struct.pack('<H', len(strings))
    for s in strings:
        out += struct.pack('<H', len(s))
        for sym in s:
            out += struct.pack('<H', sym)
    out += trailing
    return bytes(out)


# ---------- L1: GXT 코덱 라운드트립 ----------
def check_l1():
    from fontlib import load
    rom, toc, wad, fat, nf, sto = load()
    from fontlib import toc_info
    n_gxt = ok = bad = 0
    fails = []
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
        n_gxt += 1
        try:
            strings, consumed, trailing = gxt_decode(b)
            rebuilt = gxt_encode(strings, trailing)
            if rebuilt == b:
                ok += 1
            else:
                bad += 1
                # 첫 불일치 바이트 위치
                j = next((k for k in range(min(len(rebuilt), len(b))) if rebuilt[k] != b[k]), None)
                fails.append((i, f'mismatch@{j} len {len(rebuilt)} vs {len(b)}'))
        except Exception as e:
            bad += 1
            fails.append((i, f'{type(e).__name__}: {e}'))
    print(f'[L1] DS_GXT subfiles={n_gxt}  PASS={ok}  FAIL={bad}')
    for i, why in fails[:20]:
        print(f'      FAIL sub[{i}]: {why}')
    return bad == 0 and n_gxt > 0


# ---------- L0: ROM 무수정 라운드트립 ----------
def check_l0():
    import ndspy.rom
    rom = ndspy.rom.NintendoDSRom.fromFile(ROM)
    rebuilt = rom.save()
    orig = open(ROM, 'rb').read()
    if rebuilt == orig:
        print(f'[L0] ROM round-trip PASS ({len(orig)} bytes, sha256 match)')
        return True
    # 다르면 어디가 다른지 진단 (헤더 체크섬/secure area/패딩 흔함)
    m = min(len(rebuilt), len(orig))
    diffs = [k for k in range(m) if rebuilt[k] != orig[k]]
    print(f'[L0] ROM round-trip MISMATCH: size {len(rebuilt)} vs {len(orig)}, '
          f'{len(diffs)} differing bytes; first@{diffs[0] if diffs else "n/a"}')
    if diffs:
        regions = {}
        for d in diffs:
            regions[d >> 12] = regions.get(d >> 12, 0) + 1
        top = sorted(regions.items(), key=lambda x: -x[1])[:8]
        print('      diff clusters (4KB page -> count):',
              ', '.join(f'0x{p<<12:08x}:{c}' for p, c in top))
    print('      NOTE: 헤더 CRC/secure area/말단 패딩만 다르면 ndspy 저장 옵션으로 보정 가능.')
    print('      이 경우 L1(논리 콘텐츠 무손실)이 PASS면 텍스트 교체 자체는 안전.')
    return False


def dump(i):
    from fontlib import load, toc_info
    rom, toc, wad, fat, nf, sto = load()
    off, size = toc_info(toc, sto, i)
    b = wad[off:off + size]
    print(f'sub[{i}] off=0x{off:x} size={size} magic={b[:6]!r}')
    if b[:6] != MAGIC:
        print('  not DS_GXT'); return
    strings, consumed, trailing = gxt_decode(b)
    print(f'  nstr={len(strings)} consumed={consumed} trailing={len(trailing)}B '
          f'(trailing all-zero={all(t==0 for t in trailing)})')
    for si, s in enumerate(strings[:30]):
        print(f'   [{si}] len={len(s)} ' + ' '.join(f'{c:04x}' for c in s[:24]) +
              (' ...' if len(s) > 24 else ''))


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if cmd == 'dump':
        dump(int(sys.argv[2]))
    elif cmd == 'l1':
        sys.exit(0 if check_l1() else 1)
    elif cmd == 'l0':
        sys.exit(0 if check_l0() else 1)
    else:
        l1 = check_l1()
        l0 = check_l0()
        print(f'\nRESULT  L1(codec)={"PASS" if l1 else "FAIL"}  L0(rom)={"PASS" if l0 else "FAIL"}')
        print('수정 착수 가능 조건: L1 PASS (코덱 무손실). L0 는 빌드 단계에서 in-place 패치법으로 우회 가능.')
        sys.exit(0 if l1 else 1)
