# -*- coding: utf-8 -*-
"""타이틀 폰트 [lo,hi) 구간을 14등분해 각 부분구간에 구분되는 한글음절 페인트(범위-마커 탐색).
   제목=단일코드로 부팅→표시음절로 슬롯구간 확정. 사용: python title_sweep.py <rom> <lo> <hi>"""
import struct, sys
from title_font_kr import load_bdf, render_cell
MARKERS='가나다라마바사아자차카타파하'  # 14개 구분음절
def main():
    rom=sys.argv[1]; lo=int(sys.argv[2],0); hi=int(sys.argv[3],0)
    glyphs,H=load_bdf('fonts/ext/Galmuri14.bdf')
    raw=bytearray(open(rom,'rb').read())
    tcb=0x7a3200; N=1207; RECEND=tcb+N*4; GLYPH_LO=RECEND; GLYPH_HI=0x7a7f60
    seg=(hi-lo)/14.0
    bounds=[]
    print('구간→음절:')
    for k in range(14):
        s=lo+int(k*seg); e=lo+int((k+1)*seg) if k<13 else hi
        ch=MARKERS[k]; bounds.append((s,e,ch))
        print('  [%d,%d) <- %s'%(s,e,ch))
        cols=render_cell(glyphs,H,ch)
        for slot in range(s,e):
            if slot>=N: break
            w,fl,off=struct.unpack_from('<BBH',raw,tcb+slot*4)
            b=tcb+off
            if b<GLYPH_LO or b+w*2>GLYPH_HI: continue
            for x in range(w): raw[b+x*2]=0; raw[b+x*2+1]=0
            for x in range(min(w,len(cols))):
                raw[b+x*2]=cols[x]&0xff; raw[b+x*2+1]=(cols[x]>>8)&0xff
    open(rom,'wb').write(raw)
    print('스윕 페인트 완료 [%d,%d): %s'%(lo,hi,rom))
main()
