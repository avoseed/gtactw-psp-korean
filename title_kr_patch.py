# -*- coding: utf-8 -*-
"""타이틀 폰트(16px) 전체 한글 미러링 — Galmuri11-Bold.
   해독(2026-07-07): slot=code-0x4023, planar[(w-1)B상단][(w-1)B하단], 렌더창=off-3(XSHIFT).
   ★N=604: slot604+는 별도 테이블(off 재사용) — 페인트 절대 금지(앞쪽 파괴).
   타이틀 등장 음절은 title_syllables.txt로 pool 선두 배정(코드<0x4023+604 보장).
   사용: nds_full_kr → fix_dblrender → python title_kr_patch.py <rom>
"""
import struct, sys, json, io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8')
from title_font_kr import render_cell_pix
FONTPATH='fonts/ext/scdream/SCDream7.otf'; FONTPX=15  # 달무리식 픽셀화(중앙샘플)

TCB=0x7a3200; N=604; C0=0x4023; XSHIFT=3
GLYPH_LO=TCB+N*4; GLYPH_HI=0x7a7f60  # rec테이블(604엔트리) 바로 뒤부터 글리프영역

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
    painted=0
    for ch in tchars:
        if ch not in assign: print('배정없음:',ch); continue
        slot=assign[ch]-C0
        if not(0<=slot<N): print('%s 슬롯범위밖(%d)'%(ch,slot)); continue
        w,fl,off=struct.unpack_from('<BBH',raw,TCB+slot*4)
        b=TCB+off-XSHIFT; W=w   # 성공 레시피: planar W=w (한자영역 실증)
        if not(1<=w<=40) or b<GLYPH_LO or b+2*W>GLYPH_HI: print('%s 무효슬롯%d'%(ch,slot)); continue
        cols=render_cell_pix(FONTPATH,ch,FONTPX)
        if cols is None: continue
        clear(slot-1)  # 그림자 소스(이전 슬롯) 제거
        for x in range(2*W): raw[b+x]=0
        for x in range(min(W,len(cols))):
            raw[b+x]=cols[x]&0xff; raw[b+W+x]=(cols[x]>>8)&0xff
        painted+=1
    open(rom,'wb').write(raw)
    print('타이틀 음절 페인트(Bold, 비인접+이전슬롯클리어): %d개: %s'%(painted,rom))

if __name__=='__main__':
    main()
