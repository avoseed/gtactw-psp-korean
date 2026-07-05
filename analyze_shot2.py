#!/usr/bin/env python3
"""대사 밴드의 컬럼별 잉크 높이를 숫자로 출력 → width-8 드롭 판정.
계단(pos0): col c 가 c+1 px 높이여야 함. 컬럼별 ink count로 즉시 확인.
사용: python analyze_shot2.py <png> [thr=150]
"""
import sys
from PIL import Image

path = sys.argv[1]
THR = int(sys.argv[2]) if len(sys.argv) > 2 else 150
img = Image.open(path).convert('L'); W, H = img.size; px = img.load()
# 대사 밴드 행을 명시(인자 3,4) 또는 v1 기본값 사용
ty0 = int(sys.argv[3]) if len(sys.argv) > 3 else 353
ty1 = int(sys.argv[4]) if len(sys.argv) > 4 else 363
print(f'band y[{ty0}..{ty1}] h={ty1-ty0+1}')

# 컬럼별 잉크 높이 + 최상단 위치
firstx = next((x for x in range(W) if any(px[x, y] >= THR for y in range(ty0, ty1+1))), 0)
lastx = next((x for x in range(W-1, -1, -1) if any(px[x, y] >= THR for y in range(ty0, ty1+1))), W-1)
print(f'ink x[{firstx}..{lastx}]')
print('\ncol: height(top-row)  [.]=빈칸')
hdr = 'x=   '; cnt = 'cnt  '; topr = 'top  '
for x in range(firstx, min(firstx + 96, W)):
    h = sum(1 for y in range(ty0, ty1+1) if px[x, y] >= THR)
    top = next((y - ty0 for y in range(ty0, ty1+1) if px[x, y] >= THR), -1)
    hdr += '%2d' % ((x - firstx) % 100)
    cnt += ('%2d' % h) if h else ' .'
    topr += ('%2d' % top) if top >= 0 else ' .'
print(hdr); print(cnt + '   <- 컬럼별 잉크 픽셀 수(높이)'); print(topr + '   <- 잉크 최상단 행(0=밴드top)')
print('\n계단 글자(pos0)면 cnt가 1 2 3 4 5 ... 로 증가. width-8 클린이면 8까지. 5에서 끊기면 cols5-7 드롭.')
