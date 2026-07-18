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
from nds_full_kr import glyph_cols, font_base, BIAS, _load_bdf

# ★영문 폰트 = galmuri7 (2026-07-16 사용자 '영문은 갈무리7으로 전환'). 한글은 dalmoori 유지.
#   배경: dalmoori ASCII는 TTF→8px 축소라 m/n/u/v/w 뭉갬·굵기불균일이 태생적. galmuri7은 8px
#   전용 픽셀폰트라 전 글자 또렷·균일. 한글(dalmoori)과 베이스라인·높이도 맞음(실측 확인).
#   galmuri7 네이티브 글리프를 col1 시작으로 배치 → baseline_shift가 row7 정렬(한글과 동일).
#   KR_ASCII_FONT=dalmoori 로 두면 구 방식(dalmoori+PUNCT_FIX+fit-to-advance) 복귀 가능.
ASCII_FONT=os.environ.get('KR_ASCII_FONT','galmuri7')
# i/l/I/1은 galmuri7 세로 스템이 1px라 실기 비가시(1='LONG-WAIT' I소실과 동류, '10'의 1 비가시
# 사용자 실기 제보 2026-07-16) → galmuri7 대신 2px 볼드(PUNCT_FIX) 유지. 나머지만 galmuri7.
# (v/w/x/X/Y도 1px지만 대각선이라 가시적 → 제외.)
# ★2026-07-17 v1.2.26: '!' 추가. galmuri7의 '!'는 1px 세로스템이라 i/l/I/1과 동일하게 실기
#   비가시(사용자 '느낌표 점처럼 보임'). galmuri7 전환(2026-07-16) 전엔 PUNCT_FIX 2px 볼드였는데
#   KEEP_BOLD에서 빠지며 조용히 퇴행함 → 복원.
KEEP_BOLD=set('ilI1!'+'\'"')  # 따옴표도 galmuri7 대신 PUNCT_FIX 2px(비가시 회피)
_G7=_load_bdf('fonts/ext/Galmuri7.bdf')
def g7_native(ch):
    """galmuri7 BDF 글리프를 8행 셀에 네이티브 배치(baseline row6), col1 시작. 없으면 None."""
    o=ord(ch)
    if o not in _G7: return None
    (bw,bh,bx,by),bmp=_G7[o]
    cols=[0]*(bw+2)
    for ry,row in enumerate(bmp):
        cy=max(0,min(7,(7-by-bh)+ry))    # _bdf_cols와 동일 baseline 계산(bh<=8)
        v=int(row,16); nb=len(row)*4
        for gx in range(bw):
            if (v>>(nb-1-gx))&1: cols[1+gx]|=1<<cy
    return cols

ROM=sys.argv[1] if len(sys.argv)>1 else 'gtactw_jp_KR_149on.nds'
raw=bytearray(open(ROM,'rb').read())
fa=font_base(raw); cmapbase=fa+BIAS
def rec(idx): return struct.unpack_from('<BBH',raw,cmapbase+idx*4)

# 수제보정: '!'=w2 자동변환이 실기 비가시(2026-07-07) → 2px 세로줄+점
# '0'/'8': 달무리 0=3px dotted-zero(중앙점), 8=좁은허리 → NN확대시 0↔8 혼동(실기 통계 확인).
#   5px 수제 아웃라인으로 교체(rows0-6): 0=중앙 비움, 8=중앙 가로대.
# 'i'/'l'/'I': 달무리 1px 스템이 실기 비가시 수준(2026-07-12 사용자 '라디오 영문 l·i 가늘어').
#   JP 원본은 2px 설계(양 컬럼 잉크·무갭 허용) → 동일하게 2px 볼드화.
#   ★galmuri7 전환(2026-07-16) 후에도 이 3자는 galmuri7의 얇은 1px라 실기 비가시 → 'LONG-WAIT'가
#   'LONG-WAT'로 I 소실(사용자 실기 제보). 그래서 i/l/I는 galmuri7 대신 이 2px 볼드 유지(KEEP_BOLD).
#   (대문자 I는 단어 중간이면 small-caps로 소문자 'i' 슬롯#100에 렌더되므로 'i' 볼드가 핵심.)
# '('/')' : 달무리 잉크가 col3(w-1)에 걸려 일부 렌더러에서 우측 잘림 + '(' 왜소(2026-07-12
#   사용자 지적) → 3px 수제(잉크 col0~2 한정 = w-1 클립세이프). rows0-6 기준(하강은 baseline_shift).
# 'm'/'w'/'W'/'v'/'V': 달무리 원본이 3px뿐이라 NN확대시 중앙 획 소실/뭉갬 → m 판독난, w=u 동형
#   ('www'→'uuu' 오독), v 바닥 뭉개짐. 구 수제(2.0확대 대응 굵은 외곽)는 자연폭(1.0) 전환 후
#   나머지 얇은 글자와 '이질감'(2026-07-15 사용자 지적) + m 여전히 판독난. → galmuri7(8px 네이티브
#   픽셀폰트)의 m/M/v/V/w/w 글리프를 이식(얇고 또렷·일관). 앞 0x00=col1 시작 정렬(달무리 규약).
#   n/u는 달무리 자연폭이 양호해 유지. 세로위치는 baseline_shift가 row7로 하강(타 글자와 동일).
# ★2026-07-17 v1.2.27: 세로스템 굵기 절충(사용자 'l 두꺼움'). 2px 솔리드(bold)는 실기 가시성엔
#   안전하나 뚱뚱함. serif='1.5px'=주열(col0)은 전높이 1px 솔리드 유지 + 보조열(col1)은 상단2·하단2
#   행만(앵커) → 획이 얇아 보이되 양끝 무게로 형태 유지. 중앙 1px가 실기 비가시면 KR_STEM_WEIGHT=bold로
#   즉시 원복(2px). i/l/I/1/! 대상.
# ★2026-07-18 v1.2.42: 기본을 'thin'(순수 1px)으로. serif(1.5px)는 실기서 col1 상하 앵커가
#   "중간이 파이고 두꺼운" 모양으로 보임(사용자 스크린샷: Alchemist/Ticklah의 l).
#   과거 '1px 비가시(LONG-WAT의 I 소실)' 진범은 얇기가 아니라 **galmuri7 이식 글리프의 잉크가
#   col1에만 있어 끝열(w-1) 클리핑에 먹힌 것** — 여기 스템은 잉크가 col0(클립 불가)이므로 1px 안전
#   (한글 달무리 1px 획이 전 화면에서 가시인 것과 동일). 문제 시 KR_STEM_WEIGHT=serif|bold 원복.
STEM_WEIGHT=os.environ.get('KR_STEM_WEIGHT','thin')  # 'thin'(1px, 기본) | 'serif'(1.5px) | 'bold'(2px)
def _serif(solid):
    bits=[b for b in range(8) if (solid>>b)&1]
    if len(bits)<=2: return solid
    keep=set(bits[:2])|set(bits[-2:])
    return sum(1<<b for b in keep)
