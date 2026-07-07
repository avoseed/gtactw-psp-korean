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

def render_cell_pix(fontpath,ch,target=15,cellh=16,ss=4):
    """SCDream 픽셀화: ss배 슈퍼샘플 렌더 → 타겟픽셀 '중앙점' 샘플.
       ★세로정렬=폰트 baseline 고정(2026-07-07 사용자지적: 글자별 높이불균일 교정).
         이전엔 잉크 bbox 중앙정렬(oy)이라 받침유무로 글자마다 세로위치 들쭉.
         이제 baseline row 고정 → 모든 글자 윗선/아랫선 일관.
       가로만 잉크 bbox로 폭 결정. 중앙점 샘플(커버리지는 볼드 획뭉침으로 반증)."""
    from PIL import Image, ImageFont, ImageDraw
    big=target*ss
    font=ImageFont.truetype(fontpath,big)
    asc,desc=font.getmetrics()          # baseline 기준 정렬용
    pad=ss*4
    img=Image.new('L',(big*2,big*3),0); d=ImageDraw.Draw(img)
    # anchor 'ls'=left-baseline: 원점 y가 곧 baseline → 전 글자 baseline 통일
    baseY=pad+asc
    try: d.text((pad,baseY),ch,font=font,fill=255,anchor='ls')
    except TypeError: d.text((pad,baseY-asc),ch,font=font,fill=255)  # anchor 미지원 폴백
    px=img.load(); W2,H2=img.size
    xs=[x for x in range(W2) for y in range(H2) if px[x,y]>127]
    if not xs: return None
    x0=min(xs); mx=max(xs)
    bw=(mx-x0)//ss+1
    # 셀 baseline row 고정: 한글은 하단 여백 소량. baseline을 row(cellh-2)에 매핑.
    BASE_ROW=cellh-2
    cols=[0]*min(bw,16)
    for gx in range(len(cols)):
        for gy in range(cellh):
            cx=x0+gx*ss+ss//2
            # gy=BASE_ROW 픽셀 중앙이 baseY에 오도록: cy = baseY - (BASE_ROW-gy)*ss + ss//2
            cy=baseY-(BASE_ROW-gy)*ss+ss//2
            if 0<=cx<W2 and 0<=cy<H2:
                s=(px[cx,cy]+px[cx-1,cy]+px[cx,cy-1]+px[cx-1,cy-1])//4
                if s>127: cols[gx]|=(1<<gy)
    return cols

def render_cell_pixfont(fontpath,ch,px=16,cellh=16,thr=110):
    """픽셀(비트맵) 폰트 전용: native px 1:1 렌더 → 정수 그리드 이진화(삐침 없음).
       세로정렬=baseline 고정(render_cell_pix와 동일 규약, ss 슈퍼샘플 없음).
       neodgm/Galmuri처럼 그리드 설계 폰트에 사용."""
    from PIL import Image, ImageFont, ImageDraw
    font=ImageFont.truetype(fontpath,px)
    asc,desc=font.getmetrics()
    pad=4
    img=Image.new('L',(px*2+pad*2,px*3+pad*2),0); d=ImageDraw.Draw(img)
    baseY=pad+asc
    try: d.text((pad,baseY),ch,font=font,fill=255,anchor='ls')
    except TypeError: d.text((pad,baseY-asc),ch,font=font,fill=255)
    pxl=img.load(); W,H=img.size
    xs=[x for x in range(W) for y in range(H) if pxl[x,y]>thr]
    if not xs: return None
    x0=min(xs); mx=max(xs); bw=mx-x0+1
    BASE_ROW=cellh-2
    cols=[0]*min(bw,16)
    for gx in range(len(cols)):
        for gy in range(cellh):
            cx=x0+gx; cy=baseY-(BASE_ROW-gy)
            if 0<=cx<W and 0<=cy<H and pxl[cx,cy]>thr:
                cols[gx]|=(1<<gy)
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
