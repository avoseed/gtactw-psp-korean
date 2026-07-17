# -*- coding: utf-8 -*-
"""확장된 ROM을 TOC부터 독립 재파싱해 title폰트 컨테이너 무결성 검증.
사용: py verify_titlefont.py <rom> [expected_N]"""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
ROM = sys.argv[1]; EXP_N = int(sys.argv[2]) if len(sys.argv) > 2 else None
CONT = 663
raw = open(ROM, 'rb').read()
fat_off = struct.unpack_from('<I', raw, 0x48)[0]
f193s = struct.unpack_from('<I', raw, fat_off+193*8)[0]
f193e = struct.unpack_from('<I', raw, fat_off+193*8+4)[0]
f194s, f194e = struct.unpack_from('<II', raw, fat_off+194*8)
toc = raw[f193s:f193e]
fat = struct.unpack_from('<I', toc, 0)[0]; nf = fat//8; sto = fat+8
nslots = (len(toc)-sto)//4
off = (struct.unpack_from('<I', toc, 4+CONT*8+3)[0] & 0xFFFFFF) << 8
sp = struct.unpack_from('<H', toc, 4+CONT*8+6)[0]
size = struct.unpack_from('<I', toc, sto+sp*4)
size = struct.unpack_from('<I', toc, sto+sp*4)[0]
C = f194s + off
print('TOC #%d: pak-off 0x%x → file 0x%x, sp=%d, size=0x%x' % (CONT, off, C, sp, size))
print('game.pak: [0x%x..0x%x) len=0x%x  | ROM 크기=0x%x, 헤더0x80=0x%x'
      % (f194s, f194e, f194e-f194s, len(raw), struct.unpack_from('<I', raw, 0x80)[0]))
assert C + size <= f194e, '★컨테이너가 game.pak 밖!'

ver, N = struct.unpack_from('<HH', raw, C)
print('헤더: ver=%d N=%d %s' % (ver, N, ('(기대 %d %s)' % (EXP_N, 'OK' if N == EXP_N else '★불일치')) if EXP_N else ''))
RECA, RECB = 4, 4+N*4
MYST = RECB+N*4
def A(k): return struct.unpack_from('<BBH', raw, C+RECA+k*4)
def B(k): return struct.unpack_from('<BBH', raw, C+RECB+k*4)
wfl = sum(1 for k in range(N) if A(k)[:2] == B(k)[:2])
print('A/B의 w·fl 동일: %d / %d' % (wfl, N))
GL = min(A(k)[2] for k in range(N))
lastk = max(range(N), key=lambda k: A(k)[2])
GH = A(lastk)[2] + 2*(A(lastk)[0]-1)
print('레이아웃: recA@0x%x recB@0x%x myst@0x%x(%dB) glyph[0x%x..0x%x)'
      % (RECA, RECB, MYST, GL-MYST, GL, GH))
print('  컨테이너 끝(글리프끝) 0x%x vs TOC size 0x%x → %s' % (GH, size, 'OK' if GH <= size else '★초과'))
okp = sum(1 for k in range(N-1) if A(k+1)[2]-A(k)[2] == 2*(A(k)[0]-1))
print('패킹법칙 일치: %d / %d' % (okp, N-1))

def show(k):
    w, fl, o = A(k); S = w-1
    cols = [raw[C+o+x] | (raw[C+o+S+x] << 8) for x in range(S)]
    print('\n rec[%d] w=%d off=0x%x:' % (k, w, o))
    for r in range(16):
        print('   ' + ''.join('#' if (cols[x] >> r) & 1 else '.' for x in range(S)))
print('\n=== 원본 글리프 무손상 확인 (+ , -) ===')
for k in (0, 1, 2): show(k)
if EXP_N and N > 603:
    print('\n=== 신규 슬롯 (빈칸이어야 정상, title_kr_patch가 페인트) ===')
    for k in (603, N-1):
        w, fl, o = A(k)
        S = w-1
        ink = sum(bin(raw[C+o+x] | (raw[C+o+S+x] << 8)).count('1') for x in range(S))
        print('  rec[%d] w=%d fl=%d off=0x%x ink=%d %s' % (k, w, fl, o, ink, '(빈칸 OK)' if ink == 0 else '(★잉크있음)'))
        print('    → idx=%d code=0x%x' % (k+0x24, 0x4000 | (k+0x24)))
