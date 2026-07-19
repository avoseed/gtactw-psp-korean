#!/usr/bin/env python3
"""CTW 한글패치 파이프라인 엔진.
- 번역 텍스트(제어코드 <xxxx> 보존) -> 심볼 인코딩
- 한글 음절 -> 한자 코드포인트(0x4160+) 동적 배정 (아틀라스 셀 재사용)
- Galmuri9@10으로 배정 셀 렌더 (512² 아틀라스)
- GXT 컨테이너 재작성: 원본 크기 이하면 in-place(제로패딩), 초과하면 여유공간 재배치 + ROM.TOC 오프셋 갱신
- 재배치가 ROM.WAD 원본 끝을 넘으면 ROM.WAD 디렉터리 파일 크기 자동 확장(안 하면 재배치분 전부 공백)
- ISO(WAD@0x18f80000) 직접 패치
사용: translations.json = {"container_idx": {"string_idx": "korean text"}}
"""
import json, struct, os, re, sys
from PIL import Image, ImageFont, ImageDraw
import numpy as np

NEW = r'GTACTW-KR-최종모음\소스\texture-base\08f0e2906bafc90f416a2dd6_원본덤프.png'
GOUT = r'_build\atlas_out.png'
ISO = r'_build\work_패치본.iso'
WADBASE = 0x18f80000
KF = r'E:\claude session\fonts\ext\Galmuri9.ttf'
C0 = 0x4162   # game anchor: codepoint 0x4162 -> atlas cell index 0 (empirically calibrated; earlier 0x4160 was off by 2)

# ---- atlas geometry ----
orig = Image.open(NEW).convert('RGBA'); W, H = orig.size
_alpha = np.asarray(orig.split()[3])
rs = (_alpha > 40).sum(axis=1); bands = []; y = 0
while y < H:
    if rs[y] > 55:
        y0 = y
        while y < H and rs[y] > 25: y += 1
        if 6 <= y - y0 <= 13: bands.append((y0, y))
    else: y += 1
kb = bands[4:]
# ---- empirically-probed codepoint->atlas mapping (color-probe RE, 2026-07-01) ----
# game's codepoint->cell is 42/row EXCEPT row2 & row13 are 48 wide (measured via probe4/decode4).
# rowstart[r] = cell index at (row r, col 0).
# measured atlas glyph positions (segmentation + 12px split): ATLAS_GLYPHS[cell]=[row,left_x,subwidth]
# cell = codepoint-C0 (sequential reading order). Captures real per-row positions incl. variable rows.
ATLAS_GLYPHS = json.load(open('atlas_glyphs.json', encoding='utf-8'))
# usable = full-width slots (subwidth>=10); skip narrow punctuation slots (Korean would overflow)
USABLE = [cell for cell in range(len(ATLAS_GLYPHS))
          if ATLAS_GLYPHS[cell][0] < len(kb) and ATLAS_GLYPHS[cell][2] >= 10]
NCELL = len(USABLE)

def slotxs(y0, y1):
    band = (_alpha[y0:y1] > 40); cs = band.sum(axis=0); boxes = []; inc = False; c0 = 0
    for x in range(W):
        if cs[x] > 0 and not inc: inc = True; c0 = x
        elif cs[x] <= 0 and inc: inc = False; boxes.append((c0, x))
    if inc: boxes.append((c0, W))
    ox = boxes[0][0]; pitch = 11.99; slot = {}
    for x0, x1 in boxes:
        k = int(round((x0 - ox) / pitch)); slot[k] = min(slot.get(k, 9999), x0)
    return ox, pitch, slot

# ---- codepoint assignment (persisted) ----
ASSIGN_F = 'assign.json'
def load_assign():
    if os.path.exists(ASSIGN_F):
        return json.load(open(ASSIGN_F, encoding='utf-8'))
    return {}
def save_assign(a):
    json.dump(a, open(ASSIGN_F, 'w', encoding='utf-8'), ensure_ascii=False)

assign = load_assign()
def get_cp(ch):
    if ch in assign: return assign[ch]
    idx = len(assign)
    if idx >= NCELL: raise RuntimeError('out of atlas cells (%d)' % NCELL)
    assign[ch] = C0 + USABLE[idx]   # map to a col<=41 cell using the probed layout
    return assign[ch]

