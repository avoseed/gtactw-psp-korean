# -*- coding: utf-8 -*-
"""미션 결과/사망 배너(타이틀폰트 오버레이) 글자 col0-공백 시프트 (2026-07-14).

배경(§19 재확정): c149 nds69/70/73/74(미션 실패/성공/취소/종료), nds77/78(저장 중/
자동 저장 중), WASTED!/BUSTED! 배너는 **타이틀폰트 렌더러 + 시프트 렌더(첫 바이트=col0 스킵)**로
그려진다(BUSTED! 라틴이 그 증거). 이 경로는 글리프 col0을 그리지 않으므로 col0에 잉크가 있는
글자는 왼쪽 획이 통째로 잘린다. 특히 '미'는 col0에 ㅁ 왼쪽 세로변(10px)이 있어 심각히 깨짐
(실기 드로잉 재현·바이트확인 2026-07-14).

주의: 기존 fix_overlay_col0.py는 **메인폰트**를 건드려 이 배너(타이틀폰트)엔 무효였다(§19 line458).

해법: 배너에 쓰이는 타이틀 글리프를 우측 1px 시프트(col0 공백, 잉크 col1+). 시프트 렌더가
col1부터 그리므로 글자 온전. 비배너(대화/UI) 경로는 col0 스킵 안 하므로 1px 우측 이동뿐(무해).
- 대상 글자는 LABELCHARS(카러셀 라벨)에 없어 그림자존(col>=9) 회귀 위험 없음(확인함).
- col0 잉크 0(이미 공백: 공/인 등)·col14 잉크(시프트 불가)는 건너뜀.

★파이프라인: title_kr_patch 실행 후, repack 전에 이 스크립트 실행(안 그러면 재발).
사용: py fix_banner_col0_title.py [정본rom]  (기본 gtactw_jp_KR_149on.nds)
"""
import sys, io, json, struct, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

TCB = 0x7a3200; STRIDE = 15
# 배너 오버레이 문자(nds69/70/73/74/77/78 + WASTED/BUSTED는 라틴이라 제외)
BANNER_CHARS = '미션실패성공취소종료저장중자동'

def xshift(w):
    return 3 if w >= 16 else 0

def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else 'gtactw_jp_KR_149on.nds'
    raw = bytearray(open(rom, 'rb').read())
    a = json.load(open('kr_assign.json', encoding='utf-8'))
    shifted = []; skipped = []; noroom = []
    for ch in BANNER_CHARS:
        code = a.get(ch)
        if code is None or code < 0x4000:
            skipped.append(ch); continue
        slot = (code & 0x3fff) - 0x23
        w, fl, off = struct.unpack_from('<BBH', raw, TCB + slot * 4)
        b = TCB + off - xshift(w)
        cols = [raw[b + x] | (raw[b + STRIDE + x] << 8) for x in range(STRIDE)]
        if cols[0] == 0:                 # 이미 col0 공백
            skipped.append(ch); continue
        if cols[STRIDE - 1] != 0:        # 시프트 공간 없음(끝 컬럼 잉크)
            noroom.append(ch); continue
        new = [0] + cols[:STRIDE - 1]    # 우측 1px 시프트
        for x in range(STRIDE):
            raw[b + x] = new[x] & 0xff
            raw[b + STRIDE + x] = (new[x] >> 8) & 0xff
        shifted.append(ch)
    open(rom, 'wb').write(bytes(raw))
    print('배너 col0-공백 시프트: %s (이미공백/무타이틀 %s) (무공간 %s) → %s'
          % (''.join(shifted), ''.join(skipped), ''.join(noroom), rom))

if __name__ == '__main__':
    main()
