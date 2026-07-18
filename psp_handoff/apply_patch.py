# -*- coding: utf-8 -*-
"""검증 통과한 PSP 제안만 translations.json에 반영. 스냅샷 자동.

사용(검수자 전용): py psp_handoff/apply_patch.py psp_handoff/proposals/001_162.json --approved

★translations.json은 NDS와 공유 정본이다.
  - NDS override가 있는 슬롯: NDS 표시 불변(override 우선) → 자유.
  - NDS override가 없는 슬롯: 이 수정이 NDS 화면에도 반영된다 → verify가 PSP 전용
    어휘를 차단하고, 반영 후 NDS 재빌드 시 자동 포함된다(플랫폼 중립 교정만 허용).
복원: py psp_handoff/revert.py  (목록/번호/baseline)
"""
import json, sys, io, os, shutil, subprocess
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
SNAP = 'psp_handoff/snapshots'


def main():
    if len(sys.argv) < 2:
        sys.exit('사용: py psp_handoff/apply_patch.py <patch.json> --approved')
    pf = sys.argv[1]
    if '--approved' not in sys.argv:
        sys.exit('거부: --approved 없음.\n'
                 '  코덱스는 psp_handoff/proposals/ 에 제안만 남기고 멈춘다.\n'
                 '  검수자가 review_proposals.py 확인 후 --approved 로 반영한다.')
    r = subprocess.run([sys.executable, 'psp_handoff/verify_patch.py', pf])
    if r.returncode != 0:
        sys.exit('\n검증 실패 → 반영하지 않았습니다.')

    P = json.load(open(pf, encoding='utf-8'))
    tr = json.load(open('translations.json', encoding='utf-8'))
    cm = json.load(open('nds_container_map.json'))
    ov = json.load(open('nds_slot_override.json', encoding='utf-8'))

    os.makedirs(SNAP, exist_ok=True)
    idx = len([f for f in os.listdir(SNAP) if f.startswith('psp') and f.endswith('.json')]) // 2 + 1
    shutil.copy('translations.json', os.path.join(SNAP, 'psp%03d_before.json' % idx))

    n = 0
    log = {}
    nds_exposed = []
    for ji, dd in P.items():
        tr.setdefault(ji, {})
        sm = cm.get(ji, {}).get('strmap') or {}
        rev = {}
        for nsi, jsi in sm.items():
            rev.setdefault(str(jsi), []).append(nsi)
        for si, rec in dd.items():
            old = tr[ji].get(si, '')
            tr[ji][si] = rec['new']
            log.setdefault(ji, {})[si] = {'old': old, 'new': rec['new'],
                                          'en': rec.get('en', ''), 'why': rec.get('why', '')}
            n += 1
            for nsi in rev.get(si, [si]):
                if not (ji in ov and nsi in ov[ji]):
                    nds_exposed.append('%s.%s(NDS슬롯%s)' % (ji, si, nsi))

    json.dump(log, open(os.path.join(SNAP, 'psp%03d_changes.json' % idx), 'w',
                        encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(tr, open('translations.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('반영 %d슬롯. 스냅샷: %s' % (n, os.path.join(SNAP, 'psp%03d_before.json' % idx)))
    if nds_exposed:
        print('ℹ NDS 화면에도 반영되는 슬롯 %d개(override 없음) — 다음 NDS 빌드에 포함:'
              % len(nds_exposed))
        print('  ' + ' '.join(nds_exposed[:20]) + (' …' if len(nds_exposed) > 20 else ''))
    print('되돌리기: py psp_handoff/revert.py %d' % idx)


if __name__ == '__main__':
    main()
