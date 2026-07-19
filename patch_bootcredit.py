# -*- coding: utf-8 -*-
"""부팅 'LICENSED BY NINTENDO' 화면을 '한글화 by 사파리얼룩말' 크레딧으로 교체.

엔진A BG3 자산(ROM.WAD 내부, 무압축 4bpp): 타일 @0x8ed400(0x600) / 맵 @0x8eca04(0x800).
그레이스케일 팔레트(0=검정~14=흰색)에 SCDream5 16px AA 텍스트를 매핑, in-place 동일 크기 기록.
tile0=blank 유지(맵 공백셀이 참조). 최대 48타일(0=blank + 47).

사용: py patch_bootcredit.py <대상.nds>   (기본 gtactw_test_149expand.nds)
"""
import sys, struct
from PIL import Image, ImageFont, ImageDraw

TILE_OFF = 0x8ed400
MAP_OFF  = 0x8eca04
TILE_SZ  = 0x600      # 48 tiles
MAP_SZ   = 0x800      # 32x32
TEXT = '한글화 by 사파리얼룩말'
FONT = 'fonts/ext/scdream/SCDream5.otf'
FSIZE = 16

# 팔레트 그레이(5bit) — 잉크 매핑용 (index 0..14, 15 unused)
PAL_GRAY = [0, 2, 5, 8, 11, 14, 15, 18, 22, 25, 27, 27, 29, 29, 31]


def gray_to_idx(g255):
    g5 = g255 * 31 // 255
    # 0..14 중 가장 가까운 밝기
    best, bd = 0, 999
    for i in range(15):
        d = abs(PAL_GRAY[i] - g5)
        if d < bd:
            bd, best = d, i
    return best


def render_credit():
    f = ImageFont.truetype(FONT, FSIZE)
    t = Image.new('L', (300, 32), 0)
    ImageDraw.Draw(t).text((0, 3), TEXT, font=f, fill=255)
    bb = t.getbbox()
    t = t.crop((bb[0], bb[1], bb[2], bb[3]))
    # 256x192 화면에 tile-aligned 중앙 배치
    canvas = Image.new('L', (256, 256), 0)   # BG는 32x32타일=256x256
    ox = (256 - t.width) // 2 // 8 * 8
    oy = (192 - t.height) // 2 // 8 * 8       # 세로는 가시영역(192) 기준 중앙
    canvas.paste(t, (ox, oy))
    return canvas


def build():
    canvas = render_credit()
    tiles = [bytearray(32)]           # tile 0 = blank
    tile_index = {}                    # cell(tx,ty) -> tile idx
    mapdata = bytearray(MAP_SZ)        # 전부 0(=tile0 blank)
    for ty in range(32):
        for tx in range(32):
            cell = canvas.crop((tx * 8, ty * 8, tx * 8 + 8, ty * 8 + 8))
            if not cell.getbbox():
                continue               # 공백 셀 → 맵 0
            # 4bpp 타일 생성
            tb = bytearray(32)
            for y in range(8):
                for x in range(8):
                    idx = gray_to_idx(cell.getpixel((x, y)))
                    if idx:
                        bi = y * 4 + x // 2
                        if x & 1:
                            tb[bi] = (tb[bi] & 0x0f) | (idx << 4)
                        else:
                            tb[bi] = (tb[bi] & 0xf0) | idx
            tiles.append(tb)
            ti = len(tiles) - 1
            struct.pack_into('<H', mapdata, (ty * 32 + tx) * 2, ti)  # palette 0
    if len(tiles) > 48:
        sys.exit('타일 초과: %d개 (최대 48). 폰트 크기를 줄이세요.' % len(tiles))
    # 타일 블록 0x600 채우기
    tileblk = bytearray(TILE_SZ)
    for i, tb in enumerate(tiles):
        tileblk[i * 32:i * 32 + 32] = tb
    return bytes(tileblk), bytes(mapdata), len(tiles)


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else 'gtactw_test_149expand.nds'
    tileblk, mapdata, ntiles = build()
    raw = bytearray(open(target, 'rb').read())
    # 무결성 가드: 대상이 LICENSED 자산(원본) 또는 이미 반영된 크레딧이어야 함
    ORIG_PROBE = bytes.fromhex('ecee9c03eeeeee0a')  # 원본 LICENSED tile8 선두
    cur = bytes(raw[TILE_OFF + 0x100:TILE_OFF + 0x108])
    if cur != ORIG_PROBE and cur != bytes(tileblk[0x100:0x108]):
        sys.exit('가드 실패: 0x%x가 예상 LICENSED 자산이 아님(구조 변경?). 반영 중단.' % TILE_OFF)
    raw[TILE_OFF:TILE_OFF + TILE_SZ] = tileblk
    raw[MAP_OFF:MAP_OFF + MAP_SZ] = mapdata
    open(target, 'wb').write(raw)
    print('부팅 크레딧 반영: %s' % target)
    print('  텍스트: %s (SCDream5 %dpx)' % (TEXT, FSIZE))
    print('  타일 %d개 / 맵 갱신 완료 (타일@0x%x 맵@0x%x, in-place)' % (ntiles, TILE_OFF, MAP_OFF))


if __name__ == '__main__':
    main()
