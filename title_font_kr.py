# -*- coding: utf-8 -*-
"""타이틀 폰트(0x7a3200, 16px, 2바이트/컬럼)에 Galmuri14 한글 글리프 페인트.
   사용법: python title_font_kr.py <rom> <slot:char> [slot:char ...]  (slot은 16진 or 10진)
   글리프영역 한정 쓰기. 컬럼=2바이트(하위8=상단행0-7, 상위8=하단행8-15)."""
import struct, sys

def load_bdf(path):
    glyphs={}; cur=None; enc=None; bbx=None; bitmap=None; reading=False; H=0
    for line in open(path,encoding='latin-1'):
        p=line.split()
        if not p: continue
        if p[0]=='FONTBOUNDINGBOX': H=int(p[2])
        elif p[0]=='ENCODING': enc=int(p[1])
        elif p[0]=='BBX': bbx=(int(p[1]),int(p[2]),int(p[3]),int(p[4]))
        elif p[0]=='BITMAP': bitmap=[]; reading=True
        elif p[0]=='ENDCHAR':
            reading=False
            if enc is not None and bbx: glyphs[enc]=(bbx,bitmap)
            enc=None;bbx=None;bitmap=None
        elif reading:
            bitmap.append(int(p[0],16))
    return glyphs,H

def render_cell_pix(fontpath,ch,target=15,cellh=16,ss=4,thr=0.33):
    """SCDream 정밀 픽셀화: ss배 슈퍼샘플 후 타겟픽셀별 'ss×ss 영역 커버리지'가
       thr 이상이면 on. 중앙점 샘플은 획이 픽셀중앙을 안 지나면 끊겨(세/이/브 등
       원본 미반영) → 영역평균으로 원본 폰트에 충실. (2026-07-07 사용자지적 개선)"""
    from PIL import Image, ImageFont, ImageDraw
    big=target*ss
    font=ImageFont.truetype(fontpath,big)
    img=Image.new('L',(big*2,big*2),0); d=ImageDraw.Draw(img)
    d.text((ss*2,ss*2),ch,font=font,fill=255)
    px=img.load(); W2,H2=img.size
    xs=[x for x in range(W2) for y in range(H2) if px[x,y]>127]
    ys=[y for x in range(W2) for y in range(H2) if px[x,y]>127]
    if not xs: return None
    x0,y0=min(xs),min(ys)
    bw=(max(xs)-x0)//ss+1; bh=(max(ys)-y0)//ss+1
    oy=max(0,(cellh-bh)//2)
    cols=[0]*min(bw,16)
    for gx in range(len(cols)):
        for gy in range(min(bh,cellh)):
            tot=0
            for dx in range(ss):
                for dy in range(ss):
                    xx=x0+gx*ss+dx; yy2=y0+gy*ss+dy
                    if 0<=xx<W2 and 0<=yy2<H2: tot+=px[xx,yy2]
            cov=tot/(ss*ss*255)
            if cov>=thr:
                yy=oy+gy
                if 0<=yy<cellh: cols[gx]|=(1<<yy)
    return cols

def render_cell_ttf(font,ch,cellh=16,thr=110):
    """PIL TTF 렌더 → 컬럼비트(16px). 픽셀폰트=정수px 퍼펙트, 벡터폰트=임계값 이진화."""
    from PIL import Image, ImageDraw
    img=Image.new('L',(24,24),0); d=ImageDraw.Draw(img)
    d.text((2,2),ch,font=font,fill=255)
    xs=[x for x in range(24) for y in range(24) if img.getpixel((x,y))>thr]
    ys=[y for x in range(24) for y in range(24) if img.getpixel((x,y))>thr]
    if not xs: return None
    x0,x1,y0,y1=min(xs),max(xs),min(ys),max(ys)
    bw=x1-x0+1; bh=y1-y0+1
    oy=max(0,(cellh-bh)//2)
    cols=[0]*bw
    for x in range(bw):
        for y in range(bh):
            if img.getpixel((x0+x,y0+y))>thr:
                yy=oy+y
                if 0<=yy<cellh: cols[x]|=(1<<yy)
    return cols

def render_cell(glyphs,H,ch,cellh=16,ascent=14):
    """char -> list of columns(각 16px int, bit y). 폭=글리프폭."""
    g=glyphs.get(ord(ch))
    if not g: return None
    (bw,bh,bx,by),bitmap=g
    # 셀 내 수직 중앙정렬(16px 셀, 폰트 bh<=16)
    y0 = max(0,(cellh-bh)//2)
    W=bw
    cols=[0]*W
    hexbits=((bw+7)//8)*8   # BDF hex행은 8배수 비트, 좌측정렬
    for r,rowval in enumerate(bitmap):
        for x in range(bw):
            bit=(rowval>>(hexbits-1-x))&1
            if bit:
                yy=y0+r
                if 0<=yy<cellh:
                    cols[x]|=(1<<yy)
    return cols

def main():
    rom=sys.argv[1]
    pairs=sys.argv[2:]
    glyphs,H=load_bdf('fonts/ext/Galmuri11.bdf')
    raw=bytearray(open(rom,'rb').read())
    tcb=0x7a3200; N=1207; RECEND=tcb+N*4; GLYPH_LO=RECEND; GLYPH_HI=0x7a7f60
    done=0
    for pr in pairs:
        s,ch=pr.split(':')
        slot=int(s,0)
        w,fl,off=struct.unpack_from('<BBH',raw,tcb+slot*4)
        b=tcb+off
        if b<GLYPH_LO or b+w*2>GLYPH_HI:
            print('slot %d 글리프영역밖, skip'%slot); continue
        cols=render_cell(glyphs,H,ch)
        if cols is None: print('글리프없음:',ch); continue
        # planar 포맷: [(w-1)바이트 상단][(w-1)바이트 하단] (stride=2(w-1) 실측)
        W=w-1
        for x in range(W): raw[b+x]=0; raw[b+W+x]=0
        for x in range(min(W,len(cols))):
            raw[b+x]=cols[x]&0xff
            raw[b+W+x]=(cols[x]>>8)&0xff
        done+=1
        print('slot 0x%x(%d) <- %r (w=%d, glyphw=%d)'%(slot,slot,ch,w,len(cols)))
    open(rom,'wb').write(raw)
    print('페인트 %d개: %s'%(done,rom))

if __name__=='__main__':
    main()
