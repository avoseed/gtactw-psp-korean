#!/usr/bin/env python3
"""고화질 한글 아틀라스 렌더러 (공식 레이아웃 기반).
PSP_Hel12x12.bin(게임 공식 메트릭스)의 정확한 글리프 사각형에 스냅해서
NotoSansKR을 고해상도로 렌더링. 세그멘테이션 1~3px 오차 제거 -> 5배에서도 정확 정렬.
pipeline.py의 assign/atlas_glyphs/kb/C0/orig 재사용해 배정은 유지, 위치만 공식화.
"""
import sys, struct, json, math
from PIL import Image, ImageFont, ImageDraw
import numpy as np
import pipeline as P

S       = int(sys.argv[1]) if len(sys.argv) > 1 else 5
KRFONT  = sys.argv[2] if len(sys.argv) > 2 else r"C:\Windows\Fonts\NotoSansKR-VF.ttf"
STROKE  = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0   # 획 두께 보강(px, HD공간)
BIN     = int(sys.argv[4]) if len(sys.argv) > 4 else 0       # >0: alpha 이진화 임계값(알파테스트 통과용)
FSCALE  = float(sys.argv[5]) if len(sys.argv) > 5 else 0.98  # 글리프 크기 배율(셀 대비)
GOUT    = P.GOUT
ISO     = P.ISO; WAD = P.WADBASE

# --- 공식 메트릭스 로드: AUTH[j] = (w, x, y) ---
f = open(ISO, 'rb'); f.seek(WAD + 0x006e8a00); d = f.read(0x29f2)
ng, hgt = struct.unpack_from("<HH", d, 0)
AUTH = [struct.unpack_from("<HHH", d, 4 + i * 6) for i in range(ng)]   # (w,x,y)
AX = np.array([g[1] for g in AUTH]); AY = np.array([g[2] for g in AUTH])
AW = np.array([g[0] for g in AUTH])

orig = P.orig; W, H = orig.size
base = orig.resize((W * S, H * S), Image.LANCZOS).convert("RGBA")
draw = ImageDraw.Draw(base)

# --- 배정 셀 -> 공식 글리프로 스냅 ---
snapped = []   # (ch, ax, ay, aw)
for ch, cp in P.assign.items():
    cell = (cp - P.C0) + P._atlas_drift(cp - P.C0)   # 세그먼테이션 팬텀셀 드리프트 보정(川/北 오분할)
    if not (0 <= cell < len(P.ATLAS_GLYPHS)): continue
    r, lx, sw = P.ATLAS_GLYPHS[cell]
    if r >= len(P.kb): continue
    y0, y1 = P.kb[r]
    j = int(np.argmin((AX - lx) ** 2 + (AY - y0) ** 2))    # 최근접 공식 글리프
    snapped.append((ch, int(AX[j]), int(AY[j]), int(AW[j])))
print("HD(auth): scale=%dx size=%dx%d cells=%d font=%s stroke=%.1f" %
      (S, W * S, H * S, len(snapped), KRFONT.split("\\")[-1], STROKE))

# --- PASS1: 공식 셀 클리어(정확) ---
for ch, ax, ay, aw in snapped:
    x0 = ax * S; x1 = (ax + aw) * S
    y0 = ay * S; y1 = (ay + hgt) * S
    draw.rectangle([x0, y0, x1 - 1, y1 - 1], fill=(255, 255, 255, 0))

# --- PASS2: 한글 HD 렌더 (공식 사각형 중앙 정렬) ---
CELLH = hgt                                   # 12
fsize = int(round(CELLH * S * FSCALE))
font = ImageFont.truetype(KRFONT, fsize)
VOFF = float(sys.argv[6]) if len(sys.argv) > 6 else 0.0   # 세로 미세조정(px, HD공간)
HOFF = float(sys.argv[7]) if len(sys.argv) > 7 else 0.0   # 가로 미세조정
WEIGHT = int(sys.argv[8]) if len(sys.argv) > 8 else 0     # 가변폰트 가중치(0=기본, 500=Medium 등)
if WEIGHT > 0:
    try:
        font.set_variation_by_axes([WEIGHT]); print("VF weight ->", WEIGHT)
    except Exception as e:
        print("VF weight set failed:", e)
# 핵심: 가로=advance 중심(anchor 'ms'), 세로=일정 베이스라인 -> 모든 글자 균일.
# + 각 글리프를 셀 경계로 클리핑 -> 세로 누출(노이즈 점) 차단.
# + 문장부호(마침표/쉼표)는 좌측 정렬 -> 앞 글자에 붙임.
BASE_R = float(sys.argv[9]) if len(sys.argv) > 9 else 0.82   # 베이스라인 세로위치(셀 대비)
PUNCT_LEFT = set('.,·')
for ch, ax, ay, aw in snapped:
    cw = aw * S; chh = CELLH * S
    pad = fsize
    tmp = Image.new("L", (cw + 2 * pad, chh + 2 * pad), 0)
    dd = ImageDraw.Draw(tmp)
    by = pad + chh * BASE_R + VOFF
    if ch in PUNCT_LEFT:
        dd.text((pad + 1.5 * S + HOFF, by), ch, font=font, fill=255,
                anchor="ls", stroke_width=int(STROKE))      # 좌측+베이스라인
    else:
        dd.text((pad + cw / 2.0 + HOFF, by), ch, font=font, fill=255,
                anchor="ms", stroke_width=int(STROKE))       # advance중심+베이스라인
    if BIN > 0:
        tmp = tmp.point(lambda v: 255 if v >= BIN else 0)
    cell = tmp.crop((pad, pad, pad + cw, pad + chh))         # 셀 경계로 클리핑
    white = Image.new("RGBA", cell.size, (255, 255, 255, 0))
    white.putalpha(cell)
    base.alpha_composite(white, (int(round(ax * S)), int(round(ay * S))))

# --- ASCII/라틴/숫자/기호 HD (게임 ASCII폰트: glyph_index = codepoint - 0x20, glyph0=space, 행0~1) ---
n_ascii = 0
for c in range(0x21, 0x7f):
    gi = c - 0x20          # off-by-one 수정: 원본 glyph0=space(0x20)
    if gi >= ng:
        break
    aw2, ax2, ay2 = AUTH[gi]
    if ay2 >= 24:          # 행0(y=0),행1(y=12)만 = ASCII 영역
        continue
    ch2 = chr(c)
    cw = aw2 * S; chh = CELLH * S; pad = fsize
    draw.rectangle([ax2 * S, ay2 * S, (ax2 + aw2) * S - 1, (ay2 + hgt) * S - 1],
                   fill=(255, 255, 255, 0))
    tmp = Image.new("L", (cw + 2 * pad, chh + 2 * pad), 0)
    by = pad + chh * BASE_R + VOFF
    ImageDraw.Draw(tmp).text((pad + HOFF, by), ch2, font=font, fill=255,
                             anchor="ls", stroke_width=int(STROKE))   # 좌측+베이스라인
    if BIN > 0:
        tmp = tmp.point(lambda v: 255 if v >= BIN else 0)
    cell = tmp.crop((pad, pad, pad + cw, pad + chh))
    white = Image.new("RGBA", cell.size, (255, 255, 255, 0)); white.putalpha(cell)
    base.alpha_composite(white, (int(round(ax2 * S)), int(round(ay2 * S))))
    n_ascii += 1
print("ASCII HD glyphs:", n_ascii)

base.save(GOUT)
print("saved -> %s" % GOUT)
