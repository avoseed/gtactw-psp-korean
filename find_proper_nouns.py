# -*- coding: utf-8 -*-
"""고유명사 컨테이너(차량명/지명/무기명/미션명/라디오국) 탐색 + 현재 번역상태.
음역/의역된 고유명사를 찾아 영문유지 검토 대상 파악."""
import json, re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

euj = json.load(open('gxt_EU.json', encoding='utf-8'))
tr = json.load(open('translations.json', encoding='utf-8'))

def eu_dec(sym):
    out = []
    for c in sym:
        if 0x20 <= c < 0x7f: out.append(chr(c))
        elif c == 0x100: out.append(' ')
        elif c == 0x0a: out.append(' ')
        elif 0xff00 <= c <= 0xff20: out.append('')
        else: out.append('')
    return ''.join(out).strip()

def has_alpha(t): return bool(re.search(r'[A-Za-z]', t))
def is_hangul(t): return bool(re.search(r'[가-힣]', t))

# 짧은 명사구(고유명사 후보) 목록 컨테이너 탐지:
# - 문자열 대부분이 짧고(<=25자), 문장부호/동사 없이 명사구, 첫 글자 대문자
def looks_proper(t):
    if len(t) > 28 or not has_alpha(t): return False
    if re.search(r'[.!?]', t): return False   # 문장 아님
    words = t.split()
    if not words: return False
    cap = sum(1 for w in words if w[:1].isupper())
    return cap >= max(1, len(words)-1)

cands = []
for ji in sorted(tr.keys(), key=lambda x: int(x)):
    idx = int(ji)
    if idx >= len(euj): continue
    strs = euj[idx]['strings']
    asc = [(i, eu_dec(s)) for i, s in enumerate(strs) if has_alpha(eu_dec(s))]
    if not asc: continue
    proper = [t for i, t in asc if looks_proper(t)]
    ratio = len(proper) / len(asc)
    if ratio >= 0.6 and len(asc) >= 3:
        # 현재 번역 상태: 이 컨테이너 번역이 한글화됐나
        kr_samples = []
        for i, t in asc[:6]:
            jsi = str(i)
            krt = tr[ji].get(jsi, '')
            kr_samples.append('%s→%s' % (t[:18], krt[:18]))
        cands.append((ji, len(asc), ratio, kr_samples))

print('=== 고유명사 목록 추정 컨테이너 (명사구 비율>=60%) ===')
for ji, n, ratio, samples in cands:
    print('c%s (n=%d, %d%%):' % (ji, n, int(ratio*100)))
    for s in samples[:5]:
        print('    ', s)
