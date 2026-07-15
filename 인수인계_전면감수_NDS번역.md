# GTA:CTW (NDS) 한글패치 — 전면 번역 감수 인수인계

> **목적**: NDS 버전 **전체 번역(UI 포함 전수)** 을 영문 원문과 대조해 재검수·개선한다.
> **최우선 원칙**: ① PSP 번역 **혼입 금지** ② 폰트 **음절 풀 밖 글자 금지**(빈 글리프) ③ **고유명사 영문 유지**.
> 이 문서만으로 작업 가능하도록 자기완결로 작성함. 작업 폴더: `E:\claude session`

---

## 0. 30초 요약 (먼저 읽어라)

- 번역은 `translations.json` **하나**에 다 들어있다. 컨테이너 `ji`(0~207) → 문자열 `si` → 한국어.
- 영문 원문은 `gxt_EU.json`. **`gxt_EU[ji]['strings'][si]` 가 `translations.json[ji][si]` 와 1:1로 정렬**된다(확인됨). 이게 감수의 핵심 열쇠.
- 감수 = 각 `(ji,si)`에서 **한국어 vs 영문**을 비교해 어색/직역/비문/오역을 고친다. 자연스러운 건 건드리지 마라.
- **고칠 때 3가지를 반드시 지켜라**: (1) 새 한글 음절을 만들지 마라(폰트 풀 밖이면 화면에 안 보임), (2) 색상/동적값/버튼 토큰을 훼손하지 마라, (3) 고유명사(미션명·차량 브랜드·지명·인명)는 영문 유지.
- 편집 후 **빌드→검증**은 정해진 스크립트로만. (§7, §8)
- **NDS(.nds), kr_assign.json, *.sav, *.png 는 절대 커밋 금지**(저작권/생성물). git에서 이미 ignore됨.

---

## 1. 파일 지도

| 파일 | 역할 |
|---|---|
| `translations.json` | **번역 본체**. `{ "ji": { "si": "한국어", ... }, ... }`. ji=0~207, 7,949 문자열. **여기를 편집한다.** |
| `gxt_EU.json` | 영문(+불·독·이·스) 원문. list, len 1248. **`[ji]['strings'][si]` = 영문**(ji 0~207 구간이 영어). |
| `nds_container_map.json` | NDS 컨테이너 지도. `cmap[ji] = {nds_off, nds_end, nstr, nstr_json, strmap}`. **strmap = {nds_si → json_si}** (혼입의 근원, §4). |
| `nds_slot_override.json` | **NDS 전용 직접 오버라이드**. `{ "ji": { "nds_si": "한국어" } }`. tstr에서 **최우선**(strmap 우회). UI 라벨·런타임 고정서수용. |
| `kr_assign.json` | 폰트 글리프 배치(음절→슬롯). **커밋 금지**. 새 음절 필요 시 여기 재생성(§5). |
| `nds_full_kr.py` | 폰트 페인팅 + 문자열 인코딩 **본 빌드 엔진**. `tstr()` 에 번역 조회 우선순위 있음(§3). |
| `repack_expand_final.py` | game.pak 컨테이너 확장 리패커. `--apply`로 ROM 생성(§7). |
| `title_kr_patch.py` | 타이틀 폰트(별도 폰트B) 패치. 폰트 바뀔 때만 필요. |
| `fix_leadcolor.py` | repack 후: 화자 이름 선행 색상토큰을 NDS 원본색으로 복원. |
| `fix_overlay_col0.py` | repack 전(정본에): 배너 글자 col0 공백 시프트(§6-배너). |
| `verify_expand.py` | 검증(149 제외). `gtactw_jp_KR_149on_expand.nds` 대상. |
| `gtactw_jp.nds` | **원본 일본어 ROM**(비교 기준·폰트 소스). 수정 금지. |
| `gtactw_jp_KR_149on.nds` | **정본**(패치 마스터). 폰트+149 반영본. 빌드 입력. |
| `GTACTW_KR_v{VERSION}.nds` | **현재 최종 배포 ROM**(버전본). VERSION 파일이 최신 번호. 릴리스는 `release.py`(§7). |

---

## 2. 번역이 화면에 뜨기까지 (데이터 흐름)

```
게임이 컨테이너 ji, 문자열 nds_si 를 요청
  → tstr(ji, nds_si):
      1) nds_slot_override.json[ji][nds_si] 있으면 → 그걸 반환 (최우선)
      2) 없으면 strmap[nds_si] = json_si 로 변환 → translations.json[ji][json_si] 반환
  → 반환된 한국어를 코드열로 인코딩(색상/동적값/버튼 토큰 처리)
  → game.pak 컨테이너에 기록 → repack → ROM
```

