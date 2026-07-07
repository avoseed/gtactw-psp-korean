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
from title_font_kr import render_cell_pixfont
import os as _os
FONTPATH=_os.environ.get('KR_TITLE_FONT','fonts/ext/neodgm.ttf'); FONTPX=int(_os.environ.get('KR_TITLE_PX','16'))  # 픽셀폰트 native 1:1(삐침없음)·baseline정렬. neodgm 16px(사용자선택 2026-07-07)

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
    tchars=[c for c in dict.fromkeys(open('title_syllables.txt',encoding='utf-8').read()) if not c.isspace()]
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
        b=TCB+off-xshift(w)
        if not(2<=w<=40) or b<GLYPH_LO or b+2*STRIDE>GLYPH_HI: print('%s 무효슬롯%d'%(ch,slot)); continue
        cols=render_cell_pixfont(FONTPATH,ch,FONTPX)
        if cols is None: continue
        # ★잉크폭 상한 = MAXW=13 필수(2026-07-07 회귀 규명): 다음 슬롯 렌더창(off-3)이
        # 이전 슬롯 마지막 3바이트(하단 마지막 컬럼들)를 자기 첫 컬럼으로 읽음 → 잉크폭>13이면
        # 다음 글자에 점·조각 번짐(연→락 점, PDA라벨 노이즈). S=15 완화가 원인이었음.
        if len(cols)>MAXW:
            shrunk+=1
            for lp in (FONTPX-1,FONTPX-2,FONTPX-3,FONTPX-4):
                c2=render_cell_pixfont(FONTPATH,ch,lp)
                if c2 and len(c2)<=MAXW: cols=c2; break
            else: cols=cols[:MAXW]
        if (slot-1) not in slots: clear(slot-1)  # 그림자소스(이전슬롯) 억제 — 비대상 이웃만
        if (slot+1) not in slots: clear(slot+1)  # 다음슬롯도(라벨경로 그림자 방향 불확정, 2026-07-08)
        for x in range(2*STRIDE): raw[b+x]=0     # 자기 저장창 정리(고정 30B)
        for x in range(min(STRIDE,len(cols))):
            v=cols[x]
            raw[b+x]=v&0xff; raw[b+STRIDE+x]=(v>>8)&0xff   # planar 고정 stride=15 (rec 무수정)
        painted+=1
    open(rom,'wb').write(raw)
    print('타이틀 음절 페인트(stride=15고정, rec무수정): %d개 (축소 %d): %s'%(painted,shrunk,rom))

if __name__=='__main__':
    main()
