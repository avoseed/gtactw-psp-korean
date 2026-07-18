# -*- coding: utf-8 -*-
"""NDS 검수 라운드(49제안/125슬롯) 확정 교정을 PSP 정본 translations.json에 이식.

판정 근거: psp_port_report.txt + PSP EN(gxt_EU) 개별 대조 (2026-07-19 검수).
- SKIP: PSP측이 이미 올바르거나(NDS 전용 오류), PSP EN과 이미 정합(예: 168.48 화염방사기,
  55.8 'Lots of luck', 64 크레딧 정렬, 84.17/82.38 변수 보존 원문형).
- CUSTOM: PSP 문맥에 맞게 부분 이식(버튼 문구 유지, 변수 <feff> 보존, 서명만 교체 등).
- 그 외: 제안 텍스트 그대로 이식(플랫폼 공통 품질/오역 교정).
"""
import json, os, re, io, sys, shutil
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

SKIP = {
    ('149','605'),  # tr 이미 '친구의 제안'
    ('149','526'),  # PSP측 NOT USED (Wi-Fi 커넥션 ID는 NDS 전용)
    ('162','222'),  # PSP측 NOT USED (ENTER/친구 코드 NDS 전용)
    ('162','260'),  # PSP는 이미 버튼 문구로 올바름
    ('90','115'),('90','116'),('90','117'),('90','118'),  # tr 이미 '소셜 클럽'
    ('84','17'),    # PSP EN에 <feff> 있음 — tr 원문형이 정합
    ('64','164'),('64','166'),  # PSP 크레딧은 정렬 올바름 (NDS 물리슬롯 문제였음)
    ('168','48'),   # PSP EN='grenades and the flamethrower' — tr이 PSP 정답
    ('205','32'),('113','11'),('113','28'),  # tr 이미 완전(존댓말 UI)
    ('133','10'),('133','21'),('133','24'),  # tr 이미 올바름/동일
    ('94','0'),('94','5'),('94','20'),('94','22'),  # tr에 해당 오타 없음(NDS trn 전용)
    ('134','9'),('134','20'),  # tr 동일
    ('124','15'),   # tr 이미 자연스러움
    ('138','4'),('138','8'),  # tr 정합(firebomb=화염병)·자연스러움
    ('145','8'),    # tr 존댓말로 이미 올바름
    ('136','19'),   # tr 이미 '문신 가게'
    ('42','13'),('42','14'),('42','16'),  # tr 존댓말 정합("경비가 있습니다")
    ('47','8'),     # tr 이미 두 사과 모두 포함
    ('55','8'),     # PSP EN 'Lots of luck' — '행운을 빈다'가 정합(NDS JP만 다름)
    ('187','10'),   # PSP c187=메뉴 라벨(LAPTOP=노트북 올바름), NDS 전용 슬롯 문제
    ('77','2'),     # tr '저 조무래기 새끼를 죽여!' 이미 명확
    ('84','48'),('82','38'),('96','10'),('96','13'),  # CUSTOM으로 처리
    ('202','0'),('136','12'),('145','7'),             # CUSTOM으로 처리
}

CUSTOM = {
    # PSP는 버튼 연타(EN: Repeatedly tap ▣) — 인명만 교정
    ('202','0'): '유리의 심장이 다시 뛸 때까지 <ff14>를 반복해서 누르세요.',
    # 존댓말 UI 유지, 단수 대상만 교정 (EN: Help them = 성중립 단수)
    ('136','12'): '다른 누군가가 곤경에 처했습니다. 늦기 전에 <ff09>그 사람<ff00>을 도우세요.',
    # 선두 <ff00> 보존 (제안은 NDS override 맥락이라 누락)
    ('145','7'): '<ff00>그의 독특한 우산을 눈여겨보며 놓치지 마세요.',
    # PSP EN에 <feff> 있음 — 변수 보존하며 어순만 교정
    ('84','48'): '<fef1>FIB에 있는 내 연줄은 <feff>를 이보다 좋은 값에 구해주는데, 네가 마음에 드니 가진 거 살게.',
    ('82','38'): '<fef1>어떤 놈은 <feff>를 싸게 가져와서 잘해줬는데. 넌 빈손으로 와서 같은 대접 바라?',
    # 서명만 교체(본문은 PSP 자체 번역이 정상) — 아래 SIGN 처리
}
SIGN = {('96','10'), ('96','13')}  # '우 리 두목' → '케니 두목' 치환만

TOK = re.compile(r'<(fef[ef])>')

def main():
    cm = json.load(open('nds_container_map.json'))
    tr = json.load(open('translations.json', encoding='utf-8'))
    shutil.copy('translations.json', 'gpt_handoff/snapshots/psp_port_translations_before.json')

    n_apply = n_skip = n_custom = 0
    warns, log = [], {}
    for f in sorted(os.listdir('gpt_handoff/proposals')):
        if not f.endswith('.json'):
            continue
        P = json.load(open('gpt_handoff/proposals/' + f, encoding='utf-8'))
        for ji, dd in P.items():
            sm = cm[ji].get('strmap') or {}
            for si, rec in dd.items():
                key = (ji, si)
                jsi = str(sm.get(si, si))
                old = tr.get(ji, {}).get(jsi)
                if key in SIGN:
                    new = old.replace('우 리 두목', '케니 두목')
                    n_custom += 1
                elif key in CUSTOM:
                    new = CUSTOM[key]
                    n_custom += 1
                elif key in SKIP:
                    n_skip += 1
                    continue
                else:
                    new = rec['new']
                    n_apply += 1
                if old is None:
                    warns.append('%s.%s(json %s): tr에 슬롯 없음!' % (ji, si, jsi))
                    continue
                if sorted(TOK.findall(old)) != sorted(TOK.findall(new)):
                    warns.append('%s.%s(json %s): 동적변수 수 불일치 %s→%s' %
                                 (ji, si, jsi, TOK.findall(old), TOK.findall(new)))
                if old == new:
                    warns.append('%s.%s(json %s): 변경 없음(동일 텍스트)' % (ji, si, jsi))
                tr[ji][jsi] = new
                log.setdefault(ji, {})[jsi] = {'old': old, 'new': new, 'from': f + ':' + si}

    json.dump(log, open('gpt_handoff/snapshots/psp_port_changes.json', 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    json.dump(tr, open('translations.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('직접 이식 %d / 커스텀 %d / 스킵 %d' % (n_apply, n_custom, n_skip))
    for w in warns:
        print('⚠', w)

if __name__ == '__main__':
    main()
