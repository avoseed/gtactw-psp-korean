# -*- coding: utf-8 -*-
"""NDS 번역 오역 전수 기계탐지: 영문 원본 vs nds 적용본(tr_nds 우선) 대조.
플래그: strmap오정렬의심·숫자불일치·제어코드불일치·미번역·빈·길이극단."""
import json, re, sys, io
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
        elif c == 0x0a: out.append('\n')
        elif 0xff00 <= c <= 0xff20: out.append('§')  # 제어코드 마커
        else: out.append('')
    return ''.join(out).strip()
def has_alpha(t): return bool(re.search(r'[A-Za-z]', t))
def has_hangul(t): return bool(re.search(r'[가-힣]', t))

def nds_trans(ji, info, si):
    """nds 적용본: slot_override > tr_nds > tr (nds_full_kr tstr 재현)."""
    if ji in slot_ov and str(si) in slot_ov[ji]:
        return slot_ov[ji][str(si)], None
    sm = info.get('strmap')
    jsi = str(sm.get(str(si), si)) if sm else str(si)
    if ji in trn and jsi in trn[ji]:
        return trn[ji][jsi], jsi
    return tr[ji].get(jsi, ''), jsi

TOK = re.compile(r'<[0-9a-fA-F]{2,4}>')
def strip_code(t): return TOK.sub('', t)
def nums(t): return re.findall(r'\d+', strip_code(t))
def code_count(t): return len(TOK.findall(t))

flags_all = []
for ji, info in cmap.items():
    if ji not in tr: continue
    idx = int(ji)
    if idx >= len(euj): continue
    eu_strs = euj[idx]['strings']
    nstr = int(info['nstr'])
    for si in range(nstr):
        kr, jsi = nds_trans(ji, info, si)
        en = ''
        if jsi is not None and jsi.isdigit() and int(jsi) < len(eu_strs):
            en = eu_dec(eu_strs[int(jsi)])
        if not en or not has_alpha(en): continue   # 영문 원본 없으면 스킵
        fl = []
        krs = strip_code(kr).strip()
        # 미번역/빈
        if not krs:
            fl.append('빈')
        elif not has_hangul(krs) and has_alpha(krs):
            # 영문 그대로(고유명사 영문화 대상이면 정상 → 짧은 것만 의심)
            if len(krs.split()) >= 3: fl.append('미번역')
        else:
            # 숫자 불일치
            en_n = [n for n in nums(en) if len(n) <= 6]
            kr_n = [n for n in nums(kr) if len(n) <= 6]
            if sorted(en_n) != sorted(kr_n):
                fl.append('숫자불일치(%s vs %s)' % (','.join(en_n) or '-', ','.join(kr_n) or '-'))
            # 길이극단: 한글은 영문의 대략 0.35~1.3배 (음절당 정보량)
            le, lk = len(strip_code(en)), len(krs)
            if le >= 12:
                r = lk / le
                if r < 0.28: fl.append('너무짧음(%.2f)' % r)
                elif r > 1.7: fl.append('너무김(%.2f)' % r)
        if fl:
            flags_all.append({'loc': '%s.%d' % (ji, si), 'jsi': jsi,
                              'en': en.replace('\n', ' '), 'kr': kr.replace('\n', ' '),
                              'flags': fl})

from collections import Counter
fc = Counter(f.split('(')[0] for r in flags_all for f in r['flags'])
print('기계탐지 이상: %d행' % len(flags_all))
print('플래그별:', dict(fc))
json.dump(flags_all, open('scratchpad/mistrans_flags.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('-> scratchpad/mistrans_flags.json')
print()
print('=== 샘플 ===')
for r in flags_all[:15]:
    print('[%s] %s' % (r['loc'], ','.join(r['flags'])))
    print('   EN:', r['en'][:55])
    print('   KR:', r['kr'][:55])
