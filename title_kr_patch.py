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
FONTPATH=_os.environ.get('KR_TITLE_FONT','fonts/ext/Galmuri11.bdf'); FONTPX=int(_os.environ.get('KR_TITLE_PX','16'))  # ★2026-07-12 Galmuri9→11: 잉크폭<=11(tail col12-14 무잉크=파편조건 유지)이면서 더 크고 넓어 자간·세로몰림 개선(PDA 글씨깨짐 사용자 지적).
# ★2026-07-11 방향전환: 2차렌더 파편은 카러셀/PDA 라벨 렌더경로에서만 발생. 그 라벨 글자만 Galmuri9(파편회피),
#   나머지(통계 카테고리·다이얼로그·헤더·받은편지함)는 Galmuri14 유지 → 원본 레이아웃/세로정렬 보존.
#   (전역 Galmuri9는 짧은 글자가 메뉴 아이콘과 어긋나 '하단몰림'·받은편지함 깨짐 유발했음). 공유글자는 라벨측 우선.
# ★2026-07-12 축소: 지도→GPS·라디오→RADIO(영문 라벨화)로 라/디/오/지/도 제외,
#   '임'(게임 서브라벨) 제외 — '일'(이메일)이 임-보호용 G9로 작아지는 괴리 해소(사용자 지적).
# ★2026-07-12 실기: "배저 OS 정보" 다이얼로그 제목 '배' 앞 파편(그림자 tail) → 배저정보 추가.
#   신규 멀티 라벨(네트워크/게임 선택/DS 무선 플레이/통계)용 네트워크선택무선 추가.
#   ('온라인'은 라-락, 인-일 라벨인접 상충으로 기각 — 702는 "네트워크" 채택)
LABELCHARS=set(_os.environ.get('KR_LABEL_CHARS','멀티플레이어연락처브리핑옵션통계이메일켬끔차고게호스트배저정보네트워크선택무선'))
# 커스텀 타이틀 글리프: '쉈'(빈도1, 대사는 메인폰트라 무영향) 슬롯을 십자키(D-pad)로 전용.
# 사망화면 "이동" 힌트(c149 nds69)가 이 코드를 사용. 16px 십자(세로 cols4-7, 가로 rows5-8).
DPAD16=[0x01e0,0x01e0,0x01e0,0x01e0,0x1ffe,0x1ffe,0x1ffe,0x1ffe,0x01e0,0x01e0,0x01e0,0x01e0]
CUSTOM_TITLE={'쉈':DPAD16}
# ㄹ받침 1px 좌시프트 대상(대각초성 ㅅ/ㅈ/ㅊ + ㄹ받침). 초성 col0 vs ㄹ받침 col1 정합.
BATCHIM_LSHIFT=set(_os.environ.get('KR_BATCHIM_LSHIFT','살설셀슬실젤졸즐찰'))
BIGFONT=_os.environ.get('KR_TITLE_BIGFONT','fonts/ext/Galmuri14.bdf') # 라벨 외 전부 Galmuri14(원본 크기)
TIGHTEN=_os.environ.get('KR_TITLE_TIGHTEN','0')=='1'                  # ★rec.w(advance) 축소=PDA 크래시(2026-07-11 실증 [[ctw-recw-crash]]) → 기본 OFF. 절대 켜지 말것.
HISHIFT=_os.environ.get('KR_HISHIFT','0')=='1'                        # ★planar 하단면 좌측1 pre-시프트.
# 기본 OFF로 전환(2026-07-17, v1.2.10): ON은 대화상자 헤더의 planar 1px 계단을 고치지만, PDA
# 캐러셀/라벨은 렌더 경로가 달라(하단면 +1px 안 함) 오히려 하단면이 1px 밀려 미→",口"로 깨짐
# (사용자 실기 제보, 오프라인 글리프 디코드로 확정). 대화상자 vs 캐러셀이 같은 글리프를 반대로
# 기대하는 근본 충돌 → 글리프 데이터로는 둘 다 불가. 캐러셀이 훨씬 자주·크게 보여 OFF 우선.
# 둘 다 완벽히는 렌더 코드(ARM) 패치 필요(멜론 GDB stub 실행제어 버그로 보류, no$gba 협업 예정).
# ★2026-07-17 v1.2.25 구조수정: 헤더 판정이 **글자 단위**였다 → '주'가 든 모든 타이틀 텍스트가
#   커졌고("잠시 기다려 주세요"의 주만 큼), '경고'를 넣으면 '경찰서'·'최고 점수' 등 81종이 같은 병에
#   걸려 넣을 수도 없었다. → 헤더 글자에 **전용 PUA 별칭 슬롯**을 따로 주고 그것만 BIGFONT로 칠한다.
#   별칭은 헤더 문자열('주의'/'경고')에서만 생성되므로 다른 라벨은 영향 0. [[title_header_alias]]
from title_header_alias import ALIAS_CHARS, basechar, is_alias
HEADERCHARS=set(ALIAS_CHARS)  # 대화상자 헤더 전용 별칭만 BIGFONT(Galmuri14)
MARGINCHARS=set(_os.environ.get('KR_MARGIN_CHARS',''))  # ★왼쪽 2컬럼 여백 강제. v1.2.12에선 직전슬롯이 w15라 우연히 margin=2를 받아 정상이었음(w15 슬롯 제거 후 재현 필요).
LABEL_BASE=int(_os.environ.get('KR_LABEL_BASEROW','14'))              # ★Galmuri9 라벨 baseline. 라벨은 카러셀 전용경로라 14 유지(원래 정상).
def _isbdf(fp): return fp.lower().endswith('.bdf')
def rc(ch,px,fp,base=14):  # ★BDF는 정수 비트맵 baseline렌더(세로 일관, 샘플링 오차0). base=글리프 baseline행.
    ch=basechar(ch)        # 헤더 PUA 별칭 → 본래 글자 모양으로 렌더
    return render_cell_bdf_baseline(fp,ch,BASE=base) if _isbdf(fp) else render_cell_pixfont(fp,ch,px)

