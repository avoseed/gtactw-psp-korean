#!/usr/bin/env python3
"""PSP 최소 가시성 PoC: 'A'(glyph idx8)를 달무리 한글로 덮어 ISO in-place 패치.
check : 원본 idx8 글리프 렌더(='A' 확인) + 쓸 한글 글리프 미리보기
build : gtactw_psp_KRPOC.iso 생성 (원본 복사 후 바이트 패치)
"""
import sys, struct, shutil
from dalmoori_extract import cols_of, measure_cell

ISO = 'Grand Theft Auto - Chinatown Wars (Europe) (PSP) (PSN).iso'
OUT = 'gtactw_psp_KRPOC.iso'
WAD_ISO = 0x19e40000          # ROM.WAD 위치 (ISO 내, 시그니처 검색으로 확인)
FONT = 0x423200              # 대사 폰트 base (WAD 내)
IDX = 8                      # 'A' glyph index
CH = '한'
NEWW = 11                   # 넓힌 폭

wad = open('psp/ROM.WAD', 'rb').read()

def rec(i):
    return struct.unpack_from('<BBH', wad, FONT + 4 + i * 4)

def show(cols, w, label):
    print(label)
    for y in range(8):
        print('  ' + ''.join('#' if (cols[x] >> y) & 1 else '.' for x in range(w)))

def korean_cols():
    t, h = measure_cell()
    return cols_of(CH, NEWW, t, h)   # 8px, 1byte/col, lsb (PSP와 동일 포맷)

cmd = sys.argv[1] if len(sys.argv) > 1 else 'check'
if cmd == 'check':
    w, fl, off = rec(IDX)
    print('idx%d w=%d fl=0x%02x off=0x%x (absWAD=0x%x, ISO=0x%x)' % (IDX, w, fl, off, FONT+off, WAD_ISO+FONT+off))
    show([wad[FONT+off+x] for x in range(w)], w, "원본 glyph[8] (='A' 여야 함):")
    kc = korean_cols()
    print('한글 %r cols(%d):' % (CH, NEWW), ' '.join('%02x' % c for c in kc))
    show(kc, NEWW, "쓸 한글 글리프:")
elif cmd == 'build':
    w, fl, off = rec(IDX)
    kc = korean_cols()
    print('copying ISO -> %s ...' % OUT)
    shutil.copyfile(ISO, OUT)
    f = open(OUT, 'r+b')
    # 1) width 바이트: record = FONT+4+IDX*4, width=byte0
    wpos = WAD_ISO + FONT + 4 + IDX * 4
    f.seek(wpos); f.write(bytes([NEWW]))
    # 2) glyph 픽셀 NEWW 컬럼
    gpos = WAD_ISO + FONT + off
    f.seek(gpos); f.write(bytes(kc[:NEWW]))
    f.flush()
    # verify
    f.seek(wpos); vw = f.read(1)[0]
    f.seek(gpos); vg = list(f.read(NEWW))
    f.close()
    print('patched: width@0x%x=%d  glyph@0x%x=%s' % (wpos, vw, gpos, ' '.join('%02x'%b for b in vg)))
    print('OK' if vw == NEWW and vg == list(kc[:NEWW]) else 'VERIFY FAILED')
    print('wrote', OUT)
