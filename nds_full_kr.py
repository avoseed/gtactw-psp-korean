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

ROM='gtactw_jp.nds'
FA_OFF=0x1efc00; BIAS=-0x7c

# --- 폰트: KR_FONT=galmuri7(기본)|galmuri9|dalmoori ---
# galmuri7 = DS계열 픽셀폰트의 8px(7px) 전용 설계 + BDF 비트맵을 픽셀-퍼펙트로 사용.
#   TTF→8px 축소(galmuri9/dalmoori)의 대각선 흩어짐·형태붕괴 없음. 가/기·아/이 네이티브 구분
#   (합성 tick 불필요). 이게 "8px 전용 한글" 요구의 정답.
FONTS={
    'dalmoori': ('fonts/dalmoori/dalmoori.ttf', 8),
    'galmuri9': ('fonts/ext/Galmuri9.ttf', 9),
    'galmuri11': ('fonts/ext/Galmuri11.ttf', 11),
}
BDF_FONTS={'galmuri7':'fonts/ext/Galmuri7.bdf'}
FONTKEY=os.environ.get('KR_FONT','galmuri7')
OUT=os.environ.get('KR_OUT', 'gtactw_jp_KR.nds' if FONTKEY=='galmuri7' else 'gtactw_jp_KR_%s.nds'%FONTKEY)
_THRESH=100
IS_BDF=FONTKEY in BDF_FONTS
TICK=os.environ.get('KR_TICK','1')=='1' and (not IS_BDF) and FONTKEY.startswith('galmuri')
if not IS_BDF:
    FONT_TTF,FONT_SIZE=FONTS[FONTKEY]
    _pilfont=ImageFont.truetype(FONT_TTF, FONT_SIZE)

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
    _BDF=_load_bdf(BDF_FONTS[FONTKEY])

def _bdf_cols(ch, w=10):
    o=ord(ch)
    if o not in _BDF: return [0]*w
    (bw,bh,bx,by),bmp=_BDF[o]
    cols=[0]*w
    for ry,row in enumerate(bmp):
        if ry>=8: break
        v=int(row,16); nbits=len(row)*4
        for cx in range(min(bw,w)):
            if (v>>(nbits-1-cx))&1: cols[cx]|=1<<ry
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

def glyph_cols(ch, w=10):
    """8px 1bpp 컬럼 추출. BDF면 픽셀-퍼펙트 사용, 아니면 TTF 렌더(+옵션 tick)."""
    if IS_BDF:
        return _bdf_cols(ch, w)
    img=Image.new('L',(32,32),0); ImageDraw.Draw(img).text((2,1),ch,font=_pilfont,fill=255)
    bb=img.getbbox()
    if not bb: return [0]*w
    px=img.load()
    rows=[y for y in range(32) if any(px[x,y]>=_THRESH for x in range(32))]
    if not rows: return [0]*w
    r0,r1=rows[0],rows[-1]
    if r1-r0<8: top=r0
    else: top=max(range(0,25),key=lambda r:sum(1 for y in range(r,r+8) for x in range(32) if px[x,y]>=_THRESH))
    x0=bb[0]; cols=[0]*w
    for cx in range(w):
        bv=0
        for ry in range(8):
            sx,sy=x0+cx,top+ry
            if 0<=sx<32 and 0<=sy<32 and px[sx,sy]>=_THRESH: bv|=1<<ry
        cols[cx]=bv
    if TICK:
        m=_medial(ch)
        if m in _RIGHT_TICK: cols=_add_right_tick(cols,_RIGHT_TICK[m])
    return cols

def font_base(raw):
    fat=struct.unpack_from('<I',raw,0x48)[0]
    wad=struct.unpack_from('<I',raw,fat+194*8)[0]
    return wad+FA_OFF

TOK=re.compile(r'<([0-9a-fA-F]{2,4})>')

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
    cmap=json.load(open('nds_container_map.json'))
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
        sm=info.get('strmap')
        jsi=sm.get(str(si),si) if sm else si
        return tr[ji].get(str(jsi),'')

    # --- 전역 음절 수집(제어코드/ASCII 제외한 모든 문자) ---
    syset=[]; seen=set()
    for ji,info in cmap.items():
        if ji not in tr: continue
        nstr=int(info['nstr'])
        for si in range(nstr):
            for typ,val in tokenize(tstr(ji,info,si)):
                if typ!='ch': continue
                o=ord(val)
                if val=='\n' or (0x20<=o<0x7f): continue
                if val not in seen: seen.add(val); syset.append(val)
    print('global syllables:',len(syset))

    # --- 배정 풀: width10 rec-index >=0x80, 제어/마커 제외 ---
    reserved=set(range(0,0x80)) | {0xff00&0x3fff, 0xff0c&0x3fff}
    pool=[]
    for idx in range(n_recs):
        if idx in reserved: continue
        w,fl,off=rec(idx)
        if w==10: pool.append(idx)
    print('width10 pool:',len(pool),'need',len(syset))
    assert len(pool)>=len(syset),'not enough slots'
    assign={ch:pool[k] for k,ch in enumerate(syset)}

    # --- 글리프 페인트(선택 폰트) ---
    for ch,idx in assign.items():
        w,fl,off=rec(idx)
        cols=glyph_cols(ch,w)
        for x in range(w): raw[cmapbase+off+x]=cols[x]
    print('painted %d glyphs [font=%s %s tick=%s]'%(len(assign),FONTKEY,'BDF' if IS_BDF else ('@%dpx'%FONT_SIZE),TICK))

    def enc_string(text):
        """번역 문자열 전체를 코드열로(제어코드/이름/본문 모두 보존)."""
        out=[]
        for typ,val in tokenize(text):
            if typ=='ctrl': out.append(val)
            else:
                o=ord(val)
                if val=='\n': out.append(0x0a)
                elif val==' ': out.append(0x20)
                elif 0x21<=o<0x7f: out.append(o)
                else: out.append(0x4000|assign[val])
        return out

    def is_ctrl(code):  # 트림 금지 코드(제어/마커)
        return code>=0xff00 or code<0x20

    def build_container(ji,info,capacity):
        nstr=int(info['nstr'])
        strs=[enc_string(tstr(ji,info,si)) for si in range(nstr)]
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

    import os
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
