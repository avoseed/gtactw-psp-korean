# -*- coding: utf-8 -*-
"""수정된 컨테이너를 정본 롬에 정확 반영(nds_full_kr enc_string 이식).
버튼아이콘(ffXX)→원본NDS아이콘 변환 처리. tr(수정본) 우선+용량초과 시 tr_nds 폴백+트림.
149 SKIP. 사용: py -X utf8 repack_all.py <rom> [--apply] [--only=149,...]"""
import json, struct, re, sys, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROM = sys.argv[1]
APPLY = '--apply' in sys.argv
ONLY = None
for a in sys.argv:
    if a.startswith('--only='): ONLY = set(a.split('=', 1)[1].split(','))
NO_SKIP = '--noskip' in sys.argv

tr = json.load(open('translations.json', encoding='utf-8'))
trn = json.load(open('translations_nds.json', encoding='utf-8'))
cmap = json.load(open('nds_container_map.json', encoding='utf-8'))
assign = json.load(open('kr_assign.json', encoding='utf-8'))
slot_ov = json.load(open('nds_slot_override.json', encoding='utf-8')) if os.path.exists('nds_slot_override.json') else {}
keep_orig = json.load(open('nds_keep_original.json', encoding='utf-8')) if os.path.exists('nds_keep_original.json') else {}
raw = bytearray(open(ROM, 'rb').read())
SKIP = set() if NO_SKIP else set(['149'])

# --- nds_full_kr 인코딩 로직 이식 ---
BTN_NDS = {0xff10:0xa8,0xff11:0xa9,0xff12:0xaa,0xff13:0xab,0xff14:0xac,0xff15:0xad,
 0xff16:0xae,0xff17:0xaf,0xff18:0xb0,0xff19:0xb1,0xff1a:0xb2,0xff1b:0xb3,0xff1c:0xb4,
 0xff1d:0xb5,0xff1e:0xb6,0xff1f:0xb7,0xff20:0xb8,0xff21:0xb9,0xff22:0xb9,0xff23:0xba,
 0xff27:0xbe,0xff28:0xbf,0xff2d:0xac,0xff2e:0xad,0xff2f:0xac,0xff30:0xad,0xff31:0xbd,
 0xff0f:0xff0c}
BTN_DROP = {0xff32, 0xff33}
TOK = re.compile(r'<([0-9a-fA-F]{2,4})>')
def tokenize(v):
    out = []; i = 0
    while i < len(v):
        m = TOK.match(v, i)
        if m: out.append(('ctrl', int(m.group(1), 16))); i = m.end()
        else: out.append(('ch', v[i])); i += 1
    return out
def enc_string(text, orig_icons=None):
    out = []; bi = 0
    for typ, val in tokenize(text):
        if typ == 'ctrl':
            if val in BTN_DROP: continue
            if val in BTN_NDS:
                if orig_icons is not None and bi < len(orig_icons): out.append(orig_icons[bi])
                else: out.append(BTN_NDS[val])
                bi += 1
            else: out.append(val)
        else:
            o = ord(val)
            if val == '\n': out.append(0x0a)
            elif val == ' ': out.append(0x20)
            elif 0x21 <= o < 0x7f: out.append(o)
            elif val in assign: out.append(assign[val] if assign[val] >= 0x4000 else (0x4000 | assign[val]))
            else: out.append(0x20)
    return out
def is_ctrl(code): return code >= 0xff00 or code < 0x20

def tstr(ji, info, si, use_short):
    if ji in slot_ov and str(si) in slot_ov[ji]: return slot_ov[ji][str(si)]
    if ji in keep_orig and si in keep_orig[ji]: return ''
    sm = info.get('strmap')
    jsi = str(sm.get(str(si), si)) if sm else str(si)
    if use_short and ji in trn and jsi in trn[ji]: return trn[ji][jsi]
    return tr[ji].get(jsi, '')

jp = open('gtactw_jp.nds', 'rb').read()
allc = []; pos = 0
while True:
    i = jp.find(b'DS_GXT', pos)
    if i < 0: break
    pos = i+1
    if 0 < struct.unpack_from('<H', jp, i+6)[0] <= 4000: allc.append(i)
