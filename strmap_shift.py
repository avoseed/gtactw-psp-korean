# -*- coding: utf-8 -*-
"""strmap 밀림/오염 검출기 (JP↔JP 실측 대조).

원리: NDS롬 JP원문과 PSP JP원문(gxt_JP.json)은 '같은 게임의 같은 일본어'다.
글리프 코드는 롬마다 다르지만 대응은 전단사 → identity-strmap 컨테이너에서
코드 대응표를 다수결로 학습하고, 그걸로 NDS 코드를 PSP 코드공간으로 번역해
strmap이 가리키는 PSP 슬롯과 직접 대조한다. (휴리스틱 아님)

플래그:
  밀림      : strmap[nds_si]가 아니라 +delta 슬롯이 훨씬 잘 맞음 → 연속 run으로 보고
  NDS전용   : 컨테이너 어느 PSP 슬롯과도 안 맞음 → slot_override 대상 (밀림 아님)
  불일치    : 잘 맞는 후보가 없음 (원인 불명, 사람 확인 필요)

산출: scratchpad/strmap_shift.json
"""
import struct, json, re, sys, io, os
from collections import defaultdict, Counter
from difflib import SequenceMatcher

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROM = 'gtactw_jp.nds'
DELTAS = range(-4, 5)      # 밀림 후보 탐색 범위
SIM_OK = 0.75              # 이 이상이면 정렬 정상
SIM_STRONG = 0.85          # 밀림 후보로 인정할 최소 유사도
MINLEN_SHIFT = 8           # 짧은 문자열은 우연히 맞음 → 단독 밀림 주장 금지

raw = open(ROM, 'rb').read()
cmap = json.load(open('nds_container_map.json'))
jp = json.load(open('gxt_JP.json', encoding='utf-8'))
eu = json.load(open('gxt_EU.json', encoding='utf-8'))
tr = json.load(open('translations.json', encoding='utf-8'))
slot_ov = json.load(open('nds_slot_override.json', encoding='utf-8'))


def overridden(ji, si):
    """slot_override는 strmap을 무시하고 직접 꽂힌다 → 정렬 오류가 화면에 안 나온다."""
    return ji in slot_ov and str(si) in slot_ov[ji]


def eu_dec(sym):
    """PSP 영문 원본 디코드(사람 확인용). detect_mistrans.py와 동일 규칙."""
    out = []
    for c in sym:
        if 0x20 <= c < 0x7f:
            out.append(chr(c))
        elif c == 0x100:
            out.append(' ')
        elif c == 0x0a:
            out.append(' ')
        elif 0xff00 <= c <= 0xff20:
            out.append('§')
        else:
            out.append('')
    return ' '.join(''.join(out).split())


def en_at(ji, si):
    i = int(ji)
    if i >= len(eu) or si is None or si < 0:
        return ''
    s = eu[i]['strings']
    return eu_dec(s[si]) if si < len(s) else ''


def kr_at(ji, si):
    return tr.get(ji, {}).get(str(si), '') if si is not None and si >= 0 else ''


def read_c(off, ns):
    """NDS DS_GXT 컨테이너에서 문자열 코드열 읽기."""
    strs = []
    p = off + 8
    for _ in range(ns):
        ln = struct.unpack_from('<H', raw, p)[0]
        p += 2
        strs.append(list(struct.unpack_from('<%dH' % ln, raw, p)))
        p += 2 * ln
    return strs


# --- 1. NDS→PSP 코드 대응표 학습 (identity strmap + nstr 일치 컨테이너만) ---
def learn_codemap():
    obs = defaultdict(Counter)
    used = 0
    for ji, info in cmap.items():
        i = int(ji)
        if i >= len(jp):
            continue
        if int(info['nstr']) != int(info.get('nstr_json', -1)):
            continue
        sm = info.get('strmap') or {}
        if any(int(k) != v for k, v in sm.items()):
            continue
        nds = read_c(int(info['nds_off']), int(info['nstr']))
        ps = jp[i]['strings']
        if len(nds) != len(ps):
            continue
        used += 1
        for a, b in zip(nds, ps):
            if len(a) != len(b):
                continue           # 길이 다르면 위치대응 불가 → 학습 제외
            for x, y in zip(a, b):
                obs[x][y] += 1
    cm = {}
    for x, c in obs.items():
        y, n = c.most_common(1)[0]
        if n >= 2 or len(c) == 1:  # 1회 관측 + 다중후보 = 신뢰불가
            cm[x] = y
    return cm, used, obs


CODEMAP, n_learn, OBS = learn_codemap()


def to_psp(codes):
    """NDS 코드열 → PSP 코드공간. 미학습 코드는 고유 음수(=절대 매치 안 됨)."""
    return [CODEMAP.get(c, -c - 1) for c in codes]


