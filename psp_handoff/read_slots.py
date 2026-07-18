# -*- coding: utf-8 -*-
"""PSP 검수 주력 도구: PSP EN 원문 + 현재 한국어를 나란히 표시.

  py psp_handoff/read_slots.py 162 --all --start 0 --count 25
  py psp_handoff/read_slots.py 162 130 131          # 특정 슬롯
  py psp_handoff/read_slots.py 149 65 --ctx 3       # 앞뒤 3슬롯 함께(맥락)

NDS와 달리 렌더가 필요 없다 — PSP EN은 평문 ASCII다. KR은 EN을 따른다(§README).
JP(PSP 일본어판)는 독자 현지화라 참고만. --jp 로 코드 배열을 표시한다(직독 필요시
jp_render.py + CODEMAP 역변환 — README §5).
"""
import json, sys, io, os, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

eu = json.load(open('gxt_EU.json', encoding='utf-8'))
tr = json.load(open('translations.json', encoding='utf-8'))
jp = json.load(open('gxt_JP.json', encoding='utf-8'))
NT = {}
if os.path.exists('psp_handoff/psp_no_translate.json'):
    for cat, v in json.load(open('psp_handoff/psp_no_translate.json', encoding='utf-8')).items():
        for loc in v:
            NT[loc] = cat

DYN = (0xfefe, 0xfeff)


def en_dec(sym):
    o = []
    for c in sym:
        if 0x20 <= c < 0x7f:
            o.append(chr(c))
        elif c == 0x100:
            o.append(' ')
        elif c == 0x0a:
            o.append('\n')
        elif c in DYN or 0xff00 <= c <= 0xff31:
            o.append('<%04x>' % c)
        elif c == 0:
            break
    return ''.join(o)


def dyn_count(s):
    if isinstance(s, str):
        return len(re.findall(r'<fef[ef]>', s))
    return sum(1 for c in s if c in DYN)


def show(ci, si, mark='→'):
    ss = eu[ci]['strings']
    e = en_dec(ss[si]) if 0 <= si < len(ss) else '(범위밖)'
    k = tr.get(str(ci), {}).get(str(si), '')
    j = jp[ci]['strings'][si] if ci < len(jp) and si < len(jp[ci]['strings']) else []
    fl = []
    loc = '%d.%d' % (ci, si)
    if loc in NT:
        fl.append('★미번역대상(%s)' % NT[loc])
    if not e.strip():
        fl.append('EN빈칸')
    if not k.strip():
        fl.append('KR빈칸')
    de, dk = dyn_count(ss[si] if si < len(ss) else []), dyn_count(k)
    if de != dk:
        fl.append('★동적변수 EN%d≠KR%d' % (de, dk))
    print('%s [%s]%s' % (mark, loc, ('  ⚠' + ' '.join(fl)) if fl else ''))
    print('  EN: %s' % e.replace('\n', ' | '))
    print('  KR: %s' % k.replace('\n', ' | '))
    if '--jp' in sys.argv:
        print('  JP(코드 %d개): %s' % (len(j), ' '.join('%04x' % c for c in j[:40])))


def main():
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    ci = int(a[0])
    opts = sys.argv[1:]
    if '--all' in opts:
        st = int(opts[opts.index('--start') + 1]) if '--start' in opts else 0
        cnt = int(opts[opts.index('--count') + 1]) if '--count' in opts else 25
        n = len(eu[ci]['strings'])
        for si in range(st, min(st + cnt, n)):
            show(ci, si)
        print('\n(%d/%d 표시. 컨테이너 %d 총 %d슬롯)' % (min(st + cnt, n) - st, n, ci, n))
        return
    ctx = int(opts[opts.index('--ctx') + 1]) if '--ctx' in opts else 0
    for s in a[1:]:
        si = int(s)
        for x in range(max(0, si - ctx), min(len(eu[ci]['strings']), si + ctx + 1)):
            show(ci, x, '→' if x == si else ' ')


if __name__ == '__main__':
    main()
