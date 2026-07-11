# -*- coding: utf-8 -*-
"""컨테이너 96(이메일) 내부 재분배: 용량(5632B) 내에서 최대한 완전판(translations.json).
리버싱 불요 — 컨테이너 크기 유지, 각 문자열을 tr(완전판) 우선 배정하되
총 용량 초과 시 '축약 절약 큰 이메일'부터 tr_nds(축약)로 폴백. nds0(케니 첫메일) 보호.
사용: py -X utf8 repack96.py <rom> [--apply]"""
import json, struct, re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROM = sys.argv[1]
APPLY = '--apply' in sys.argv
cm = json.load(open('nds_container_map.json', encoding='utf-8'))['96']
tr = json.load(open('translations.json', encoding='utf-8'))['96']
trn = json.load(open('translations_nds.json', encoding='utf-8'))['96']
OFF = int(cm['nds_off']); NSTR = int(cm['nstr'])
sm = {int(k): v for k, v in cm.get('strmap', {}).items()}
a = json.load(open('kr_assign.json', encoding='utf-8'))

raw = bytearray(open(ROM, 'rb').read())
# 용량 = 다음 DS_GXT 컨테이너까지
tmp = open('gtactw_jp.nds', 'rb').read()
allc = []; pos = 0
while True:
    i = tmp.find(b'DS_GXT', pos)
    if i < 0: break
    pos = i+1
    nn = struct.unpack_from('<H', tmp, i+6)[0]
    if 0 < nn <= 4000: allc.append(i)
allc = sorted(set(allc)); CAP = allc[allc.index(OFF)+1] - OFF

TOK = re.compile(r'<([0-9a-fA-F]{2,4})>')
def enc(text):
    """번역문 → 코드열 (제어토큰/개행/ASCII/한글)"""
    out = []; i = 0
    while i < len(text):
        m = TOK.match(text, i)
        if m:
            out.append(int(m.group(1), 16)); i = m.end(); continue
        ch = text[i]; o = ord(ch)
        if ch == '\n': out.append(0x0a)
        elif ch == ' ': out.append(0x20)
        elif 0x21 <= o < 0x7f: out.append(o)
        elif ch in a: out.append(a[ch])
        else: out.append(0x20)  # 미배정=공백(안전)
        i += 1
    return out

# 각 nds_si: 완전판(tr) / 축약(trn) 코드열
full = {}; short = {}
for si in range(NSTR):
    jsi = str(sm.get(si, si))
    vf = tr.get(jsi, '')
    vn = trn.get(jsi) or tr.get(jsi, '')
    full[si] = enc(vf) if vf.strip() else []
    short[si] = enc(vn) if vn.strip() else []

def total(choice):
    t = 8
    for si in range(NSTR):
        cols = choice[si]
        t += 2 + 2*len(cols)
    return t

# 1) 전부 완전판으로 시작
choice = {si: (full[si] if full[si] else short[si]) for si in range(NSTR)}
# 2) 초과 시 '완전→축약 절약 큰 것'부터 폴백 (nds0 보호)
PROTECT = {0}
while total(choice) > CAP:
    best = None
    for si in range(NSTR):
        if si in PROTECT: continue
        if choice[si] is full[si] and full[si] and short[si] is not full[si]:
            save = 2*(len(full[si]) - len(short[si]))
            if save > 0 and (best is None or save > best[1]):
                best = (si, save)
    if best is None:
        # nds0 외 폴백 소진 → nds0도 폴백(최후)
        if choice[0] is full[0] and short[0]:
            choice[0] = short[0]; continue
        break
    choice[best[0]] = short[best[0]]

t = total(choice)
full_cnt = sum(1 for si in range(NSTR) if choice[si] is full[si] and full[si])
print('컨테이너96 용량=%d, 재배분 총=%d, 여유=%d' % (CAP, t, CAP-t))
print('완전판 적용: %d/%d 문자열' % (full_cnt, NSTR))
rev = {v: k for k, v in a.items()}
def dec(cols): return ''.join(rev.get(c, chr(c) if 0x20<=c<0x7f else ('\\n' if c==0xa else '<%04x>'%c)) for c in cols)
for si in range(NSTR):
    tag = '완전' if choice[si] is full[si] and full[si] else '축약'
    if si in (0, 1, 5, 8):
        print('  nds%d[%s] %s' % (si, tag, dec(choice[si])[:60]))

if APPLY:
    buf = bytearray()
    for si in range(NSTR):
        cols = choice[si]
        buf += struct.pack('<H', len(cols))
        for c in cols: buf += struct.pack('<H', c)
    new_end = OFF + 8 + len(buf)
    assert new_end <= OFF + CAP, '용량초과'
    # count 유지(OFF+6)
    raw[OFF+8:new_end] = buf
    # 잔여 zero-fill(다음 컨테이너 전까지)
    old_end = OFF + CAP
    for p in range(new_end, old_end):
        raw[p] = 0
    open(ROM, 'wb').write(bytes(raw))
    print('적용 완료: %s (new_end=0x%x)' % (ROM, new_end))
