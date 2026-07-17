#!/usr/bin/env python3
"""NDS 전체 한글화 빌더(in-place) — §7-4/§7-6/§7-7 위에 전 컨테이너로 확장.

- 컨테이너 매핑: nds_container_map.json (json_idx -> NDS off/end/nstr, nstr-LCS 정렬).
- 번역: translations.json (208 컨테이너 한글). 문자열 인덱스로 대응.
- 전역 음절→폰트 rec-index 배정(width10, ASCII/제어 슬롯 제외). 코드=0x4000|idx.
- 글리프: dalmoori 8px 1bpp를 cmapbase+off 에 페인트(§7-6: base=fa-0x7c).
- 컨테이너 재작성: 마커(ff0c ff00)+sep(20 0a)+본문. 용량초과분은 최장 문자열부터
  트림해 in-place 수용(재배치 회피). 미매핑 컨테이너는 원본 유지.
산출: gtactw_jp_KR.nds
"""
import struct, json, re, os
from PIL import Image, ImageFont, ImageDraw
from title_header_alias import apply_alias, basechar, ALIAS_CHARS

ROM='gtactw_jp.nds'
FA_OFF=0x1efc00; BIAS=-0x7c

# --- 폰트: KR_FONT=galmuri7(기본)|galmuri9|dalmoori ---
# galmuri7 = DS계열 픽셀폰트의 8px(7px) 전용 설계 + BDF 비트맵을 픽셀-퍼펙트로 사용.
#   TTF→8px 축소(galmuri9/dalmoori)의 대각선 흩어짐·형태붕괴 없음. 가/기·아/이 네이티브 구분
#   (합성 tick 불필요). 이게 "8px 전용 한글" 요구의 정답.
FONTS={
    'dalmoori': ('fonts/dalmoori_new/dalmoori.ttf', 8),
    'galmuri9': ('fonts/ext/Galmuri9.ttf', 9),
    'galmuri11': ('fonts/ext/Galmuri11.ttf', 11),
}
BDF_FONTS={'galmuri7':'fonts/ext/Galmuri7.bdf', 'galmuri7_wide':'fonts/ext/Galmuri7.bdf',
           'galmuri9_8':'fonts/ext/Galmuri9.bdf', 'galmuri11_8':'fonts/ext/Galmuri11.bdf'}
