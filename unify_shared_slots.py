# -*- coding: utf-8 -*-
"""공유 슬롯 NDS/PSP 한국어 단일화 (2026-07-19).

원칙: 같은 EN 원문의 플랫폼 공통 슬롯은 한국어도 하나여야 한다.
분기는 '플랫폼 필연'(NDS 어휘·동적변수·내용 차이·NDS 축약 스타일)만 허용.

판정 기준:
- UI 지시문/목표문 = 존댓말 (§1-3b) → 42, 113.11, 124.15, 136.12, 145.7/8, 205.32는 tr(존대) 채택
- KR은 PSP EN을 따른다 (§1-1) → 55.8 'Lots of luck'='행운을 빈다'로 NDS 원복(어제 승인 실수 교정)
- GTA 톤 순화 금지 → 77.2 '조무래기 새끼'(tr) 채택
- 품질 우위 병합 → 47.8(ov 구조+'큰 두목' 용어), 42.14('보관용'+존대), 96.10/13·138.8(ov 채택)
"""
import json, io, sys, shutil
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 단일화 확정 텍스트: (컨, nds_si, json_si): text  — ov와 tr 모두 이 값으로
UNIFIED = {
    ('42', '13', '13'): '<ff00>조심하세요, 창고에는 경비가 있습니다.',
    ('42', '14', '14'): '<ff00>저 보관용 밴이 딱 좋은 표적으로 보입니다.',
    ('42', '16', '16'): '조심하세요, 시설에는 경비가 있습니다!<0000>',
    ('47', '8', '8'): '<ff09>케니<ff00>\n미안하다, 황. 더 좋은 일을 못 줘서! 내가 큰 두목이 아니라서 미안하다!',
    ('55', '8', '8'): '<ff09>다반조<ff00>\n메시나 대로 구역에 주차돼 있을 거다 ...행운을 빈다.',
    ('77', '2', '2'): '<ff09>경비<ff00>\n황이다! 저우를 노리고 왔어! 저 조무래기 새끼를 죽여!',
    ('113', '11', '11'): '아버지의 원수를 갚으세요.',
    ('124', '15', '15'): '서두르세요. <ff09>신의 부하들<ff00>에게 시간이 얼마 없습니다.',
    ('133', '10', '10'): '케니가 불법 거래에 참여해 달라고 합니다.',
    ('136', '12', '12'): '다른 누군가가 곤경에 처했습니다. 늦기 전에 <ff09>그 사람<ff00>을 도우세요.',
    ('138', '4', '4'): '<ff00>스패니시 로드가 가게에 화염병을 던지지 못하게 막으세요.',
    ('138', '8', '8'): '<ff00>가게를 떠나지 마세요. 화염병 공격을 당할 겁니다.',
    ('145', '7', '7'): '<ff00>그의 독특한 우산을 눈여겨보며 놓치지 마세요.',
    ('145', '8', '8'): '저 <ff09>한국인<ff00>을 계속 시야에 두세요. 안 그러면 놓칩니다.',
    ('205', '32', '32'): '또 기뢰입니다. 터지기 전에 벗어나세요.',
}
# 96.10/13: ov(개선판) 텍스트를 tr로 복사 (서명 '케니 두목' 포함)
COPY_OV_TO_TR = [('96', '10', '10'), ('96', '13', '13')]


def main():
    ov = json.load(open('nds_slot_override.json', encoding='utf-8'))
    tr = json.load(open('translations.json', encoding='utf-8'))
    shutil.copy('nds_slot_override.json', 'gpt_handoff/snapshots/unify_ov_before.json')
    shutil.copy('translations.json', 'psp_handoff/snapshots/unify_tr_before.json')

    n_ov = n_tr = 0
    for (ji, nsi, jsi), txt in UNIFIED.items():
        if ov.setdefault(ji, {}).get(nsi) != txt:
            ov[ji][nsi] = txt
            n_ov += 1
        if tr.setdefault(ji, {}).get(jsi) != txt:
            tr[ji][jsi] = txt
            n_tr += 1
    for ji, nsi, jsi in COPY_OV_TO_TR:
        txt = ov[ji][nsi]
        if tr[ji].get(jsi) != txt:
            tr[ji][jsi] = txt
            n_tr += 1

    json.dump(ov, open('nds_slot_override.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(tr, open('translations.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('단일화 완료: override %d건, translations %d건 갱신' % (n_ov, n_tr))


if __name__ == '__main__':
    main()
