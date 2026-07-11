# -*- coding: utf-8 -*-
"""타이틀 폰트(16px) 한글 페인트 — SCDream7 15px 달무리식(중앙점) 픽셀화.
   ★★스트라이드 확정(2026-07-07, 원본 注/意 슬롯425/426 디코드 판정):
     저장 = planar [(w-1)B 상단8행][(w-1)B 하단8행], 스트라이드 S=w-1.
     (stride=w 해석은 8행 경계서 세로획 1px 어긋남 → 반증. off간격=2(w-1) 실측과 일치.)
     rec(w,fl,off)은 절대 수정하지 않는다(rec.w=advance, 게임 하단읽기와 무관).
   렌더원점 off-3(XSHIFT). 페인트 창=[off-3, off-3+2S). 잉크폭<=13(다음슬롯 간섭바이트=빈컬럼).
   페인트는 슬롯 오름차순, 이전 슬롯이 우리 글리프면 클리어 생략.
   사용: nds_full_kr → fix_dblrender → python title_kr_patch.py <rom>
"""
import struct, sys, json, io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
from title_font_kr import render_cell_pixfont, render_cell_bdf_baseline
import os as _os
FONTPATH=_os.environ.get('KR_TITLE_FONT','fonts/ext/Galmuri9.bdf'); FONTPX=int(_os.environ.get('KR_TITLE_PX','16'))  # 라벨/서브메뉴=Galmuri9(렌더오프셋~3px에도 우끝<clip). BDF native baseline.
# ★2026-07-11 방향전환: 2차렌더 파편은 카러셀/PDA 라벨 렌더경로에서만 발생. 그 라벨 글자만 Galmuri9(파편회피),
#   나머지(통계 카테고리·다이얼로그·헤더·받은편지함)는 Galmuri14 유지 → 원본 레이아웃/세로정렬 보존.
#   (전역 Galmuri9는 짧은 글자가 메뉴 아이콘과 어긋나 '하단몰림'·받은편지함 깨짐 유발했음). 공유글자는 라벨측 우선.
LABELCHARS=set(_os.environ.get('KR_LABEL_CHARS','멀티플레이어연락처라디오브리핑옵션통계이메일지도켬끔차고게임호스트'))
BIGFONT=_os.environ.get('KR_TITLE_BIGFONT','fonts/ext/Galmuri14.bdf') # 라벨 외 전부 Galmuri14(원본 크기)
TIGHTEN=_os.environ.get('KR_TITLE_TIGHTEN','0')=='1'                  # ★rec.w(advance) 축소=PDA 크래시(2026-07-11 실증 [[ctw-recw-crash]]) → 기본 OFF. 절대 켜지 말것.
LABEL_BASE=int(_os.environ.get('KR_LABEL_BASEROW','14'))              # ★Galmuri9 라벨 baseline. 라벨은 카러셀 전용경로라 14 유지(원래 정상).
def _isbdf(fp): return fp.lower().endswith('.bdf')
def rc(ch,px,fp,base=14):  # ★BDF는 정수 비트맵 baseline렌더(세로 일관, 샘플링 오차0). base=글리프 baseline행.
    return render_cell_bdf_baseline(fp,ch,BASE=base) if _isbdf(fp) else render_cell_pixfont(fp,ch,px)

TCB=0x7a3200; N=604; C0=0x4023; XSHIFT=3
GLYPH_LO=TCB+N*4; GLYPH_HI=0x7a7f60  # rec테이블(604엔트리) 바로 뒤부터 글리프영역
MAXW=13  # 잉크폭 상한(인접 슬롯 간섭바이트=빈컬럼). 12는 전 글자 과축소로 품질저하 → 13 유지.
         # '이' 위 잔점·연락처 점은 라벨렌더러 2차렌더 그림자(off+stride 읽기)로, MAXW로는 미해결.
STRIDE=15  # ★저장/렌더 스트라이드 = 전 슬롯 고정 15(2026-07-07 확정): w16=15(w-1처럼 보였던 우연),
           #  w15도 15(=w). 원본 w15 글리프가 stride15에서만 정합(stride14=산란) + 실기 '계'(w15슬롯)
           #  깨짐 재현으로 판정. 'stride=w-1' 기록은 w16만 검증한 오류였음.
def xshift(w):  # ★렌더원점 시프트도 폭 의존(2026-07-08 확정): w16=off-3, w15=off±0.
    #  원본 w15 슬롯(s33/s167)이 shift0에서만 정합(shift3=상하단 섞임+이웃 블리드),
    #  w16(s425 注)은 shift3 정합. 실기 '계'(w15) 산란의 최종 원인.
    return 3 if w>=16 else 0

