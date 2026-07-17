# -*- coding: utf-8 -*-
"""복원 도구. 잘못 수정해도 언제든 되돌린다.

  py gpt_handoff/revert.py             # 스냅샷 목록 + 각 시점의 변경 내역
  py gpt_handoff/revert.py 3           # 3번 스냅샷 직전 상태로 복원
  py gpt_handoff/revert.py baseline    # 코덱스 작업 시작 전으로 완전 복원
  py gpt_handoff/revert.py check       # 고정 파일이 오염됐는지 검사

복원 후에는 반드시 재빌드: py gpt_handoff/build_and_verify.py
"""
import json, sys, io, os, shutil, hashlib
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
SNAP = 'gpt_handoff/snapshots'
BASE = 'gpt_handoff/baseline'
FROZEN = ['translations.json', 'translations_nds.json', 'nds_container_map.json',
          'nds_keep_original.json']


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def check():
    print('=== 고정 파일 무결성 (이 파일들은 수정 금지) ===')
    bad = 0
    for f in FROZEN:
        ok = md5(f) == md5(os.path.join(BASE, f))
        print('  %-28s %s' % (f, 'OK' if ok else '★변경됨 → 복원 필요'))
        bad += not ok
    if bad:
        print('\n복원: py gpt_handoff/revert.py baseline')
    return bad


def main():
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    if arg == 'check':
        sys.exit(1 if check() else 0)

    if arg is None:
        print('=== 스냅샷 목록 ===')
        if not os.path.isdir(SNAP):
            print('  (없음 — 아직 반영한 패치가 없습니다)')
        else:
            for f in sorted(os.listdir(SNAP)):
                if not f.endswith('_before.json'):
                    continue
                i = f.split('_')[0]
                cf = os.path.join(SNAP, '%s_changes.json' % i)
                nch = len(json.load(open(cf, encoding='utf-8'))) if os.path.exists(cf) else 0
                print('  %s: %d슬롯 변경  (py gpt_handoff/revert.py %d → 이 반영 직전으로)'
                      % (i, nch, int(i)))
                if os.path.exists(cf):
                    for c in json.load(open(cf, encoding='utf-8'))[:3]:
                        print('       %s: %r → %r' % (c['loc'], (c['old'] or '')[:26], c['new'][:26]))
        print()
        check()
        print('\n  py gpt_handoff/revert.py baseline  → 코덱스 작업 시작 전으로 완전 복원')
        return

    if arg == 'baseline':
        for f in FROZEN + ['nds_slot_override.json']:
            shutil.copy(os.path.join(BASE, f), f)
        print('baseline 복원 완료 (코덱스 작업 시작 전 상태)')
        print('★재빌드 필요: py gpt_handoff/build_and_verify.py')
        return

    snap = os.path.join(SNAP, '%03d_before.json' % int(arg))
    if not os.path.exists(snap):
        sys.exit('스냅샷 %s 없음' % snap)
    shutil.copy(snap, 'nds_slot_override.json')
    print('%s번 반영 직전 상태로 복원 완료' % arg)
    print('★재빌드 필요: py gpt_handoff/build_and_verify.py')


if __name__ == '__main__':
    main()