_STEM_BOLD={'!':[0x5f,0x5f],'i':[0x7a,0x7a],'l':[0x7f,0x7f],'I':[0x7f,0x7f],'1':[0x42,0x7f,0x7c]}
def _stem(ch):
    b=_STEM_BOLD[ch]
    if STEM_WEIGHT=='bold': return list(b)
    # ★2026-07-18 v1.2.29: '1'은 serif/thin 제외(bold 유지). '1'의 col1은 자형의 주 세로획인데
    #   중앙을 비우면 숫자 1이 끊겨 안 보임(실기 '숫자 1 안됨'). 컴파운드라 부적합.
    if ch=='1': return list(b)
    if STEM_WEIGHT=='thin': return [b[0]]      # col0 솔리드 1px만
    return [b[0],_serif(b[1])]
PUNCT_FIX={'!':_stem('!'),
           '0':[0x00,0x3e,0x41,0x41,0x41,0x3e,0x00],
           '8':[0x00,0x36,0x49,0x49,0x49,0x36,0x00],
           'i':_stem('i'),
           'l':_stem('l'),
           'I':_stem('I'),
           '1':_stem('1'),
           # ★2026-07-18 v1.2.29: 작은따옴표/큰따옴표. galmuri7 원본은 1px 세로줄이라 실기 비가시
           #   (사용자 "따옴표가(케니·유 지안 등) 안나온다"). 2px 상단 마크로 키움. baseline_shift 제외
           #   (아래 TOPPUNCT)로 상단 고정 — 따옴표는 baseline이 아니라 어센더 위치.
           "'":[0x07,0x03],
           '"':[0x07,0x03,0x07,0x03],
           '(':[0x00,0x3e,0x41,0x00],
           ')':[0x41,0x3e,0x00,0x00],
           'm':[0x00,0x7c,0x04,0x7c,0x04,0x78],
           'M':[0x00,0x7f,0x06,0x18,0x06,0x7f],
           'v':[0x00,0x0c,0x30,0x40,0x30,0x0c],
           'V':[0x00,0x03,0x1c,0x60,0x1c,0x03],
           'w':[0x00,0x1c,0x60,0x18,0x60,0x1c],
           'W':[0x00,0x0f,0x70,0x0e,0x70,0x0f]}

ASCII_STRETCH=float(os.environ.get('KR_ASCII_STRETCH','1.0'))  # ★기본 1.0=확대끔(자연폭).
# 사용자 지적(2026-07-15 '알파벳에서도 leftboost 꺼야한다'): NN 가로확대(구 2.0)가 세로획을
# 컬럼복제로 두껍게 만들어 m/n/u가 뭉치고 n이 m처럼 보임 → 자연폭 유지로 획 얇고 또렷하게.
def fit_cols(ch, w, maxstretch=None):
    """달무리 잉크를 [col1..col w-2]에 NN 가로확대로 맞춤. w<=3은 무확대. maxstretch=1.0이면 확대끔."""
    if maxstretch is None: maxstretch=ASCII_STRETCH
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
    if ch in (',',"'",'"'): return cols   # 하강부호(,)·상단부호(따옴표)는 시프트 제외
    ys=[y for c in cols for y in range(8) if (c>>y)&1]
    if not ys: return cols
    if max(ys)<=6: return [(c<<1)&0xff for c in cols]
    return [((c<<1)&0xff)|(c&0x80) for c in cols]

def paint(code, ch):
    w,fl,off=rec(code)
    if w<=0 or off<=0:
        print('  [경고] %r code=%d rec 무효(w=%d off=%d)'%(ch,code,w,off)); return 0
    g=g7_native(ch) if (ASCII_FONT=='galmuri7' and ch not in KEEP_BOLD) else None
    if g is not None:
        cols=baseline_shift((g+[0]*w)[:w], ch)   # galmuri7 네이티브(col1) → row7 정렬
    else:
        cols=baseline_shift(fit_cols(ch,w), ch)  # dalmoori 폴백(galmuri7에 없는 글자/모드)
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
