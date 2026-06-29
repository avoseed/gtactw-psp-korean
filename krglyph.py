#!/usr/bin/env python3
"""수작업 한글 글리프 도구 — '화면 픽셀'을 직접 설계 → 살아남는 src 컬럼으로 역매핑.

피드백(2026-06-29): TTF 자동축소 '가'는 ㄱ이 끊겨 불명확. → 8px 제약에 맞춰 직접 디자인.

확정 변환(HANDOFF/RULER): 폭10 글리프 → 화면 8열 = [s0,s1,s2,s3,s4, 빈칸(x5), s8, s9].
설계는 '화면 8열' ASCII 아트로 하고(역매핑은 도구가 처리):
  화면 x0..x4 = src col 0..4 (1:1)
  화면 x5     = 강제 빈칸 (엔진이 src 5,6,7 누락 → 항상 0)
  화면 x6     = src col 8
  화면 x7     = src col 9
즉 가운데(x5) 갭은 피할 수 없으므로, 자음(좌 x0-4)·모음(우 x6-7)을 갭 양옆에 배치한다.

사용:
  python krglyph.py preview 가              # 디자인 ASCII + 화면 src 바이트
  python krglyph.py one 470 가              # 슬롯 470 in-place 패치 -> gtactw_jp_KRPOC2.nds
  python krglyph.py png 가                  # 화면 예측 PNG (render_glyph_가.png)
산출물: in-place 픽셀 패치만 (record/width/header 불변).
"""
import sys, struct

FA_OFF = 0x1efc00
SCALE = 16

# --- 화면 8열 디자인 (행0=top, 문자열[ x ], x5 은 항상 '.'). ---
# '가' : ㄱ(좌 x0-4) + ㅏ(우 x6-7), x5 갭. ㄱ을 연결된 Γ 형태로.
GLYPHS = {
    '가': [
        "#####..#",
        "....#..#",
        "....#.##",
        "....#..#",
        "....#..#",
        ".......#",
        ".......#",
        ".......#",
    ],
}


def screen_to_src(rows, w):
    """화면 8행×8열 디자인 -> w바이트 src 컬럼(bit y=row y).
    src[0..4]=screen x0..4, src[8]=x6, src[9]=x7, src[5,6,7]=0."""
    # 화면 x -> src col 매핑
    x_to_src = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 6: 8, 7: 9}
    cols = [0] * w
    for y, line in enumerate(rows):
        for x, ch in enumerate(line):
            if ch == '#':
                if x == 5:
                    continue  # 강제 빈칸 (무시)
                sc = x_to_src.get(x)
                if sc is not None and sc < w:
                    cols[sc] |= (1 << y)
    return cols


def src_to_screen(cols, w):
    left = cols[:min(5, w)]
    right = cols[8:w]
    return left + [0] + right  # [s0..s4, blank(x5), s8, s9]


def font_base(raw):
    fat_off = struct.unpack_from('<I', raw, 0x48)[0]
    wad_s = struct.unpack_from('<I', raw, fat_off + 194 * 8)[0]
    return wad_s + FA_OFF


def read_recs(raw, fa):
    n = struct.unpack_from('<H', raw, fa + 2)[0]
    return n, [struct.unpack_from('<BBH', raw, fa + 4 + g * 4) for g in range(n)]


def ascii_preview(rows):
    print('설계(화면 8열, x5=강제빈칸):')
    for line in rows:
        print('  ' + line.replace('#', '█').replace('.', '·'))


def render_png(scr, w, name):
    from PIL import Image, ImageDraw
    img = Image.new('RGB', (w * SCALE, 8 * SCALE + 24), (16, 16, 20))
    d = ImageDraw.Draw(img)
    for x in range(w):
        for y in range(8):
            base = (235, 235, 245) if (scr[x] >> y) & 1 else None
            x0, y0 = x * SCALE, y * SCALE + 24
            d.rectangle([x0, y0, x0 + SCALE - 1, y0 + SCALE - 1], outline=(48, 48, 60))
            if base:
                d.rectangle([x0 + 1, y0 + 1, x0 + SCALE - 1, y0 + SCALE - 1], fill=base)
    d.text((2, 6), 'ON SCREEN preview', fill=(180, 220, 180))
    img.save(name)
    print('wrote', name)


def get_rows(ch):
    if ch not in GLYPHS:
        raise SystemExit('미정의 글리프: %r (GLYPHS 에 추가)' % ch)
    return GLYPHS[ch]


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'help'
    if cmd == 'preview':
        ch = sys.argv[2]; rows = get_rows(ch)
        ascii_preview(rows)
        cols = screen_to_src(rows, 10)
        scr = src_to_screen(cols, 10)
        print('src cols(10) : ' + ' '.join('%02x' % c for c in cols))
        print('screen(8)    : ' + ' '.join('%02x' % c for c in scr))
    elif cmd == 'png':
        ch = sys.argv[2]; rows = get_rows(ch)
        cols = screen_to_src(rows, 10)
        render_png(src_to_screen(cols, 10), 8, 'render_glyph_%s.png' % ch)
    elif cmd == 'one':
        slot, ch = int(sys.argv[2]), sys.argv[3]
        raw = bytearray(open('gtactw_jp.nds', 'rb').read())
        fa = font_base(raw); n, recs = read_recs(raw, fa)
        w, fl, off = recs[slot]
        cols = screen_to_src(get_rows(ch), w)
        for x in range(w):
            raw[fa + off + x] = cols[x]
        open('gtactw_jp_KRPOC2.nds', 'wb').write(raw)
        print('slot %d <- %r  width=%d  src=%s' % (slot, ch, w, ' '.join('%02x' % c for c in cols)))
        print('wrote gtactw_jp_KRPOC2.nds')
    else:
        print(__doc__)


if __name__ == '__main__':
    main()
