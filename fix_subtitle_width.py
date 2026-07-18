# -*- coding: utf-8 -*-
"""자막 박스 폭 한계 확대 (2026-07-18, 한글 너비 잘림 근본해결 시도).

RE 결과(ARM9 THUMB): 문자열 레이아웃 함수 0x02006638이 글자 advance를 누적해
  right_edge_columns = (누적폭-1)>>3  을 만들고, 텍스트박스 디스크립터의
  byte[5](=폭 한계, 8px 컬럼 단위)와 비교(0x020066dc cmp)해 넘으면 줄바꿈/잘림.
  → 좁은 자막 박스(매니저 컷씬 등, ~14컬럼=113px)에서 한글이 넓어 뒤가 잘림.

해법: 한계 로드 지점(0x020066da ldrb r0,[r0,#5])을 스텁으로 우회 →
  r0 = max(byte[5], MIN)  으로 좁은 박스만 넓힌다(넓은 박스는 불변).
  이 렌더경로는 4개 UI만 사용(메뉴 전역 아님)이라 범위가 좁다.

★실험적 ARM9 코드패치. 문제 시 이 스크립트를 빌드에서 빼면 즉시 원복.
사용: py fix_subtitle_width.py [rom]  (기본 gtactw_jp_KR.nds, in-place)
"""
import sys, struct

MIN_COLS = 26  # 최소 폭(8px 컬럼). 26=208px. 매니저 전문 183px(=23컬럼) 수용, 256px 화면내.
ARM9_ROM = 0x4000            # ROM내 ARM9 위치(무압축) = RAM 0x02000000
PATCH_RAM = 0x020066da       # ldrb r0,[r0,#5] + cmp r1,r0 (4바이트를 bl로 교체)
STUB_RAM  = 0x02156420       # 참조 전무한 안전 제로영역(0x0215641b~ padding, 25B)

def ram2rom(ram): return ARM9_ROM + (ram - 0x02000000)

def bl_encode(src, dst):
    """THUMB BL(src→dst) 4바이트 리틀엔디언."""
    off = dst - (src + 4)
    imm = off >> 1
    S = (imm >> 23) & 1
    i1 = (imm >> 22) & 1
    i2 = (imm >> 21) & 1
    imm10 = (imm >> 11) & 0x3FF
    imm11 = imm & 0x7FF
    J1 = (~i1 ^ S) & 1
    J2 = (~i2 ^ S) & 1
    hw1 = 0xF000 | (S << 10) | imm10
    hw2 = 0xD000 | (J1 << 13) | (J2 << 11) | imm11   # 0xD000: BL(bit12=1)
    return struct.pack('<HH', hw1, hw2)

def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else 'gtactw_jp_KR.nds'
    raw = bytearray(open(rom, 'rb').read())
    poff = ram2rom(PATCH_RAM)
    soff = ram2rom(STUB_RAM)

    # 이미 패치됐는지(리다이렉트 자리가 원본 ldrb 4079인지)
    orig = bytes.fromhex('40798142')  # ldrb r0,[r0,#5] ; cmp r1,r0
    cur = bytes(raw[poff:poff+4])
    bl = bl_encode(PATCH_RAM, STUB_RAM)
    if cur == bl:
        print('이미 패치됨(자막폭 확대)'); return
    if cur != orig:
        sys.exit('예상 원본 아님 @0x%x: %s (기대 %s) — RE 전제 확인 필요' % (PATCH_RAM, cur.hex(), orig.hex()))

    # 스텁 영역이 비어있는지(제로) 확인
    stub = bytes([
        0x40,0x79,           # ldrb r0,[r0,#5]
        MIN_COLS,0x28,       # cmp r0, #MIN
        0x00,0xd2,           # bhs .skip(+0 → cmp)
        MIN_COLS,0x20,       # movs r0, #MIN
        0x81,0x42,           # cmp r1, r0  (원래 비교)
        0x70,0x47,           # bx lr
    ])
    if any(raw[soff:soff+len(stub)]):
        sys.exit('스텁 영역 0x%x 비어있지 않음 — 다른 여유공간 필요' % STUB_RAM)

    raw[soff:soff+len(stub)] = stub          # 스텁 기록
    raw[poff:poff+4] = bl                     # ldrb+cmp → bl stub
    open(rom, 'wb').write(raw)
    print('자막폭 확대 패치 적용: MIN=%d컬럼(%dpx)' % (MIN_COLS, MIN_COLS*8))
    print('  스텁@0x%08x, 리다이렉트@0x%08x (bl=%s)' % (STUB_RAM, PATCH_RAM, bl.hex()))

if __name__ == '__main__':
    main()
