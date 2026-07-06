# -*- coding: utf-8 -*-
"""타이틀 폰트(16px) 한글 페인트 — SCDream7 15px 달무리식 픽셀화.
   해독(2026-07-07): slot=code-0x4023, planar [(W)B상단][(W)B하단] W=w, 렌더창=off-3(XSHIFT).
   ★N=604: slot604+는 별도 테이블(off 재사용) — 페인트 절대 금지(앞쪽 파괴).
   ★전밀도(인접허용) 페인트(2026-07-07 실증): 300·301·302 연속 페인트 안전.
     단 글리프 잉크폭<=13 필수 — 다음 슬롯 페인트의 창(off-3)이 이전 슬롯 마지막 3B(1.5컬럼)를
     0으로 덮으므로, 그 컬럼이 빈 컬럼이어야 무손상. 폭>13이면 13px로 재렌더.
   페인트는 슬롯 오름차순, 이전 슬롯이 '우리 글리프'면 클리어 생략(보존).
   사용: nds_full_kr → fix_dblrender → python title_kr_patch.py <rom>
"""
import struct, sys, json, io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
from title_font_kr import render_cell_pix
FONTPATH='fonts/ext/scdream/SCDream7.otf'; FONTPX=15  # 달무리식 픽셀화(중앙샘플)

TCB=0x7a3200; N=604; C0=0x4023; XSHIFT=3
GLYPH_LO=TCB+N*4; GLYPH_HI=0x7a7f60  # rec테이블(604엔트리) 바로 뒤부터 글리프영역
MAXW=13  # 잉크폭 상한(인접 페인트 무손상 조건)

def render_cell(ch):
    cols=render_cell_pix(FONTPATH,ch,FONTPX)
    if cols and len(cols)>MAXW:
        cols=render_cell_pix(FONTPATH,ch,MAXW)  # 폭 초과 → 축소 재렌더
    return cols

def main():
    rom=sys.argv[1]
    assign=json.load(open('kr_assign.json',encoding='utf-8'))
    tchars=[c for c in dict.fromkeys(open('title_syllables.txt',encoding='utf-8').read()) if not c.isspace()]
    raw=bytearray(open(rom,'rb').read())
    def clear(slot):
        if not(0<=slot<N): return
        w,fl,off=struct.unpack_from('<BBH',raw,TCB+slot*4); b=TCB+off-XSHIFT; W=w
        if not(1<=w<=40) or b<GLYPH_LO or b+2*W>GLYPH_HI: return
        for x in range(2*W): raw[b+x]=0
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
        b=TCB+off-XSHIFT; W=w
        if not(1<=w<=40) or b<GLYPH_LO or b+2*W>GLYPH_HI: print('%s 무효슬롯%d'%(ch,slot)); continue
        cols=render_cell_pix(FONTPATH,ch,FONTPX)
        if cols is None: continue
        if len(cols)>MAXW:
            shrunk+=1
            cols=render_cell_pix(FONTPATH,ch,MAXW) or cols  # 폭 초과 → 축소 재렌더
            if len(cols)>MAXW: cols=cols[:MAXW]  # 그래도 초과면 잘라 안전 확보
        if (slot-1) not in slots: clear(slot-1)  # 그림자소스 억제(이웃이 한글이면 보존)
        for x in range(2*W): raw[b+x]=0
        for x in range(min(W,len(cols))):
            raw[b+x]=cols[x]&0xff; raw[b+W+x]=(cols[x]>>8)&0xff
        painted+=1
    open(rom,'wb').write(raw)
    print('타이틀 음절 전밀도 페인트: %d개 (폭축소 %d): %s'%(painted,shrunk,rom))

if __name__=='__main__':
    main()