# ---- encode translation string -> symbols ----
def encode(text):
    syms = []
    for part in re.split(r'(<[0-9a-fA-F]{4}>)', text):
        if not part: continue
        m = re.fullmatch(r'<([0-9a-fA-F]{4})>', part)
        if m: syms.append(int(m.group(1), 16)); continue
        for ch in part:
            o = ord(ch)
            if ch == '\n': syms.append(0x0a)
            elif ch == ' ': syms.append(0x20)               # space stays ASCII (blank)
            elif ch.isalnum() and o < 0x7f: syms.append(o)  # latin letters/digits -> game ASCII font
            elif 0x21 <= o < 0x7f: syms.append(get_cp(ch))  # ASCII punctuation -> render in Galmuri (match Korean)
            else: syms.append(get_cp(ch))                   # Hangul & others -> atlas cell
    return syms

# atlas_glyphs.json 세그먼테이션 팬텀 보정: 일부 한자가 획 단위로 잘못 쪼개져 셀이 과다 생성됨.
#   "川"(587-589, 3조각=+2), "北"(1131-1132, 2조각=+1). 이 뒤 셀들은 게임 실제 위치보다 앞으로 밀려,
#   게임은 우리가 그린 곳보다 +drift 셀 뒤를 샘플링 -> 특정 음절이 인접 음절로 표기됨.
#   해결: 각 글자를 ATLAS_GLYPHS[cell+drift]에 그려 게임 샘플 위치와 일치시킴(ROM/배정 불변).
def _atlas_drift(cell):
    d = 0
    if cell > 589:  d += 2      # "川"이 587-589 3셀로 분할(+2)
    if cell > 1132: d += 1      # "北"이 1131-1132 2셀로 분할(+1)
    return d

# ---- render assigned cells into atlas ----
def render_atlas():
    base = orig.copy(); px = base.load(); f = ImageFont.truetype(KF, 10)
    cells = []   # (ch, cellx, y0, y1)
    for ch, cp in assign.items():
        cell = (cp - C0) + _atlas_drift(cp - C0)   # 게임 실제 샘플 위치로 보정
        if not (0 <= cell < len(ATLAS_GLYPHS)): continue
        r, lx, sw = ATLAS_GLYPHS[cell]
        if r >= len(kb): continue
        y0, y1 = kb[r]
        cells.append((ch, int(lx), y0, y1))   # measured atlas left-edge
    # PASS 1: clear ONLY the ~12px cell of each painted glyph (white transparent), preserving
    # ASCII / punctuation / untouched glyphs (e.g. '?' 0x3f) elsewhere in the atlas.
    for ch, cellx, y0, y1 in cells:
        for yy in range(y0 - 2, y1 + 2):
            for xx in range(cellx - 1, cellx + 12):
                if 0 <= xx < W and 0 <= yy < H: px[xx, yy] = (255, 255, 255, 0)
    # PASS 2: paint glyphs
    for ch, cellx, y0, y1 in cells:
        cellh = y1 - y0
        t = Image.new('L', (16, 16), 0); ImageDraw.Draw(t).text((1, 1), ch, font=f, fill=255)
        arr = (np.array(t) >= 128).astype(np.uint8); ys2, xs2 = np.where(arr > 0)
        if len(xs2) == 0: continue
        gx0, gy0, gx1, gy1 = xs2.min(), ys2.min(), xs2.max(), ys2.max()
        px0 = cellx                       # horizontal: left-align glyph to measured cell x
        for yy in range(gy0, gy1 + 1):    # vertical: keep the font's natural baseline (temp y=1 -> cell top)
            for xx in range(gx0, gx1 + 1):
                if arr[yy, xx] > 0:
                    X = px0 + (xx - gx0); Y = y0 + (yy - 1)
                    if 0 <= X < W and 0 <= Y < H: px[X, Y] = (255, 255, 255, 255)
    base.save(GOUT)

# ---- build GXT container bytes ----
def build_container(strings):
    out = bytearray(b'DS_GXT'); out += struct.pack('<H', len(strings))
    for s in strings:
        out += struct.pack('<H', len(s))
        for sym in s: out += struct.pack('<H', sym & 0xFFFF)
    return bytes(out)

TOC_ISO   = 0x183b8000            # ROM.TOC 위치(ISO 내)
WAD_FREE_LIMIT = 0x6738000        # 재배치 상한(=GAME.PAK 시작, WADBASE 기준). 이 위로 넘으면 GAME.PAK 침범
ROMWAD_ORIG_SIZE = 0x63d6800      # ROM.WAD 원본 파일 크기. 재배치는 이 뒤(파일 밖)로 나가므로 디렉터리 크기 확장 필수
def _align(x, a=0x200): return (x + a - 1) // a * a