**중요**: 게임은 `nds_si`로 요청하는데 번역은 `json_si`에 있다. 둘을 잇는 게 **strmap**. strmap이 틀리면 엉뚱한 문자열(주로 PSP 잔재)이 뜬다 = 혼입.

---

## 3. tstr() 조회 우선순위 (nds_full_kr.py 내부, 확인됨)

```python
def tstr(ji, info, si):
    if ji in slot_override and str(si) in slot_override[ji]:  # ① 최우선
        return slot_override[ji][str(si)]
    sm = info.get('strmap')                                   # ② strmap
    json_si = sm[str(si)] if sm and str(si) in sm else si
    return translations[ji][str(json_si)]
```

- **UI 라벨·시스템 문구를 고칠 때는** `nds_slot_override.json`에 `nds_si` 기준으로 넣는 게 안전하다(strmap 오정렬 영향 안 받음).
- **스토리 대사를 고칠 때는** `translations.json`의 `json_si`를 직접 고친다.
- 헷갈리면: 특정 화면 문자열의 `(ji, nds_si)`를 잡고 → strmap으로 json_si 확인 → 그 json_si의 영문/한국어를 대조.

---

## 4. ★혼입(PSP 오염) — 원인과 방지 (가장 중요)

### 왜 생기나
이 프로젝트의 번역 원본은 **PSP판 한글화**에서 왔다. NDS와 PSP는 컨테이너·문자열 구성이 **다르다**. strmap이 NDS 문자열을 PSP 번역에 **억지로 매칭**하면, NDS에만 있는 문자열이 **전혀 다른 PSP 문장**으로 뜬다. (예: 라디오국명·차량명·Wi-Fi 메뉴·PDA 툴팁·사망배너가 과거에 다 오염됐었다.)

### 감수 중 혼입을 만들지 않는 규칙
1. **영문과 대조해서 의미가 안 맞으면 그건 혼입 후보다.** 한국어가 아무리 자연스러워도, **영문 원문과 내용이 다르면** 오역/혼입이다. 반드시 영문 기준으로 판단하라.
2. **strmap을 함부로 바꾸지 마라.** strmap 수정은 최후수단. UI/라벨 교정은 `nds_slot_override.json`(nds_si 직접)로 하는 게 안전.
3. **PSP 번역을 참조 소스로 쓰지 마라.** 새 번역은 **영문 원문에서** 만들어라. PSP 문장을 복붙하면 오염이 재유입된다.
4. 의심 시 검출: 아래 신호를 보라.
   - **collapse**: 여러 nds_si가 같은 json_si로 매핑(strmap 값 중복) → 한 번역이 여러 슬롯에 복제됨.
   - **길이 급불일치**: 영문은 긴데 한국어가 뜬금없이 짧거나(또는 반대) → 다른 문자열이 들어옴.
   - **맥락 이탈**: UI 자리인데 대사가, 대사 자리인데 UI 라벨이.
5. **기존에 잡은 오염은 이미 고쳐져 있다**(라디오국·차량명·Wi-Fi·PDA·사망배너·경품기·수상이메일 등). 같은 자리를 되돌리지 마라. `nds_slot_override.json`에 이미 든 컨테이너: `162,90,149,115,125,193,190,163,132,136,165,203,164,94,114,202,187,98,64,161,84,82,166`.

---

## 5. ★폰트 음절 풀 제약 (두 번째로 중요)

**한글 글리프는 미리 그려둔 것만 화면에 나온다.** 현재 폰트에 그려진 한글 = `kr_assign.json`의 음절(현재 **1,181자**). 번역에 이 풀 **밖의 음절**을 쓰면 → **빈 글리프(안 보임)**.

### 규칙
- **가능하면 기존 1,181음절 안에서 단어를 골라라.** (풀은 현재 번역이 쓰는 음절로 구성돼 있어, 흔한 한국어는 대체로 커버됨.)
- 새 음절이 꼭 필요하면 → **폰트 슬롯 여유 안에서만** 추가 가능:
  - 메인폰트 width10 풀 슬롯 **1,523개** 중 **1,181개 사용** → **여유 약 342자**.
  - 타이틀폰트(별도) 유효 슬롯 **304개**.
