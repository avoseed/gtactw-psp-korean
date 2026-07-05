#!/usr/bin/env python3
"""폰트 글리프 데이터 영역을 연속 비트맵 스트립으로 렌더 — 진짜 포맷/내용 시각 확인."""
import struct, sys
from PIL import Image

wad = open('psp/ROM.WAD', 'rb').read()
base = 0x423200
t, ng = struct.unpack_from('<HH', wad, base)
recs = [struct.unpack_from('<BBH', wad, base + 4 + i * 4) for i in range(ng)]
data_start = base + min(r[2] for r in recs)
data_end = base + (struct.unpack_from('<III', open('psp/ROM.TOC','rb').read(), 0)[0] if False else 0)
# size from TOC: hash 0x93e51d8a -> size 19247
data_len = 19247 - min(r[2] for r in recs)

mode = sys.argv[1] if len(sys.argv) > 1 else 'col8'   # col8 | col16 | row8
ncols = int(sys.argv[2]) if len(sys.argv) > 2 else 700
S = 3

if mode == 'col8':
    H = 8
    grid = [[0]*ncols for _ in range(H)]
    for x in range(ncols):
        v = wad[data_start + x]
        for y in range(H):
            grid[y][x] = (v >> y) & 1
elif mode == 'col16':
    H = 16
    grid = [[0]*ncols for _ in range(H)]
    for x in range(ncols):
        v = struct.unpack_from('<H', wad, data_start + x*2)[0]
        for y in range(H):
            grid[y][x] = (v >> y) & 1
elif mode == 'row8':
    # 각 바이트=한 행(8 horizontal px) 가정; ncols개 바이트를 8px 폭으로 세로 적층
    H = ncols
    grid = [[0]*8 for _ in range(H)]
    for r in range(H):
        v = wad[data_start + r]
        for x in range(8):
            grid[r][x] = (v >> x) & 1
    ncols = 8

W = ncols
img = Image.new('RGB', (W*S, len(grid)*S), (20,20,28))
px = img.load()
for y in range(len(grid)):
    for x in range(W):
        if grid[y][x]:
            for dy in range(S):
                for dx in range(S):
                    px[x*S+dx, y*S+dy] = (240,240,250)
out = 'strip_%s.png' % mode
img.save(out)
print('wrote %s  data_start=0x%x data_len=%d mode=%s' % (out, data_start, data_len, mode))
