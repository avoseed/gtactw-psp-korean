#!/usr/bin/env python3
"""달무리(Dalmoori) 8px 한글 글리프 추출 파이프라인 — 드롭 해결(§7-4) 시 즉시 투입.

근거(RESEARCH_small_hangul.md): 8px 한글은 전용 픽셀폰트 1:1 이식만 가능(다운스케일 금지).
달무리 = 8×8, Apache 2.0, 현대 한글 11172자 전체. 본 스크립트는 TTF를 native 8px로
1:1 렌더해 게임 글리프 포맷(1 byte/col, bit y=row y)으로 추출한다.

중요: 현재 게임은 src 컬럼 {5,6,7}을 드롭하므로 8열 한글을 그대로 넣어도 화면에선 깨진다.
이 파이프라인의 출력은 **드롭 제거(§7-4) 후 전폭(~10열) 슬롯에 1:1 기록**하는 것을 전제로 한다.
드롭 영향을 보이기 위해 preview는 (A)클린 (B)드롭적용 두 버전을 함께 그린다.

사용:
  python dalmoori_extract.py cell                 # 공통 8행 셀 좌표 실측
  python dalmoori_extract.py cols 가              # '가' native 8px 컬럼 + ASCII
  python dalmoori_extract.py preview 아버지가죽다 # 클린 vs 드롭적용 비교 PNG
  python dalmoori_extract.py build               # 인트로 17자 전폭 1:1 -> gtactw_jp_DALMOORI.nds
산출물: dalmoori_preview.png / gtactw_jp_DALMOORI.nds
주의: build 출력 ROM은 **§7-4(드롭 제거) 후에만** 제대로 보임(현재는 {5,6,7} 드롭으로 깨짐).
"""
import sys, struct
from PIL import Image, ImageFont, ImageDraw

TTF = 'fonts/dalmoori/dalmoori.ttf'
SIZE = 8           # native px
DROP = (5, 6, 7)
THRESH = 110       # AA 대비 1bit 임계
# 공통 셀: cell() 로 실측한 값(아래 main에서 갱신). 기본 추정.
ORIGIN = (1, 1)    # draw 위치
CELL_TOP = 1       # 잉크 시작 행(캔버스 기준)
CELL_H = 8


def _font():
    return ImageFont.truetype(TTF, SIZE)


def render_char(ch, canvas=24):
    img = Image.new('L', (canvas, canvas), 0)
    ImageDraw.Draw(img).text(ORIGIN, ch, font=_font(), fill=255)
    return img


def measure_cell(sample='가나다힣국밟뷁웱를없닭삶짧넓읽엌암살당한죽룽였버지에서거쿠'):
    """행별 잉크 히스토그램으로 8행을 가장 많이 담는 창 시작행 r0 자동 보정.
    달무리 size8은 행 1~8에 자형이 놓임(대부분 8행). 0~7로 읽으면 8행을 놓침."""
    f = _font()
    rowink = [0] * 24
    for ch in sample:
        img = Image.new('L', (24, 24), 0)
        ImageDraw.Draw(img).text(ORIGIN, ch, font=f, fill=255)
        px = img.load()
        for y in range(24):
            for x in range(24):
                if px[x, y] >= THRESH:
                    rowink[y] += 1
    best_r0, best = 0, -1
    for r0 in range(0, 16):
        s = sum(rowink[r0:r0 + 8])
        if s > best:
            best, best_r0 = s, r0
    return best_r0, 8


def cols_of(ch, w=10, cell_top=None, cell_h=None):
    """ch -> w 컬럼(bit y=row y). 공통 셀 기준 좌측정렬, 8행."""
    ct = CELL_TOP if cell_top is None else cell_top
    chh = CELL_H if cell_h is None else cell_h
    img = render_char(ch)
    px = img.load()
    bb = img.getbbox()
    x0 = bb[0] if bb else ORIGIN[0]
    cols = [0] * w
    for cx in range(w):
        bv = 0
        for ry in range(8):
            sy = ct + ry
            sx = x0 + cx
            if 0 <= sx < img.width and 0 <= sy < img.height and px[sx, sy] >= THRESH:
                bv |= (1 << ry)
        cols[cx] = bv
    return cols


def apply_drop(cols, w):
    return cols[:min(5, w)] + [0] + cols[8:w]