- 새 음절을 추가하려면 **전체 리빌드**(`nds_full_kr.py` 실행)가 kr_assign을 **현재 번역의 음절 집합에서 재생성**한다. 즉 translations.json을 고친 뒤 전체 리빌드하면 새 음절이 자동 편입된다 — **단 342자 여유를 넘기면 실패**하니, 감수 전체에서 신규 음절 총량을 342 이하로 관리하라.
- **자가 점검(편집 후 반드시)**: 아래로 "풀 밖에 새로 생긴 음절"을 세라. 0이 이상적, 커지면 여유 초과 위험.

```python
import json, re
tr = json.load(open('translations.json', encoding='utf-8'))
a  = json.load(open('kr_assign.json', encoding='utf-8'))
used = set()
for d in tr.values():
    for v in d.values():
        for c in re.sub(r'<[0-9a-fA-F]+>', '', v):
            if 0xAC00 <= ord(c) <= 0xD7A3: used.add(c)
new = [c for c in used if c not in a]
print('풀 밖 신규 음절 %d개: %s' % (len(new), ''.join(new)))
# (nds_slot_override.json의 값도 같은 방식으로 점검할 것)
```

> 과거 사례: '햄','뉘','숫','갛','뺄' 등이 풀에 없어 화면에서 사라졌다. 이럴 땐 **동의어로 리라이트**(햄버거→버거, 나뉘어→구분되어, 숫자→번호, 빨갛게→빨간색으로)가 정석.

---

## 6. 인코딩 규칙 (문자열 안에 훼손하면 안 되는 것들)

translations.json / override의 값은 **평문 한국어 + 특수 토큰**이다. 토큰을 지우거나 옮기면 렌더가 깨진다.

- **색상 토큰**: `<ff01>`~`<ff0f>` = 색 켜기, `<ff00>` = 리셋. 화자 이름 색 등에서 씀.
  - 규칙: **선행(맨앞) `<ff00>` 금지**(목표 토스트 파편이 깨짐 — `fix_leading_ff00.py` 참고). 색을 열면 적절히 닫아라(과다 열림 = 검출 대상).
  - 화자 이름 색은 repack 후 `fix_leadcolor.py`가 NDS 원본색으로 자동 복원하니, **선행 색값 자체는 크게 신경 안 써도 됨**(단 토큰 존재/개수는 유지).
- **동적값(런타임 삽입)**: 원문의 `[값]`/`[#]`류 placeholder는 게임이 값을 채운다. 내부 코드로는 `0xfeff`(문자값: 마약명·금액 등), `0xfefe`(숫자). **개수를 NDS 원문과 맞춰라**(불일치 시 값 오삽입). 텍스트에선 보통 `{값}`/`{#}` 형태로 보일 수 있음 — 개수·위치 보존.
- **버튼 아이콘**: 코드 `0xa8~0xc3`(십자키·○×□△ 등). 문자열에 그대로 유지. 임의 삭제 금지.
- **줄바꿈**: `\n`(코드 0x0a). 원문 줄 구성 존중(특히 이메일·브리핑).
- **`—`(엠대시)**: 폰트에 글리프 특수처리됨(`nds_full_kr.py`의 `_PUNCT_GLYPH`). 그대로 써도 됨.
- **배너 시프트 렌더**: c149의 사망/미션 결과 배너(nds69~78: 미션 실패/성공/취소/종료, 저장 중, 자동 등)는 메인폰트 **col0 스킵 시프트 렌더**라, 쓰인 글자는 **col0가 공백**이어야 안 깨진다. 이 배너 문구를 바꾸면 `fix_overlay_col0.py`의 `OVERLAY_CHARS`에 새 글자를 추가하고 반드시 실행. (되도록 배너 문구는 기존 글자 조합으로.)

---

## 7. 빌드 파이프라인 (정확한 순서)

