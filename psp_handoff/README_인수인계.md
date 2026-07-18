# GTA:CTW 한글패치 — PSP 전문 검수 인수인계 (코덱스용)

작성: 2026-07-19 / 기준 릴리스 **v1.2.43** / 대상 **7,822슬롯 / 208컨테이너** (`psp_handoff/worklist.json`)

> NDS 라운드(gpt_handoff, 6,935슬롯 완주)의 PSP판. **범위는 동일하게 전문(全文)**이되,
> 판정 기준과 도구가 다르다. NDS 매뉴얼(`gpt_handoff/README_인수인계.md`)의 번역
> 원칙(§1-2b 품질, §1-2c 맥락, §1-3b 화자 톤)은 그대로 적용한다 — 여기 반복하지 않는다.

---

## 0. 30초 요약 — NDS와 뭐가 다른가

| | NDS 라운드 | **PSP 라운드(이번)** |
|---|---|---|
| 원문 판정 기준 | NDS JP (렌더 직독) | **PSP EN (평문 — 그냥 읽으면 된다)** |
| 슬롯 매핑 | strmap (밀림 위험) | **서수 1:1 (translations.json = PSP 서수)** |
| 반영 대상 | nds_slot_override.json | **translations.json (NDS와 공유 정본!)** |
| JP 역할 | 판정 근거 | 참고(tiebreaker)만 — PSP JP도 독자 현지화 |

```
py psp_handoff/read_slots.py 162 --all --start 0 --count 25   # EN+KR 나란히
  → 고칠 것만 psp_handoff/proposals/NNN_<컨>.json (형식 §4)
py psp_handoff/verify_patch.py psp_handoff/proposals/NNN_<컨>.json
  → PASS면 멈춘다. progress.md에 기록. 반영은 검수자가 --approved로.
```

**한국어는 PSP EN을 따른다.** EN↔KR을 직접 대조할 수 있으므로 NDS 때처럼 글리프
판독 실수는 없다. 대신 아래 §1 함정들이 있다.

## 1. ★PSP 특유의 함정

1. **PSP GXT에는 NDS 잔재 문자열이 남아 있다.** EU 원문 자체가 `Touch the laptop`,
   `Nintendo Wi-Fi Connection`, `Tap the centre of the screen`(186.63) 같은 문구를
   담고 있다(포팅 잔재). **KR이 그 EN을 충실히 따르면 정상이다** — '터치'가 보인다고
   오염이라 단정하지 말 것. verify가 EU 원문에 근거 있는 경우를 자동 허용한다.
2. **`Link-Up`은 PSP EN의 정식 용어다** (149.744 등 21건). '링크업'은 정상 번역.
   혼입방지 가이드의 'PSP=애드혹' 표는 추정이었고 실제 PSP EN은 Link-Up을 쓴다.
3. **translations.json은 NDS와 공유 정본이다.** NDS override가 없는 슬롯의 수정은
   NDS 화면에도 반영된다(apply가 해당 슬롯을 고지). 따라서 **플랫폼 중립 문구만** 쓸 것.
   PSP 전용 어휘(아날로그 스틱/메모리 스틱/애드혹 등)는 verify가 차단한다.
4. **동적변수 <fefe>/<feff> 수는 EN 원문과 반드시 일치**해야 한다(verify 자동 차단).
   실제 결함 예: 102.1 — KR만 4개(EN·JP 3개), 4번째가 쓰레기 값 렌더.
   ★이것이 PSP 라운드의 '매칭 오류' 1순위 신호다. read_slots가 ⚠로 표시한다.
5. **마약 검열 없음.** PSP EU 원문이 이미 무검열이다. NDS 매뉴얼 §1-4의 '되돌리지
   말 것' 경고는 여기선 '이미 원문과 일치하니 건드릴 일 없음'으로 읽으면 된다.
6. **의도적 미번역 = `psp_no_translate.json`** (NDS 목록을 PSP 서수로 재매핑, 202슬롯).
   크레딧 빈칸(c63/64 118슬롯)·내부 기호(149의 `$`,`st`,`nd` 등 15슬롯)도 채우지 말 것.
   레이스명·라디오국명 등 영문 유지 정책 동일.

## 2. 우선순위 (flags.json — 기계 사전검출)

