# -*- coding: utf-8 -*-
"""컨테이너 162 순차 재패킹 교정 도구.
사용: py -X utf8 repack162.py <rom경로>
FIXES의 nds_si 문자열을 교체 후 컨테이너를 재패킹(길이 prefix), 잔여영역 zero-fill.
검증: 재파싱 + kr_assign 역디코드 출력. (2026-07-11: 38=설정 은 이미 적용됨)"""
import struct, json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

OFF = 0x834800
CONT_END = 0x838792   # 다음 컨테이너 직전 경계(§12)

rom_path = sys.argv[1] if len(sys.argv) > 1 else r'gtactw_jp_KR_149on.nds'
a = json.load(open('kr_assign.json', encoding='utf-8'))
rev = {v: k for k, v in a.items()}

def enc(text):
    out = []
    for ch in text:
        o = ord(ch)
        if ch == ' ': out.append(0x20)
        elif 0x21 <= o < 0x7f: out.append(o)
        else: out.append(a[ch])   # kr_assign 값은 0x4000 포함 완성코드
    return out

FIXES = {
    25: '% 완료',        # JP: % コンプリート (기존: 빈 슬롯 dupe)
    46: '레이더 숨기기',   # JP: 上画面のレーダー表示 → json39 Hide Radar (기존: 체력 숨기기 오정렬)
    47: '체력 숨기기',     # JP: 上画面のライフ表示 → json40 Hide Health (기존: 월드 GPS dupe)
    87: '택시',           # JP: タクシー (기존: 레벨 다시하기 dupe)
}

raw = bytearray(open(rom_path, 'rb').read())
cnt = struct.unpack_from('<H', raw, OFF+6)[0]
p = OFF + 8; strs = []
for _ in range(cnt):
    ln = struct.unpack_from('<H', raw, p)[0]; p += 2
    strs.append(list(struct.unpack_from('<%dH' % ln, raw, p))); p += 2*ln
old_end = p
print('parsed %d strings, old_end=%s' % (cnt, hex(old_end)))

for si, txt in FIXES.items():
    old = ''.join(rev.get(c, '<%04x>' % c) for c in strs[si])
    strs[si] = enc(txt)
    print('nds%d: %r -> %r' % (si, old, txt))

buf = bytearray()
for s in strs:
    buf += struct.pack('<H', len(s))
    for c in s: buf += struct.pack('<H', c)
new_end = OFF + 8 + len(buf)
assert new_end <= CONT_END, '용량 초과: %s > %s' % (hex(new_end), hex(CONT_END))
raw[OFF+8:new_end] = buf
for i in range(new_end, max(old_end, new_end)):
    raw[i] = 0
open(rom_path, 'wb').write(bytes(raw))
print('written. new_end=%s (여유 %dB)' % (hex(new_end), CONT_END - new_end))

# 재검증
rom = open(rom_path, 'rb').read()
cnt2 = struct.unpack_from('<H', rom, OFF+6)[0]
p = OFF + 8; ok = []
for i in range(cnt2):
    ln = struct.unpack_from('<H', rom, p)[0]; p += 2
    s = struct.unpack_from('<%dH' % ln, rom, p); p += 2*ln
    if i in FIXES or i in (24, 38, 39, 45, 48, 86, 88):
        ok.append('%3d: %s' % (i, ''.join(rev.get(c, '<%04x>' % c) for c in s)))
print('count=%d end=%s' % (cnt2, hex(p)))
print('\n'.join(ok))