def main():
    rom=sys.argv[1]
    assign=json.load(open('kr_assign.json',encoding='utf-8'))
    # ★title_syllables.txt는 실제 타이틀텍스트를 다 못담아 받/함/확 등 115자 누락 → 미페인트 깨짐(2026-07-11 받은편지함).
    #   범위내(slot 0..N-1) 배정된 모든 타이틀 한글을 자동수집해 전수 페인트(슬롯충돌 없음 확인). 미사용 슬롯은 무해.
    tchars=[ch for ch,c in assign.items() if c>=0x4000 and 0<=(c-C0)<N and 0xAC00<=ord(ch)<=0xD7A3]
    raw=bytearray(open(rom,'rb').read())
    def clear(slot):
        if not(0<=slot<N): return
        w,fl,off=struct.unpack_from('<BBH',raw,TCB+slot*4); b=TCB+off-xshift(w)
        if not(2<=w<=40) or b<GLYPH_LO or b+2*STRIDE>GLYPH_HI: return
        for x in range(2*STRIDE): raw[b+x]=0
    slots={}
    for ch in tchars:
        if ch not in assign: print('배정없음:',ch); continue
        slot=assign[ch]-C0
        if not(0<=slot<N): print('%s 슬롯범위밖(%d)'%(ch,slot)); continue
        slots[slot]=ch
    painted=0; shrunk=0
    for slot in sorted(slots):
        ch=slots[slot]
        w,fl,off=struct.unpack_from('<BBH',raw,TCB+slot*4)
        ob=TCB+off-xshift(w)                     # 원본 페인트 원점(유효성/구잔여 클리어용)
        if not(2<=w<=40) or ob<GLYPH_LO or ob+2*STRIDE>GLYPH_HI: print('%s 무효슬롯%d'%(ch,slot)); continue
        isbig=ch in set('주의')                   # 주의 헤더만 Galmuri14, 나머지 전부 Galmuri9(Build B: 라벨 파편 최소화)
        fp=BIGFONT if isbig else FONTPATH
        cols=rc(ch,FONTPX,fp,14 if isbig else LABEL_BASE)
        if cols is None: continue
        # ★잉크폭 상한 MAXW=13(off-3 렌더창 간섭 방지). BDF는 클리핑만.
        if len(cols)>MAXW:
            shrunk+=1
            if _isbdf(fp):
                cols=cols[:MAXW]
            else:
                for lp in (FONTPX-1,FONTPX-2,FONTPX-3,FONTPX-4):
                    c2=render_cell_pixfont(FONTPATH,ch,lp)
                    if c2 and len(c2)<=MAXW: cols=c2; break
                else: cols=cols[:MAXW]
        # ★advance(rec.w) 축소(2026-07-11): 글리프 실제 잉크폭에 맞춤 → 글자간 큰공백(밀림) 제거.
        #   부수효과: 라벨 2차렌더가 off+w(=글리프 우측 빈컬럼)를 읽어 그림자원도 차단.
        #   BIG(헤더)는 원본 advance 유지. w<16 → xshift=0 → 페인트원점 off(구 w16의 off-3에서 +3 이동, 화면위치 불변).
        iw=max([x for x in range(len(cols)) if cols[x]]+[0])+1
        if TIGHTEN and ch not in BIG:
            neww=min(max(iw+2,4),15)
            struct.pack_into('<B',raw,TCB+slot*4,neww)   # rec.w 갱신(advance)
        else:
            neww=w
        b=TCB+off-xshift(neww)
        if (slot-1) not in slots: clear(slot-1)  # 그림자소스(이전슬롯) 억제 — 비대상 이웃만
        if (slot+1) not in slots: clear(slot+1)
        for x in range(2*STRIDE): raw[b+x]=0     # 신 저장창 정리
        for p in range(ob,b):                    # 구원점(off-3)이 신원점(off)보다 앞이면 잔여 클리어
            if GLYPH_LO<=p<GLYPH_HI: raw[p]=0
        for x in range(min(STRIDE,len(cols))):
            v=cols[x]
            raw[b+x]=v&0xff; raw[b+STRIDE+x]=(v>>8)&0xff   # planar 고정 stride=15
        painted+=1
    open(rom,'wb').write(raw)
    print('타이틀 페인트(advance축소=%s): %d개 (축소 %d): %s'%(TIGHTEN,painted,shrunk,rom))

if __name__=='__main__':
    main()
