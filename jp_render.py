# -*- coding: utf-8 -*-
"""NDS 클린롬 JP 원문 직독 렌더러.

임의 컨테이너/슬롯의 일본어 원문을 롬 폰트 글리프로 PNG 렌더한다.
코드→글리프: rec(code)=(w,flag,off) @ cmapbase+code*4, 픽셀=cmapbase+off (1바이트/컬럼).
flag&0x02 = 상하 2단(16px). (nds_full_kr.py §250/§390 규칙과 동일)

사용:
  py jp_render.py 149 62 80            # 컨테이너149 슬롯62~80
  py jp_render.py 188 266 267 -o x.png
"""
import struct, json, sys, os, argparse

from PIL import Image, ImageDraw

FA_OFF = 0x1efc00
BIAS = -0x7c
SCALE = 5


def font_base(raw):
    """nds_full_kr.py와 동일 — 폰트는 WAD(FAT#194) 안에 있다. FA_OFF는 WAD 내 상대주소."""
    fat = struct.unpack_from('<I', raw, 0x48)[0]
    wad = struct.unpack_from('<I', raw, fat + 194 * 8)[0]
    return wad + FA_OFF


def code_to_idx(code):
    """문자 코드 → 폰트 레코드 인덱스. 본문 글자는 0x4000|idx로 인코딩된다."""
    return code & 0x3fff if code >= 0x4000 else code


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ji')
    ap.add_argument('si_from', type=int)
    ap.add_argument('si_to', type=int, nargs='?')
    ap.add_argument('-o', '--out', default='scratchpad/jp_render.png')
    ap.add_argument('--rom', default='gtactw_jp.nds')
    a = ap.parse_args()
    si_to = a.si_to if a.si_to is not None else a.si_from

    raw = open(a.rom, 'rb').read()
    cmap = json.load(open('nds_container_map.json'))
    info = cmap[a.ji]
    fa = font_base(raw)
    cmapbase = fa + BIAS
    n_recs = struct.unpack_from('<H', raw, fa + 2)[0]

    def rec(idx):
        if not (0 <= idx < n_recs):
            return None
        return struct.unpack_from('<BBH', raw, cmapbase + idx * 4)

    def read_c(off, ns):
        strs = []
        p = off + 8
        for _ in range(ns):
            ln = struct.unpack_from('<H', raw, p)[0]
            p += 2
            strs.append(list(struct.unpack_from('<%dH' % ln, raw, p)))
            p += 2 * ln
        return strs

    nds = read_c(int(info['nds_off']), int(info['nstr']))

    def glyph_cols(code):
        """(cols, w). 각 col = 8비트 세로 픽셀.

        ★클린 JP 롬의 글리프는 8px 단일단이다(w바이트 = w컬럼으로 글자 완결).
        off+w 이후는 정렬 패딩과 '다음 글리프'라 하단면으로 읽으면 쓰레기가 섞인다.
        (16px top+bottom 배치는 nds_full_kr의 KR 빌드 산출물에만 해당)
        """
        if code >= 0xfe00 or code == 0:
            return None, 0              # 제어토큰은 글리프 아님
        r = rec(code_to_idx(code))
        if not r:
            return None, 0
        w, flag, off = r
        if w <= 0 or off <= 0 or cmapbase + off + w > len(raw):
            return None, 0
        return list(raw[cmapbase + off: cmapbase + off + w]), w

    rows = list(range(a.si_from, min(si_to + 1, len(nds))))
    LH = 12
    maxw = 0
    for si in rows:
        tw = 40
        for c in nds[si]:
            _, w = glyph_cols(c)
            tw += (w or 4) + 1
        maxw = max(maxw, tw)
    img = Image.new('L', (max(maxw, 200), LH * len(rows) + 6), 0)
    px = img.load()
    d = ImageDraw.Draw(img)

    for i, si in enumerate(rows):
        y0 = i * LH + 2
        d.text((2, y0), '%d' % si, fill=110)
        x = 40
        for code in nds[si]:
            cols, w = glyph_cols(code)
            if not cols:
                x += 5
                continue
            for cx in range(w):
                for by in range(8):
                    if cols[cx] >> by & 1:
                        px[x + cx, y0 + by] = 255
            x += w + 1
    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    img = img.resize((img.width * SCALE, img.height * SCALE), Image.NEAREST)
    img.save(a.out)
    print('렌더: 컨테이너%s 슬롯%d~%d -> %s (%dx%d)'
          % (a.ji, a.si_from, si_to, a.out, img.width, img.height))


if __name__ == '__main__':
    main()
