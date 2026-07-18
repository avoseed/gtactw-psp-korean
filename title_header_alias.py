# -*- coding: utf-8 -*-
"""대화상자 헤더 전용 글리프 별칭 (2026-07-17, v1.2.25).

문제: title_kr_patch가 헤더 여부를 **글자 단위**(HEADERCHARS=set('주의'))로 판정했다.
  → '주'가 든 모든 타이틀폰트 텍스트가 커진다("잠시 기다려 **주**세요"의 주만 큼).
  → '경고'를 그냥 추가하면 '경찰서'·'최고 점수'·'차고:' 등 81종 라벨이 같은 병에 걸린다.

해법: 헤더 글자에 **별도 코드(글리프 슬롯)를 하나 더** 준다. 타이틀폰트 유효슬롯 693개 중
  549개만 쓰고 있어 여유가 144개 있다(4개만 쓴다).
  - 인코딩 시점에 헤더 문자열의 글자를 PUA 별칭으로 치환 → 별칭이 독립 슬롯을 배정받는다.
  - title_kr_patch는 별칭 슬롯만 BIGFONT(Galmuri14)로 페인트한다.
  - 본래 글자(주/의/경/고)는 평범한 라벨 글자로 남아 영향 없음.

헤더 판정은 **문자열 전체 일치**로 한다(글자 단위 아님). 실측 결과 헤더는 3슬롯뿐:
  translations.json 162/67·149/522 = '경고',  nds_slot_override.json 162/75 = '주의'.
"""

HEADER_STRINGS = {'주의', '경고'}          # 대화상자 헤더 = 문자열 전체가 이것과 같은 슬롯
# PUA U+E000.. = 헤더 전용 별칭. 번역 JSON에는 절대 넣지 않는다(인코딩 시점에만 치환).
ALIAS = {'주': '', '의': '', '경': '', '고': ''}

# ★2026-07-18 v1.2.41: 오토세이브 배너 전용 별칭(U+E004..E00A).
#   배너 렌더러(가시 8칸)용 Galmuri9 축소 글리프를 fix_banner_compact가 이 별칭 슬롯에만
#   그린다 → 본래 자/동/저/장/중/완/료 글리프(Galmuri11)는 미션 타이틀 등에서 온전 유지.
#   (v1.2.38~40에서 본문자 슬롯을 직접 축소했더니 '추격 소동'의 '동'이 작아지는 부작용.)
BANNER_STRINGS = {'자동 저장 중...', '자동 저장... 완료'}
BANNER_ALIAS = {'자': '', '동': '', '저': '', '장': '',
                '중': '', '완': '', '료': ''}
ALIAS.update(BANNER_ALIAS)
RALIAS = {v: k for k, v in ALIAS.items()}
ALIAS_CHARS = ''.join(ALIAS.values())      # title_kr_patch의 HEADERCHARS / nds_full_kr의 HEADER_SYL


def apply_alias(s):
    """문자열 전체가 헤더면 글자를 PUA 별칭으로 치환. 아니면 그대로."""
    if not isinstance(s, str):
        return s
    core = s.strip()
    if core in HEADER_STRINGS or core in BANNER_STRINGS:
        return s.replace(core, ''.join(ALIAS.get(c, c) for c in core))
    return s


def basechar(ch):
    """PUA 별칭 -> 본래 글자. 별칭이 아니면 그대로. (글리프 렌더·디코드 검증용)"""
    return RALIAS.get(ch, ch)


def unalias(s):
    """문자열의 PUA 별칭을 전부 본래 글자로 되돌린다."""
    return ''.join(RALIAS.get(c, c) for c in s)


def is_alias(ch):
    return ch in RALIAS