allc = sorted(set(allc))
def cap_of(off):
    import bisect
    i = allc.index(off) if off in allc else bisect.bisect_left(allc, off)
    return (allc[i+1]-off) if i+1 < len(allc) else 0x400

def build(ji, info):
    off = int(info['nds_off']); nstr = int(info['nstr']); cap = cap_of(off)
    orig = []; p = off+8
    for _ in range(nstr):
        ln = struct.unpack_from('<H', raw, p)[0]; p += 2
        orig.append(list(struct.unpack_from('<%dH' % ln, raw, p))); p += 2*ln
    # 149는 무기데이터 손상(부팅hang) 회피: whitelist json_si만 번역, 나머지 원본유지
    WL_149 = set(range(1161, 1170))  # 마약명 구간(Weed~Heroin)
    def bstr(si, use_short):
        if ji == '149':
            sm = info.get('strmap', {})
            jsi = int(sm.get(str(si), si))
            if jsi not in WL_149:
                return list(orig[si])  # 무기/기타 원본 보존
        t = tstr(ji, info, si, use_short)
        if t.strip() == '<ffa0>' or t == '': return list(orig[si])
        oic = [c for c in orig[si] if 0xa8 <= c <= 0xc3]
        return enc_string(t, oic)
    strs = [bstr(si, False) for si in range(nstr)]   # 완전판(tr) 우선
    short = [bstr(si, True) for si in range(nstr)]    # 축약(tr_nds)
    def total(ss): return 8 + sum(2 + 2*len(s) for s in ss)
    # 완전판 초과 시: 완전→축약(절약 큰 것부터)
    guard = 0
    while total(strs) > cap and guard < nstr*2:
        guard += 1
        best = None
        for si in range(nstr):
            if strs[si] is not short[si] and len(strs[si]) > len(short[si]):
                sv = len(strs[si]) - len(short[si])
                if best is None or sv > best[1]: best = (si, sv)
        if best is None: break
        strs[best[0]] = short[best[0]]
    # 그래도 초과 시 nds_full_kr식 트림(끝 비제어 제거)
    trimmed = 0
    while total(strs) > cap:
        cand = [i for i in range(nstr) if any(not is_ctrl(c) for c in strs[i])]
        if not cand: break
        k = max(cand, key=lambda i: len(strs[i]))
        for j in range(len(strs[k])-1, -1, -1):
            if not is_ctrl(strs[k][j]): strs[k].pop(j); trimmed += 1; break
        else: break
    if total(strs) > cap: return None, cap, total(strs), trimmed
    buf = bytearray(b'DS_GXT'); buf += struct.pack('<H', nstr)
    for s in strs:
        buf += struct.pack('<H', len(s)); buf += struct.pack('<%dH' % len(s), *s)
    return buf, cap, total(strs), trimmed

prev = json.load(open('translations.json.pre_rev', encoding='utf-8')) if os.path.exists('translations.json.pre_rev') else {}
def changed(ji): return ji not in prev or tr.get(ji) != prev.get(ji)
targets = [ji for ji in cmap if ji in tr and ji not in SKIP and (ONLY is None or ji in ONLY) and (ONLY is not None or changed(ji))]
print('반영대상 %d컨테이너 (SKIP=%s, ONLY=%s)' % (len(targets), SKIP, ONLY))
written = fail = tot_trim = 0
for ji in targets:
    buf, cap, need, trimmed = build(ji, cmap[ji])
    if buf is None:
        fail += 1; print('  용량초과 c%s (cap=%d need=%d)' % (ji, cap, need)); continue
    tot_trim += trimmed
    if APPLY:
        off = int(cmap[ji]['nds_off'])
        raw[off:off+len(buf)] = buf
        for k in range(off+len(buf), off+cap): raw[k] = 0
    written += 1
if APPLY:
    open(ROM, 'wb').write(bytes(raw))
print('재빌드 %d, 용량초과 %d, 트림 %d코드, apply=%s' % (written, fail, tot_trim, APPLY))