def ascii_cols(cols, label=''):
    n = len(cols)
    print(label)
    for y in range(8):
        print('  ' + ''.join('#' if (cols[x] >> y) & 1 else '.' for x in range(n)))


def render_strip(d, x0, y0, cols_list, S, fill):
    for cols in cols_list:
        for x in range(len(cols)):
            for y in range(8):
                px, py = x0 + x * S, y0 + y * S
                d.rectangle([px, py, px + S - 1, py + S - 1], outline=(40, 40, 52))
                if (cols[x] >> y) & 1:
                    d.rectangle([px + 1, py + 1, px + S - 1, py + S - 1], fill=fill)
        x0 += len(cols) * S + 6
    return x0


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'help'
    if cmd == 'cell':
        t, h = measure_cell()
        print('common cell: top=%d height=%d (SIZE=%d)' % (t, h, SIZE))
    elif cmd == 'cols':
        ch = sys.argv[2]
        t, h = measure_cell()
        c = cols_of(ch, 10, t, h)
        print('native cols(10):', ' '.join('%02x' % b for b in c))
        ascii_cols(c, '\n[CLEAN native 8px]')
        ascii_cols(apply_drop(c, 10), '\n[with {5,6,7} drop = 현재 게임]')
    elif cmd == 'preview':
        text = sys.argv[2]
        t, h = measure_cell()
        clean = [cols_of(ch, 10, t, h) for ch in text]
        dropped = [apply_drop(c, 10) for c in clean]
        S = 10
        W = max(sum(len(c) * S + 6 for c in clean), 360) + 8
        H = 2 * (8 * S + 24) + 8
        img = Image.new('RGB', (W, H), (16, 16, 22))
        d = ImageDraw.Draw(img)
        d.text((4, 4), 'Dalmoori native 8px — CLEAN (드롭 제거 §7-4 후 모습)', fill=(150, 220, 150))
        render_strip(d, 4, 22, clean, S, (235, 235, 245))
        y2 = 8 * S + 24 + 8
        d.text((4, y2 - 2), 'SAME + 현재 {5,6,7} 드롭 적용 (§7-4 전 = 깨짐)', fill=(220, 150, 150))
        render_strip(d, 4, y2 + 16, dropped, S, (235, 220, 220))
        img.save('dalmoori_preview.png')
        print('wrote dalmoori_preview.png  (chars=%d)' % len(text))
    elif cmd == 'build':
        # 인트로 17자를 전폭 1:1로 슬롯에 in-place 기록.
        # §7-4 최종 규명(2026-07-05, 실기 GDB): '{5,6,7} 컬럼 드롭'은 존재하지 않음.
        #   블리터(0x02000c68)는 1bpp(컬럼당 1바이트)·1:1. flag 0x200=1bpp 위상조정, 0x100=halfword.
        #   진짜 버그는 kr_poc/이전 build가 글리프를 fa+off 에 써서 0x7c 어긋난 위치에 기록한 것.
        #   런타임 대사폰트 ROM 소스 = cmapbase = fa - 0x7c (블리터 glyphptr = cmapbase+off).
        #   실기 검증: cmapbase+off 의 ROM 바이트가 런타임 글리프와 정확히 일치(い/え MATCH).
        from kr_poc import font_base, read_recs, INTRO
        BITMAP_BASE_BIAS = -0x7c   # 핵심 수정: 글리프 비트맵은 fa-0x7c 기준
        t, h = measure_cell()
        raw = bytearray(open('gtactw_jp.nds', 'rb').read())
        fa = font_base(raw); n, recs = read_recs(raw, fa)
        bmp_base = fa + BITMAP_BASE_BIAS
        done = []
        for slot, ch in INTRO:
            w, fl, off = recs[slot]
            cols = cols_of(ch, w, t, h)  # 전폭 1bpp 1:1, 드롭 역보정 없음(드롭 없음 확정)
            for x in range(w):
                raw[bmp_base + off + x] = cols[x]
            done.append((slot, ch, w))
        open('gtactw_jp_DALMOORI.nds', 'wb').write(raw)
        print('wrote gtactw_jp_DALMOORI.nds  (전폭 1bpp 1:1, cmapbase=fa-0x7c 보정)')
        for slot, ch, w in done:
            print('  slot %4d <- %r  width=%d' % (slot, ch, w))
    else:
        print(__doc__)


if __name__ == '__main__':
    main()
