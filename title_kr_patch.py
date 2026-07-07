# -*- coding: utf-8 -*-
"""타이틀 폰트(16px) 한글 페인트 — SCDream7 15px 달무리식 픽셀화.
   해독(2026-07-07): slot=code-0x4023, planar [(W)B상단][(W)B하단], 렌더창=off-3(XSHIFT).
   ★N=604: slot604+는 별도 테이블(off 재사용) — 페인트 절대 금지(앞쪽 파괴).
   ★★인접겹침 규명(2026-07-07): valid 304슬롯이 off 30B 간격으로 촘촘 → 렌더창(2w)이
     stride를 2B 초과, 모든 인접쌍 2B 겹침. 원본은 그 컬럼이 빈칸이라 무해했으나
     한글 전밀도 페인트 시 다음 슬롯 글리프 첫 컬럼이 이전 글리프 오른쪽에 샌다(예: '통').
   ★해결 = rec.w를 글리프 실잉크폭(iw)으로 축소 + planar stride=iw.
     게임 렌더범위 [off-3, off-3+2*iw)가 다음 슬롯 데이터(off+2*origW-3~)에 안 닿음 → 무오염.
     자간은 잉크폭 기준으로 자연스러워짐(원본 고정폭보다 타이트).
   페인트는 슬롯 오름차순, 이전 슬롯이 '우리 글리프'면 클리어 생략(그림자 억제는 비대상 이웃만).
   사용: nds_full_kr → fix_dblrender → python title_kr_patch.py <rom>
"""
import struct, sys, json, io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
from title_font_kr import render_cell_pix
FONTPATH='fonts/ext/scdream/SCDream7.otf'; FONTPX=15  # 달무리식 픽셀화(중앙샘플)

TCB=0x7a3200; N=604; C0=0x4023; XSHIFT=3
GLYPH_LO=TCB+N*4; GLYPH_HI=0x7a7f60  # rec테이블(604엔트리) 바로 뒤부터 글리프영역
MAXW=14  # 잉크폭 상한(안전 여유; origW 15/16 - 2겹침 이상)

def main():
    rom=sys.argv[1]
    assign=json.load(open('kr_assign.json',encoding='utf-8'))
    tchars=[c for c in dict.fromkeys(open('title_syllables.txt',encoding='utf-8').read()) if not c.isspace()]
    raw=bytearray(open(rom,'rb').read())
    def clear(slot):
        # 원본 고정폭(origW)만큼 넉넉히 창 정리(다음 슬롯 창 직전까지)
        if not(0<=slot<N): return
        w,fl,off=struct.unpack_from('<BBH',raw,TCB+slot*4); b=TCB+off-XSHIFT
        if not(1<=w<=40) or b<GLYPH_LO or b+2*w>GLYPH_HI: return
        for x in range(2*w): raw[b+x]=0
    slots={}
    for ch in tchars:
        if ch not in assign: print('배정없음:',ch); continue
        slot=assign[ch]-C0
        if not(0<=slot<N): print('%s 슬롯범위밖(%d)'%(ch,slot)); continue
        slots[slot]=ch
    painted=0; shrunk=0
    for slot in sorted(slots):
        ch=slots[slot]
        origw,fl,off=struct.unpack_from('<BBH',raw,TCB+slot*4)
        b=TCB+off-XSHIFT
        if not(1<=origw<=40) or b<GLYPH_LO or b+2*origw>GLYPH_HI: print('%s 무효슬롯%d'%(ch,slot)); continue
        cols=render_cell_pix(FONTPATH,ch,FONTPX)
        if cols is None: continue
        if len(cols)>MAXW:
            shrunk+=1
            cols=render_cell_pix(FONTPATH,ch,MAXW) or cols
            if len(cols)>MAXW: cols=cols[:MAXW]
        iw=max(1,len(cols))               # 실잉크폭 = 새 planar stride & 렌더폭
        if (slot-1) not in slots: clear(slot-1)  # 그림자소스(이전슬롯)=비대상 이웃만 클리어
        for x in range(2*origw): raw[b+x]=0      # 창 전체(원본폭) 정리
        for x in range(iw):
            v=cols[x]
            raw[b+x]=v&0xff; raw[b+iw+x]=(v>>8)&0xff   # planar stride=iw
        struct.pack_into('<BBH',raw,TCB+slot*4, iw,fl,off)  # rec.w=iw (게임 렌더폭 축소)
        painted+=1
    open(rom,'wb').write(raw)
    print('타이틀 음절 페인트(rec.w=잉크폭, 겹침무오염): %d개 (축소 %d): %s'%(painted,shrunk,rom))

if __name__=='__main__':
    main()
