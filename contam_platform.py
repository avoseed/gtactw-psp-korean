# -*- coding: utf-8 -*-
"""PSP↔NDS 혼입 검출기.

PSP_한글화_혼입방지_가이드.md §2 대응표를 기계 검증으로 구현.
NDS 적용본(slot_override > tr_nds > tr) 실제 출력 텍스트를 대상으로 한다.

플래그:
  PSP어휘침투 : NDS 출력에 PSP 전용 어휘(아날로그 스틱/메모리 스틱/○×△□ 등)
  전용슬롯오염: NDS 전용 슬롯(JP 대응 없음)인데 override 없이 PSP 번역을 받음  ★핵심
  토큰잔재    : KR 제어토큰 수가 JP 원문보다 많음 = 상대 플랫폼 버튼문구 잔재
  죽은레이어  : slot_override/tr_nds 항목이 실제 컨테이너 범위 밖 = 반영 안 됨

선행: strmap_shift.py 먼저 실행(scratchpad/strmap_shift.json 필요).
산출: scratchpad/contam_platform.json
"""
import json, re, sys, io, os, struct
from collections import Counter, defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

SHIFT = 'scratchpad/strmap_shift.json'
if not os.path.exists(SHIFT):
    sys.exit('먼저 strmap_shift.py를 실행하세요 (%s 없음)' % SHIFT)

shift = json.load(open(SHIFT, encoding='utf-8'))
cmap = json.load(open('nds_container_map.json'))
tr = json.load(open('translations.json', encoding='utf-8'))
trn = json.load(open('translations_nds.json', encoding='utf-8'))
slot_ov = json.load(open('nds_slot_override.json', encoding='utf-8'))
jp = json.load(open('gxt_JP.json', encoding='utf-8'))
raw = open('gtactw_jp.nds', 'rb').read()

# --- 플랫폼 전용 어휘 (가이드 §2) ---
# NDS 출력에 나오면 안 되는 PSP 어휘
PSP_ONLY = [
    (r'아날로그\s*스틱', 'PSP 조작'),
    (r'메모리\s*스틱', 'PSP 저장매체'),
    (r'애드혹|애드훅|Ad\s*Hoc', 'PSP 무선'),
    (r'인프라스트럭처', 'PSP 무선'),
    (r'(락스타|록스타)\s*소셜\s*클럽|Social\s*Club', 'PSP 온라인'),
    (r'[○×△□]\s*(버튼|버튼을)', 'PSP 버튼'),
    (r'\bUMD\b', 'PSP 매체'),
    (r'\bPSP\b', 'PSP 기기명'),
]
# PSP 출력에 나오면 안 되는 NDS 어휘 (향후 PSP 작업용 — 방향 뒤집어 재사용)
NDS_ONLY = [
    (r'터치(펜|스크린|하|해|를|로)?', 'NDS 조작'),
    (r'십자키', 'NDS 조작'),
    (r'DS\s*카드', 'NDS 저장매체'),
    (r'(닌텐도\s*)?Wi-?Fi\s*커넥션|와이파이\s*커넥션', 'NDS 온라인'),
    (r'DS\s*무선|링크업', 'NDS 무선'),
    (r'스타일러스', 'NDS 조작'),
    (r'마이크에?\s*(불|입김)', 'NDS 입력'),
]
MODE = os.environ.get('CONTAM_MODE', 'nds')   # nds = NDS 산출물 검사(기본)
BANNED = PSP_ONLY if MODE == 'nds' else NDS_ONLY

TOK = re.compile(r'<[0-9a-fA-F]{2,4}>')
TOKV = re.compile(r'<([0-9a-fA-F]{2,4})>')

# nds_full_kr.py의 인코딩 규칙(§230~235)과 반드시 일치해야 한다.
# 버튼토큰은 NDS 저코드(0xa8~)로 치환되므로 '제어코드' 집계에서 빼야 사과-사과 비교가 된다.
BTN_NDS = set(range(0xff10, 0xff24)) | {0xff27, 0xff28, 0xff2d, 0xff2e, 0xff2f,
                                        0xff30, 0xff31, 0xff0f}
