# -*- coding: utf-8 -*-
"""2번 폰트 아틀라스(08e9e8d0, HUD/PDA/숫자) 한글+ASCII HD 렌더 — 메트릭스 0x296200(ng=633,hgt=16).
정렬 규칙:
  - 한글/영문/숫자 : 잉크 실측 후 셀 안 가로 '중앙' 정렬 (글자간 간격 균일)
  - 문장부호(.,·'")  : 좌측/자연 배치 (가운데 정렬 시 어색)
  - 잉크가 셀보다 넓으면 가로 다운스케일 (잘림 방지)
  - 세로는 일정 베이스라인 유지
폰트: S-Core Dream (에스코어드림), 1번 아틀라스와 통일.
"""
import sys, struct, os
from PIL import Image, ImageFont, ImageDraw
import numpy as np
sys.path.insert(0, r"E:\claude session")
os.chdir(r"E:\claude session")
import pipeline as P

S=3
KRFONT = sys.argv[1] if len(sys.argv)>1 else r"E:\claude session\fonts\ext\scdream\SCDream6.otf"
STROKE = float(sys.argv[2]) if len(sys.argv)>2 else 0.0
FSCALE = float(sys.argv[3]) if len(sys.argv)>3 else 0.90
BASE_R = float(sys.argv[4]) if len(sys.argv)>4 else 0.82
ISO=r"E:\claude session\GTACTW-KR-최종모음\배포\GTACTW-KR-패치본 (ULJM05604).iso"; WAD=P.WADBASE
f=open(ISO,'rb')
f.seek(WAD+0x6e8a00); d=f.read(0x29f2)
ng1,hgt1=struct.unpack_from("<HH",d,0)
A1=[struct.unpack_from("<HHH",d,4+i*6) for i in range(ng1)]
AX=np.array([g[1] for g in A1]); AY=np.array([g[2] for g in A1])
f.seek(WAD+0x296200); d2=f.read(0xeda)
ng2,hgt2=struct.unpack_from("<HH",d2,0)
A2=[struct.unpack_from("<HHH",d2,4+i*6) for i in range(ng2)]
print("1번 ng=%d hgt=%d, 2번 ng=%d hgt=%d font=%s"%(ng1,hgt1,ng2,hgt2,os.path.basename(KRFONT)))

ATLAS2=r"C:\Users\Shin\Documents\PPSSPP\PSP\TEXTURES\ULJM05604_predeploy_bak\new\08e9e8d0690e1990e0e9308f.png"
orig=Image.open(ATLAS2).convert("RGBA"); W,H=orig.size
base=orig.resize((W*S,H*S),Image.LANCZOS)
draw=ImageDraw.Draw(base)

CELLH=hgt2
fsize=int(round(CELLH*S*FSCALE))
font=ImageFont.truetype(KRFONT,fsize)

PUNCT_LEFT=set(".,·'\"`")   # 좌측/자연 배치(가운데 정렬 금지)

def render_cell(ch, aw):
    """글자를 (aw*S x CELLH*S) 셀 이미지(L)로 렌더. 규칙 적용."""
    cw=aw*S; chh=CELLH*S; pad=fsize
    big=Image.new("L",(cw+4*pad,chh+2*pad),0)
    by=pad+chh*BASE_R
    ImageDraw.Draw(big).text((2*pad,by),ch,font=font,fill=255,anchor="ls",stroke_width=int(STROKE))
    bbox=big.getbbox()
    if not bbox: return None
    ix0,_,ix1,_=bbox; iw=ix1-ix0
    strip=big.crop((ix0,pad,ix1,pad+chh))        # 잉크 가로폭 x 셀높이(세로 baseline 유지)
    cell=Image.new("L",(cw,chh),0)
    if ch in PUNCT_LEFT:
        ox=int(round(1.0*S))                      # 좌측 소여백
        cell.paste(strip,(ox,0))
    elif iw>cw:
        cell.paste(strip.resize((cw,chh),Image.LANCZOS),(0,0))   # 넓으면 다운스케일(잘림 방지)
    else:
        cell.paste(strip,((cw-iw)//2,0))          # 가로 중앙
    return cell

# --- 한글: 1번 메트릭스 스냅(드리프트 보정) -> 2번 글리프 인덱스 j -> A2[j] ---
snapped=[]; skipped=0
for ch,cp in P.assign.items():
    cell=(cp-P.C0)+P._atlas_drift(cp-P.C0)        # 팬텀셀 드리프트 보정
    if not (0<=cell<len(P.ATLAS_GLYPHS)): continue
    r,lx,sw=P.ATLAS_GLYPHS[cell]
    if r>=len(P.kb): continue
    y0,y1=P.kb[r]
    j=int(np.argmin((AX-lx)**2+(AY-y0)**2))
    if j>=ng2: skipped+=1; continue
    w2,x2,y2=A2[j]
    snapped.append((ch,x2,y2,w2))
print("2번 한글:", len(snapped), "범위밖:", skipped)
for ch,ax,ay,aw in snapped:                        # PASS1 클리어
    draw.rectangle([ax*S,ay*S,(ax+aw)*S-1,(ay+hgt2)*S-1],fill=(255,255,255,0))
for ch,ax,ay,aw in snapped:
    c=render_cell(ch,aw)
    if c is None: continue
    w=Image.new("RGBA",c.size,(255,255,255,0)); w.putalpha(c)
    base.alpha_composite(w,(int(round(ax*S)),int(round(ay*S))))

# --- ASCII/숫자/기호: 2번폰트 glyph_index = codepoint-0x20 ---
n=0
for c in range(0x21,0x7f):
    gi=c-0x20
    if gi>=ng2: break
    w2,x2,y2=A2[gi]
    if w2==0: continue
    ch2=chr(c)
    draw.rectangle([x2*S,y2*S,(x2+w2)*S-1,(y2+hgt2)*S-1],fill=(255,255,255,0))
    cimg=render_cell(ch2,w2)
    if cimg is None: n+=1; continue
    w=Image.new("RGBA",cimg.size,(255,255,255,0)); w.putalpha(cimg)
    base.alpha_composite(w,(int(round(x2*S)),int(round(y2*S))))
    n+=1
print("2번 ASCII:", n)

OUT=r"C:\Users\Shin\AppData\Local\Temp\claude\E--claude-session\59cae3bc-6439-4587-bb80-4dbe0c210404\scratchpad\atlas2_kr.png"
base.save(OUT); print("saved ->",OUT)
