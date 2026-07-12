# -*- coding: utf-8 -*-
"""용량확장 가능성 실험: 마지막 컨테이너 하나를 뒤로 N바이트 밀고 부팅테스트.
순차스캔이면 정상부팅(밀기가능), 오프셋참조면 hang.
안전: 마지막 컨테이너(0x84b600)만 밀어 후속 영향 최소화."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import json
cmap = json.load(open('nds_container_map.json', encoding='utf-8'))
raw = bytearray(open('gtactw_jp_KR_149on.nds', 'rb').read())

# 모든 DS_GXT 컨테이너
allc = []; pos = 0
while True:
    i = raw.find(b'DS_GXT', pos)
    if i < 0: break
    pos = i+1
    if 0 < struct.unpack_from('<H', raw, i+6)[0] <= 4000: allc.append(i)
allc = sorted(set(allc))
print('컨테이너 %d개, 첫 0x%x, 마지막 0x%x' % (len(allc), allc[0], allc[-1]))

# 마지막 컨테이너 크기
last = allc[-1]
n = struct.unpack_from('<H', raw, last+6)[0]
p = last+8
for _ in range(n):
    ln = struct.unpack_from('<H', raw, p)[0]; p += 2+2*ln
last_end = p
print('마지막 컨테이너 0x%x~0x%x (%d바이트)' % (last, last_end, last_end-last))

# 그 뒤 빈공간(0xff/0/0xad 패딩)
z = last_end
while z < len(raw) and raw[z] in (0x00, 0xff, 0xad): z += 1
print('뒤 빈공간 0x%x~0x%x (%d바이트)' % (last_end, z, z-last_end))

# NDS FAT에서 컨테이너 포함 파일
fat_off = struct.unpack_from('<I', raw, 0x48)[0]
fat_len = struct.unpack_from('<I', raw, 0x4c)[0]
for f in range(fat_len//8):
    s = struct.unpack_from('<I', raw, fat_off+f*8)[0]
    e = struct.unpack_from('<I', raw, fat_off+f*8+4)[0]
    if s <= last < e:
        print('파일 #%d: 0x%x~0x%x, 마지막컨테이너 포함, 파일끝여유=0x%x' % (f, s, e, e-last_end))
        break

# 실험: 마지막 컨테이너를 뒤로 SHIFT바이트 밀기(앞에 패딩 삽입)
# 안전하게: 마지막 컨테이너 데이터를 SHIFT 뒤로 복사, 원위치는 0xff 채움
SHIFT = 16
buf = bytes(raw[last:last_end])
for k in range(last, last_end): raw[k] = 0xff
raw[last+SHIFT:last+SHIFT+len(buf)] = buf
open('gtactw_test_shift.nds', 'wb').write(bytes(raw))
print('마지막 컨테이너를 +%d바이트 밀어 gtactw_test_shift.nds 생성' % SHIFT)
print('=> 부팅 정상=순차스캔(밀기가능), hang=오프셋참조')