def sim(a, b):
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b, autojunk=False).ratio()


# --- 2. 컨테이너별 슬롯 정렬 검증 ---
rows = []
stats = Counter()
for ji, info in sorted(cmap.items(), key=lambda kv: int(kv[0])):
    i = int(ji)
    if i >= len(jp):
        continue
    ps = jp[i]['strings']
    try:
        nds = read_c(int(info['nds_off']), int(info['nstr']))
    except struct.error:
        print('컨테이너 %s 읽기 실패(스킵)' % ji)
        continue
    sm = info.get('strmap') or {}
    # 중복 원문 가드: 같은 JP가 여러 슬롯에 있으면 정확일치로 슬롯을 특정할 수 없다
    # (크레딧 헤더 반복·'NOT USED' 등). 양쪽 모두 검사 — PSP쪽 중복이면 어느 json인지
    # 못 고르고, NDS쪽 중복이면 여러 NDS 슬롯이 같은 json을 주장하게 된다.
    dup = Counter(tuple(s) for s in ps)
    ndup = Counter(tuple(s) for s in nds)
    for si, ncodes in enumerate(nds):
        mapped = sm.get(str(si), si)
        npsp = to_psp(ncodes)
        exact = 0 <= mapped < len(ps) and npsp == ps[mapped]
        base = sim(npsp, ps[mapped]) if 0 <= mapped < len(ps) else 0.0
        stats['총슬롯'] += 1
        if exact:
            stats['정상(정확일치)'] += 1
            continue
        if base >= SIM_OK:
            stats['정상(유사)'] += 1
            continue
        # 밀림 후보: 주변 슬롯이 더 잘 맞나? 정확일치 후보를 최우선.
        cands = []
        for d in DELTAS:
            if d == 0:
                continue
            t = mapped + d
            if 0 <= t < len(ps):
                if npsp == ps[t]:
                    cands.append((2.0, d, t))     # 정확일치 = 확정 증거
                else:
                    s = sim(npsp, ps[t])
                    if s >= SIM_STRONG:
                        cands.append((s, d, t))
        cands.sort(reverse=True)
        if cands:
            s, d, t = cands[0]
            kind = '밀림'
            stats['밀림'] += 1
        else:
            # 컨테이너 전체에서 최적 매치 탐색 → 그래도 없으면 NDS 전용
            best = (0.0, -1)
            for t, pcodes in enumerate(ps):
                if abs(len(pcodes) - len(npsp)) > max(6, len(npsp) // 2):
                    continue           # 길이 크게 다르면 후보 아님(속도)
                s = sim(npsp, pcodes)
                if s > best[0]:
                    best = (s, t)
            if best[0] >= SIM_STRONG:
                s, t = best
                d = t - mapped
                kind = '밀림'
                stats['밀림'] += 1
            elif best[0] < 0.45:
                s, d, t = best[0], None, None
                kind = 'NDS전용'
                stats['NDS전용'] += 1
            else:
                s, d, t = best[0], None, best[1]
                kind = '불일치'
                stats['불일치'] += 1
        # 중복 원문이면 정확일치라도 슬롯 특정 불가 → 확정 증거에서 제외
        ambiguous = (ndup[tuple(ncodes)] > 1
                     or (t is not None and 0 <= t < len(ps) and dup[tuple(ps[t])] > 1))
        # 짧은 문자열의 단독 밀림 주장은 신뢰불가 → '약함'으로 강등(run 집계에서 제외).
        # 단, 유일한 정확일치(s==2.0)는 길이 무관하게 확정.
        certain = kind == '밀림' and s >= 2.0 and not ambiguous
        weak = kind == '밀림' and not certain and (len(ncodes) < MINLEN_SHIFT or ambiguous)
        rows.append({'ji': ji, 'si': si, 'mapped': mapped, 'kind': kind,
                     'weak': weak, 'certain': certain, 'ambiguous': ambiguous,
                     'base_sim': round(base, 3),
                     'best_sim': '정확일치' if s >= 2.0 else round(s, 3),
                     'delta': d, 'suggest': t, 'nlen': len(ncodes),
                     'ov': overridden(ji, si),
                     'en_mapped': en_at(ji, mapped)[:70],
                     'en_suggest': en_at(ji, t)[:70] if t is not None else '',
                     'kr_now': kr_at(ji, mapped)[:70]})
        if overridden(ji, si):
            stats['(그중 slot_override로 무해화)'] += 1
        if weak:
            stats['밀림'] -= 1
            stats['밀림(약함:짧음/중복모호)'] += 1

# --- 2b. strmap 구조 불변식: 단조증가 + 1:1 (LCS 정렬의 성질) ---
# JP 증거와 무관하게 위반 자체가 버그다. 역전=정렬이 되돌아감, 중복대응=두 NDS 슬롯이
# 같은 json을 가리킴(=한쪽은 반드시 틀림).
struct_bad = []
for ji, info in sorted(cmap.items(), key=lambda kv: int(kv[0])):
    sm = info.get('strmap') or {}
    if not sm:
        continue
    pairs = sorted((int(k), v) for k, v in sm.items())
    vals = [v for _, v in pairs]
    invs = [(pairs[i][0], vals[i], vals[i + 1])
            for i in range(len(vals) - 1) if vals[i + 1] <= vals[i]]
    vc = Counter(vals)
    colls = sorted(v for v, n in vc.items() if n > 1)
    if invs or colls:
        live = [si for si, v in pairs if vc[v] > 1 and not overridden(ji, si)]
        struct_bad.append({'ji': ji, 'n_inv': len(invs), 'n_coll': len(colls),
                           'inv_at': invs[:5], 'coll_json': colls[:8],
                           'live_slots': len(live)})

# --- 3. 연속 run 집계 (밀림은 여러 슬롯이 한꺼번에 어긋난다) ---
runs = []
by_c = defaultdict(list)
for r in rows:
    if r['kind'] == '밀림' and not r['weak']:
        by_c[r['ji']].append(r)
for ji, rs in by_c.items():
    rs.sort(key=lambda r: r['si'])
    cur = []
    for r in rs:
        if cur and r['si'] == cur[-1]['si'] + 1 and r['delta'] == cur[-1]['delta']:
            cur.append(r)
        else:
            if cur:
                runs.append(cur)
            cur = [r]
    if cur:
        runs.append(cur)
runs.sort(key=lambda c: -len(c))

out = {'codemap_learned_from': n_learn, 'codemap_size': len(CODEMAP),
       'stats': dict(stats), 'struct_bad': struct_bad, 'rows': rows,
       'runs': [{'ji': c[0]['ji'], 'si_from': c[0]['si'], 'si_to': c[-1]['si'],
                 'delta': c[0]['delta'], 'n': len(c)} for c in runs]}
os.makedirs('scratchpad', exist_ok=True)
json.dump(out, open('scratchpad/strmap_shift.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

print('코드표 학습: %d컨테이너 → %d코드' % (n_learn, len(CODEMAP)))
print('슬롯 검증:', dict(stats))
print('-> scratchpad/strmap_shift.json')
print()
print('=== strmap 구조 불변식 위반 (JP증거 불필요 — 위반 자체가 버그) ===')
print('  %-8s %-6s %-10s %s' % ('컨테이너', '역전', '중복대응', 'override 안 된 충돌슬롯'))
for b in sorted(struct_bad, key=lambda x: -(x['n_inv'] + x['n_coll'])):
    print('  %-8s %-6d %-10d %d' % (b['ji'], b['n_inv'], b['n_coll'], b['live_slots']))
if not struct_bad:
    print('  (없음)')
print()
print('=== 밀림 run (연속구간, 길이>=%d 또는 정확일치) — 상위 12 ===' % MINLEN_SHIFT)
for c in runs[:12]:
    r = c[0]
    tag = '확정(정확일치)' if r['certain'] else '유력(유사 %s)' % r['best_sim']
    print('  컨테이너 %s  NDS슬롯 %d~%d  (%d슬롯)  %s'
          % (r['ji'], r['si'], c[-1]['si'], len(c), tag))
    print('     현재 strmap: NDS %d -> json %d   EN: %s'
          % (r['si'], r['mapped'], r['en_mapped'] or '(없음)'))
    print('     JP원문 증거: NDS %d == json %d   EN: %s'
          % (r['si'], r['suggest'], r['en_suggest'] or '(없음)'))
    print('     지금 표시중인 KR: %s' % (r['kr_now'] or '(빈칸)'))
if not runs:
    print('  (없음)')
print()
print('=== NDS전용 (=slot_override 대상, 밀림 아님) — 컨테이너별 집계 ===')
nc = Counter(r['ji'] for r in rows if r['kind'] == 'NDS전용')
for ji, n in nc.most_common(12):
    print('  컨테이너 %-4s %3d슬롯' % (ji, n))
print()
print('=== 불일치(사람 확인 필요) 상위 8 ===')
for r in [r for r in rows if r['kind'] == '불일치'][:8]:
    print('  %s.%d  mapped=%d base=%.2f best=%.2f @si %s'
          % (r['ji'], r['si'], r['mapped'], r['base_sim'], r['best_sim'], r['suggest']))
    print('     현재대응 EN: %s' % (r['en_mapped'] or '(없음)'))
    print('     현재 KR    : %s' % (r['kr_now'] or '(빈칸)'))
