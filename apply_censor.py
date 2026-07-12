# -*- coding: utf-8 -*-
"""검열/순화 26건을 translations.json에 원문수위로 반영(부분 치환).
사용자 지시: 작품이므로 부당한 검열 제거, 원문 수위 유지."""
import json, sys, io, shutil
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
tr = json.load(open('translations.json', encoding='utf-8'))
cmap = json.load(open('nds_container_map.json', encoding='utf-8'))
shutil.copy('translations.json', 'translations.json.pre_censor')
def js(ji, nsi):
    sm = {int(k): v for k, v in cmap[ji].get('strmap', {}).items()} if ji in cmap else {}
    return str(sm.get(nsi, nsi))

# (ji, nds_si, old부분, new원문수위)
R = [
 ('78', 25, '덤으로 한 대 맞기까지 했고', '덤으로 빨아주기까지 했지'),
 ('52', 6, '이 조그만 새끼야', '이 좆만 한 씹새끼야'),
 ('9', 4, '이 멍청한 새끼.', '이 멍청한 씹새끼.'),
 ('94', 10, '당신 여자가 모든 인치를 실감할', '네 년이 한 인치 한 인치 다 실감할'),
 ('172', 4, '도와주는 건 관심 없어', '꼴리게 해주는 짓엔 관심 없어'),
 ('37', 14, '여러 놈들한테 농락당하고 있다', '여러 놈들한테 뒤로 따먹히고 있다'),
 ('86', 36, '너랑 첫 경험 했을 때', '너랑 처음 박았을 때'),
 ('80', 48, '하고 해본 적 있어?', '하고 떡쳐본 적 있어?'),
 ('50', 10, '반항적인 애송이들', '반항적인 좆만 한 새끼들'),
 ('50', 11, '잘난 척하는 늙다리', '잘난 척하는 늙은 똥싸개'),
 ('31', 12, '우연이란 참 얄궂어', '우연이란 참 좆같지'),
 ('37', 35, '여자랑 애송이 하나?', '쌍년 하나랑 애송이 하나?'),
 ('80', 35, '내 여자들이', '내 년들이'),
 ('31', 15, '어떤 놈들을 중세식으로', '어떤 개자식들을 중세식으로'),
 ('86', 42, '내 거시기도 빨아줘야', '내 자지도 빨아줘야'),
 ('86', 42, '네 거시기도 빨아줘야', '네 자지도 빨아줘야'),
 ('86', 37, '없어, 호모야?', '없어, 호모새끼야?'),
 ('86', 63, '이 시간낭비 호모야', '이 시간낭비 호모새끼야'),
 ('78', 19, '이 가격에 삥땅친다고? 참 나!', '이 가격에 삥땅친다고? 참 나, 임마!'),
 ('7', 23, '뭐야, 인마?', '씨발 뭐야, 인마?'),
 ('7', 25, '엿 먹어!', '좆까!'),
 ('8', 6, '대체 뭐가 문제야?', '대체 뭐가 문제야, 씨발?'),
 ('13', 33, '엿 먹어. 난 네 심부름꾼이 아니야.', '좆까. 난 네 심부름꾼이 아니야.'),
 ('13', 35, '젠장!', '씨발!'),
 ('14', 6, '엿이나 먹어라', '좆까라'),
 ('15', 3, '웃기지 마, 친구!', '좆까, 친구!'),
 ('28', 17, '오 젠장!', '오 씨발!'),
]
n = 0; miss = []
for ji, nsi, old, new in R:
    jsi = js(ji, nsi)
    v = tr.get(ji, {}).get(jsi)
    if v and old in v:
        tr[ji][jsi] = v.replace(old, new); n += 1
    else:
        miss.append('%s.%d(%s)' % (ji, nsi, old[:14]))
json.dump(tr, open('translations.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('검열 원상복구 %d건, 미적용 %d: %s' % (n, len(miss), miss))
