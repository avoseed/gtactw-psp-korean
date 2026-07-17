# -*- coding: utf-8 -*-
"""ㅐ/ㅔ(이중 세로) 모음이 자음에 바싹 붙은 음절 자간 교정 (2026-07-14).

배경: 달무리 8px 조합에서 ㅐ계열 모음(두 세로줄+row3 연결)의 배치가 음절마다 불일치.
- 배·대·매·때·깨·패 등은 자음과 모음 사이 공백 1px 있음(양호).
- 해·개·새·재·채·태·래·애 등은 모음 좌세로가 자음 바로 옆 col4에 붙어 뭉갬(가독성↓).
  (사용자 지적 2026-07-14: '해' ㅎ과 ㅐ 사이를 벌려달라)

해법: 모음 시그니처 [0xff, 0x08, 0xff](좌세로·연결·우세로)를 찾아, 바로 앞 컬럼에 자음
잉크가 붙어있고(cols[i-1]!=0) 오른쪽이 완전히 비었으면(개음절: cols[i+3:]==0) 모음블록을
우측 1px 시프트(col i에 공백 삽입, 끝의 0 흡수). advance(w) 불변 → 안전.
받침 음절은 우측/하단에 잉크가 남아 조건(cols[i+3:]==0) 자동 배제.

★파이프라인: nds_full_kr 재빌드(폰트 재생성) 후, repack 전에 실행. ascii_dalmoori 뒤 권장.
사용: py fix_ae_spacing.py [정본rom]  (기본 gtactw_jp_KR_149on.nds)
"""
import sys, io, json, struct, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('KR_FONT', 'dalmoori')
from nds_full_kr import font_base, BIAS

def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else 'gtactw_jp_KR_149on.nds'
    raw = bytearray(open(rom, 'rb').read())
    fa = font_base(raw); cb = fa + BIAS
    a = json.load(open('kr_assign.json', encoding='utf-8'))
    def mrec(i): return struct.unpack_from('<BBH', raw, cb + i * 4)
    fixed = []; skipped = []
    for ch, code in a.items():
        if not (0xAC00 <= ord(ch) <= 0xD7A3):   # 완성형 한글만
            continue
        idx = code & 0x3fff
        if idx == 0: continue
        w, fl, off = mrec(idx)
        if w < 8 or off <= 0: continue
        cols = [raw[cb + off + x] for x in range(w)]
        # ㅐ계열 시그니처 탐색
        for i in range(1, w - 2):
            if cols[i] == 0xff and cols[i + 1] == 0x08 and cols[i + 2] == 0xff:
                if cols[i - 1] == 0:            # 이미 공백(양호) → 스킵
                    break
                if any(cols[j] for j in range(i + 3, w)):  # 우측 잉크(받침 등) → 스킵
                    break
                # ★2026-07-17: 렌더러는 슬롯의 마지막 열을 그리지 않는다(nds_full_kr §474 참조).
                #   우측 시프트가 잉크를 col w-1로 밀면 그 획이 통째로 잘린다(실기: 패→파, 빼→빠).
                #   → 마지막 열을 침범하는 시프트는 하지 않는다(자간보다 획 보존이 우선).
                new = cols[:i] + [0] + cols[i:w - 1]       # 모음 우측 1px 시프트
                if new[w - 1]:
                    skipped.append(ch)
                    break
                for x in range(w):
                    raw[cb + off + x] = new[x]
                fixed.append(ch)
                break
    open(rom, 'wb').write(bytes(raw))
    print('ㅐ계열 자간 교정 %d자: %s → %s' % (len(fixed), ''.join(fixed), rom))
    if skipped: print('  (끝열 침범이라 시프트 생략 %d자: %s — 획 보존 우선)' % (len(skipped), ''.join(skipped)))

if __name__ == '__main__':
    main()