def _extend_romwad_size(fp, new_size):
    """ROM.WAD의 ISO9660 디렉터리 레코드 데이터 길이를 new_size로 확장.
    재배치 데이터가 원본 ROM.WAD 파일 끝(0x63d6800)을 넘어가면, 파일 크기를 안 늘릴 경우
    게임의 스트리밍 read가 파일 범위 밖이라 실패 -> 컨테이너 공백. 디렉터리 크기를 늘려 해결."""
    fp.seek(0); head = fp.read(0x100000)          # 디렉터리 영역(앞 1MB)만 스캔
    expect_lba = WADBASE // 0x800                 # ROM.WAD extent LBA
    i = 0
    while True:
        j = head.find(b'ROM.WAD', i)
        if j < 0: raise RuntimeError('ROM.WAD 디렉터리 레코드를 찾지 못함')
        i = j + 1; rec = j - 33
        if rec < 0 or head[j-1] != 7: continue    # name_len == len('ROM.WAD')
        if struct.unpack_from('<I', head, rec + 2)[0] != expect_lba: continue
        cur = struct.unpack_from('<I', head, rec + 10)[0]
        if new_size <= cur: return cur, cur        # 이미 충분
        fp.seek(rec + 10); fp.write(struct.pack('<I', new_size))   # data length (LE)
        fp.seek(rec + 14); fp.write(struct.pack('>I', new_size))   # data length (BE)
        return cur, new_size

def main():
    JP = json.load(open('gxt_JP.json', encoding='utf-8'))
    trans = json.load(open('translations.json', encoding='utf-8'))
    # 원본 TOC: 컨테이너 off -> TOC 레코드 인덱스 (재배치 시 offset/size 갱신용)
    toc = open('jp/ROM.TOC', 'rb').read()
    recs = [list(struct.unpack_from('<III', toc, i * 12)) for i in range(len(toc) // 12)]
    off2idx = {o: i for i, (h, o, s) in enumerate(recs)}
    maxend = max(o + s for h, o, s in recs)
    free_ptr = _align(maxend)     # ROM.WAD 끝 여유공간(0xad 패딩)부터 재배치
    inplace = []                  # (off, bytes)  원위치 패치
    reloc = []                    # (off, bytes)  재배치 기록
    toc_upd = {}                  # idx -> (hash, new_off, new_size)
    ovf = 0
    for ci_s, strmap in sorted(trans.items(), key=lambda kv: int(kv[0])):
        ci = int(ci_s); cont = JP[ci]
        strings = [list(s) for s in cont['strings']]   # original symbols
        origsize = cont['end'] - cont['off']
        for si_s, ktext in strmap.items():
            strings[int(si_s)] = encode(ktext)
        newb = build_container(strings)
        idx = off2idx[cont['off']]
        if len(newb) <= origsize:
            inplace.append((cont['off'], newb + b'\x00' * (origsize - len(newb))))
        else:
            # 여유공간에 재배치 + TOC offset/size 갱신
            reloc.append((free_ptr, newb))
            toc_upd[idx] = (recs[idx][0], free_ptr, len(newb))
            free_ptr = _align(free_ptr + len(newb)); ovf += 1
    if free_ptr > WAD_FREE_LIMIT:
        print('  !! FREE SPACE EXCEEDED: need %#x, limit %#x' % (free_ptr, WAD_FREE_LIMIT))
    render_atlas(); save_assign(assign)
    print('assigned syllables: %d / %d cells' % (len(assign), NCELL))
    with open(ISO, 'r+b') as fp:
        for off, newb in inplace:
            fp.seek(WADBASE + off); fp.write(newb)
        for off, newb in reloc:
            fp.seek(WADBASE + off); fp.write(newb)
        for idx, (h, o, s) in toc_upd.items():
            fp.seek(TOC_ISO + idx * 12); fp.write(struct.pack('<III', h, o, s))
        # 재배치가 원본 ROM.WAD 파일 끝을 넘으면 디렉터리 크기를 확장(없으면 재배치 컨테이너 전부 공백)
        if reloc:
            new_wad_size = _align(free_ptr, 0x800)             # 섹터 정렬로 마지막 재배치 데이터까지 포함
            old_sz, new_sz = _extend_romwad_size(fp, new_wad_size)
            print('ROM.WAD 크기 확장: %#x -> %#x (+%d bytes)' % (old_sz, new_sz, new_sz - old_sz))
    print('ISO patched: in-place %d, relocated %d (free_ptr %#x / %#x)'
          % (len(inplace), len(reloc), free_ptr, WAD_FREE_LIMIT))

if __name__ == '__main__':
    main()
