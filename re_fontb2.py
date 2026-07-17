# -*- coding: utf-8 -*-
"""B의 base 직격 판정: B[0]은 A[0]과 같은 문자('+')여야 한다.
후보 base로 B[0](off0x9f2,w7,stride6,12B)을 렌더해 '+'꼴이 나오는 base를 찾는다.
+ 전ROM 스캔: B[0]..B[3] 4글자를 연속 배치로 만족하는 base 탐색."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
raw = open('gtactw_jp_KR_149on.nds', 'rb').read()
TCB = 0x7a3200; GAP = 0x970
def gap(k): return struct.unpack_from('<BBH', raw, TCB + GAP + k*4)

def draw(fileaddr, w):
    S = w - 1
    cols = [raw[fileaddr+x] | (raw[fileaddr+S+x] << 8) for x in range(S)]
    return cols
def show(cols, S, ind='   '):
    for row in range(16):
        print(ind + ''.join('#' if (cols[x] >> row) & 1 else '.' for x in range(S)))
def plusness(cols, S):
    """'+'꼴 점수: 중앙 세로획 + 중앙 가로획"""
    if S < 4: return -99
    mid = S//2
    vert = sum(1 for r in range(4, 12) if (cols[mid] >> r) & 1)
    horiz = sum(1 for x in range(S) if (cols[x] >> 7) & 1 or (cols[x] >> 8) & 1)
    corner = sum(1 for x in (0, S-1) for r in (0, 1, 14, 15) if (cols[x] >> r) & 1)
    return vert + horiz - 2*corner

w0, fl0, off0 = gap(0)
print('B[0]: w=%d fl=%d off=0x%x  → stride=%d, %dB' % (w0, fl0, off0, w0-1, 2*(w0-1)))
print('A[0](정답 모양) @ TCB+0x1358:')
show(draw(TCB+0x1358, 7), 6)

# 후보 base (컨테이너-상대)
print('\n=== base 후보별 B[0] 렌더 ===')
for name, base in (('A블롭 직후(0x4d4a)', 0x4d4a - off0),
                   ('컨끝 TOC(0x4cce)', 0x4cce - off0),
                   ('GLYPH_HI(0x7a7f60)', (0x7a7f60 - TCB) - off0)):
    addr = TCB + base + off0
    if not (0 < addr < len(raw)-64): print('  %s: 범위밖' % name); continue
    cols = draw(addr, w0)
    print('\n  [%s] base=0x%x → file 0x%x  plus점수=%d' % (name, base, addr, plusness(cols, 6)))
    show(cols, 6, '     ')

# 전ROM 스캔: B[0](+), B[1](,), B[2](-) 가 A와 같은 문자열이므로
# A의 실제 글리프 바이트와 '비슷한' 위치 대신, plus점수 높은 base를 전수 탐색
print('\n=== 전ROM base 스캔(plus점수 상위) ===')
best = []
step = 2
for base_file in range(0x5ac200, len(raw)-0x8000, step):   # game.pak 영역
    a = base_file + off0
    if a + 12 > len(raw): break
    # 빠른 필터: 중앙 컬럼(2,3)이 세로획, 상하 여백
    c2 = raw[a+2] | (raw[a+6+2] << 8)
    if bin(c2).count('1') < 6: continue
    cols = [raw[a+x] | (raw[a+6+x] << 8) for x in range(6)]
    s = plusness(cols, 6)
    if s >= 12: best.append((s, base_file))
best.sort(reverse=True)
print('후보 %d개, 상위 5:' % len(best))
for s, bf in best[:5]:
    print('\n  score=%d base_file=0x%x (컨테이너-상대 base=0x%x)' % (s, bf, bf-TCB))
    show(draw(bf+off0, 7), 6, '     ')
