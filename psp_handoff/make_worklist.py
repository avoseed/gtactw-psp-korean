# -*- coding: utf-8 -*-
"""PSP 워크리스트 + 기계 사전검출(Phase 3) 생성.

산출:
  psp_handoff/worklist.json        {컨: [si...]}  — 직독 대상
  psp_handoff/flags.json           기계 검출 플래그(우선 검토 대상)
  psp_handoff/psp_no_translate.json  NDS no_translate를 json 서수로 재매핑
  psp_handoff/fixed_md5.json       고정 파일 md5

워크리스트 = EN 비어있지 않은 슬롯(0~207 전 컨테이너) − 의도적 미번역 − 'NOT USED'류.
플래그:
  dyn_mismatch   EN↔KR 동적변수(<fefe>/<feff>) 수 불일치 — ★매칭 오류 최우선 신호
  nds_vocab      KR에 NDS 어휘가 있는데 EU 원문에 근거 없음 — 혼입
  missing_kr     EN 실문자열인데 KR 빈칸 — 미번역
  untranslated   KR == EN(영문 그대로)인데 미번역 목록에 없음
  quality        기계 품질(아니오/이중피동/에 의해 ~되/연속 공백)
  nds_reviewed   NDS 라운드에서 이미 직독된 슬롯(참고 — 재검 우선순위 낮음)
"""
import json, io, sys, os, re, hashlib
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

eu = json.load(open('gxt_EU.json', encoding='utf-8'))
tr = json.load(open('translations.json', encoding='utf-8'))
cm = json.load(open('nds_container_map.json'))
nt_nds = json.load(open('gpt_handoff/no_translate.json', encoding='utf-8'))
wl_nds = json.load(open('gpt_handoff/worklist.json', encoding='utf-8'))

NDS_KO = re.compile(r'터치|닌텐도|친구 코드|DS ?무선|십자키|링크업|아래 화면|위 화면|하단 화면|마이크에')
NDS_EN = re.compile(r'touch|tap|nintendo|friend code|ds wireless|stylus|microphone|blow|link[- ]?up', re.I)
BAD = [(re.compile(r'(?<![오요])아니오(?![가-힣])'), 'ANIYO'),
       (re.compile(r'되어지|지어지'), 'DBLPASS'),
       (re.compile(r'에 의해 [가-힣]+되'), 'BYPASS'),
       (re.compile(r'[가-힣]  +[가-힣]'), 'DBLSPACE')]
NOTUSED = re.compile(r'^\s*(NOT USED|Dummy|dummy|null|<empty>)\s*[.!]?\s*$', re.I)


def en_dec(sym):
    o = []
    for c in sym:
        if 0x20 <= c < 0x7f:
            o.append(chr(c))
        elif c == 0x100:
            o.append(' ')
        elif c == 0x0a:
            o.append('\n')
    return ''.join(o)


def dyn_en(sym):
    return sum(1 for c in sym if c in (0xfefe, 0xfeff))


# 1) no_translate 재매핑 (NDS si → json si)
psp_nt = {}
for cat, v in nt_nds.get('유형별', {}).items():
    for s in v['slots']:
        ji, si = s['loc'].split('.')
        sm = cm.get(ji, {}).get('strmap') or {}
        jsi = str(sm.get(si, si))
        psp_nt.setdefault(cat, []).append('%s.%s' % (ji, jsi))
json.dump(psp_nt, open('psp_handoff/psp_no_translate.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
NT = {loc for v in psp_nt.values() for loc in v}

# 2) NDS 라운드가 이미 직독한 json 슬롯 (strmap 이미지)
nds_seen = set()
for ji, sis in wl_nds.items():
    sm = cm.get(ji, {}).get('strmap') or {}
    for ent in sis:
        si = ent['si'] if isinstance(ent, dict) else ent
        nds_seen.add('%s.%s' % (ji, sm.get(str(si), str(si))))

# 3) 워크리스트 + 플래그
wl, flags = {}, {'dyn_mismatch': [], 'nds_vocab': [], 'missing_kr': [],
                 'untranslated': [], 'quality': []}
n_total = n_ndsseen = 0
for ci in range(208):
    sis = []
    for si, sym in enumerate(eu[ci]['strings']):
        e = en_dec(sym).strip()
        if not e:
            continue
        loc = '%d.%d' % (ci, si)
        if loc in NT:
            continue
        k = tr.get(str(ci), {}).get(str(si), '')
        if NOTUSED.match(e):
            continue
        sis.append(si)
        n_total += 1
        if loc in nds_seen:
            n_ndsseen += 1
        de, dk = dyn_en(sym), len(re.findall(r'<fef[ef]>', k))
        if k.strip() and de != dk:
            flags['dyn_mismatch'].append([loc, 'EN%d KR%d' % (de, dk)])
        if k.strip() and NDS_KO.search(k) and not NDS_EN.search(e):
            flags['nds_vocab'].append([loc, NDS_KO.search(k).group(0)])
        if not k.strip():
            if ci not in (63, 64):  # 크레딧 빈칸은 의도적(빌더가 원문 표시)
                flags['missing_kr'].append([loc, e[:40]])
        elif not re.search(r'[가-힣]', k) and len(e) > 3:
            flags['untranslated'].append([loc, k[:40]])
        for rx, tag in BAD:
            if rx.search(k):
                flags['quality'].append([loc, tag])
    if sis:
        wl[str(ci)] = sis

json.dump(wl, open('psp_handoff/worklist.json', 'w', encoding='utf-8'), indent=0)
json.dump(flags, open('psp_handoff/flags.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
json.dump({f: hashlib.md5(open(f, 'rb').read()).hexdigest()
           for f in ['gxt_EU.json', 'gxt_JP.json', 'nds_container_map.json',
                     'nds_keep_original.json', 'psp_handoff/psp_no_translate.json']},
          open('psp_handoff/fixed_md5.json', 'w'), indent=1)

print('워크리스트: %d컨테이너 / %d슬롯 (NDS 라운드 기검토 %d, PSP 신규 %d)'
      % (len(wl), n_total, n_ndsseen, n_total - n_ndsseen))
for k2, v in flags.items():
    print('  %-14s %d' % (k2, len(v)))
