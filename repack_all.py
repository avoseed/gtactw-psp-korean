# -*- coding: utf-8 -*-
"""수정된 컨테이너를 정본 롬에 일괄 반영(repack96 일반화).
각 컨테이너를 tr(수정본 반영) 우선 + 용량초과 시 tr_nds 축약 폴백으로 재빌드.
slot_override(162 등) 유지. 149(부팅hang)·크기 안맞는 컨테이너 SKIP.
사용: py -X utf8 repack_all.py <rom> [--apply]"""
import json, struct, re, sys, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROM = sys.argv[1]
APPLY = '--apply' in sys.argv
tr = json.load(open('translations.json', encoding='utf-8'))
trn = json.load(open('translations_nds.json', encoding='utf-8'))
cmap = json.load(open('nds_container_map.json', encoding='utf-8'))
a = json.load(open('kr_assign.json', encoding='utf-8'))
slot_ov = json.load(open('nds_slot_override.json', encoding='utf-8')) if os.path.exists('nds_slot_override.json') else {}
keep_orig = json.load(open('nds_keep_original.json', encoding='utf-8')) if os.path.exists('nds_keep_original.json') else {}

raw = bytearray(open(ROM, 'rb').read())
SKIP = set(['149'])  # 부팅 hang(무기데이터)

# 용량: 파일순서상 다음 DS_GXT까지
jp = open('gtactw_jp.nds', 'rb').read()
allc = []; pos = 0
while True:
    i = jp.find(b'DS_GXT', pos)
    if i < 0: break
    pos = i+1
    nn = struct.unpack_from('<H', jp, i+6)[0]
    if 0 < nn <= 4000: allc.append(i)
allc = sorted(set(allc))
def cap_of(off):
    i = allc.index(off) if off in allc else None
    if i is None:
        import bisect; i = bisect.bisect_left(allc, off)
    return (allc[i+1]-off) if i+1 < len(allc) else 0x400

TOK = re.compile(r'<([0-9a-fA-F]{2,4})>')
def enc(text):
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
        else: out.append(0x20)
        i += 1
    return out

def tstr_full(ji, info, si):
    """완전판(수정본 반영) 우선. slot_override > tr[strmap]."""
    if ji in slot_ov and str(si) in slot_ov[ji]:
        return slot_ov[ji][str(si)]
    if ji in keep_orig and si in keep_orig[ji]:
        return None  # 원문유지
    sm = info.get('strmap')
    jsi = str(sm.get(str(si), si)) if sm else str(si)
    return tr[ji].get(jsi, '')

def tstr_short(ji, info, si):
    """축약(tr_nds) — 용량 폴백용."""
    if ji in slot_ov and str(si) in slot_ov[ji]:
        return slot_ov[ji][str(si)]
    sm = info.get('strmap')
    jsi = str(sm.get(str(si), si)) if sm else str(si)
    if ji in trn and jsi in trn[ji]:
        return trn[ji][jsi]
    return tr[ji].get(jsi, '')

def build(ji, info):
    off = int(info['nds_off']); nstr = int(info['nstr']); cap = cap_of(off)
    # 원본 문자열(원문유지용)
    orig = []; p = off+8
    for _ in range(nstr):
        ln = struct.unpack_from('<H', raw, p)[0]; p += 2
        orig.append(list(struct.unpack_from('<%dH' % ln, raw, p))); p += 2*ln
    full = {}; short = {}
    for si in range(nstr):
        vf = tstr_full(ji, info, si)
        vs = tstr_short(ji, info, si)
        full[si] = orig[si] if vf is None else (enc(vf) if vf.strip() else orig[si])
        short[si] = orig[si] if (vs is None or not vs.strip()) else enc(vs)
    def total(ch): return 8 + sum(2 + 2*len(ch[si]) for si in range(nstr))
    choice = dict(full)
    # 용량 초과 시 완전→축약(절약 큰 것부터)
    guard = 0
    while total(choice) > cap and guard < nstr*2:
        guard += 1
        best = None
        for si in range(nstr):
            if choice[si] is full[si] and len(full[si]) > len(short[si]):
                save = len(full[si]) - len(short[si])
                if best is None or save > best[1]: best = (si, save)
        if best is None: break
        choice[best[0]] = short[best[0]]
    t = total(choice)
    if t > cap: return None, cap, t   # 폴백해도 초과 → 실패
    buf = bytearray()
    for si in range(nstr):
        buf += struct.pack('<H', len(choice[si]))
        for c in choice[si]: buf += struct.pack('<H', c)
    return buf, cap, t

# 수정된 컨테이너만(translations.json.pre_rev와 다른 것) — 변경 최소화
prev = json.load(open('translations.json.pre_rev', encoding='utf-8'))
def changed(ji):
    if ji not in prev: return True
    return tr.get(ji) != prev.get(ji)
targets = [ji for ji in cmap if ji in tr and ji not in SKIP and changed(ji)]
print('수정된 컨테이너: %d개 (149 등 SKIP 제외)' % len(targets))
written = fail = 0
for ji in targets:
    info = cmap[ji]
    res = build(ji, info)
    if res[0] is None:
        fail += 1
        if fail <= 10: print('  용량초과 SKIP c%s (cap=%d need=%d)' % (ji, res[1], res[2]))
        continue
    buf, cap, t = res
    if APPLY:
        off = int(info['nds_off'])
        raw[off:off+len(buf)] = buf
        for k in range(off+len(buf), off+cap): raw[k] = 0
    written += 1
if APPLY:
    open(ROM, 'wb').write(bytes(raw))
print('재빌드 %d컨테이너, 용량초과실패 %d, apply=%s' % (written, fail, APPLY))
