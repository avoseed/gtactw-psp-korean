# -*- coding: utf-8 -*-
"""메인/소형 폰트A(cmapbase) 글리프를 w-1 컬럼으로 재페인트(2026-07-10 회귀수정).
   렌더가 w-1 컬럼만 읽어 최우측 col이 잘림(가→기, 데→더). nds_full_kr의 glyph_cols(동일 dalmoori
   소스)로 잉크를 w-1 안에 렌더, 최우측 col은 공백. 폰트영역만 수정 → 컨테이너/재배치/크래시픽스 보존.
   사용: python main_font_kr_patch.py <rom>"""
import os, struct, json, sys
os.environ.setdefault('KR_FONT','dalmoori')   # 빌드와 동일 폰트
from nds_full_kr import glyph_cols

PUNCT_FIX={'!':[0x5f,0x5f]}

def main():
    rom=sys.argv[1]
    raw=bytearray(open(rom,'rb').read())
    FA_OFF=0x1efc00; BIAS=-0x7c
    fat=struct.unpack_from('<I',raw,0x48)[0]; wad=struct.unpack_from('<I',raw,fat+194*8)[0]
    cmapbase=(wad+FA_OFF)+BIAS
    def rec(idx): return struct.unpack_from('<BBH',raw,cmapbase+idx*4)
    a=json.load(open('kr_assign.json',encoding='utf-8'))
    # 배정된 off 집합(이웃 제로화 판정용)
    painted_offs=set()
    for ch,code in a.items():
        idx=code&0x3fff; w,fl,off=rec(idx)
        if 0<w and off>0: painted_offs.add(off)
    kpaint=0
    for ch,code in a.items():
        idx=code&0x3fff; w,fl,off=rec(idx)
        if w<=0 or off<=0: continue
        uw=max(1,w-1)
        cols=glyph_cols(ch,uw)
        for x in range(w):
            raw[cmapbase+off+x]=(cols[x] if x<len(cols) and x<uw else 0)
        if (off+w) not in painted_offs:
            raw[cmapbase+off+w]=0   # 이웃 원본 첫바이트 제로화(우측 번짐 렌더러 대응)
        kpaint+=1
    # ASCII는 원본 설계상 최우측 공백이라 무손실 → 건드리지 않음(회귀방지).
    open(rom,'wb').write(raw)
    print('메인폰트A 한글 재페인트(w-1): %d개 -> %s'%(kpaint,rom))

if __name__=='__main__':
    main()
