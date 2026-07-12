# -*- coding: utf-8 -*-
"""폰트(문자맵) 오프셋 참조 위치 탐색. 찾으면 폰트 재배치+갱신으로 확장가능."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
raw=open('gtactw_jp_KR_149on.nds','rb').read()
fat_off=struct.unpack_from('<I',raw,0x48)[0]
f194s=struct.unpack_from('<I',raw,fat_off+194*8)[0]
arm9_off=struct.unpack_from('<I',raw,0x20)[0]
arm9_sz=struct.unpack_from('<I',raw,0x2c)[0]

FONT=0x84ba00
cands={
 'font_abs':FONT,
 'font_pak_rel':FONT-f194s,
 'font_sect_abs':FONT>>9,
 'font_pak_sect':(FONT-f194s)>>9,
 'font_abs-2(BOM)':FONT,  # BOM위치
}
def find_all(val,align=None):
    for w in (4,2):
        pat=struct.pack('<I' if w==4 else '<H', val & (0xffffffff if w==4 else 0xffff))
        out=[]; q=0
        while True:
            k=raw.find(pat,q)
            if k<0: break
            if align is None or k%align==0: out.append((k,w))
            q=k+1
        yield w,out

print('폰트 절대0x%x, pak상대0x%x, 절대섹터0x%x, pak섹터0x%x'%(FONT,FONT-f194s,FONT>>9,(FONT-f194s)>>9))
for name,val in cands.items():
    for w,hits in find_all(val):
        a9=[h for h,_ in hits if arm9_off<=h<arm9_off+arm9_sz]
        allh=[h for h,_ in hits]
        if hits:
            print('%-16s %dB: 총%d, ARM9내%d'%(name,w,len(hits),len(a9)))
            if a9: print('    ARM9:', [hex(x) for x in a9[:8]])
            elif len(allh)<=8: print('    위치:', [hex(x) for x in allh])

# game.pak 헤더영역(0~폰트)에서 폰트 pak상대오프 정밀검색
print('\ngame.pak 헤더/인덱스영역서 폰트참조:')
fpr=FONT-f194s
for w in (4,2):
    pat=struct.pack('<I' if w==4 else '<H', fpr & (0xffffffff if w==4 else 0xffff))
    hits=[]; q=f194s
    while q<FONT:
        k=raw.find(pat,q)
        if k<0 or k>=FONT: break
        hits.append(k-f194s); q=k+1
    print('  pak상대오프 %dB: %s'%(w,[hex(x) for x in hits[:10]]))
