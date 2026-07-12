# -*- coding: utf-8 -*-
"""ASCII 슬롯 진단: 정본 vs 원본 폰트의 0x21~0x7e rec(w,fl,off)와 글리프 비교 PNG.
핵심 가설: JP 인코딩 소문자=코드92~117(ASCII-5). 번역문은 raw ASCII(97~122) 방출.
raw ASCII 소문자 슬롯의 rec 유효성/폭이 'd 누락·자간과다'의 원인인지 확인."""
import struct, sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from PIL import Image

FA_OFF=0x1efc00; BIAS=-0x7c
def font_base(raw):
    fat=struct.unpack_from('<I',raw,0x48)[0]
    wad=struct.unpack_from('<I',raw,fat+194*8)[0]
    return wad+FA_OFF

ORIG='gtactw_jp.nds'
CUR='gtactw_jp_KR_149on.nds'
ro=open(ORIG,'rb').read()
rc=open(CUR,'rb').read()

def dump(raw,name):
    fa=font_base(raw); cb=fa+BIAS
    n=struct.unpack_from('<H',raw,fa+2)[0]
    print('== %s: fa=0x%x n_recs=%d =='%(name,fa,n))
    rows={}
    for code in range(0x20,0x80):
        w,fl,off=struct.unpack_from('<BBH',raw,cb+code*4)
        cols=[raw[cb+off+x] for x in range(w)] if (w>0 and off>0) else []
        rows[code]=(w,fl,off,cols)
    return rows

o=dump(ro,'원본JP'); c=dump(rc,'정본149on')

print('\ncode | ascii JP문자 |  w fl off(원본) | w fl off(정본) | 글리프변경')
for code in range(0x20,0x80):
    a=chr(code)
    jp=chr(code+5) if 92<=code<=117 else (a if (48<=code<=57 or 65<=code<=90) else '')
    ow,ofl,ooff,ocols=o[code]; cw,cfl,coff,ccols=c[code]
    ch='PAINTED' if ocols!=ccols else ''
    print('%3d %r JP=%r | %2d %02x %04x | %2d %02x %04x %s'%(code,a,jp,ow,ofl,ooff,cw,cfl,coff,ch))

# 글리프 시트 PNG (원본 위, 정본 아래) 8배 확대
def sheet(rows,rawsrc):
    n=0x60; cellw=12; H=10
    img=Image.new('L',(n*cellw,H),0)
    for i,code in enumerate(range(0x20,0x80)):
        w,fl,off,cols=rows[code]
        for x,cb_ in enumerate(cols[:cellw]):
            for y in range(8):
                if (cb_>>y)&1: img.putpixel((i*cellw+x,y+1),255)
    return img
im1=sheet(o,ro); im2=sheet(c,rc)
W=im1.width; comb=Image.new('L',(W,24),40)
comb.paste(im1,(0,0)); comb.paste(im2,(0,12))
comb=comb.resize((W*6,24*6),Image.NEAREST)
comb.save('DIAG_ascii_sheet.png')
print('\nsaved DIAG_ascii_sheet.png (상=원본JP, 하=정본)')

# 정본에서 'Badger'/'Cognoscenti'가 어떤 코드열로 들어있는지 검색
def find_seq(raw,s,jpenc):
    codes=[]
    for ch in s:
        oo=ord(ch)
        if jpenc and 97<=oo<=122: codes.append(oo-5)
        else: codes.append(oo)
    pat=struct.pack('<%dH'%len(codes),*codes)
    hits=[]; p=0
    while True:
        i=raw.find(pat,p)
        if i<0: break
        hits.append(i); p=i+2
        if len(hits)>8: break
    return hits

for word in ('Badger','Cognoscenti'):
    ha=find_seq(rc,word,False); hj=find_seq(rc,word,True)
    print('%-12s rawASCII:%d곳 %s | JP enc:%d곳 %s'%(word,len(ha),[hex(x) for x in ha[:4]],len(hj),[hex(x) for x in hj[:4]]))
