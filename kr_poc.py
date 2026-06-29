#!/usr/bin/env python3
"""싼 최소 가시성 PoC — '{5,6,7} 드롭'을 역보정한 한글 글리프 1자 출력.

방법론(poc.md §3): 복사 루프를 역공학하지 않고도, 살아남는 src 컬럼에만 잉크를
배치하면 렌더 후 의도한 자형이 화면에 도달한다 → 최소 가시성 게이트를 가장 싸게 닫는다.

확정 사실(FINDINGS/HANDOFF, RULER 프로브):
  - 글리프: 1 byte/col, 8px, bit y = row y (lsb=top), 폭=레코드 width.
  - 가로 렌더: src 컬럼 {5,6,7} 누락. 나머지는 좌→우 순서 그대로 출력. 세로 1:1.
  - 폭 10이면 살아남는 src = {0,1,2,3,4,8,9} (7열). 폭 9면 {0,1,2,3,4,8} (6열).
  - 따라서 한글을 '살아남는 컬럼 수'만큼의 폭으로 렌더해 그 컬럼들에만 채운다.

빌드법: in-place 픽셀 바이트만 덮어쓰기(유일하게 안정적). 레코드/폭/헤더 불변.

사용 (Claude Code, Windows):
  python kr_poc.py one 470 가              # 슬롯 470 에 '가' (가장 싼 단일자 PoC)
  python kr_poc.py line                     # 인트로 대사 17자 전부 드롭보정 빌드
  python kr_poc.py cols 가 10               # '가'의 10바이트 컬럼 패턴만 출력(디버그)
산출물: gtactw_jp_KRPOC2.nds  (DeSmuME로 부팅→인트로 대사 화면 확인)
"""
import sys, struct, shutil

FA_OFF = 0x1efc00
DROP = (5, 6, 7)  # RULER 확정: 이 src 컬럼은 화면에서 누락

# Windows 한글 폰트 후보 (맑은 고딕). 없으면 Noto 등으로 대체.
FONT_CANDIDATES = [
    r"C:\Windows\Fonts\malgun.ttf",
    r"C:\Windows\Fonts\gulim.ttc",
    r"C:\Windows\Fonts\batang.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
]


def font_base(raw):
    fat_off = struct.unpack_from('<I', raw, 0x48)[0]
    wad_s = struct.unpack_from('<I', raw, fat_off + 194 * 8)[0]
    return wad_s + FA_OFF


def read_recs(raw, fa):
    n = struct.unpack_from('<H', raw, fa + 2)[0]
    return n, [struct.unpack_from('<BBH', raw, fa + 4 + g * 4) for g in range(n)]


def base_rom():
    return bytearray(open('gtactw_jp.nds', 'rb').read())


def save(raw, name):
    open(name, 'wb').write(raw)
    print('wrote', name)


def _font(size):
    from PIL import ImageFont
    for p in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    raise SystemExit('한글 폰트를 못 찾음. FONT_CANDIDATES 에 경로 추가하세요.')


def visible_cols(ch, w, size=8, thresh=96):
    """ch -> w바이트 컬럼 배열. {5,6,7} 누락을 역보정해 살아남는 컬럼에만 채운다.

    살아남는 src 컬럼 = [c for c in range(w) if c not in {5,6,7}] (좌→우 화면 순서와 동일).
    한글을 그 개수(N열)만큼의 폭으로 렌더 -> v[k] 를 survivors[k] src 컬럼에 배치.
    누락 컬럼(5,6,7)은 0 으로 둔다(어차피 화면에서 버려짐)."""
    from PIL import Image, ImageDraw
    survivors = [c for c in range(w) if c not in DROP]
    N = len(survivors)
    if N <= 0:
        return [0] * w
    fnt = _font(size + 5)  # 약간 크게 그린 뒤 bbox 크롭
    big = Image.new('L', (48, 48), 0)
    ImageDraw.Draw(big).text((3, 1), ch, font=fnt, fill=255)
    bb = big.getbbox()
    if not bb:
        return [0] * w
    cr = big.crop(bb).resize((N, 8), Image.LANCZOS)
    px = cr.load()
    cols = [0] * w
    for k in range(N):
        bv = 0
        for y in range(8):
            if px[k, y] > thresh:
                bv |= (1 << y)
        cols[survivors[k]] = bv
    return cols


def patch_slots(mapping, name):
    """mapping: list[(slot_index, char)]. in-place 픽셀 패치."""
    raw = base_rom(); fa = font_base(raw); n, recs = read_recs(raw, fa)
    done = []
    for g, ch in mapping:
        if not (0 <= g < n):
            print(f'  skip slot {g}: out of range (n={n})'); continue
        w, fl, off = recs[g]
        cols = visible_cols(ch, w)
        for x in range(w):
            raw[fa + off + x] = cols[x]
        done.append((g, ch, w))
    save(raw, name)
    for g, ch, w in done:
        print(f'  slot {g:4d} <- {ch!r}  width={w} survivors={[c for c in range(w) if c not in DROP]}')


# 인트로 대사: 17개 검증 (slot, 글자). build_patch 와 동일 매핑.
INTRO = [(780, '아'), (781, '버'), (167, '지'), (470, '가'), (238, '죽'), (187, '다'),
         (253, '쿠'), (326, '룽'), (315, '에'), (321, '서'), (194, '암'), (565, '살'),
         (342, '당'), (176, '한'), (231, '거'), (186, '였'), (328, '다')]

if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'help'
    if cmd == 'one':
        slot, ch = int(sys.argv[2]), sys.argv[3]
        patch_slots([(slot, ch)], 'gtactw_jp_KRPOC2.nds')
    elif cmd == 'line':
        patch_slots(INTRO, 'gtactw_jp_KRPOC2.nds')
    elif cmd == 'cols':
        ch = sys.argv[2]; w = int(sys.argv[3]) if len(sys.argv) > 3 else 10
        c = visible_cols(ch, w)
        print(' '.join(f'{b:02x}' for b in c))
        # 화면에 보일 모습(누락 적용) 미리보기
        survivors = [x for x in range(w) if x not in DROP]
        print('preview (살아남는 컬럼만, 행0=top):')
        for y in range(8):
            print('  ' + ''.join('#' if (c[x] >> y) & 1 else '.' for x in survivors))
    else:
        print(__doc__)