# galmuri7_wide = Galmuri7(8px 전용, ㄹ 등 획분리 깨끗)을 '가로 nearest-neighbor 확대'(WIDEN폭)로 크게.
#   세로는 그대로(획 안 뭉갬) → 크게 보이되 식별성 유지. Galmuri11류 축소는 ㄹ 뭉갬으로 불가.
FONTKEY=os.environ.get('KR_FONT','dalmoori')   # 확정폰트: dalmoori(사용자선호). 획 굵기 균일화 교정 진행(2026-07-07)
# 149 크래시 이분탐색용: 이 json_si 범위 [LO,HI)만 번역, 나머지는 원문유지. 기본=전체.
KR149LO=int(os.environ.get('KR_149LO','-1')); KR149HI=int(os.environ.get('KR_149HI','9999999'))
WIDEN=int(os.environ.get('KR_WIDE','9'))  # 가로확대 목표폭(<=10, galmuri7_wide용)
OUT=os.environ.get('KR_OUT', 'gtactw_jp_KR.nds' if FONTKEY in ('dalmoori','galmuri7','galmuri7_wide','galmuri9_8','galmuri11_8','custom') else 'gtactw_jp_KR_%s.nds'%FONTKEY)
_THRESH=100
CUSTOM=FONTKEY=='custom'   # 엑셀로 직접 편집한 글리프(custom_glyphs.json)+Galmuri7 폴백
IS_BDF=(FONTKEY in BDF_FONTS) or CUSTOM
TICK=os.environ.get('KR_TICK','1')=='1' and (not IS_BDF) and FONTKEY.startswith('galmuri')
LEFTBOOST=os.environ.get('KR_LEFTBOOST','1')=='1' and (not IS_BDF)   # ㅓ계열 곁가지 강화(달무리 가독성)
NORM_BASELINE=os.environ.get('KR_NORM_BASELINE','1')=='1' and (not IS_BDF)  # ★ㅗ/ㅡ 가로모음 음절(7px) 하단정렬 균일화. 기본 ON.
if not IS_BDF:
    FONT_TTF,FONT_SIZE=FONTS[FONTKEY]
    _pilfont=ImageFont.truetype(FONT_TTF, FONT_SIZE)
    # 픽셀폰트 정확변환: em(1unit=1px)로 렌더 → 픽셀격자(=em/8 units)에 정렬 → 중앙샘플.
    # dalmoori: unitsPerEm=64, 1픽셀=8units. bbox/작은크기 렌더는 안티에일리어싱으로 뭉갬.
    try:
        from fontTools.ttLib import TTFont as _TTF
        _EM=_TTF(FONT_TTF)['head'].unitsPerEm
    except Exception: _EM=64
    _PIX=max(1,_EM//8)
    _pilfont_em=ImageFont.truetype(FONT_TTF,_EM)

_BDF=None
def _load_bdf(path):
    g={}; enc=None; bbx=None; inbmp=False; bmp=[]
    for line in open(path,encoding='latin1'):
        line=line.rstrip('\n')
        if line.startswith('STARTCHAR'): bmp=[]; enc=None; bbx=None
        elif line.startswith('ENCODING'): enc=int(line.split()[1])
        elif line.startswith('BBX'): bbx=list(map(int,line.split()[1:]))
        elif line.startswith('BITMAP'): inbmp=True; bmp=[]
        elif line.startswith('ENDCHAR'):
            inbmp=False
            if enc is not None and bbx: g[enc]=(bbx,bmp)
        elif inbmp: bmp.append(line.strip())
    return g
if IS_BDF:
    _BDF=_load_bdf(BDF_FONTS.get(FONTKEY,'fonts/ext/Galmuri7.bdf'))
_CUSTOM={}
if CUSTOM:
    import json as _cj
    if os.path.exists('custom_glyphs.json'):
        _CUSTOM={k:list(v) for k,v in _cj.load(open('custom_glyphs.json',encoding='utf-8')).items()}
    print('custom mode: %d edited glyphs (+Galmuri7 fallback)'%len(_CUSTOM))

def _bdf_cols(ch, w=10):
    o=ord(ch)
    if o not in _BDF: return [0]*w
    (bw,bh,bx,by),bmp=_BDF[o]
    cols=[0]*w
    wide = (FONTKEY=='galmuri7_wide')
    tw = min(WIDEN, w) if wide else min(bw, w)   # 가로 목표폭
    for ry,row in enumerate(bmp):
        # 세로: <=8px면 baseline 정렬(by 반영: 마침표·받침 하단 배치), >8px면 비례축소(OR).
        # 셀 baseline row=7(하단1px 여백). BDF 원점=baseline, by=좌하단 offset(위+).
        if bh<=8: cy=(7-by-bh)+ry
        else: cy=(ry*8)//bh
        if cy<0: cy=0
        if cy>=8: cy=7
        v=int(row,16); nbits=len(row)*4
        for gx in range(tw):
            sx = (gx*bw)//tw if (wide and bw>0) else gx   # 가로 nearest-neighbor 확대
            if sx<bw and (v>>(nbits-1-sx))&1: cols[gx]|=1<<cy
    return cols

# 오른쪽 tick 모음(중성 index): ㅏ0 ㅐ1 ㅑ2 ㅒ3 -> tick 개수
_RIGHT_TICK={0:1,1:1,2:2,3:2}
def _medial(ch):
    o=ord(ch)
    if not (0xAC00<=o<=0xD7A3): return None
    return ((o-0xAC00)%588)//28

def _add_right_tick(cols, nticks):
    """세로획(오른쪽 rows1~6 대부분 찬 컬럼) 오른쪽에 tick 추가."""
    vcol=-1
    for cx in range(9,-1,-1):
        if sum(1 for ry in range(1,7) if (cols[cx]>>ry)&1)>=4: vcol=cx; break
    if vcol<0 or vcol+1>=10: return cols
    t=vcol+1
    if nticks==1: cols[t]|=(1<<3)
    else: cols[t]|=(1<<2); cols[t]|=(1<<5)
    return cols

# ㅓㅔㅕㅖ 등 '왼쪽 곁가지' 중성 index (세로획 왼쪽으로 짧은 가로)
_LEFT_MEDIALS={4,5,6,7}   # ㅓ4 ㅔ5 ㅕ6 ㅖ7
def _boost_left_tick(cols):
    """달무리 8px에서 ㅓ계열 곁가지가 1px뿐이라 저해상도서 ㅣ(디)로 오인됨(2026-07-07 사용자지적).
       세로획을 찾아 그 왼쪽 곁가지 컬럼의 획을 위로 1px 늘려 2px로 강화(더↔디 구별)."""
    n=len(cols); vcol=-1
    for cx in range(n-1,-1,-1):
        if sum(1 for ry in range(1,7) if (cols[cx]>>ry)&1)>=4: vcol=cx; break
    if vcol<1: return cols
    lc=vcol-1
    rows=[ry for ry in range(1,7) if (cols[lc]>>ry)&1]
    if not rows: return cols
    # 곁가지(세로획 왼쪽 짧은획)만 위로 1px 확장; 세로획 자체(rows>=4연속)는 건드리지 않음
    if len(rows)>3: return cols   # 초성/받침 획이 겹친 컬럼이면 스킵
    # ★ㅕ/ㅖ 두 곁가지 보호(2026-07-15 사용자 '명의 ㅕ가 ㅓ처럼 보임'): 곁가지가 비연속(gap 존재)
    #   이면 위로 늘릴 때 두 곁가지가 붙어 ㅓ처럼 한 덩어리가 됨 → 스킵해 두 곁가지 유지.
    if rows[-1]-rows[0]+1 != len(rows): return cols
    for ry in rows:
        if ry-1>=1: cols[lc]|=1<<(ry-1)
    return cols

# ===== 16px 모드: 2차렌더(0x2000e84)를 글자 하단절반으로 활용 =====
#  1차렌더=위8px(off), 2차렌더=아래8px(off+width). Galmuri11(11px, 사용자 기준폰트)을
#  16행 셀에 native 배치(세로 다운스케일 없음=깨끗) + 가로만 목표폭으로 스케일.
#  2배 크기 대사폰트. ARM9 0x02000ee8(subne r3,#1)->nop 로 2차렌더가 off+width 읽게 함(fix_dblrender.py).
KR_16 = os.environ.get('KR_16','0')=='1'
_G16 = _load_bdf('fonts/ext/Galmuri11.bdf') if KR_16 else {}
G16_ROW = int(os.environ.get('KR_16ROW','0'))   # 글리프 세로 시작행(0=상단정렬)
def glyph16(ch, w=9):
    """16px 글리프 -> (top[w], bottom[w]) 각각 8행 컬럼바이트. 세로 native, 가로 w로 스케일."""
    o=ord(basechar(ch)); grid=[[0]*w for _ in range(16)]
    if o in _G16:
        (bw,bh,bx,by),bmp=_G16[o]
        for ry,row in enumerate(bmp):
            yy=G16_ROW+ry
            if yy<0 or yy>=16: continue
            v=int(row,16); nb=len(row)*4
            for gx in range(w):
                sx=(gx*bw)//w if bw>w else gx     # 가로 nearest-neighbor 스케일
                if sx<bw and (v>>(nb-1-sx))&1: grid[yy][gx]=1
    top=[0]*w; bot=[0]*w
    for x in range(w):
        for ry in range(8):
            if grid[ry][x]:   top[x]|=1<<ry
            if grid[8+ry][x]: bot[x]|=1<<ry
    return top,bot

_HIRES_THR=float(os.environ.get('KR_HIRES_THR','0.40'))  # 픽셀 잉크 커버리지 임계(획 굵기 균일화)
def _ttf_hires_cols(ch, w=10):
    """픽셀폰트 TTF: em(1unit=1px) 렌더 + em 좌상단 고정격자(P=em/8). 픽셀 '전체영역 커버리지'
       (>=40%면 on). 중앙50%샘플은 획이 픽셀중앙 벗어나면 누락→굵기불균일/획끊김(2026-07-07
       사용자지적). 전체영역+낮은임계로 원본획 충실·균일. dalmoori류 정확변환."""
    P=_PIX; M=P
    img=Image.new('L',(_EM+M*3,_EM+M*3),0); dr=ImageDraw.Draw(img)
    try: dr.text((M,M),ch,font=_pilfont_em,fill=255,anchor='la')
    except TypeError: dr.text((M,M),ch,font=_pilfont_em,fill=255)
    px=img.load(); W=img.width; H=img.height; cols=[0]*w
    for cx in range(w):
        for ry in range(8):
            on=tot=0
            for sy in range(P):
                for sx in range(P):
                    xx=M+cx*P+sx; yy=M+ry*P+sy
                    if 0<=xx<W and 0<=yy<H:
                        tot+=1
                        if px[xx,yy]>=128: on+=1
            if tot and on>=tot*_HIRES_THR: cols[cx]|=1<<ry
    return cols

# 달무리에 글리프 없는 문장부호 수제(2026-07-13 빈글리프 검출): em/en 대시=중앙 가로선.
# 달무리 8px에서 '—'는 잉크0(빈칸) → 이메일 40곳서 안 보임. row3~4 가로바로 대체.
_PUNCT_GLYPH={'—':lambda w:[0]+[0x18]*max(1,w-2)+[0], '–':lambda w:[0]+[0x18]*max(1,w-2)+[0],
              '―':lambda w:[0]+[0x18]*max(1,w-2)+[0]}
def glyph_cols(ch, w=10):
    """8px 1bpp 컬럼 추출. custom(엑셀편집)>수제부호>BDF>TTF(고해상도 다운샘플) 우선순위."""
    ch=basechar(ch)   # 헤더 PUA 별칭은 본래 글자로 렌더(대사폰트 슬롯도 비워두지 않는다)
    if CUSTOM and ch in _CUSTOM:
        c=list(_CUSTOM[ch]); return (c+[0]*w)[:w]
    if ch in _PUNCT_GLYPH:
        c=_PUNCT_GLYPH[ch](w); return (c+[0]*w)[:w]
    if IS_BDF:
        return _bdf_cols(ch, w)
    cols=_ttf_hires_cols(ch, w)
    m=_medial(ch)
    if TICK and m in _RIGHT_TICK: cols=_add_right_tick(cols,_RIGHT_TICK[m])
    if LEFTBOOST and m in _LEFT_MEDIALS: cols=_boost_left_tick(cols)
    # ★baseline 정규화(2026-07-15, 사용자 '대사폰트 크기 불균일'): ㅗ/ㅡ계열 가로모음 음절은
    #   모음 가로줄이 row6에서 끝나 row7 비움=1px 짧아 위로 떠 보임(측정 28/112자). fill 방식:
    #   자음은 위(row0)에 두고 하단바를 row7로 내리며 세로획을 row6까지 연장해 셀을 채움
    #   (shift-down은 상단 gap 유발=사용자 '보 위가 비어 작아보임' → 폐기). ASCII/부호 제외.
    if NORM_BASELINE and 0xAC00<=ord(ch)<=0xD7A3:
        rr=[y for y in range(8) if any((c>>y)&1 for c in cols)]
        if rr and max(rr)==6 and min(rr)==0:
            out=[]
            for c in cols:
                nc=c
                if (c>>6)&1: nc=(nc & ~(1<<6)) | (1<<7)   # 하단바 row6->row7
                if (c>>5)&1: nc|=(1<<6)                     # 세로획(row5) 있으면 row6까지 연장
                out.append(nc)
            cols=out
    return cols

def font_base(raw):
    fat=struct.unpack_from('<I',raw,0x48)[0]
    wad=struct.unpack_from('<I',raw,fat+194*8)[0]
    return wad+FA_OFF

TOK=re.compile(r'<([0-9a-fA-F]{2,4})>')

# ===== PSP 버튼토큰 -> NDS 아이콘 글리프코드(2026-07-07 규명) =====
# NDS 버튼아이콘=메인폰트 글리프 0xa8~0xc3(fl=0x03, 2bpp 컬러 planar). PSP ffXX 토큰을
# 그대로 방출하면 글리프범위 밖이라 빈칸 → 여기서 변환. 근거: nds2psp 디코더 확정
# (ff10→a8..ff15→ad,ff18→b0,ff1c→b4,ff28→bf) + 원본 위치대조 확정(ff17→af,ff1a→b2,
# ff1b→b3,ff20→b8,ff23→ba,ff27→be,ff31→bd(십자키),ff2d→ac) + 사이끼움(ff14,16,19,1d~1f,21).
# ff2e/2f/30(PSP L/R계열)=NDS 아이콘 없음 → L(ac)/R(ad) 수렴. ff21/22(도움말 [i]/[?])→b9 수렴.
# ff32/33(™/PSP로고)=NDS 무관 → 드롭. ff0f=색상 → 네이티브 ff0c로.
BTN_NDS={0xff10:0xa8,0xff11:0xa9,0xff12:0xaa,0xff13:0xab,0xff14:0xac,0xff15:0xad,
 0xff16:0xae,0xff17:0xaf,0xff18:0xb0,0xff19:0xb1,0xff1a:0xb2,0xff1b:0xb3,0xff1c:0xb4,
 0xff1d:0xb5,0xff1e:0xb6,0xff1f:0xb7,0xff20:0xb8,0xff21:0xb9,0xff22:0xb9,0xff23:0xba,
 0xff27:0xbe,0xff28:0xbf,0xff2d:0xac,0xff2e:0xad,0xff2f:0xac,0xff30:0xad,0xff31:0xbd,
 0xff0f:0xff0c}
BTN_DROP={0xff32,0xff33}   # PSP 전용 기호(™·PSP로고) — NDS엔 없음

def tokenize(v):
    """번역 문자열 -> 토큰열. ('ctrl',code) | ('ch',char). 제어코드 보존."""
    out=[]; i=0
    while i<len(v):
        m=TOK.match(v,i)
        if m:
            out.append(('ctrl',int(m.group(1),16))); i=m.end()
        else:
            out.append(('ch',v[i])); i+=1
    return out

def main():
    raw=bytearray(open(ROM,'rb').read())
    fa=font_base(raw); cmapbase=fa+BIAS
    n_recs=struct.unpack_from('<H',raw,fa+2)[0]
    def rec(idx): return struct.unpack_from('<BBH',raw,cmapbase+idx*4)

    tr=json.load(open('translations.json',encoding='utf-8'))
    # NDS 전용 간결본 오버라이드(트림 회피용). PSP는 정본 원본 유지, NDS만 이걸로 짧게.
    tr_nds={}
    if os.path.exists('translations_nds.json'):
        tr_nds=json.load(open('translations_nds.json',encoding='utf-8'))
        print('NDS 간결 오버라이드: %d컨테이너'%len(tr_nds))
    cmap=json.load(open('nds_container_map.json'))
    # 완전일치 검증 안 된(불확실) nds_si는 원문유지 → 오라우팅 크래시 방지. (일본어 디코더 정렬)
    keep_orig={}
    if os.path.exists('nds_keep_original.json'):
        keep_orig={k:set(v) for k,v in json.load(open('nds_keep_original.json')).items()}
        print('원문유지(불확실 매핑): %d컨테이너 %d문자열'%(len(keep_orig),sum(len(v) for v in keep_orig.values())))

    # 서수 직접 오버라이드: strmap 우회. {"162":{"5":"음악",...}} — 런타임 고정서수 라벨용(실기확정).
    slot_override={}
    if os.path.exists('nds_slot_override.json'):
        slot_override=json.load(open('nds_slot_override.json',encoding='utf-8'))
        print('서수 직접오버라이드: %d컨테이너 %d슬롯'%(len(slot_override),sum(len(v) for v in slot_override.values())))
    # capacity = 파일순서상 다음 DS_GXT 컨테이너까지(전체 196개 기준!).
    # 매핑된 175개만 쓰면 사이에 낀 미매핑 컨테이너를 덮어써 손상됨(부팅 hang 원인).
    allc=[]; pos=0
    while True:
        i=raw.find(b'DS_GXT',pos)
        if i<0: break
        pos=i+1
        ns=struct.unpack_from('<H',raw,i+6)[0]
        if 0<ns<=4000: allc.append(i)
    allc=sorted(set(allc))
    def cap(off):
        i=allc.index(off) if off in allc else None
        if i is None:
            import bisect; i=bisect.bisect_left(allc,off)
        return (allc[i+1]-off) if i+1<len(allc) else 0x400

    # NDS 문자열 인덱스 si -> 번역 문자열(strmap: nds_si -> json_si)
    def tstr(ji,info,si):
        if ji in slot_override and str(si) in slot_override[ji]:  # 서수 직접오버라이드(최우선)
            return apply_alias(slot_override[ji][str(si)])
        if ji in keep_orig and si in keep_orig[ji]: return ''  # 불확실 매핑=원문유지(안전)
        sm=info.get('strmap')
        jsi=sm.get(str(si),si) if sm else si
        if ji=='149' and not (KR149LO<=int(jsi)<KR149HI): return ''  # 149 이분탐색 범위밖=원문유지
        if ji in tr_nds and str(jsi) in tr_nds[ji]:  # NDS 간결본 우선(트림 회피)
            return apply_alias(tr_nds[ji][str(jsi)])
        return apply_alias(tr[ji].get(str(jsi),''))

    # --- 전역 음절 수집(제어코드/ASCII 제외한 모든 문자) ---
    # ★2026-07-17 버그수정: 여기서 tstr()만 쓰면 **NDS 간결본(tr_nds)** 기준으로만 음절을 모은다.
    #   그런데 repack_expand_final(build_full)은 컨테이너를 **full 번역(tr)**으로 재인코딩한다
    #   → full에만 있는 음절이 assign에 없어 enc_string이 **공백(0x20)으로 떨궈** 글자가 통째로 실종.
    #   (실제: 찹/꽁/딤/꿔/촬/삿/낳 등 48자 → "게이지가 찹니다"→"게이지가  니다")
    #   여태 안 터진 건 v1.2.8~12가 폰트 미변경(repack만)이라 옛 kr_assign(1187자)이 우연히 커버했기 때문.
    #   → 간결본과 full **양쪽 합집합**으로 수집해야 어느 쪽이 ROM에 실려도 안전.
    def tstr_full(ji,info,si):   # repack_expand_final.tstr 과 동일 의미
        if ji in slot_override and str(si) in slot_override[ji]: return apply_alias(slot_override[ji][str(si)])
        sm=info.get('strmap'); jsi=str(sm.get(str(si),si)) if sm else str(si)
        return apply_alias(tr[ji].get(jsi,''))
    syset=[]; seen=set()
    for ji,info in cmap.items():
        if ji not in tr: continue
        nstr=int(info['nstr'])
        for si in range(nstr):
            for src in (tstr(ji,info,si), tstr_full(ji,info,si)):
                for typ,val in tokenize(src):
                    if typ!='ch': continue
                    o=ord(val)
                    if val=='\n' or (0x20<=o<0x7f): continue
                    if val not in seen: seen.add(val); syset.append(val)
    # 타이틀폰트(604슬롯 한계) 우선 음절: 코드가 0x4023+604 안에 오도록 pool 앞쪽 배정
    if os.path.exists('title_syllables.txt'):
        pri=[ch for ch in open('title_syllables.txt',encoding='utf-8').read() if not ch.isspace()]
        pri_in=[ch for ch in dict.fromkeys(pri) if ch in seen]
        rest=[ch for ch in syset if ch not in set(pri_in)]
        syset=pri_in+rest
        print('타이틀 우선 음절 %d개 선두 배정'%len(pri_in))
    print('global syllables:',len(syset))

    # --- 배정 풀: width10 rec-index >=0x80, 제어/마커 제외 ---
    # ★2026-07-17 v1.2.25: 헤더 글자 = **PUA 별칭**(title_header_alias). 예전엔 '주의경고' 본문자를
    #   그대로 썼는데, 그러면 '주'/'경'/'고'가 든 라벨 81종("경찰서"·"최고 점수"·"잠시 기다려 주세요")이
    #   전부 그 글자만 커졌다. 별칭은 헤더 문자열에서만 나오므로 부작용이 원천적으로 없다.
    #   title_kr_patch의 HEADERCHARS와 동일해야 함 → 양쪽 다 ALIAS_CHARS를 import한다.
    HEADER_SYL=ALIAS_CHARS
    reserved=set(range(0,0x80)) | {0xff00&0x3fff, 0xff0c&0x3fff}
    pool=[]
    for idx in range(n_recs):
        if idx in reserved: continue
        w,fl,off=rec(idx)
        if w==10: pool.append(idx)
    print('width10 pool:',len(pool),'need',len(syset))
    assert len(pool)>=len(syset),'not enough slots'
    # 타이틀 음절 = 타이틀폰트 유효슬롯(한자영역 300~603) 코드에 직접 선두배정.
    # 인접배정 허용(300·301·302 연속페인트 실기실증, 글리프폭<=13 조건 — title_kr_patch가 보장).
    # 유효코드 중 메인폭10(pool)이 우선, 부족분은 메인폭9 슬롯(dalmoori 8px 글리프 수용, 자간 1px 감소뿐).
    if os.path.exists('title_valid_codes.json') and os.path.exists('title_syllables.txt'):
        valid=set(json.load(open('title_valid_codes.json')))
        tchars=[c for c in dict.fromkeys(open('title_syllables.txt',encoding='utf-8').read()) if not c.isspace() and c in seen]
        # ★헤더 PUA 별칭은 title_syllables.txt에 넣을 수 없다(사람이 읽는 파일). 여기서 뒤에 붙여
        #   타이틀 유효슬롯을 반드시 받게 한다 — 못 받으면 slot>=N이라 페인트가 통째로 누락된다.
        tchars+=[c for c in ALIAS_CHARS if c in seen and c not in tchars]
        vp=[idx for idx in pool if (0x4000|idx) in valid]
        extra=[c&0x3fff for c in sorted(valid) if (c&0x3fff) not in set(pool)]
        vall=vp+extra
        assert len(tchars)<=len(vall),'title syllables %d > valid slots %d'%(len(tchars),len(vall))
        assign={}
        for k,ch in enumerate(tchars): assign[ch]=vall[k]
        used=set(vall[:len(tchars)])
        remaining=[idx for idx in pool if idx not in used]
        # ★2026-07-17 근본수정: 비-타이틀 글자는 **타이틀 슬롯 범위 위쪽 idx**를 먼저 준다.
        #   title_kr_patch는 slot<N인 배정 한글을 전부 title에 페인트한다. remaining이 오름차순이면
        #   비-타이틀 글자가 저슬롯(원본 한자가 이웃)에 앉아 → 원본 글리프를 덮고 2차렌더 그림자
        #   파편을 뒤집어써 깨진다('받' slot178 → "받은편지함" 깨짐, A/B 실증).
        #   idx > max(valid idx) 이면 slot >= N → title_kr_patch가 건드리지 않음 = 완전 차단.
        maxv=max(c&0x3fff for c in valid)
        hi=[i for i in remaining if i>maxv]; lo=[i for i in remaining if i<=maxv]
        remaining=hi+lo   # 부족하면 lo로 폴백(그때만 저슬롯 사용)
        rest=[ch for ch in syset if ch not in assign]
        assert len(rest)<=len(remaining),'rest overflow'
        if len(rest)>len(hi):
            print('  ⚠비-타이틀 %d자 중 %d자가 타이틀범위 저슬롯 사용(그림자 위험)'%(len(rest),len(rest)-len(hi)))
        else:
            print('  비-타이틀 %d자 전부 타이틀범위 밖(idx>%d) 배정 → 저슬롯 오염 0'%(len(rest),maxv))
        for k,ch in enumerate(rest): assign[ch]=remaining[k]
        # ★그림자 제거(2026-07-08 사용자 '이/연락처 노이즈'): 타이틀 2차렌더는 이전 슬롯 데이터를
        # 그림자로 그림. title_kr_patch는 이전 슬롯이 '미배정'이면 클리어(그림자0)하나, 배정글자면
        # 생략→그 글자 조각이 새어나옴. → 노이즈 지적 글자(라벨 실표시)의 이전 title슬롯을 비운다:
        # 이전 글자를 여분 유효슬롯으로 이주 → 이전슬롯 미배정 → title_kr_patch가 클리어 → 그림자 없음.
        PROBLEM=set('이메일연락처멀티플레어옵션통계브핑라디오지도기록'+HEADER_SYL)  # 카러셀 라벨 실표시 음절
        # 사용자 지적 우선순위(여분 슬롯이 유한하므로 핵심 글자부터 그림자방지)
        # ★2026-07-17: 대화상자 헤더 글자도 그림자방지 대상(이웃 슬롯 비우기). 안 넣으면
        #   2차렌더가 이웃 글리프를 헤더 아래 그림자로 그려 깨짐('경고' 실기 확정).
        PRIO=[c for c in HEADER_SYL+'이어록락기연처멀티플레메일옵션브리핑라디오지도통계' if c in assign]
        PRIO+=[c for c in PROBLEM if c in assign and c not in PRIO]
        assigned=set(assign.values())
        valididx=set(c&0x3fff for c in valid)
        empty=[i for i in sorted(valididx) if i not in assigned]
        idx2ch={v:k for k,v in assign.items()}
        moved=[]
        for ch in PRIO:
            for d in (-1,+1):   # 이전+다음 슬롯 모두 비움(그림자 소스 방향 불확정 대비)
                nidx=assign[ch]+d
                if nidx in assigned and nidx in valididx:
                    nch=idx2ch.get(nidx)
                    if nch and nch not in PROBLEM and empty:
                        ni=empty.pop()
                        assign[nch]=ni; assigned.discard(nidx); assigned.add(ni)
                        # 로그는 basechar로 — PUA 별칭을 그대로 print하면 cp949 파이프에서 죽는다
                        idx2ch.pop(nidx,None); idx2ch[ni]=nch; moved.append('%s%+d'%(basechar(ch),d))
        print('타이틀 음절 직접배정: %d개(유효 %d), 그림자방지 이주 %d: %s'%(len(tchars),len(vall),len(moved),','.join(moved)))
        # ★★2026-07-17 사전조치: 이 폰트의 함정 2종을 **불변식으로 강제**한다.
        #   (1) narrow: title_kr_patch는 "다음 슬롯이 라벨 글자"인 글자를 Galmuri9(작게) 렌더
        #       → 라벨 앞 글자가 제멋대로 작아짐('통계'의 '계'만 작음).
        #   (2) 그림자: 2차렌더가 이웃 슬롯 글리프를 그림자로 그림(헤더 '경고' 깨짐).
        #   둘 다 **"보호글자(라벨+헤더)의 이웃 슬롯을 비우면"** 동시에 소멸한다
        #   (title_kr_patch는 이웃이 미배정이면 clear → 그림자원 0, narrow 조건 불성립).
        #   → 보호글자 slot±1을 '금지구역'으로 두고, 거기 있는 글자를 금지구역 밖 빈슬롯으로 이주.
        _LAB=set(os.environ.get('KR_LABEL_CHARS','멀티플레이어연락처브리핑옵션통계이메일켬끔차고게호스트배저정보네트워크선택무선'))
        _PROT=_LAB | set(HEADER_SYL)
        # 0단계: 보호글자끼리 인접하면(둘 다 이웃을 못 비움) 뒤쪽을 먼저 떼어놓는다.
        for _ in range(10):
            _i2c={v:k for k,v in assign.items()}; _asg=set(assign.values())
            _pp=[_i2c[v+1] for ch,v in assign.items()
                 if ch in _PROT and (v+1) in _i2c and _i2c[v+1] in _PROT]
            _pp=list(dict.fromkeys(_pp))
            if not _pp: break
            _ps={v for c,v in assign.items() if c in _PROT}
            _fb={v+d for v in _ps for d in (-1,+1)}
            _sp=[i for i in sorted(valididx) if i not in _asg and i not in _fb and i not in _ps]
            if not _sp: break
            _k=0
            for c in _pp:
                if not _sp: break
                assign[c]=_sp.pop(0); _k+=1
            if _k==0: break
        _protslots={v for ch,v in assign.items() if ch in _PROT}
        _forbid={v+d for v in _protslots for d in (-1,+1)} - _protslots
        _i2c={v:k for k,v in assign.items()}
        _vict=[_i2c[v] for v in sorted(_forbid) if v in _i2c]
        _asg=set(assign.values())
        _safe=[i for i in sorted(valididx) if i not in _asg and i not in _forbid and i not in _protslots]
        _n=0
        for ch in _vict:
            if not _safe: break
            assign[ch]=_safe.pop(0); _n+=1
        # 검증
        _i2c={v:k for k,v in assign.items()}
        _narrow=[_i2c[v] for v in _i2c if (v+1) in _i2c and _i2c[v+1] in _LAB]
        _shadow=[ch for ch,v in assign.items() if ch in _PROT and ((v-1) in _i2c or (v+1) in _i2c)]
        print('사전조치: 보호글자 %d자, 금지구역 %d슬롯, 이주 %d/%d (안전빈슬롯 잔여 %d)'
              %(len(_protslots),len(_forbid),_n,len(_vict),len(_safe)))
        print('  → ★narrow(작게)될 글자 %d개 %s / ★이웃있는 보호글자 %d개 %s'
              %(len(_narrow),''.join(basechar(c) for c in _narrow[:12]),
                len(_shadow),''.join(basechar(c) for c in _shadow[:12])))
        # ★★2026-07-18 v1.2.29: 헤더 별칭(주/의/경/고)을 **확장영역(slot>=605)의 고립 w16 슬롯**에
        #   재배치. 근본원인(실기 확정): 별칭이 저슬롯(원본영역)에 앉으면 인접 w15 슬롯과 planar
        #   바이트를 물리적으로 공유(w16 xshift=3 저장) → 대화상자 헤더 렌더가 slot-1을 그림자원으로
        #   읽어 별칭 좌측컬럼(글리프 일부)을 표출 → '의'/'경' 깨짐('주'는 이웃이 우연히 w16이라 정상).
        #   expand_titlefont 신규슬롯(604~)은 전부 w16(NEWGLYPH_W) → 확장영역 고립슬롯이면 바이트
        #   공유 0 + 이웃 비움(title_kr_patch clear)으로 그림자원 완전 클린. font/margin으론 불가.
        ORIG_N=604  # JP 타이틀 원본 슬롯수(신규 확장슬롯은 604부터, 전부 w16)
        _alias=[c for c in ALIAS_CHARS if c in assign]
        _asg2=set(assign.values())
        _iso=[]
        for i in sorted(valididx):
            if i>=ORIG_N+2 and i not in _asg2 and (i-1) not in _asg2 and (i+1) not in _asg2:
                if not _iso or i-_iso[-1]>=3:   # 별칭끼리도 3칸 이상 이격(상호 이웃 방지)
                    _iso.append(i)
            if len(_iso)>=len(_alias): break
        if len(_iso)>=len(_alias):
            for ch,ni in zip(_alias,_iso):
                oldi=assign[ch]; assign[ch]=ni
                _asg2.discard(oldi); _asg2.add(ni)
            print('헤더 별칭 확장영역 재배치(w16 고립): %s'
                  %{basechar(c):assign[c] for c in _alias})
        else:
            print('⚠헤더 별칭 재배치 실패(고립 w16 슬롯 부족 %d/%d) — 저슬롯 유지'%(len(_iso),len(_alias)))
    else:
        assign={ch:pool[k] for k,ch in enumerate(syset)}
    # 타이틀폰트 미러링용 배정표 내보내기(ch -> 코드 0x4000|idx)
    json.dump({ch:(0x4000|idx) for ch,idx in assign.items()},
              open('kr_assign.json','w',encoding='utf-8'),ensure_ascii=False)

    if KR_16:
        # --- 16px 레이아웃: 모든 사용글자(한글+ASCII)를 20/18B 슬롯에 top+bottom으로 재배치 ---
        ascii_used=set()
        for ji,info in cmap.items():
            if ji not in tr: continue
            for si in range(int(info['nstr'])):
                for typ,val in tokenize(tstr(ji,info,si)):
                    if typ=='ch' and 0x21<=ord(val)<0x7f and val!=' ': ascii_used.add(val)
        W16=9; STRIDE=2*W16; area=0x1c74
        used=[(idx,ch) for ch,idx in assign.items()]+[(ord(c),c) for c in sorted(ascii_used)]
        assert len(used)*STRIDE <= 0x7849-area, 'no room for 16px (%d*%d>%d)'%(len(used),STRIDE,0x7849-area)
        for slot,(idx,ch) in enumerate(used):
            off=area+slot*STRIDE
            top,bot=glyph16(ch,W16)
            for x in range(W16):
                raw[cmapbase+off+x]=top[x]
                raw[cmapbase+off+W16+x]=bot[x]
            struct.pack_into('<BBH',raw,cmapbase+idx*4, W16,0x02,off)   # width=9,flag=0x02,off
        print('painted %d x16px glyphs (Galmuri11, area 0x%x stride %d, row=%d)'%(len(used),area,STRIDE,G16_ROW))
    else:
        # --- 글리프 페인트(8px 선택 폰트) ---
        # ★경계 번짐 대책(2026-07-07 사용자 'PDA라벨 작대기/점'): 일부 레이어 렌더러가 글리프 폭
        # 바로 다음 바이트(off+w = 메모리상 이웃 글리프 데이터)를 1컬럼 더 그림 → 이웃 잉크가
        # 글자 우측에 점/작대기로 표출. 대책: ①한글 잉크를 우측 1px 시프트(col0 공백; dalmoori
        # 8px 잉크는 col0~7이라 w9/10에 무손실 수용) → 페인트끼리 인접시 번짐원 소멸.
        # ②off+w 바이트가 '페인트 안 된' 원본 글리프 데이터면 그 1바이트 제로화(원본 한자
        # 1컬럼 소실 — keep-original 극소수 일본어 문자열에만 영향, 노이즈 제거가 우선).
        painted_offs=set()
        for ch,idx in assign.items():
            painted_offs.add(rec(idx)[2])
        for ch,idx in assign.items():
            w,fl,off=rec(idx)
            # ★2026-07-17 실기제보(빼→빠, 패→파, 찰→칠 + 글자 아래 막대):
            #   렌더러는 슬롯의 **마지막 열을 그리지 않는다**(타이틀폰트 planar가 2면×(w-1)B로
            #   패킹된 것과 같은 규약). ASCII는 잉크가 col w-2까지라 무사했으나, 한글은 w=10을
            #   꽉 채워 ㅐ의 두번째 세로획(col9)·ㅏ의 짧은획이 잘려 나갔다.
            #   → 글리프를 w-1 폭으로 렌더하고 마지막 열은 항상 0으로 남긴다(자간 1px 손해).
            cols=(list(glyph_cols(ch,w-1))+[0]*w)[:w]
            cols[w-1]=0
            if not cols[w-2]:                        # 좌측 여백(우측 1px 시프트) — 마지막열은 계속 0
                cols=[0]+cols[:w-1]
            for x in range(w): raw[cmapbase+off+x]=cols[x]
            if (off+w) not in painted_offs:         # ②원본 이웃의 첫 바이트 제로화
                raw[cmapbase+off+w]=0
        print('painted %d glyphs [font=%s %s tick=%s, edge-guard]'%(len(assign),FONTKEY,'BDF' if IS_BDF else ('@%dpx'%FONT_SIZE),TICK))
        # ASCII/문장부호도 선택폰트로 재렌더. 원본 부호(?등)는 하단점이 2차렌더영역에 있어
        # 점제거 패치에 잘림 → 선택폰트(상단8px내 완결)로 바꿔 해결 + 일관성.
        if os.environ.get('KR_ASCII','1')=='1':
            # ASCII는 슬롯이 고정이고 오염 위험이 없으므로 전량 페인트한다.
            # (과거엔 '번역문에 등장한 ASCII'만 모았다. 실측 결과 그래도 62자 전부 칠해지긴 했으나,
            #  번역 문구가 바뀌면 특정 글자가 JP 폰트로 남을 수 있는 구조라 조건을 없앴다.
            #  ※rec의 flag는 '페인트 여부'가 아니라 원본 폰트 속성이다 — 판정에 쓰지 말 것.)
            au=set(chr(c) for c in range(0x21,0x7f))
            na=0
            # 구두점 수제보정: dalmoori 자동변환이 약한 글리프(2026-07-07 사용자 '! 안보임').
            # '!'=w2: 자동변환 [0,95](1px 세로줄, 실기 비가시) → [95,95] 2px 세로줄+점.
            PUNCT_FIX={'!':[0x5f,0x5f]}
            # JP 차트 정합: 소문자 슬롯=코드-5, '_'=122 (ascii_dalmoori.py 참고 — raw 97~122
            # 슬롯 페인트는 JP small-caps 렌더(코드+27) 슬롯을 오염시킴. 2026-07-12)
            for ch in au:
                code=ord(ch)
                if 97<=code<=122: code-=5
                elif code==95: code=122
                w,fl,off=rec(code)
                if w<=0 or off<=0: continue
                cs=PUNCT_FIX.get(ch) or glyph_cols(ch,w)
                cs=(list(cs)+[0]*w)[:w]
                for x in range(w): raw[cmapbase+off+x]=cs[x]
                na+=1
            print('painted %d ASCII/punct glyphs'%na)

    def enc_string(text, orig_icons=None):
        """번역 문자열 전체를 코드열로(제어코드/이름/본문 모두 보존).
           ★버튼토큰(PSP ffXX)은 원본 NDS 아이콘 시퀀스(orig_icons)를 위치대로 우선 사용
           (2026-07-07: PSP↔NDS 아이콘코드 체계 상이 — ff31→NDS ff16(swim), ff28→ff21(도움말) 등
           36자막 불일치. 원본 아이콘이 게임이 기대하는 정답). orig_icons 없거나 소진시 BTN_NDS 폴백."""
        out=[]; bi=0
        for typ,val in tokenize(text):
            if typ=='ctrl':
                if val in BTN_DROP: continue
                if val in BTN_NDS:  # 버튼토큰
                    if orig_icons is not None and bi<len(orig_icons):
                        out.append(orig_icons[bi])
                    else:
                        out.append(BTN_NDS[val])
                    bi+=1
                else:
                    out.append(val)
            else:
                o=ord(val)
                if val=='\n': out.append(0x0a)
                elif val==' ': out.append(0x20)
                # JP 차트 정합(2026-07-12): 소문자=코드-5(92~117), '_'=122. ascii_dalmoori.py와 세트.
                elif 97<=o<=122: out.append(o-5)
                elif o==95: out.append(122)
                elif 0x21<=o<0x7f: out.append(o)
                else: out.append(0x4000|assign[val])
        return out

    def is_ctrl(code):  # 트림 금지 코드(제어/마커)
        return code>=0xff00 or code<0x20

    def build_container(ji,info,capacity):
        nstr=int(info['nstr'])
        off0=int(info['nds_off'])
        # 원본 NDS 문자열(빈 번역시 제어코드=개행/스페이서 보존용). 크레딧 스크롤 등이 개행 구조에 의존.
        orig=[]; p0=off0+8
        for i in range(nstr):
            ln0=struct.unpack_from('<H',raw,p0)[0]; p0+=2
            orig.append(list(struct.unpack_from('<%dH'%ln0,raw,p0))); p0+=2*ln0
        def build_str(si):
            t=tstr(ji,info,si)
            if t.strip()=='<ffa0>': t=''  # PSP 미번역 마커 단독 → 원문유지(그대로 방출시 NDS 빈문자열 버그)
            if t=='':  # 빈 번역='원문 유지' 의도(크레딧 제작진 실명, 스페이서 등) → 원본 전체 보존.
                return list(orig[si])
            oic=[c for c in orig[si] if 0xa8<=c<=0xc3]  # 원본 NDS 아이콘 시퀀스(위치대로 재사용)
            return enc_string(t, oic)
        strs=[build_str(si) for si in range(nstr)]
        def total():
            return 8+sum(2+2*len(s) for s in strs)
        # 트림: 최장 문자열의 끝쪽 '비제어' 코드부터 제거
        trimmed=0
        while total()>capacity:
            cand=[i for i in range(nstr) if any(not is_ctrl(c) for c in strs[i])]
            if not cand: break
            k=max(cand,key=lambda i:len(strs[i]))
            # 끝에서 비제어 코드 제거
            for j in range(len(strs[k])-1,-1,-1):
                if not is_ctrl(strs[k][j]):
                    strs[k].pop(j); trimmed+=1; break
            else:
                break
        buf=bytearray(b'DS_GXT'); buf+=struct.pack('<H',nstr)
        for s in strs:
            buf+=struct.pack('<H',len(s)); buf+=struct.pack('<%dH'%len(s),*s)
        return buf,trimmed,total()<=capacity

    # 부팅 hang 유발 컨테이너만 원본 유지. json149=무기/아이템 컨테이너(1391 vs NDS 1215):
    # 강제매칭 오정렬이 게임 부팅 초기 로드하는 무기데이터를 손상 → 화이트스크린 hang.
    # 이분탐색으로 149가 유일 범인 확정(나머지 195 전부 번역·부팅OK). 재배치(task#2)로
    # 정확 인덱스 정렬하면 149도 복원 가능.
    SKIP=set(x for x in os.environ.get('KR_SKIP','149').split(',') if x)
    written=0; trimmed_conts=0; total_trim=0; over_fail=0; skipped_risky=0
    for ji,info in cmap.items():
        if ji not in tr: continue
        if ji in SKIP:
            skipped_risky+=1; continue
        off=int(info['nds_off']); c=cap(off)
        buf,tr_n,ok=build_container(ji,info,c)
        if not ok: over_fail+=1; continue
        raw[off:off+len(buf)]=buf
        for k in range(off+len(buf),off+c): raw[k]=0
        written+=1
        if tr_n: trimmed_conts+=1; total_trim+=tr_n

    open(OUT,'wb').write(raw)
    print('wrote %s: containers=%d trimmed=%d(%d codes) failed=%d skipped_risky=%d'%(OUT,written,trimmed_conts,total_trim,over_fail,skipped_risky))

if __name__=='__main__':
    main()
