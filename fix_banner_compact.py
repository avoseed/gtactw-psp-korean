# -*- coding: utf-8 -*-
"""미션/사망 배너 타이틀글리프를 Galmuri9(8px)로 재렌더 (2026-07-14, 실기 규명 v1.3).

★배너 렌더러의 진짜 동작(실기 드로잉 재현+눈금자/단일마커 테스트로 확정):
  미션 결과/사망 배너(c149 nds69/70/73/74/77/78, WASTED!/BUSTED!)는 타이틀폰트 렌더러로
  그려지는데 **가시 컬럼이 col0~8뿐이고, col9 이상 잉크는 글자 왼쪽으로 오버플로(래핑)**된다.
  → Galmuri11 한글(잉크 col0~10)은 우측(col9~10)이 왼쪽 파편으로 새고, 특히 '미'는 ㅣ(col9~10)가
    통째로 넘쳐 ㅁ 상자만 남아 "口"로 깨졌다(사용자 v1.0~v1.2 지속 지적).

해법: 배너 글자를 **Galmuri9(8px, 잉크 col0~8)**로 재렌더 → col9 오버플로 없음 + 8px 전용 설계라
  ㅁ이 작고 ㅣ가 분리되어 온전한 '미' 렌더(실기 드로잉 재현 확인). NN 압축(구버전)은 ㅁ 상자가
  넓게 뭉개져 실패했음 — 8px 네이티브 폰트가 정답.
  w15 슬롯(공/인)은 col13~14가 다음 슬롯과 겹쳐 write 금지(col0~12만 기록). Galmuri9 잉크는 ≤col8이라 무관.

배너 글자는 LABELCHARS(카러셀)에 없어 그림자존 회귀 없음. 대화상자/미션텍스트에선 살짝 작게 보일 뿐(무해).
★파이프라인: title_kr_patch 뒤 실행. repack 전.
사용: py fix_banner_compact.py [정본rom]  (기본 gtactw_jp_KR_149on.nds)
"""
import sys, io, json, struct, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from title_font_kr import render_cell_bdf_baseline as R

TCB = 0x7a3200; STRIDE = 15   # 기본값 — main()에서 ROM 실측으로 덮어씀(★TCB 하드코딩 금지, 인계 §2)
G9 = 'fonts/ext/Galmuri9.bdf'
# ★2026-07-18 v1.2.40: 미션 배너 한글화 폐기(영문 원복, 사용자 지시). 배너 가시창이
#   실기상 8칸(우측 초과분 좌측 래핑)이라 '미'(ㅁ+ㅣ)가 ",ㅁ"으로 깨짐 — v1.2.38 무시프트,
#   v1.2.39 +1시프트 모두 실패. 한글은 배너 렌더러로 온전 표현 불가 판정.
#   남는 배너 한글 = 오토세이브 문구('자동 저장 중...'/'자동 저장... 완료')뿐 → 그 글자만 유지.
# ★2026-07-18 v1.2.41: 본문자 슬롯 직접 축소는 미션 타이틀('추격 소동'의 동)까지 작아지는
#   부작용(실기) → **배너 전용 PUA 별칭 슬롯(title_header_alias.BANNER_ALIAS)에만 그린다**.
#   오토세이브 문자열은 인코딩 시점에 별칭으로 치환되므로 본문자 글리프는 그대로 유지된다.
BANNER_CHARS = '자동저장중완료'

def xshift(w):
    return 3 if w >= 16 else 0

def main():
    global TCB
    rom = sys.argv[1] if len(sys.argv) > 1 else 'gtactw_jp_KR_149on.nds'
    raw = bytearray(open(rom, 'rb').read())
    from titlefont_loc import locate as _tf_locate
    from title_header_alias import BANNER_ALIAS
    TCB, _n, _sz, _hn = _tf_locate(raw)   # ★확장 ROM에서 TCB 이동 대응(하드코딩 금지)
    a = json.load(open('kr_assign.json', encoding='utf-8'))
    done = []; skip = []; over = []
    for ch in BANNER_CHARS:
        code = a.get(BANNER_ALIAS.get(ch, ch))   # ★별칭 슬롯에 페인트(본문자 글리프 보존)
        if code is None or code < 0x4000:
            skip.append(ch); continue
        slot = (code & 0x3fff) - 0x23
        w, fl, off = struct.unpack_from('<BBH', raw, TCB + slot * 4)
        b = TCB + off - xshift(w)
        cols = R(G9, ch, BASE=14)
        cols = (list(cols) + [0] * STRIDE)[:STRIDE]
        mx = max([x for x in range(STRIDE) if cols[x]] + [0])
        # ★2026-07-18 v1.2.39: 배너 렌더러는 col0도 스킵(가시창 col1~8) — 실기 '미' ㅁ왼변
        #   잘림 재발로 확정. 과거 해법(fix_banner_col0_title=col0 공백 시프트)을 여기 통합:
        #   전 글자 +1 시프트. 잉크 9칸(col0~8) 글자는 시프트 시 col9 래핑되므로
        #   마지막 열(col8)을 col7에 OR-병합해 8칸으로 만든 뒤 시프트.
        if mx >= 8:
            cols[7] |= cols[8]
            for x in range(8, STRIDE): cols[x] = 0
        cols = [0] + cols[:STRIDE - 1]   # +1 시프트(col0 공백)
        mx = max([x for x in range(STRIDE) if cols[x]] + [0])
        if mx > 8:
            over.append(ch)          # 시프트 후에도 col9+ = 래핑 위험(발생하면 안 됨)
        wr = STRIDE if w >= 16 else STRIDE - 2   # w15는 col13~14(다음슬롯 겹침) 보존
        for x in range(wr):
            raw[b + x] = cols[x] & 0xff
            raw[b + STRIDE + x] = (cols[x] >> 8) & 0xff
        done.append(ch)
    open(rom, 'wb').write(bytes(raw))
    msg = '배너 Galmuri9 재렌더: %s (무타이틀 %s)' % (''.join(done), ''.join(skip))
    if over:
        msg += ' [경고 col9+오버플로:%s]' % ''.join(over)
    print(msg + ' → ' + rom)

if __name__ == '__main__':
    main()
