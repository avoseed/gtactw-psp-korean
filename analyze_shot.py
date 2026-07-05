#!/usr/bin/env python3
"""DeSmuME 스크린샷 PNG에서 대사 밴드 글자 픽셀을 정확히 추출해 ASCII로 출력.
사용: python analyze_shot.py [w8shot.png] [left_px=120]
"""
import sys
from PIL import Image

path = sys.argv[1] if len(sys.argv) > 1 else 'w8shot.png'
LEFT = int(sys.argv[2]) if len(sys.argv) > 2 else 120
THR = 150

img = Image.open(path).convert('L')
W, H = img.size
px = img.load()
# 하단 화면 분리: 높이가 위아래 두 화면이면 아래 절반
if H >= 360:
    y0_screen = H // 2
    sh = H - y0_screen
else:
    y0_screen = 0
    sh = H
print(f'image {W}x{H}  lower-screen y[{y0_screen}..{H}]  scanning left {LEFT}px')

# 대사 밴드 행 찾기: 하단 화면에서 밝은 픽셀이 모인 연속 행대
rowcnt = []
for y in range(y0_screen, H):
    c = sum(1 for x in range(min(LEFT, W)) if px[x, y] >= THR)
    rowcnt.append((y, c))
# 텍스트 밴드 = 하단부에서 count 큰 연속 구간
band = [y for y, c in rowcnt if c >= 2]
if not band:
    print('대사 밴드 못 찾음(밝은 픽셀 없음). THR 조정 또는 다른 샷 사용.')
    sys.exit(0)
# 가장 아래쪽 클러스터(대사) 선택
band.sort()
# 연속 구간들로 split, 마지막(가장 아래) 큰 구간 사용
runs = []
s = band[0]; p = band[0]
for y in band[1:]:
    if y <= p + 2:
        p = y
    else:
        runs.append((s, p)); s = y; p = y
runs.append((s, p))
runs = [r for r in runs if r[1] - r[0] >= 4]  # 최소 5행
if not runs:
    runs = [(band[0], band[-1])]
ty0, ty1 = runs[-1]
ty0 -= 1; ty1 += 1
print(f'대사 밴드 행: y[{ty0}..{ty1}]  (높이 {ty1-ty0+1})\n')

# 컬럼 눈금 (8px 셀 경계 표시)
header = '      ' + ''.join((str((x // 8) % 10) if x % 8 == 0 else ' ') for x in range(LEFT))
print(header)
print('      ' + ''.join('|' if x % 8 == 0 else '.' for x in range(LEFT)))
for y in range(ty0, ty1 + 1):
    line = ''.join('#' if px[x, y] >= THR else ' ' for x in range(LEFT))
    print(f'y{y:3d}: {line}')
print('\n셀 경계(|)는 8px마다. pos0=cell0(x0-7), pos1=cell1(x8-15) ... 실제 글자 시작 x는 약간 다를 수 있음.')
