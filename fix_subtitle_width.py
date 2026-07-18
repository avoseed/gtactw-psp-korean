# -*- coding: utf-8 -*-
"""자막 박스 폭 한계 확대 (2026-07-18, 한글 너비 잘림 근본해결 — 인라인 방식).

RE 결과(ARM9 THUMB): 문자열 레이아웃 함수 0x02006638이 글자 advance를 누적해
  right_edge_columns = (누적폭-1)>>3  을 만들고, 텍스트박스 디스크립터 byte[5]
  (=폭 한계, 8px 컬럼)와 비교(0x020066dc cmp)해 넘으면 줄바꿈/잘림.
  좁은 자막박스(매니저 컷씬 ~14컬럼=113px)에서 한글이 넓어 뒤가 잘림.

해법(v1.2.35): 폭한계 로드 `0x020066da ldrb r0,[r0,#5]`(2B)를 인라인으로
  `movs r0, #WIDTH_COLS`(2B)로 교체 → 이 렌더경로(4개 UI)의 폭한계를 고정 확대.
  - 좁은 박스: 넓어져 잘림 해소.
  - 넓은 다줄박스: 줄바꿈이 늦어질 뿐(줄이 길어짐) 텍스트 손실 없음(더 많이 들어감).
  - 단줄박스 >WIDTH_COLS(>240px)는 이론상 좁아지나 256px 화면상 사실상 없음.

  ★스텁 불필요 = 위치 위험 없음(v1.2.32는 스텁영역이 런타임 사용중이라 깨졌음).
  기존 명령 자리를 바꾸는 것이라 항상 실행됨. 문제 시 파이프라인서 빼면 원복.

사용: py fix_subtitle_width.py [rom]  (기본 gtactw_jp_KR.nds, in-place)
"""
import sys

WIDTH_COLS = 30              # 폭 한계(8px 컬럼). 30=240px. 매니저 전문 183px(=23컬럼) 수용, 256px내.
ARM9_ROM = 0x4000            # ROM내 ARM9(무압축) = RAM 0x02000000
PATCH_RAM = 0x020066da       # ldrb r0,[r0,#5]  (0x7940)

def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else 'gtactw_jp_KR.nds'
    raw = bytearray(open(rom, 'rb').read())
    poff = ARM9_ROM + (PATCH_RAM - 0x02000000)
    orig = bytes.fromhex('4079')          # ldrb r0,[r0,#5]
    new = bytes([WIDTH_COLS & 0xff, 0x20])  # movs r0, #WIDTH_COLS
    cur = bytes(raw[poff:poff+2])
    if cur == new:
        print('이미 패치됨(자막폭 %d컬럼)' % WIDTH_COLS); return
    if cur != orig:
        sys.exit('예상 원본 아님 @0x%x: %s (기대 %s)' % (PATCH_RAM, cur.hex(), orig.hex()))
    raw[poff:poff+2] = new
    open(rom, 'wb').write(raw)
    print('자막폭 인라인 패치: 폭한계 → %d컬럼(%dpx) @0x%08x (movs r0,#%d)'
          % (WIDTH_COLS, WIDTH_COLS*8, PATCH_RAM, WIDTH_COLS))

if __name__ == '__main__':
    main()
