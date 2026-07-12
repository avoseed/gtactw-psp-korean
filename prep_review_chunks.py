# -*- coding: utf-8 -*-
"""오역 전수점검용 청크 생성: 영문 원본 + nds 적용번역 페어를 카테고리/컨테이너별로.
Agent가 읽어 오역 판정. 청크당 ~적정 행수."""
import json, re, sys, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

euj = json.load(open('gxt_EU.json', encoding='utf-8'))
tr = json.load(open('translations.json', encoding='utf-8'))
trn = json.load(open('translations_nds.json', encoding='utf-8'))
cmap = json.load(open('nds_container_map.json', encoding='utf-8'))
slot_ov = json.load(open('nds_slot_override.json', encoding='utf-8'))

def eu_dec(sym):
    out = []
    for c in sym:
        if 0x20 <= c < 0x7f: out.append(chr(c))
        elif c == 0x100: out.append(' ')
        elif c == 0x0a: out.append(' / ')
        elif 0xff00 <= c <= 0xff20: out.append('')
        else: out.append('')
    return ''.join(out).strip()
def has_alpha(t): return bool(re.search(r'[A-Za-z]', t))
def clean_kr(kr): return re.sub(r'<[0-9a-fA-F]{2,4}>', '', kr).replace('\n', ' / ').strip()

USE_FULL = os.environ.get('USE_FULL', '') == '1'
def nds_trans(ji, info, si):
    if ji in slot_ov and str(si) in slot_ov[ji]:
        return slot_ov[ji][str(si)], None
    sm = info.get('strmap')
    jsi = str(sm.get(str(si), si)) if sm else str(si)
    if not USE_FULL and ji in trn and jsi in trn[ji]:
        return trn[ji][jsi], jsi
    return tr[ji].get(jsi, ''), jsi  # 완전판(translations.json)

# 카테고리(extract_trans2 분류 재사용 간소화)
def kind_of(ji, asc):
    if ji in ('90', '94', '95', '96'): return '이메일'
    if ji == '166': return '미션일지'
    if ji == '131': return '미션브리핑'
    if ji == '149': return '튜토리얼'
    if ji == '162': return 'PDA_UI'
    if ji in ('63', '64'): return '크레딧'
    if not asc: return '기타'
    dialog = sum(1 for t in asc if re.match(r"^[A-Z][A-Za-z' ]{1,15} / ", t))
    if dialog > len(asc) * 0.3: return '스토리'
    return '기타'

# 서사 우선 카테고리 (환경변수로 전환)
PRIORITY = os.environ.get('REVIEW_CATS', '스토리,이메일,미션일지,미션브리핑').split(',')
rows_by_cat = {}
for ji, info in cmap.items():
    if ji not in tr: continue
    idx = int(ji)
    if idx >= len(euj): continue
    eu_strs = euj[idx]['strings']
    asc = [eu_dec(s) for s in eu_strs if has_alpha(eu_dec(s))]
    kind = kind_of(ji, asc)
    for si in range(int(info['nstr'])):
        kr, jsi = nds_trans(ji, info, si)
        en = ''
        if jsi is not None and jsi.isdigit() and int(jsi) < len(eu_strs):
            en = eu_dec(eu_strs[int(jsi)])
        if not en or not has_alpha(en): continue
        krc = clean_kr(kr)
        if not krc: continue
        rows_by_cat.setdefault(kind, []).append((ji, si, en, krc))

os.makedirs('scratchpad/review', exist_ok=True)
# 서사 카테고리를 청크로 분할(청크당 ~120행)
CHUNK = 120
chunks = []
for cat in PRIORITY:
    rows = rows_by_cat.get(cat, [])
    for k in range(0, len(rows), CHUNK):
        part = rows[k:k+CHUNK]
        ci = len(chunks) + 1
        fn = 'scratchpad/review/chunk_%02d_%s.txt' % (ci, cat)
        with open(fn, 'w', encoding='utf-8') as f:
            f.write('# 카테고리: %s (청크 %d, %d행)\n' % (cat, ci, len(part)))
            f.write('# 형식: [위치] EN: 영문 || KR: 현재번역\n\n')
            for ji, si, en, kr in part:
                f.write('[%s.%d] EN: %s || KR: %s\n' % (ji, si, en[:200], kr[:200]))
        chunks.append((fn, cat, len(part)))

print('서사 청크 %d개 생성:' % len(chunks))
for fn, cat, n in chunks:
    print('  %s (%d행)' % (fn, n))
print()
print('카테고리별 총행:', {k: len(v) for k, v in rows_by_cat.items()})
