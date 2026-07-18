# -*- coding: utf-8 -*-
"""PSP 반영 복원.

  py psp_handoff/revert.py            # 스냅샷 목록
  py psp_handoff/revert.py 3          # psp003 반영 직전으로
  py psp_handoff/revert.py baseline   # PSP 검수 시작 전(baseline)으로
"""
import json, sys, io, os, shutil
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
SNAP = 'psp_handoff/snapshots'


def main():
    if len(sys.argv) < 2:
        print('=== PSP 스냅샷 목록 ===')
        for f in sorted(os.listdir(SNAP)):
            if f.startswith('psp') and f.endswith('_changes.json'):
                ch = json.load(open(os.path.join(SNAP, f), encoding='utf-8'))
                n = sum(len(v) for v in ch.values())
                print('  %s  %d슬롯  컨테이너=%s' % (f[:6], n, ','.join(ch.keys())))
        return
    a = sys.argv[1]
    src = (os.path.join('psp_handoff', 'baseline', 'translations.json') if a == 'baseline'
           else os.path.join(SNAP, 'psp%03d_before.json' % int(a)))
    if not os.path.exists(src):
        sys.exit('없음: ' + src)
    shutil.copy(src, 'translations.json')
    print('복원 완료: %s → translations.json' % src)
    print('※ NDS에 이미 릴리스된 변경이 섞여 있으면 gpt_handoff/snapshots 이력과 대조할 것')


if __name__ == '__main__':
    main()
