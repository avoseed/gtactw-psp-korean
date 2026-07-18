# -*- coding: utf-8 -*-
"""검수용: PSP 제안을 EN 원문·현재 KR·제안·근거와 나란히 표시.

  py psp_handoff/review_proposals.py                 # proposals/ 전체 요약
  py psp_handoff/review_proposals.py 001_102.json    # 한 건 상세

NDS와 달리 JP 렌더가 기본이 아니다 — PSP 판정 기준은 EN 평문이다.
승인 → py psp_handoff/apply_patch.py <파일> --approved
"""
import json, sys, io, os, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
PROP = 'psp_handoff/proposals'
TOK = re.compile(r'<[0-9a-fA-F]{2,4}>')

eu = json.load(open('gxt_EU.json', encoding='utf-8'))
tr = json.load(open('translations.json', encoding='utf-8'))


def en_at(ci, si):
    ss = eu[ci]['strings']
    if not (0 <= si < len(ss)):
        return '(범위밖)'
    o = []
    for c in ss[si]:
        if 0x20 <= c < 0x7f:
            o.append(chr(c))
        elif c == 0x100:
            o.append(' ')
        elif c == 0x0a:
            o.append(' | ')
        elif c in (0xfefe, 0xfeff) or 0xff00 <= c <= 0xff31:
            o.append('<%04x>' % c)
    return ''.join(o)


def main():
    files = sorted(f for f in os.listdir(PROP) if f.endswith('.json'))
    if len(sys.argv) < 2:
        print('=== PSP 제안 목록 ===')
        for f in files:
            P = json.load(open(os.path.join(PROP, f), encoding='utf-8'))
            n = sum(len(v) for v in P.values())
            print('  %-24s %3d슬롯  컨테이너=%s' % (f, n, ','.join(P)))
        return
    f = sys.argv[1]
    P = json.load(open(os.path.join(PROP, f), encoding='utf-8'))
    NT = {}
    if os.path.exists('psp_handoff/psp_no_translate.json'):
        for cat, v in json.load(open('psp_handoff/psp_no_translate.json', encoding='utf-8')).items():
            for loc in v:
                NT[loc] = cat
    for ji, dd in P.items():
        print('\n' + '=' * 72 + '\n컨테이너 %s\n' % ji + '=' * 72)
        for si in sorted(dd, key=int):
            rec = dd[si]
            cur = tr.get(ji, {}).get(si, '')
            new = rec['new']
            print('\n[%s.%s]' % (ji, si))
            print('  PSP EN   : %s' % en_at(int(ji), int(si))[:110])
            print('  현재 KR  : %s' % cur.replace('\n', ' | ')[:110])
            print('  제안     : %s' % new.replace('\n', ' | ')[:110])
            print('  근거     : %s' % rec.get('why', '(없음)'))
            fl = []
            lo, ln = len(TOK.sub('', cur)), len(TOK.sub('', new))
            if ln > lo * 1.5 + 8:
                fl.append('길이 급증 %d→%d' % (lo, ln))
            if ln < lo * 0.6:
                fl.append('★정보 손실 의심 %d→%d' % (lo, ln))
            if '%s.%s' % (ji, si) in NT:
                fl.append('★의도적 미번역(%s)' % NT['%s.%s' % (ji, si)])
            if not rec.get('en') or not rec.get('why'):
                fl.append('근거 미기재')
            if fl:
                print('  ⚠ %s' % ' / '.join(fl))
    print('\n승인: py psp_handoff/apply_patch.py %s --approved' % os.path.join(PROP, f))


if __name__ == '__main__':
    main()
