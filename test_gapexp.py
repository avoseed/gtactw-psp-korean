# -*- coding: utf-8 -*-
"""가설검증: 컨테이너를 '자기 갭(다음 0x200 경계)' 안에서 확장하면 후속 위치 불변 → 정상부팅?
첫 컨테이너를 마지막문자열 +16워드(32B) 확장. 갭 42B 안에 흡수. 다음 컨테이너 위치 유지."""
import struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
raw = bytearray(open('gtactw_jp_KR_149on.nds', 'rb').read())

allc = []; pos = 0
while True:
    i = raw.find(b'DS_GXT', pos)
    if i < 0: break
    pos = i+1
    if 0 < struct.unpack_from('<H', raw, i+6)[0] <= 4000: allc.append(i)
allc = sorted(set(allc))

c0s = allc[0]
n0 = struct.unpack_from('<H', raw, c0s+6)[0]
p = c0s+8; laststart = None
for _ in range(n0):
    laststart = p
    ln = struct.unpack_from('<H', raw, p)[0]; p += 2+2*ln
c0end = p
nextc = allc[1]
gap = nextc - c0end
print('c0 0x%x~0x%x, 다음 0x%x, 갭 %d' % (c0s, c0end, nextc, gap))

ADD = 16  # +16워드=32B, 갭42B 안
lastlen = struct.unpack_from('<H', raw, laststart)[0]
# 마지막 문자열 len +ADD, 뒤에 0x20 ADD개 삽입. 이후 데이터를 뒤로 밀되 다음 컨테이너 전까지만.
struct.pack_into('<H', raw, laststart, lastlen+ADD)
strdata_end = laststart+2+2*lastlen
# strdata_end 이후(원래 없음, 이 컨테이너 마지막문자열이 컨테이너 끝) → 32B 삽입
ins = struct.pack('<%dH' % ADD, *([0x20]*ADD))
# c0end 위치에 32B 삽입, 그만큼 갭 소비(다음 컨테이너 위치 유지 위해 갭 패딩에서 32B 차감)
raw[c0end:c0end] = ins
# 삽입으로 전체가 32B 밀렸으니, 다음 컨테이너 시작 전 32B 패딩 제거해 위치 복원
del raw[nextc:nextc+ADD*2]  # 삽입32 + 여기서 32삭제 = 순증0? 아니 ins는 32바이트(ADD*2)
# 위 del은 ADD*2=32바이트 삭제. 삽입도 32바이트. 순 0. 다음 컨테이너 위치 유지.
open('gtactw_test_gapexp.nds','wb').write(bytes(raw))
# 검증: 다음 컨테이너 위치 유지?
v = bytes(raw).find(b'DS_GXT', c0s+1)
print('삽입후 다음 DS_GXT 위치 0x%x (기대 0x%x) %s' % (v, nextc, 'OK' if v==nextc else 'MISMATCH'))
print('gtactw_test_gapexp.nds 생성: c0 갭내 +32B, 다음위치 유지')
print('=> 정상부팅=갭내확장가능(재배치불필요!), hang=다른요인')