TCB=0x7a3200; N=604; C0=0x4023; XSHIFT=3   # ★기본값. main()에서 ROM 실측으로 덮어씀(아래).
GLYPH_LO=TCB+N*4; GLYPH_HI=0x7a7f60  # rec테이블 바로 뒤부터 글리프영역(느슨한 하한: 실제로는 recB 시작)
# ★2026-07-17: 컨테이너 #663을 expand_titlefont.py로 확장하면 game.pak 끝으로 재배치되고
#   글리프수(헤더 u16@2)도 늘어남 → TCB/N/GLYPH_HI를 ROM에서 동적 조회(titlefont_loc).
#   미확장 ROM이면 기존 값(0x7a3200/604)과 동일하게 나오므로 무해.
from titlefont_loc import locate as _tf_locate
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
    raw=bytearray(open(rom,'rb').read())
    global TCB,N,GLYPH_LO,GLYPH_HI
    TCB,N,_sz,_hN=_tf_locate(raw)
    GLYPH_LO=TCB+N*4; GLYPH_HI=TCB+_sz
    print('title폰트 컨테이너: TCB=0x%x 헤더N=%d (파이프라인N=%d) size=0x%x → GLYPH[0x%x..0x%x)'
          %(TCB,_hN,N,_sz,GLYPH_LO,GLYPH_HI))
    # 한글 음절 + 헤더 PUA 별칭(=별도 슬롯을 받은 헤더 전용 큰 글리프)을 페인트 대상으로.
    tchars=[ch for ch,c in assign.items() if c>=0x4000 and 0<=(c-C0)<N
            and (0xAC00<=ord(ch)<=0xD7A3 or is_alias(ch))]
    # ★w15 슬롯(45개)은 할당간격 28B(=2*14) < 쓰기창 30B(stride15) → 이웃과 2B 겹침.
    #   이전슬롯 창 tail = 우리 글자 col0-1 → 그림자렌더가 글자 왼쪽에 파편("받은편지함"의
    #   받 앞 쉼표꼴, 2026-07-12 사용자 스크린샷·바이트대조 실증). 대책: (a)겹침 피해자
    #   (w15 자신/직전이 w15인 슬롯)는 왼쪽 2컬럼 공백, (b)쓰기·클리어를 할당창으로 제한.
    def alloc(slot):
        w,fl,off=struct.unpack_from('<BBH',raw,TCB+slot*4)
        return 2*STRIDE if w>=16 else 2*(STRIDE-1)
    def prev_w15(slot):
        if slot<=0: return False
        w,_,_=struct.unpack_from('<BBH',raw,TCB+(slot-1)*4)
        return w<16
    def clear(slot):
        if not(0<=slot<N): return
        w,fl,off=struct.unpack_from('<BBH',raw,TCB+slot*4); b=TCB+off-xshift(w)
        if not(2<=w<=40) or b<GLYPH_LO or b+alloc(slot)>GLYPH_HI: return
        for x in range(alloc(slot)): raw[b+x]=0
    slots={}
    for ch in tchars:
        if ch not in assign: print('배정없음:',ch); continue
        slot=assign[ch]-C0
        if not(0<=slot<N): print('%s 슬롯범위밖(%d)'%(ch,slot)); continue
        slots[slot]=ch
    # ★카러셀 라벨 그림자(2026-07-12 실기): 라벨 렌더러가 이전 슬롯 창의 tail(col>=10)을
    #   그림자로 표출. Galmuri11(잉크<=11)은 col10-11이 걸려 "이'메일" 틱 발생(Galmuri9<=9는 무증상).
    #   → 라벨 글자의 '직전 슬롯' 점유 글자만 Galmuri9(좁음)로 페인트해 그림자원 제거.
    label_slots=set(s for s,c in slots.items() if c in LABELCHARS)
    narrow_slots=set(s for s in slots if (s+1) in label_slots)
    ll_adj=[(slots[s],slots[s+1]) for s in label_slots if (s+1) in label_slots and s in slots]
    if ll_adj: print('★라벨-라벨 인접(그림자 상충):',ll_adj)
    painted=0; shrunk=0
    for slot in sorted(slots):
        ch=slots[slot]
        w,fl,off=struct.unpack_from('<BBH',raw,TCB+slot*4)
        ob=TCB+off-xshift(w)                     # 원본 페인트 원점(유효성/구잔여 클리어용)
        if not(2<=w<=40) or ob<GLYPH_LO or ob+2*STRIDE>GLYPH_HI: print('%s 무효슬롯%d'%(ch,slot)); continue
        isbig=ch in HEADERCHARS                   # 대화상자 헤더 별칭(주/의/경/고)
        isnarrow=(slot in narrow_slots) and not isbig
        # ★narrow는 G9 네이티브(잉크<=col8, 그림자존 밖). G11 NN압축은 '일'→'을' 오독 유발(실기).
        # ★2026-07-18 v1.2.29: 헤더 별칭도 Galmuri11(FONTPATH). 종전 BIGFONT(Galmuri14, ≈12컬럼)는
        #   w16 xshift=3 저장이 인접 w15 슬롯 plane1 꼬리와 바이트를 공유 → 대화상자 헤더 렌더가
        #   slot-1을 그림자원으로 읽어 별칭 좌측컬럼(=글리프 일부)을 표출→'의'/'경' 깨짐(실기 확정).
        #   Galmuri11(≈10컬럼)+margin(아래)이면 좌측 2컬럼 비어 그림자원 클린, 우측 ㅣ 안잘림.
        #   "멀티 플레이어"(G11 헤더) 정상 렌더와 동일 원리.
        fp='fonts/ext/Galmuri9.bdf' if isnarrow else FONTPATH
        if ch in CUSTOM_TITLE:
            cols=list(CUSTOM_TITLE[ch]); isnarrow=False
        else:
            cols=rc(ch,FONTPX,fp,LABEL_BASE)
        if cols is None: continue
        # ★2026-07-18 v1.2.30: ㄹ받침 정렬(사용자 '설정의 ㄹ이 우측 1칸 밀림'). Galmuri11은 대각
        #   초성(ㅅ/ㅈ/ㅊ)이 col0, ㄹ받침이 col1에서 시작해 1px 어긋남. 해당 9자(살설셀슬실젤졸즐찰)만
        #   하단행(rows≥9=ㄹ받침)을 1px 좌시프트해 초성과 정렬. ㅇ초성(일/알 등)은 초성도 col1이라 제외.
        if ch in BATCHIM_LSHIFT:
            _M=0xfe00
            cols=[(cols[x]&~_M)|((cols[x+1]&_M) if x+1<len(cols) else 0) for x in range(len(cols))]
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
        A=alloc(slot)
        for x in range(A): raw[b+x]=0            # 신 저장창 정리(할당범위만)
        for p in range(ob,b):                    # 구원점(off-3)이 신원점(off)보다 앞이면 잔여 클리어
            if GLYPH_LO<=p<GLYPH_HI: raw[p]=0
        # ★겹침 피해자(w15 자신 or 직전이 w15)는 왼쪽 2컬럼 여백 → 이전창 tail=0 → 파편소멸.
        # ★2026-07-18 v1.2.29: 헤더 별칭(isbig)도 margin 적용(항상). 대화상자 헤더 그림자원(slot-1)이
        #   별칭 좌측컬럼과 물리 공유되므로, margin으로 좌측 2컬럼을 비워야 그림자가 클린해진다.
        #   Galmuri11(≤10컬럼)이라 +2 시프트해도 우측 ㅣ(col≤9→11)가 cols[:13] 안이라 안잘림.
        #   (v1.2.26의 'isbig margin 제외'는 Galmuri14(≈12컬럼)에서 ㅣ 잘림을 막으려던 것인데,
        #    Galmuri11 전환으로 잘림 위험이 사라져 다시 margin을 켠다=그림자 클린 우선.)
        margin=2 if (isbig or w<16 or prev_w15(slot) or ch in MARGINCHARS) else 0
        if margin:
            cols=[0]*margin+list(cols)
            while len(cols)>0 and len(cols)>13 and not cols[-1]: cols.pop()
            cols=cols[:13]                       # 잉크 col<=12 보장(다음슬롯 head 침범 방지)
        if isnarrow: cols=cols[:9]               # 그림자 가시영역(col>=9) 잉크 금지 보증(G9는 원래 <=8)
        # ★planar 밀림 보정(2026-07-15): 렌더 엔진이 하단면(rows8-15)을 상단면보다 +1px 오른쪽으로 그림
        #   (경고 헤더 실측: col9 세로획 상단 vs 하단 1px 어긋남, 저장 글리프는 정렬됨=렌더 동작).
        #   hi 내용을 좌측 1px pre-시프트해 상쇄. lo 불변(글자 위치 유지). col0 hi 소실은 대개 여백이라 무해.
        if HISHIFT and ch not in CUSTOM_TITLE:
            cols=[(cols[x]&0xff)|((((cols[x+1]>>8)&0xff)<<8) if x+1<len(cols) else 0)
                  for x in range(len(cols))]
        for x in range(min(STRIDE,len(cols))):
            v=cols[x]
            lo_i=b+x; hi_i=b+STRIDE+x
            if hi_i>=b+A and (v>>8)&0xff==0: continue  # 할당 밖(겹침 2B)엔 0 쓰기 생략=이웃 보존
            if lo_i<b+A: raw[lo_i]=v&0xff
            if hi_i<b+A: raw[hi_i]=(v>>8)&0xff   # planar stride=15, 쓰기는 할당창 내로 제한
        painted+=1
    open(rom,'wb').write(raw)
    print('타이틀 페인트(advance축소=%s): %d개 (축소 %d): %s'%(TIGHTEN,painted,shrunk,rom))

if __name__=='__main__':
    main()
