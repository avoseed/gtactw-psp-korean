# 번역 단일 소스 관리 (PSP + NDS 공용)

**정본(canonical) = `E:\claude session\translations.json`** — 이 파일 하나만 편집한다.

## 구조
- 포맷: `{ "컨테이너번호": { "문자열인덱스": "한글텍스트" } }` (208 컨테이너)
- 제어코드는 `<ffXX>` 형태로 인라인(화자라벨 `<ff0c>황<ff00>` 등).

## 이 정본을 읽는 빌드 (둘 다 루트에서 실행)
| 플랫폼 | 빌더 | 컨테이너 매핑 | 산출 |
|---|---|---|---|
| PSP (ULJM05604) | `pipeline.py` | GXT 컨테이너 직접(208 전부) | 패치 ISO |
| NDS (gtactw_jp) | `nds_full_kr.py` | `nds_container_map.json` (196개, `strmap`으로 json 인덱스 참조) | `gtactw_jp_KR.nds` |

→ **PSP·NDS가 같은 `translations.json`을 공유**한다. 번역을 고치면 두 플랫폼에 자동 반영(각각 재빌드 시).

## 규칙
1. **오직 루트 `translations.json`만 손으로 편집.**
2. 배포 스냅샷 `GTACTW-KR-최종모음/소스/translations.json`은 **절대 직접 편집 금지** — `sync_translations.py`로 정본에서 재생성.
3. 번역 수정 후 재배포하려면:
   - PSP: `pipeline.py`로 ISO 재패치 → xdelta 재생성
   - NDS: `nds_full_kr.py`로 `gtactw_jp_KR.nds` 재빌드 (단 §7-4 컬럼드롭 미해결 상태)
   - `python sync_translations.py` 로 배포 스냅샷 동기화

## NDS 커버리지 (NDS 한글화 작업용, 2026-07-05 점검)
- PSP 208 컨테이너 중 **NDS는 196개 사용**(`nds_container_map.json`). NDS 매핑 컨테이너는 **번역 누락 0** — 전부 사용 가능.
- **PSP 전용(NDS 미사용) 12개**: 26·27·58·59·60·61·121·122·150·151·152·185 (NDS엔 없는 컨테이너, 무시).
- **부분번역은 정상(의도됨)**: 컨테이너 63·64=엔딩 크레딧(제작진 실명 Ian Bowden/Dan Houser 등은 원문 유지), 98=비-텍스트 특수코드, 149=UI(숫자/코드 문자열 다수). → 미번역 문자열은 텍스트가 아니거나 고유명사라 그대로 두는 게 맞음.
- NDS 빌드는 `nds_full_kr.py`가 이 정본을 읽어 `strmap`으로 문자열 대응 → **번역 수정 시 NDS 재빌드만으로 자동 반영**.

## 아카이브
- `translation_archive/` : stale 사본 보관(스크립트 미참조). `translations_full.json`(구 테스트, 컨테이너162만), `*.bak_before_yujian`(유지안 교정 전), `*.bak_stale_surak`(수락 stale 배포본).

## 이력
- 2026-07-05: `위 젠`→`유 지안`(검 이름, Yu Jian) 28곳 교정. 안드로이드판·영어 원문 대조로 확정. 백업 `translations.json.bak_before_yujian`.
- 2026-07-05: 배포 스냅샷을 정본과 동기화(이전엔 버튼 "수락"이 stale하게 남아 있었음). 백업 `...소스/translations.json.bak_stale_surak`.