**텍스트만 고친 경우(폰트 불변)** — 대부분의 감수:
```bash
# 1) translations.json / nds_slot_override.json 편집

# 2) (신규 음절이 생겼으면) 전체 리빌드로 폰트 재생성:
py nds_full_kr.py            # kr_assign 재생성+글리프 페인트 → 정본(gtactw_jp_KR_149on.nds) 갱신
py title_kr_patch.py gtactw_jp_KR_149on.nds
py fix_ye_branches.py gtactw_jp_KR_149on.nds       # ㅕ/ㅖ 두 곁가지 리페인트(명의 ㅕ→ㅓ 오인 방지). 전체리빌드면 glyph_cols에 이미 반영돼 무변화(idempotent).
py ascii_dalmoori.py         # ★필수: 영문=galmuri7(2026-07-16 전환). KR_ASCII_FONT=dalmoori로 구방식 복귀.
                             #   nds_full_kr가 ASCII를 구방식(달무리 무확대)으로 되칠하므로 생략하면 회귀!
py fix_ae_spacing.py gtactw_jp_KR_149on.nds        # ㅐ계열 모음이 자음에 붙은 음절(해·개·새 등) 자간 교정
py fix_baseline_norm.py gtactw_jp_KR_149on.nds     # ㅗ/ㅡ 가로모음 음절(고·그·보 등 46자, 7px) fill 정규화(v1.2.6). idempotent.
py fix_overlay_col0.py gtactw_jp_KR_149on.nds
#    (신규 음절이 없으면 위 4줄 생략 가능 — 폰트 그대로)
#    ※배너(미션 결과/사망)는 v1.2.2에서 영문 원판 문구로 전환(MISSION FAILED/PASSED/CANCELED/OVER, nds_slot_override
#      nds69/70/73/74). 이유: 배너 렌더러가 가시 col0~8뿐+col9↑ 좌측 오버플로+하단면 1px 밀림이라 한글이 깨짐/도트/계단
#      (실기 규명, [[ctw-banner-overlay-render]]). 라틴 글리프는 WASTED처럼 깨끗 → 근본 해결. fix_banner_compact.py(Galmuri9)는
#      더 이상 파이프라인에 없음(배너가 영문이라 불필요). 스크립트는 참고용으로 남김.

# 3) 컨테이너 리패킹(확장):
py repack_expand_final.py --apply --with149   # → gtactw_test_149expand.nds (149 포함, 실기용)
py repack_expand_final.py --apply             # → gtactw_jp_KR_149on_expand.nds (149 제외 백업)

# 4) repack 후 후처리:
py fix_leadcolor.py gtactw_test_149expand.nds gtactw_jp_KR_149on_expand.nds

# 5) 검증(§8) 통과 후, 최종 파일명으로 복사
```

> 순서 주의: `fix_overlay_col0`는 **repack 전**(정본에), `fix_leadcolor`는 **repack 후**(확장 ROM에). swap/repaint 계열을 돌렸으면 `fix_overlay_col0`를 반드시 뒤에.

---

## 8. 검증