BTN_DROP = {0xff32, 0xff33}          # PSP 전용(™·PSP로고) — 빌더가 드롭


def kr_ctrl_codes(txt):
    """KR 토큰 중 '제어코드로 남는 것'만. 버튼/드롭 토큰 제외."""
    out = []
    for h in TOKV.findall(txt):
        v = int(h, 16)
        if v in BTN_DROP or v in BTN_NDS:
            continue
        if v >= 0xfe00 or v == 0:
            out.append(v)
    return out


def kr_btn_codes(txt):
    return [int(h, 16) for h in TOKV.findall(txt) if int(h, 16) in BTN_NDS]


def jp_ctrl_codes(codes):
    return [c for c in codes if c >= 0xfe00 or c == 0]


def jp_btn_codes(codes):
    # ★범위는 빌더와 반드시 일치해야 한다: repack_expand_final.py 의
    #   oic=[c for c in ostr[si] if 0xa8<=c<=0xc3]  ← 이게 orig_icons 채취 기준.
    #   0xbf로 좁게 잡으면 0xc0~0xc3 아이콘을 못 세서 '잔재' 오탐이 난다(예: 149.777).
    return [c for c in codes if 0xa8 <= c <= 0xc3]   # NDS 버튼 아이콘 글리프 영역


def read_c(off, ns):
    strs = []
    p = off + 8
    for _ in range(ns):
        ln = struct.unpack_from('<H', raw, p)[0]
        p += 2
        strs.append(list(struct.unpack_from('<%dH' % ln, raw, p)))
        p += 2 * ln
    return strs


def nds_trans(ji, info, si):
    """NDS 적용본 해석 — nds_full_kr / detect_mistrans와 동일 우선순위."""
    if ji in slot_ov and str(si) in slot_ov[ji]:
        return slot_ov[ji][str(si)], 'slot_override'
    sm = info.get('strmap')
    jsi = str(sm.get(str(si), si)) if sm else str(si)
    if ji in trn and jsi in trn[ji]:
        return trn[ji][jsi], 'tr_nds'
    return tr.get(ji, {}).get(jsi, ''), 'tr(공통)'


flags = []
stats = Counter()

# --- 1. NDS 전용 슬롯이 override 없이 PSP 번역을 받는가 (★핵심 혼입 경로) ---
for r in shift['rows']:
    if r['kind'] != 'NDS전용':
        continue
    ji, si = r['ji'], r['si']
    info = cmap[ji]
    txt, layer = nds_trans(ji, info, si)
    stats['NDS전용_총'] += 1
    if layer == 'slot_override':
        stats['NDS전용_override됨(정상)'] += 1
        continue
    if not txt.strip():
        stats['NDS전용_빈칸(무해)'] += 1
        continue
    flags.append({'kind': '전용슬롯오염', 'loc': '%s.%d' % (ji, si), 'layer': layer,
                  'text': txt[:60],
                  'note': 'NDS 전용 문자열인데 PSP 번역(%s)이 새어들어옴' % layer})
    stats['전용슬롯오염'] += 1

# --- 2. 플랫폼 전용 어휘 침투 ---
for ji, info in cmap.items():
    for si in range(int(info['nstr'])):
        txt, layer = nds_trans(ji, info, si)
        if not txt.strip():
            continue
        body = TOK.sub('', txt)
        for pat, why in BANNED:
            if re.search(pat, body, re.I):
                flags.append({'kind': 'PSP어휘침투' if MODE == 'nds' else 'NDS어휘침투',
                              'loc': '%s.%d' % (ji, si), 'layer': layer,
                              'text': txt[:60], 'note': '%s: %s' % (why, pat)})
                stats['PSP어휘침투' if MODE == 'nds' else 'NDS어휘침투'] += 1
                break

