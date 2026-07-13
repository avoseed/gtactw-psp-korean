# -*- coding: utf-8 -*-
"""영문·숫자 달무리 통일 + JP 소문자 슬롯 정합화 (2026-07-12).

배경: 차량명 등 원본 대문자 문자열은 게임이 small-caps 렌더(첫글자 대문자,
이후 코드+27 = JP 소문자 슬롯 92~117=a~z, ASCII-5). 기존 KR_ASCII는 raw
ASCII(97~122) 슬롯에 페인트해 JP 차트상 f~z 자리를 오염 → "Badger"→"Ba_bem"
류 깨짐('d 누락'=슬롯95의 '_' 페인트). 자간 과다는 달무리 글리프(4~5px)가
advance(8~10px)를 못 채워서 + raw 슬롯 폭이 엉뚱한 글자 폭이어서.

해법(rec.w 무수정):
 1) 소문자는 JP 네이티브 슬롯 92~117에 페인트(폭이 원래 그 글자용이라 정확),
    번역문 인코딩도 소문자→코드-5 전환(repack_expand_final/nds_full_kr enc_string).
 2) '_'는 원본 미사용 슬롯 122(w=8)에 페인트, 인코딩 '_'→122.
 3) 전 ASCII(숫자·대문자·구두점 포함)를 fit-to-advance 가로 NN확대로 재페인트:
    잉크를 [col1..w-2]로 확대(최대 2배) → advance 채워 자간 정상화+굵어 보임.
    좁은 슬롯(w<=3: i,l,1,점류)은 무확대(glyph_cols 직접, 확대시 형태붕괴).

사용: py ascii_dalmoori.py [정본rom]  (기본 gtactw_jp_KR_149on.nds, in-place)
"""
import os, struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
os.environ.setdefault('KR_FONT','dalmoori')
from nds_full_kr import glyph_cols, font_base, BIAS

ROM=sys.argv[1] if len(sys.argv)>1 else 'gtactw_jp_KR_149on.nds'
raw=bytearray(open(ROM,'rb').read())
fa=font_base(raw); cmapbase=fa+BIAS
def rec(idx): return struct.unpack_from('<BBH',raw,cmapbase+idx*4)

# 수제보정: '!'=w2 자동변환이 실기 비가시(2026-07-07) → 2px 세로줄+점
# '0'/'8': 달무리 0=3px dotted-zero(중앙점), 8=좁은허리 → NN확대시 0↔8 혼동(실기 통계 확인).
#   5px 수제 아웃라인으로 교체(rows0-6): 0=중앙 비움, 8=중앙 가로대.
# 'i'/'l': 달무리 1px 스템이 실기 비가시 수준(2026-07-12 사용자 '라디오 영문 l·i 가늘어').
#   JP 원본은 2px 설계(양 컬럼 잉크·무갭 허용) → 동일하게 2px 볼드화.
# '('/')' : 달무리 잉크가 col3(w-1)에 걸려 일부 렌더러에서 우측 잘림 + '(' 왜소(2026-07-12
#   사용자 지적) → 3px 수제(잉크 col0~2 한정 = w-1 클립세이프). rows0-6 기준(하강은 baseline_shift).
# 'w'/'W'/'v'/'V': 달무리 원본이 3px뿐이라 NN확대시 중앙 획 소실 → w가 u와 동형
#   (실기 URL 'www'→'uuu' 오독, 2026-07-13 사용자 지적), v는 바닥이 왼쪽으로 뭉개짐.
#   수제 재설계: 외곽 2px 스템, w=중앙 1px 스템+분리 바닥(.##.##.), v=2px 수렴점.
#   w/W 슬롯 advance=10(잉크 col1~7), v/V=8(col1~6). col0 공백 유지.
PUNCT_FIX={'!':[0x5f,0x5f],
           '0':[0x00,0x3e,0x41,0x41,0x41,0x3e,0x00],
           '8':[0x00,0x36,0x49,0x49,0x49,0x36,0x00],
           'i':[0x7a,0x7a],
           'l':[0x7f,0x7f],
           '(':[0x00,0x3e,0x41,0x00],
           ')':[0x41,0x3e,0x00,0x00],
           'w':[0x00,0x3c,0x7c,0x40,0x30,0x40,0x7c,0x3c],
           'W':[0x00,0x3f,0x7f,0x40,0x38,0x40,0x7f,0x3f],
           'v':[0x00,0x1c,0x3c,0x60,0x60,0x3c,0x1c],
           'V':[0x00,0x1f,0x3f,0x60,0x60,0x3f,0x1f]}

