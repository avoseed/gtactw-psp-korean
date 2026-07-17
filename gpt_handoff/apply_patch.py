# -*- coding: utf-8 -*-
"""검증 통과한 패치만 nds_slot_override.json에 반영. 매 반영마다 되돌릴 수 있는 스냅샷 생성.

사용: py gpt_handoff/apply_patch.py gpt_handoff/patch.json
되돌리기: py gpt_handoff/revert.py            (목록 보기)
          py gpt_handoff/revert.py <번호>     (그 시점으로 복원)
          py gpt_handoff/revert.py baseline   (코덱스 작업 시작 전으로 완전 복원)

★translations.json / strmap(nds_container_map.json)은 절대 수정하지 않는다.
  override는 NDS 물리 슬롯에 직접 꽂히므로 strmap을 우회한다 = 밀림이 원천적으로 불가능.
"""
import json, sys, io, os, shutil, subprocess
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
SNAP = 'gpt_handoff/snapshots'


def main():
    if len(sys.argv) < 2:
        sys.exit('사용: py gpt_handoff/apply_patch.py <patch.json> --approved')
    pf = sys.argv[1]

    # ★코덱스는 이걸 직접 실행하지 않는다. 제안만 하고, 검수자가 승인 후 --approved로 반영한다.
    if '--approved' not in sys.argv:
        sys.exit('거부: --approved 없음.\n'
                 '  코덱스는 gpt_handoff/proposals/ 에 제안만 남기고 여기서 멈춘다.\n'
                 '  검수자(클로드/사람)가 review_proposals.py로 확인한 뒤 --approved 로 반영한다.')

    # 1. 검증 먼저 — 실패하면 아무것도 안 함
    r = subprocess.run([sys.executable, 'gpt_handoff/verify_patch.py', pf])
    if r.returncode != 0:
        sys.exit('\n검증 실패 → 반영하지 않았습니다. 패치를 고쳐서 다시 시도하세요.')

    P = json.load(open(pf, encoding='utf-8'))
    ov = json.load(open('nds_slot_override.json', encoding='utf-8'))

    # 2. 스냅샷(되돌리기용)
    os.makedirs(SNAP, exist_ok=True)
    idx = len([f for f in os.listdir(SNAP) if f.endswith('.json')]) + 1
    snap = os.path.join(SNAP, '%03d_before.json' % idx)
    shutil.copy('nds_slot_override.json', snap)

    # 3. 반영
    n_new = n_upd = 0
    log = []
    for ji, d in P.items():
        ov.setdefault(ji, {})
        for si, rec in d.items():
            old = ov[ji].get(si)
            if old is None:
                n_new += 1
            elif old != rec['new']:
                n_upd += 1
            else:
                continue
            log.append({'loc': '%s.%s' % (ji, si), 'old': old, 'new': rec['new'],
                        'jp': rec.get('jp', ''), 'why': rec.get('why', '')})
            ov[ji][si] = rec['new']
    json.dump(ov, open('nds_slot_override.json', 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    json.dump(log, open(os.path.join(SNAP, '%03d_changes.json' % idx), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)

    print('\n반영: 신규 %d, 갱신 %d (총 override %d슬롯)'
          % (n_new, n_upd, sum(len(v) for v in ov.values())))
    print('스냅샷: %s  → 되돌리려면  py gpt_handoff/revert.py %d' % (snap, idx))
    print('\n다음: 빌드 → py gpt_handoff/build_and_verify.py')


if __name__ == '__main__':
    main()