`psp_handoff/flags.json`이 우선 검토 대상을 담는다. 직독 회차를 여기서 시작할 것:
- `dyn_mismatch` — 동적변수 수 불일치(★매칭 오류). 1건 검출 → 102.1 수정 완료(psp001).
- `untranslated` 31 — 영문 그대로인 슬롯. 대부분 레이스명(영문 유지 정책상 정상 추정)
  이지만 **한 건씩 정책 해당 여부 확인 후 progress.md에 판정 기록**.
- `missing_kr` 15 — c149 내부 기호. 채우지 말 것(확인만).
- **직독의 본체는 NDS 미검토 981슬롯**(worklist에서 NDS 라운드가 strmap으로 커버하지
  못한 슬롯). 나머지 6,841슬롯은 NDS 라운드에서 같은 텍스트를 이미 직독했으므로
  **PSP 관점 차이(EN이 NDS JP와 다른 내용, 플랫폼 문구, 토큰)만 빠르게 재확인**한다.

## 3. 역할 분리 (NDS와 동일)

코덱스 = 직독 → `proposals/NNN_<컨>.json` 제안 → `verify_patch.py` 자가검증 → `progress.md` 기록 → 멈춤.
검수자 = `review_proposals.py` → 승인 → `apply_patch.py --approved`(스냅샷 자동) → 릴리스.
복원 = `revert.py [목록|번호|baseline]`. baseline = v1.2.43 시점 translations.json.

## 4. 제안 형식 — proposals/NNN_<컨>.json

```json
{
  "102": {
    "1": {
      "new": "…<feff> 지나면 물건 사라져.",
      "en": "…Don't take too long, <feff> is gone day.",
      "why": "정렬(동적변수): EN·JP 3개인데 KR만 4개 — 4번째가 쓰레기 값"
    }
  }
}
```
`jp` 대신 **`en`**(PSP EN 원문)이 필수 근거다. `why`에 세 축(정렬/품질/맥락) 명시.
근거 미기재는 반려된다.

## 5. 도구

| 파일 | 용도 |
|---|---|
| `read_slots.py` | **EN+KR 나란히**(주력). `--ctx 3` 맥락, `--jp` JP 코드 표시 |
| `verify_patch.py` | §1의 함정 전부 기계 검증(동적변수·NDS/PSP어휘·미번역목록·품질·md5) |
| `review_proposals.py` / `apply_patch.py` / `revert.py` | 검수자용 (NDS와 동일 흐름) |
| `make_worklist.py` | worklist/flags/no_translate/md5 재생성 (기준 파일 바뀔 때만) |
| `flags.json` | 기계 사전검출 결과 (우선 검토) |

JP 직독이 꼭 필요하면(EN이 모호할 때): PSP JP 코드는 `strmap_shift.py`의 CODEMAP
역변환으로 NDS 코드로 바꿔 `jp_render.py`로 렌더할 수 있다. 대부분은 EN으로 충분하다.

## 6. 완료 판정

- worklist 전 슬롯 판독 + progress.md 기록 (NDS 기검토 슬롯은 약식 재확인 허용)
- flags.json 전 항목 판정 기록 (수정 or 정상 사유)
- ★PSP 실기/에뮬 검증은 별도 단계 — PSP KR 빌더(폰트 포함)가 아직 없다.
  이 라운드는 **텍스트 정본을 완성**하는 것이 목표다.

## 7. ★공유 슬롯 단일화 원칙 (2026-07-19 확립)

**같은 EN 원문의 플랫폼 공통 슬롯은 한국어도 하나여야 한다.** NDS override와
translations.json이 문체·어휘만 다른 '불필요한 분기'는 발견 즉시 단일화한다
(v1.2.46에서 17건 정리, `unify_shared_slots.py` 판정 기록 참조).

분기가 허용되는 것은 **플랫폼 필연**뿐:
1. 원문 내용이 실제로 다름 (168.48 폭발무기↔화염방사기, 64 크레딧, 187.10)
2. NDS 전용 문자열 (149.526 Wi-Fi 커넥션 ID 등 — PSP는 NOT USED)
3. NDS 하드웨어 어휘 (터치/하단 화면/친구 코드 ↔ 버튼/Link-Up)
4. 동적변수 수가 플랫폼별로 다른 슬롯
5. NDS 화면 제약에 따른 축약 스타일 (c94·c95 이메일 — PSP는 완전판 유지)

단일화 방향 판정: UI 지시문·목표문=존댓말(§1-3b) / 대사=화자 톤 / KR은 EN을
따른다(§1-1 — 55.8 'Lots of luck'을 JP 따라 고쳤다가 원복한 사례) / GTA 톤 순화 금지.