def fit_cols(ch, w, maxstretch=2.0):
    """달무리 잉크를 [col1..col w-2]에 NN 가로확대로 맞춤. w<=3은 무확대."""
    if ch in PUNCT_FIX:
        c=list(PUNCT_FIX[ch]); return (c+[0]*w)[:w]
    if w==2:
        # 최대잉크 1컬럼만 col0에(달무리 i/l은 col1이 점·획 완전체) → col1 공백=인접분리
        src=glyph_cols(ch,10)
        best=max(range(10),key=lambda x:bin(src[x]).count('1'))
        return [src[best],0]
    if w==3:
        cols=glyph_cols(ch,w); return (list(cols)+[0]*w)[:w]
    src=glyph_cols(ch,10)
    xs=[x for x in range(10) if src[x]]
    if not xs: return [0]*w
    x0,x1=min(xs),max(xs); span=x1-x0+1
    tw=min(max(span,w-2), int(span*maxstretch))
    out=[0]*w
    for gx in range(tw):
        sx=x0+(gx*span)//tw
        if 1+gx<w: out[1+gx]=src[min(sx,x1)]
    return out

def baseline_shift(cols, ch):
    """원본 JP 정합: ASCII 베이스라인=row7(한글과 동일). bot<=6이면 1px 하강,
    bot==7(descender g/j/p/q/y·Q꼬리)은 row7에 흡수. ','는 점6+꼬리7 해부가 이미 정답이라 제외.
    (ascii_baseline_shift.py와 동일 규칙, 2026-07-12)"""
    if ch==',': return cols
    ys=[y for c in cols for y in range(8) if (c>>y)&1]
    if not ys: return cols
    if max(ys)<=6: return [(c<<1)&0xff for c in cols]
    return [((c<<1)&0xff)|(c&0x80) for c in cols]

def paint(code, ch):
    w,fl,off=rec(code)
    if w<=0 or off<=0:
        print('  [경고] %r code=%d rec 무효(w=%d off=%d)'%(ch,code,w,off)); return 0
    cols=baseline_shift(fit_cols(ch,w), ch)
    ink=sum(bin(c).count('1') for c in cols)
    for x in range(w): raw[cmapbase+off+x]=cols[x]
    if ink<3: print('  [주의] %r code=%d w=%d ink=%d픽셀 — 육안확인 필요'%(ch,code,w,ink))
    return 1

n=0
# 1) 구두점·숫자·대문자 (identity 슬롯) — 번역 사용집합 + 원본 사용 부호
IDENT="!\"$%&'()*+,-./0123456789:;=?@ABCDEFGHIJKLMNOPQRSTUVWXYZ~"
for ch in IDENT:
    n+=paint(ord(ch), ch)
# 2) JP 소문자 슬롯 92~117 = a~z
for code in range(92,118):
    n+=paint(code, chr(code+5))
# 3) '_' → 원본 미사용 슬롯 122 (w=8)
n+=paint(122,'_')
open(ROM,'wb').write(bytes(raw))
print('페인트 %d슬롯 (fit-to-advance) → %s'%(n,ROM))

# --- 렌더 시뮬 프리뷰 ---
from PIL import Image
def sim(text, smallcaps=False):
    seq=[]
    for i,ch in enumerate(text):
        o=ord(ch)
        if ch==' ': seq.append(32)
        elif smallcaps and i>0 and 65<=o<=90: seq.append(o+27)
        elif 97<=o<=122: seq.append(o-5)
        elif o==95: seq.append(122)
        else: seq.append(o)
    W=sum(rec(c)[0] for c in seq)+4
    img=Image.new('L',(W,10),0); x=2
    for c in seq:
        w,fl,off=rec(c)
        for cx in range(w):
            b=raw[cmapbase+off+cx]
            for y in range(8):
                if (b>>y)&1: img.putpixel((x+cx,y+1),255)
        x+=w
    return img
tests=[('COGNOSCENTI',True),('BADGER',True),('Cognoscenti  Badger  Hellenbach',False),
       ('$1000  0123456789  50%!',False),('j_nutter07  MEDAL_GOLD',False),
       ('The quick brown fox jumps over the lazy dog.',False)]
imgs=[sim(t,sc) for t,sc in tests]
W=max(i.width for i in imgs); H=sum(i.height+2 for i in imgs)
comb=Image.new('L',(W,H),30); y=0
for im in imgs: comb.paste(im,(0,y)); y+=im.height+2
comb=comb.resize((W*5,H*5),Image.NEAREST)
comb.save('PREVIEW_ascii_dalmoori.png')
print('saved PREVIEW_ascii_dalmoori.png')