```bash
py verify_expand.py                 # 149 제외, 기대: 5927/5927 일치
# 149 포함 검증은 scratchpad/verify_149full.py (기대 ~1203/1203)
```
- 그리고 **§5 자가점검(풀 밖 음절 0)** 과 **§6 토큰 보존**(색상/동적값 개수 = NDS 원문)을 매 배치마다 확인.
- 실기/에뮬(melonDS) 확인 팁: 컷씬 스킵=Enter, 빨리감기=`` ` ``, 탑승=S. (메모리 `melonDS 팁` 참조)

---

## 9. 고유명사 정책 (확정)

- **미션명·지명·인명·조직명·라디오국명 = 영문 유지**(번역/음역 안 함).
- **차량명 = 브랜드만 영문, 차종은 한국어**(예: 브랜드는 그대로, "sedan/coupe" 같은 일반 차종어는 한국어).
- 애매하면 **영문 유지** 쪽으로.

---

## 10. 감수 실무 (어떻게 고칠지)

각 `(ji, si)`에 대해:
1. **영문 원문**(`gxt_EU[ji]['strings'][si]`)과 **현재 한국어**를 나란히 본다.
2. 판단:
   - 의미가 **영문과 다르다** → 오역/혼입. 영문 기준으로 다시 쓴다.
   - **직역체·비문·어색한 조사/어순** → 자연스러운 구어체로 다듬는다(캐릭터 톤 유지 — 갱스터·거친 말투).
   - **자연스럽고 정확** → **그대로 둔다**(과편집 금지).
3. 고칠 때 §5(음절)·§6(토큰)·§9(고유명사) 준수.
4. 대량 편집은 **컨테이너 단위 배치**로. 배치마다 §8 검증.

### 대사 톤 가이드
- 원작은 범죄·마약·갱스터물. **거칠고 비속한 구어체**가 정상(순화 과하면 원작 훼손).
- 화자별 말투 일관성 유지(황=젊은 후계자, 헤스턴=비아냥 형사 등).
- 이메일/브리핑은 문어체지만 캐릭터 개성 살릴 것.

---

## 11. 절대 금지 (사고 방지)

- ❌ **PSP 문장을 소스로 재사용** → 혼입 재발.
- ❌ **폰트 풀 밖 음절 사용**(여유 342 초과 포함) → 빈 글리프.
- ❌ **색상/동적값/버튼 토큰 삭제·개수 변경** → 렌더/런타임 깨짐.
- ❌ **선행 `<ff00>`** → 토스트 파편 깨짐.
- ❌ **타이틀폰트 rec.w(advance) 수정** → PDA 검은화면 크래시(메모리 `rec.w 수정 크래시`). 라벨 간격은 글리프로만.
- ❌ **strmap 무분별 수정** → 새 오염. 꼭 필요하면 override로.
- ❌ **고유명사 번역/음역**.
- ❌ **.nds / kr_assign.json / *.sav / *.png 커밋**.
- ❌ **ndspy saveToFile로 ROM 저장**(game.pak만 raw in-place 패치하는 규약).

---

## 12. 매 배치 체크리스트

- [ ] 영문 대조로 판단했는가(한국어 감만으로 X)?
- [ ] 고유명사 영문 유지?
- [ ] 풀 밖 신규 음절 0(§5 스크립트)?
- [ ] 색상·동적값·버튼 토큰 개수/위치 보존(§6)?
- [ ] 배너 문구 바꿨으면 fix_overlay_col0 반영?
- [ ] 빌드→verify_expand 통과(5927/5927)?
- [ ] .nds/kr_assign/sav/png 커밋 안 함?

---

## 13. 참고: 혼입/드리프트 과거 이력 (되돌리지 말 것)

이미 해결된 것들 — 같은 자리를 원복하면 회귀:
- 라디오국명(nds206~210), 차량명 92브랜드 영문화·12차종 한국어화
- Wi-Fi/DS 무선 UI ~40슬롯, PDA 툴팁(c162) ~20슬롯
- 사망/미션 배너(WASTED↔BUSTED 정렬, 미션 성공 col0)
- 레이스 랩카운터(c193), 연락처(c164), 경품기(c187), 수상 이메일(c98 8종)
- 난동 피드백(c168), c166 브리핑, 엠대시 40곳, 화자 색 14슬롯
- 통계화면 밀림(c162 strmap 교정), 글리프 드리프트(atlas 팬텀셀 보정)

메모리 파일(`C:\Users\Shin\.claude\projects\E--claude-session\memory\`)에 상세 기록:
`ctw-psp-crosscontamination.md`, `ctw-strmap-shift.md`, `ctw-nds-only-strings.md`, `ctw-translation-policy.md`, `PSP_한글화_혼입방지_가이드.md`(repo).

---

## 부록 A. 감수용 대조 덤프 만들기 (다른 AI에 넘길 입력 생성)

컨테이너별로 `(si, 영문, 한국어)` 표를 뽑아 넘기면 된다:

```python
import json, re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
tr   = json.load(open('translations.json', encoding='utf-8'))
eu   = json.load(open('gxt_EU.json', encoding='utf-8'))
cmap = json.load(open('nds_container_map.json', encoding='utf-8'))

def eng(codes):  # 영문 코드열 → 텍스트
    return ''.join(chr(c) if 0x20 <= c < 0x7f else ('\n' if c == 0x0a else '') for c in codes)

ji = sys.argv[1]                       # 예: "13"
e = eu[int(ji)]['strings']
for si in sorted(tr[ji], key=int):
    kr = tr[ji][si]
    en = eng(e[int(si)]) if int(si) < len(e) else '(no EN)'
    print('--- [%s] ---\nEN: %s\nKR: %s\n' % (si, en.replace('\n','\\n'), kr.replace('\n','\\n')))
```

- 이 표를 감수 AI에 주고 "영문 대조로 어색/직역/비문/오역만 고쳐 새 KR 반환, §5/§6/§9 준수"로 지시.
- 반환된 KR을 `translations.json[ji][si]`(또는 UI면 override의 nds_si)에 반영 → §7 빌드 → §8 검증.

## 부록 B. 서사 vs UI 컨테이너 분류 (참고)

전수검사라도 우선순위엔 도움. 평균 문자열 길이·긴문자열 비율로 분류:
- **서사(대사·브리핑·이메일)**: c3~c57 대부분, 이메일군 등. (품질 체감 큼 — 먼저)
- **UI/시스템**: 짧은 라벨 컨테이너(c149 일부, c162 PDA, c188 통계 등). override 위주로 이미 다수 교정됨 — **영문 대조로 최종 확인**.

분류 스크립트는 §부록A와 유사하게 컨테이너별 평균길이 계산으로 재현 가능.
