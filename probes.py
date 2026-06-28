#!/usr/bin/env python3
"""GTA:CTW (JP) 한글화 프로브/디코드 툴킷.
사용: gtactw_jp.nds 가 같은 디렉토리에 있어야 함. fontlib.py 동봉.
명령:
  python probes.py row        # ROW0..3 (code->index 디코드용) 빌드
  python probes.py ruler      # 가로 변환 측정 프로브 빌드
  python probes.py solid      # 전 글리프 솔리드(폰트 식별용)
  python probes.py patch      # 17개 검증쌍 슬롯에 한글 넣은 데모 빌드
  python probes.py decode-row R0.png R1.png R2.png R3.png   # 4샷->인덱스
  python probes.py gxt 1284 21    # GXT 문자열 코드 덤프
필요시 함수만 import 해서 사용.
"""
import struct, sys, shutil

FA_OFF = 0x1efc00  # wad_s + this = gtafontjp base (cartridge absolute)

def font_base(raw):
    fat_off = struct.unpack_from('<I', raw, 0x48)[0]
    wad_s   = struct.unpack_from('<I', raw, fat_off + 194*8)[0]
    return wad_s + FA_OFF

def read_recs(raw, fa):
    n = struct.unpack_from('<H', raw, fa+2)[0]
    return n, [struct.unpack_from('<BBH', raw, fa+4+g*4) for g in range(n)]

def base_rom():
    return bytearray(open('gtactw_jp.nds','rb').read())

def save(raw, name):
    open(name,'wb').write(raw)
    try: shutil.copy(name, '/mnt/user-data/outputs/'+name)
    except OSError: pass
    print('wrote', name)

# ---------- probe builders (in-place pixel patch only) ----------
def build_row(k, name):
    raw = base_rom(); fa = font_base(raw); n, recs = read_recs(raw, fa)
    for g in range(95, n):
        w, fl, off = recs[g]
        if w < 3: continue
        r = (g >> (3*k)) & 7
        raw[fa+off] = 0xFF
        for x in range(1, w): raw[fa+off+x] = (1 << r)
    save(raw, name)

def build_ruler(name='gtactw_jp_RULER.nds'):
    COL = [0x01,0x02,0x04,0x08,0x10,0x20,0x40,0x80,0x81,0x42]
    raw = base_rom(); fa = font_base(raw); n, recs = read_recs(raw, fa)
    for g in range(95, n):
        w, fl, off = recs[g]
        for x in range(min(w,10)): raw[fa+off+x] = COL[x]
        for x in range(10, w): raw[fa+off+x] = 0
    save(raw, name)

def build_solid(name='gtactw_jp_SOLID.nds'):
    raw = base_rom(); fa = font_base(raw); n, recs = read_recs(raw, fa)
    for g in range(95, n):
        w, fl, off = recs[g]
        for x in range(w): raw[fa+off+x] = 0xFF
    save(raw, name)

# ---------- decode ----------
def decode_row(pngs):
    """4개 ROW png -> 인덱스 리스트. 대사 띠 y354-361, threshold>120."""
    from PIL import Image
    import numpy as np
    def band(f):
        a = np.array(Image.open(f).convert('L'))
        return (a[354:362] > 120).astype(int)
    R = [band(p) for p in pngs]
    b0 = R[0]; cs = b0.sum(0)
    full = [x for x in range(40,220) if cs[x] >= 7]
    seps = []
    for x in full:
        if not seps or x-seps[-1] >= 6: seps.append(x)
    out = []
    for i, sx in enumerate(seps):
        nx = seps[i+1] if i+1 < len(seps) else sx+10
        vals = []
        for k in range(4):
            cols = range(sx+1, min(sx+5, nx))
            ink = [sum(R[k][r,x] for x in cols) for r in range(8)]
            vals.append(int(np.argmax(ink)))
        out.append(vals[0] | (vals[1]<<3) | (vals[2]<<6) | (vals[3]<<9))
    print('seps', seps); print('indices', out); return out

# ---------- GXT ----------
def gxt_strings(i):
    from fontlib import load, toc_info
    rom, toc, wad, fat, nf, sto = load()
    o, s = toc_info(toc, sto, i); b = wad[o:o+s]
    if b[:4] != b'DS_G' or s < 10: return []
    nstr = struct.unpack_from('<H', b, 6)[0]; pos = 8; out = []
    for _ in range(nstr):
        L = struct.unpack_from('<H', b, pos)[0]; pos += 2
        try: out.append(struct.unpack_from(f'<{L}H', b, pos))
        except struct.error: out.append(())
        pos += L*2
    return out

# ---------- hangul patch demo (17 verified slots) ----------
PAIRS17 = {0x4153:780,0x0119:781,0x016b:167,0x40d4:470,0x40e2:238,0x00e8:187,
           0x41cb:253,0x40e6:326,0x44cd:315,0x40e0:321,0x40dc:194,0x40eb:565,
           0x40e4:342,0x419e:176,0x4177:231,0x40d0:186,0x0172:328}

def hangul_cols(ch, w, fontpath='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', size=13):
    """ch -> w바이트(col-major,lsb=top). 가로 변환 고려시 visible_cols 배치 권장."""
    from PIL import Image, ImageFont, ImageDraw
    fnt = ImageFont.truetype(fontpath, size)
    big = Image.new('L', (40,40), 0); ImageDraw.Draw(big).text((2,2), ch, font=fnt, fill=255)
    bb = big.getbbox()
    if not bb: return [0]*w
    cr = big.crop(bb).resize((max(1,w-1), 8), Image.LANCZOS); px = cr.load()
    cols = [0]*w
    for x in range(max(1,w-1)):
        bvv = 0
        for y in range(8):
            if px[x,y] > 96: bvv |= (1 << y)
        cols[x] = bvv
    return cols

def build_patch(mapping=None, name='gtactw_jp_KRPOC.nds'):
    if mapping is None:
        mapping = [(780,'아'),(781,'버'),(167,'지'),(470,'가'),(238,'죽'),(187,'다'),
                   (253,'쿠'),(326,'룽'),(315,'에'),(321,'서'),(194,'암'),(565,'살'),
                   (342,'당'),(176,'한'),(231,'거'),(186,'였'),(328,'다')]
    raw = base_rom(); fa = font_base(raw); n, recs = read_recs(raw, fa)
    for g, ch in mapping:
        w, fl, off = recs[g]; cols = hangul_cols(ch, w)
        for x in range(w): raw[fa+off+x] = cols[x]
    save(raw, name)

if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'help'
    if cmd == 'row':
        for k in range(4): build_row(k, f'gtactw_jp_ROW{k}.nds')
    elif cmd == 'ruler': build_ruler()
    elif cmd == 'solid': build_solid()
    elif cmd == 'patch': build_patch()
    elif cmd == 'decode-row': decode_row(sys.argv[2:6])
    elif cmd == 'gxt':
        i, si = int(sys.argv[2]), int(sys.argv[3])
        print(' '.join(f'{c:04x}' for c in gxt_strings(i)[si]))
    else: print(__doc__)
