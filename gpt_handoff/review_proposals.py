# -*- coding: utf-8 -*-
"""검수용: 코덱스 제안을 항목별로 펼쳐 판단 근거를 한자리에 모은다.

  py gpt_handoff/review_proposals.py                 # proposals/ 전체 요약
  py gpt_handoff/review_proposals.py 001_162.json    # 한 건 상세(+JP렌더)

각 항목마다 보여주는 것:
  · JP 원문 렌더 PNG (눈으로 확인 — 코덱스 판독이 맞았는지)
  · PSP 영문 원본   (KR의 근거. 영문과 맞으면 JP와 달라도 정상)
  · 현재 한국어 / 코덱스 제안 / 코덱스가 적은 근거
  · 자동 플래그: 길이 급증, 의도적 미번역 목록 저촉, 정보 손실 의심

승인 → py gpt_handoff/apply_patch.py <파일> --approved
"""
import json, sys, io, os, re, subprocess
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
PROP = 'gpt_handoff/proposals'
TOK = re.compile(r'<[0-9a-fA-F]{2,4}>')

cm = json.load(open('nds_container_map.json'))
eu = json.load(open('gxt_EU.json', encoding='utf-8'))
tr = json.load(open('translations.json', encoding='utf-8'))
trn = json.load(open('translations_nds.json', encoding='utf-8'))
ov = json.load(open('nds_slot_override.json', encoding='utf-8'))


def en_at(ji, si):
    i = int(ji)
    if i >= len(eu):
        return ''
    sm = cm[ji].get('strmap') or {}
    m = int(sm.get(str(si), si))
    s = eu[i]['strings']
    if not (0 <= m < len(s)):
        return ''
    o = []
    for c in s[m]:
        if 0x20 <= c < 0x7f:
            o.append(chr(c))
        elif c == 0x100:
            o.append(' ')
        elif c == 0x0a:
            o.append(' | ')
        elif 0xff00 <= c <= 0xff31:
            o.append('▣')
    return ' '.join(''.join(o).split())


def cur(ji, si):
    if ji in ov and str(si) in ov[ji]:
        return ov[ji][str(si)], 'override'
    sm = cm[ji].get('strmap') or {}
    m = str(sm.get(str(si), si))
    if ji in trn and m in trn[ji]:
        return trn[ji][m], 'tr_nds'
    return tr.get(ji, {}).get(m, ''), 'tr'


def body(t):
    return TOK.sub('', t)


def main():
    if not os.path.isdir(PROP):
        os.makedirs(PROP, exist_ok=True)
        print('%s 가 비었습니다. 코덱스가 제안을 넣으면 여기서 검수합니다.' % PROP)
        return
    files = sorted(f for f in os.listdir(PROP) if f.endswith('.json'))
    if len(sys.argv) < 2:
        print('=== 코덱스 제안 목록 ===')
        if not files:
            print('  (없음)')
        for f in files:
            P = json.load(open(os.path.join(PROP, f), encoding='utf-8'))
            n = sum(len(v) for v in P.values() if isinstance(v, dict))
            print('  %-28s %3d슬롯  컨테이너=%s' % (f, n, ','.join(P.keys())))
        print('\n상세: py gpt_handoff/review_proposals.py <파일명>')
        return

    f = sys.argv[1]
    P = json.load(open(os.path.join(PROP, f), encoding='utf-8'))
    NT = {}
    if os.path.exists('gpt_handoff/no_translate.json'):
        d = json.load(open('gpt_handoff/no_translate.json', encoding='utf-8'))
        for cat, v in d.get('유형별', {}).items():
            for s in v['slots']:
                NT[s['loc']] = cat

    for ji, dd in P.items():
        sis = sorted(int(x) for x in dd)
        out = 'gpt_handoff/renders/review_%s.png' % ji
        subprocess.run([sys.executable, 'gpt_handoff/read_slots.py', ji] +
                       [str(s) for s in sis], capture_output=True)
        print('\n' + '=' * 72)
        print('컨테이너 %s — JP 원문 렌더: gpt_handoff/renders/%s_0.png  ★눈으로 확인' % (ji, ji))
        print('=' * 72)
        for si in sis:
            rec = dd[str(si)]
            c, layer = cur(ji, si)
            new = rec['new']
            print('\n[%s.%d]  (현재 레이어: %s)' % (ji, si, layer))
            print('  JP(코덱스 판독): %s' % rec.get('jp', '(없음 — 근거 미기재)'))
            print('  PSP 영문       : %s' % (en_at(ji, si) or '(없음)'))
            print('  현재 한국어     : %s' % c.replace('\n', ' | ')[:100])
            print('  코덱스 제안     : %s' % new.replace('\n', ' | ')[:100])
            print('  근거           : %s' % rec.get('why', '(없음)'))
            fl = []
            lo, ln = len(body(c)), len(body(new))
            if ln > lo * 1.5 + 8:
                fl.append('길이 급증 %d→%d' % (lo, ln))
            if ln < lo * 0.6:
                fl.append('★정보 손실 의심 %d→%d — 영문 원본과 대조할 것' % (lo, ln))
            if '%s.%d' % (ji, si) in NT:
                fl.append('★의도적 미번역 목록(%s)' % NT['%s.%d' % (ji, si)])
            if not rec.get('jp') or not rec.get('why'):
                fl.append('근거 미기재')
            if fl:
                print('  ⚠ %s' % ' / '.join(fl))
    print('\n' + '-' * 72)
    print('승인하면: py gpt_handoff/apply_patch.py %s --approved' % os.path.join(PROP, f))


if __name__ == '__main__':
    main()
