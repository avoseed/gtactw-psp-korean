# -*- coding: utf-8 -*-
"""ARM9에서 title폰트 렌더 함수 앵커 탐색.
핵심 상수: C0=0x4023(코드→슬롯), N=604=0x25c, GBIAS 0x8c, C0 상한 0x427e(=0x4023+603)."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
a9 = open('arm9_main.bin', 'rb').read()
BASE = 0x02000000

def find32(val):
    out = []; q = 0
    pat = struct.pack('<I', val)
    while True:
        k = a9.find(pat, q)
        if k < 0: break
        if k % 4 == 0: out.append(k)
        q = k + 1
    return out

def find16(val):
    out = []; q = 0
    pat = struct.pack('<H', val)
    while True:
        k = a9.find(pat, q)
        if k < 0: break
        out.append(k); q = k + 1
    return out

for name, val in (('C0=0x4023', 0x4023), ('C0max=0x427e', 0x427e),
                  ('N=604', 604), ('code0x4000', 0x4000), ('0x4023+604=0x427f', 0x427f)):
    h32 = find32(val)
    print('%-18s 32b(align4) %d곳: %s' % (name, len(h32), [hex(BASE+x) for x in h32[:12]]))

# C0=0x4023 리터럴 근처(±0x40)에 다른 폰트상수(0x25c/0x427e/0x8c/0x4000)가 같이 있으면 = 폰트 렌더 리터럴풀
print('\n=== 0x4023 리터럴 주변 상수 동거 검사 ===')
comp = {0x4023:'C0', 0x427e:'Cmax', 0x427f:'Cmax+1', 604:'N', 0x25c:'N', 0x4000:'hibit',
        0x8c:'GBIAS', 0x23:'C0lo?', 0x970:'glyphLO', 0x7a3200:'TCBfile'}
for h in find32(0x4023):
    win = a9[max(0,h-0x40):h+0x44]
    near = []
    for d in range(0, len(win)-3, 4):
        v = struct.unpack_from('<I', win, d)[0]
        if v in comp: near.append('%s=0x%x' % (comp[v], v))
    print('  0x%08x : %s' % (BASE+h, ' '.join(near)))