# --- 3. 아이콘 잔재: KR 버튼아이콘 수 > NDS 원문 아이콘 수 (가이드 §4) ---
# NDS 원문에 아이콘이 1개인데 KR에 3개면 PSP쪽 버튼문구가 그대로 들어온 것.
for ji, info in sorted(cmap.items(), key=lambda kv: int(kv[0])):
    try:
        nds = read_c(int(info['nds_off']), int(info['nstr']))
    except struct.error:
        continue
    sm = info.get('strmap') or {}
    for si in range(min(len(nds), int(info['nstr']))):
        txt, layer = nds_trans(ji, info, si)
        if not txt.strip():
            continue
        nb_kr, nb_jp = len(kr_btn_codes(txt)), len(jp_btn_codes(nds[si]))
        if nb_kr > nb_jp:
            flags.append({'kind': '아이콘잔재', 'loc': '%s.%d' % (ji, si), 'layer': layer,
                          'text': txt[:60],
                          'note': 'KR 버튼아이콘 %d개 > NDS원문 %d개' % (nb_kr, nb_jp)})
            stats['아이콘잔재'] += 1
        # PSP 전용 기호는 빌더가 드롭 → 문장이 깨질 수 있으니 별도 보고
        drop = [h for h in TOKV.findall(txt) if int(h, 16) in BTN_DROP]
        if drop:
            flags.append({'kind': 'PSP기호드롭', 'loc': '%s.%d' % (ji, si), 'layer': layer,
                          'text': txt[:60],
                          'note': 'PSP 전용기호 <%s> → 빌드시 삭제됨' % ','.join(drop)})
            stats['PSP기호드롭'] += 1

# --- 4. 죽은 레이어 항목 (반영 안 되는 편집 = 조용한 실패) ---
for ji, d in slot_ov.items():
    if ji not in cmap:
        flags.append({'kind': '죽은레이어', 'loc': '%s.*' % ji, 'layer': 'slot_override',
                      'text': '', 'note': '컨테이너가 nds_container_map에 없음'})
        stats['죽은레이어'] += 1
        continue
    n = int(cmap[ji]['nstr'])
    for si in d:
        if int(si) >= n:
            flags.append({'kind': '죽은레이어', 'loc': '%s.%s' % (ji, si),
                          'layer': 'slot_override', 'text': d[si][:40],
                          'note': 'NDS 슬롯범위(%d) 밖 → 반영 안 됨' % n})
            stats['죽은레이어'] += 1

os.makedirs('scratchpad', exist_ok=True)
json.dump({'mode': MODE, 'stats': dict(stats), 'flags': flags},
          open('scratchpad/contam_platform.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

print('혼입 검사 (모드=%s, 검사대상=NDS 적용본)' % MODE)
print('집계:', dict(stats))
print('-> scratchpad/contam_platform.json')
print()
# 정밀도 근거: 검출기가 'NDS전용'이라 한 슬롯 중 사람이 이미 override로 처리해둔 비율.
# 높을수록 이 판정이 사람 판단과 독립적으로 일치한다는 뜻.
n_tot = stats['NDS전용_총']
n_ov = stats['NDS전용_override됨(정상)']
if n_tot:
    print('[정밀도 근거] NDS전용 판정 %d슬롯 중 %d개(%.0f%%)는 기존 slot_override와 일치'
          % (n_tot, n_ov, 100 * n_ov / n_tot))
    print('              → 남은 %d개가 이번에 새로 발견된 오염 후보'
          % (n_tot - n_ov - stats['NDS전용_빈칸(무해)']))
    print()
for kind in ['전용슬롯오염', 'PSP어휘침투', 'NDS어휘침투', '아이콘잔재',
             'PSP기호드롭', '죽은레이어']:
    sel = [f for f in flags if f['kind'] == kind]
    if not sel:
        continue
    print('=== %s: %d건 (상위 10) ===' % (kind, len(sel)))
    for f in sel[:10]:
        print('  [%s] %s' % (f['loc'], f['note']))
        print('     %s' % f['text'])
    print()
