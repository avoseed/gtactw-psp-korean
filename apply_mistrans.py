# -*- coding: utf-8 -*-
"""translations.json에 남은 오역만 반영(부분 치환=제어코드/문맥 보존).
대부분 오역은 이미 수정본 반영으로 정확 → 실제 남은 것만."""
import json, sys, io, shutil
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
tr = json.load(open('translations.json', encoding='utf-8'))
shutil.copy('translations.json', 'translations.json.pre_mistrans')

# 부분 치환: (ji, json_si, old, new)
REPLACE = [
 ('78', '62', '네 쩨쩨한 놈한테', '쩨쩨한 너한테'),
 ('191', '63', '스플릿 사이즈', '스플릿 사이드스'),
 ('149', '353', '토니 메달', '토너먼트 메달'),
 ('149', '446', '검은 없지만', '칼은 없지만'),
 ('149', '934', '$<fefe>에 화염병', '$<fefe>를 내고 화염병'),
 ('166', '62', '더한 콧물 자식일지도 모를 꼬맹이', '더 건방진 꼬맹이일지도'),
 ('162', '201', 'GPS 켬/끔', 'GPS 켜기/끄기'),
 ('162', '156', 'GPS 켬/끔', 'GPS 켜기/끄기'),
 ('165', '56', '결정', '수락'),
]
# 전체 교체: (ji, json_si, new)
SET = [
 ('188', '231', '사기 치는 뱀'),
 ('162', '100', '후진 시 카메라 자동 전환'),
 # 149 레이스명 영문화(밀림 해결)
 ('149', '655', "Industrial 'Hammer' GT"),
 ('149', '656', 'Burning Bridges'),
 ('149', '657', 'Dukes of Earn'),
 ('149', '659', 'Downtown Throwdown'),
 ('149', '660', 'Dukes and Hazards'),
]

n_rep = n_set = 0; miss = []
for ji, jsi, old, new in REPLACE:
    v = tr.get(ji, {}).get(jsi)
    if v is None: miss.append('%s.%s(없음)' % (ji, jsi)); continue
    if old in v:
        tr[ji][jsi] = v.replace(old, new); n_rep += 1
    else:
        miss.append('%s.%s(패턴없음:%s)' % (ji, jsi, old[:12]))
for ji, jsi, new in SET:
    if ji in tr and jsi in tr[ji]:
        tr[ji][jsi] = new; n_set += 1
    else:
        miss.append('%s.%s(set없음)' % (ji, jsi))

json.dump(tr, open('translations.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('부분치환 %d, 전체교체 %d, 미적용 %d: %s' % (n_rep, n_set, len(miss), miss))
# 검증
for ji, jsi in [('78','62'),('191','63'),('188','231'),('162','100'),('149','657'),('149','659')]:
    print('  %s.%s = %s' % (ji, jsi, tr[ji].get(jsi, '')[:45]))
