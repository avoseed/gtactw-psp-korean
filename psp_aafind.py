#!/usr/bin/env python3
"""ROM.WAD의 폰트형 서브파일(매직 01 0e 11 11 등) 식별 + 그레이스케일 렌더."""
import struct, sys
from PIL import Image
toc = open('psp/ROM.TOC', 'rb').read()
wad = open('psp/ROM.WAD', 'rb').read()
N = len(toc)//12
ent = [struct.unpack_from('<III', toc, k*12) for k in range(N)]
valid = [(h,o,s) for h,o,s in ent if 0<o<len(wad) and 0<s and o+s<=len(wad)]

# 폰트형: 첫 바이트 0x01 또는 0x02, 그리고 0x11 0x11 패턴 포함 초반
fonts = []
for h,o,s in valid:
    head = wad[o:o+8]
    if head[0] in (1,2) and (head[2]==0x11 or head[3]==0x11 or head[2:4]==b'\x11\x11' or head[1]==0x0e):
        fonts.append((o,s,head))
print('폰트형 후보 %d개:' % len(fonts))
for o,s,head in sorted(fonts, key=lambda x:x[1]):
    print('  off=0x%08x size=%8d magic=%s' % (o,s,head.hex()))

if len(sys.argv)>1:
    base = int(sys.argv[1],16)
    print('\n=== examine 0x%x ==='%base)
    for r in range(0,48,16):
        print('  +%03x: %s'%(r,' '.join('%02x'%wad[base+r+k] for k in range(16))))
    # 헤더 가정 파싱
    t,ng = struct.unpack_from('<HH',wad,base)
    print('  u16: type=0x%x ng=0x%x(%d)'%(t,ng,ng))
    # 그레이스케일 raw 렌더 (레코드 뒤 추정 + 여러 시작점)
    # 여러 후보 시작 오프셋에서 그레이스케일 strip
    for skip in (4, 4+ng*4 if ng<20000 else 0x4000, 0x2000):
        if skip<=0: continue
        W,H=480,180
        img=Image.new('L',(W,H),0); px=img.load()
        for i in range(W*H):
            if base+skip+i<len(wad): px[i%W,i//W]=wad[base+skip+i]
        img.save('aaf_%x_skip%x.png'%(base,skip))
        print('  wrote aaf_%x_skip%x.png'%(base,skip))
