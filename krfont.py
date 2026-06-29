#!/usr/bin/env python3
"""개선 래스터화 — 8px 한글 글리프의 획 연결성 보존.

피드백: 기존 kr_poc.visible_cols(LANCZOS+thresh96)는 가는 획이 끊김('가'의 ㄱ).
개선: (1) 고해상 렌더 후 면적평균 다운샘플, (2) 적응 임계값, (3) 모폴로지 클로징으로
1px 끊김 재연결. {5,6,7} 드롭 상한은 그대로(받침·가로모음은 §7-4 전엔 한계) — 이건
드롭과 무관한 '다운스케일 손실'만 고친다.

사용:
  python krfont.py compare         # 인트로 17자 old(auto) vs new(HQ) 화면 비교 PNG
  python krfont.py cols 가 10       # HQ 컬럼 패턴
"""
import sys, struct
DROP = (5, 6, 7)
FONT_CANDIDATES = [
    r"C:\Windows\Fonts\malgun.ttf",
    r"C:\Windows\Fonts\gulim.ttc",
    r"C:\Windows\Fonts\batang.ttc",
]


def _font(size):
    from PIL import ImageFont
    for p in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    raise SystemExit('한글 폰트 못 찾음')


def _close(bits, N):
    """N×8 비트맵(cols[x] bit y)에서 1px 끊김 재연결.
    빈 픽셀이 상하 둘다 OR 좌우 둘다 잉크면 채움(획 복원, 과팽창 방지)."""
    def on(x, y):
        return 0 <= x < N and 0 <= y < 8 and (bits[x] >> y) & 1
    out = list(bits)
    for x in range(N):
        for y in range(8):
            if (bits[x] >> y) & 1:
                continue
            if (on(x, y - 1) and on(x, y + 1)) or (on(x - 1, y) and on(x + 1, y)):
                out[x] |= (1 << y)
    return out


def visible_cols_hq(ch, w, ss=6, thresh=70):
    """드롭 역보정 + 고품질 래스터. survivors 개수 N열로 렌더."""
    from PIL import Image, ImageDraw
    survivors = [c for c in range(w) if c not in DROP]
    N = len(survivors)
    if N <= 0:
        return [0] * w
    # 고해상 렌더
    big = Image.new('L', (96, 96), 0)
    fnt = _font(80)
    ImageDraw.Draw(big).text((8, 2), ch, font=fnt, fill=255)
    bb = big.getbbox()
    if not bb:
        return [0] * w
    g = big.crop(bb)
    # 슈퍼샘플 타깃 → 면적평균 다운샘플(BOX)
    g = g.resize((N * ss, 8 * ss), Image.LANCZOS).resize((N, 8), Image.BOX)
    px = g.load()
    cols = [0] * N
    for k in range(N):
        bv = 0
        for y in range(8):
            if px[k, y] >= thresh:
                bv |= (1 << y)
        cols[k] = bv
    cols = _close(cols, N)  # 끊김 재연결
    out = [0] * w
    for k in range(N):
        out[survivors[k]] = cols[k]
    return out


def to_screen(cols, w):
    return cols[:min(5, w)] + [0] + cols[8:w]


def _ascii(scr):
    return '\n'.join('  ' + ''.join('#' if (scr[x] >> y) & 1 else '.' for x in range(len(scr))) for y in range(8))


INTRO_CHARS = ['아', '버', '지', '가', '죽', '다', '쿠', '룽', '에', '서', '암', '살', '당', '한', '거', '였', '다']
# 인트로 슬롯 폭 (kr_poc 빌드 출력 기준): 10 또는 9
WIDTHS = [10, 10, 10, 10, 9, 10, 9, 9, 9, 9, 10, 10, 10, 10, 9, 9, 10]


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'help'
    if cmd == 'cols':
        ch = sys.argv[2]; w = int(sys.argv[3]) if len(sys.argv) > 3 else 10
        c = visible_cols_hq(ch, w)
        print('src:', ' '.join('%02x' % b for b in c))
        print(_ascii(to_screen(c, w)))
    elif cmd == 'compare':
        from kr_poc import visible_cols as vc_old
        from PIL import Image, ImageDraw
        S = 9
        rows = []
        for label, fn in [('OLD auto (LANCZOS+thr96)', lambda ch, w: vc_old(ch, w)),
                          ('NEW HQ (area+close)', visible_cols_hq)]:
            cells = []
            for ch, w in zip(INTRO_CHARS, WIDTHS):
                cells.append(to_screen(fn(ch, w), w))
            rows.append((label, cells))
        gap = 6
        cellw = 8
        W = sum(len(c) * S + gap for c in rows[0][1]) + 10
        H = len(rows) * (8 * S + 22) + 6
        img = Image.new('RGB', (W, H), (16, 16, 22))
        d = ImageDraw.Draw(img)
        for ri, (label, cells) in enumerate(rows):
            y0 = ri * (8 * S + 22) + 18
            d.text((4, y0 - 14), label, fill=(180, 210, 180))
            x0 = 4
            for scr in cells:
                for x in range(len(scr)):
                    for y in range(8):
                        on = (scr[x] >> y) & 1
                        px, py = x0 + x * S, y0 + y * S
                        d.rectangle([px, py, px + S - 1, py + S - 1], outline=(40, 40, 52))
                        if on:
                            d.rectangle([px + 1, py + 1, px + S - 1, py + S - 1], fill=(235, 235, 245))
                x0 += len(scr) * S + gap
        img.save('line_compare.png')
        print('wrote line_compare.png')
    else:
        print(__doc__)


if __name__ == '__main__':
    main()
