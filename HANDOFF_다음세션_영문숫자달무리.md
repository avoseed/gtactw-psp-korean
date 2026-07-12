# ✅ 완료됨 (2026-07-12) — 영문·숫자 달무리 통일
이 작업은 완료되어 인수인계 문서 §17에 정리됨. 핵심:
- 원인: 차량명=대문자 저장 + small-caps 렌더(코드+27=JP 소문자 슬롯 92~117). raw ASCII 페인트가 그 슬롯을 오염.
- 해법: ascii_dalmoori.py(92~117=a~z, '_'=122, fit-to-advance, 0/8 수제교정) + enc_string 소문자→코드-5 전환.
- 결과: GTACTW_KR_최종_확장_폰트40.nds 갱신, verify 100%, melonDS 실기 부팅·통계 숫자 확인.
- melonDS 자동입력 확립: melon_seq.ps1(스캔코드 SendInput+클릭), cap_melon.ps1(PrintWindow).
- 미완: 차량 탑승 트리거 실패로 차량명 육안검증만 남음(에뮬을 차 옆 상태로 남김), 버튼아이콘·한글자간·149 검증.

--- 이하 원문(참고용) ---

# 인수인계 — 다음 세션 작업 지시

## 🎯 다음 작업: 영문·숫자를 달무리(dalmoori) 폰트로 일관 통일

### 문제 (실기 확인됨)
현재 게임의 **영문·숫자가 원본 일본판 ASCII 폰트**로 렌더되어 가독성이 심각하게 나쁨:
- 차량명 "Cognoscenti" → 자간이 과도하게 벌어져 깨져 보임
- "Badger" → 'd' 누락·간격 이상
- 숫자("$1" 등) 가독성 저하
- 한글은 dalmoori로 잘 나오는데 영문/숫자만 원본 폰트라 이질적

### 목표
ASCII(0x21~0x7e, 영문 대소문자+숫자+기호)를 **dalmoori glyph_cols로 재페인트**하여 한글과 일관된 가독성 확보.

### 방법 (이미 파이프라인 존재)
- `nds_full_kr.py` line 391~408에 **KR_ASCII 로직**이 있음: ASCII 사용글자를 `rec(code)`의 (w,off)에 `glyph_cols(ch,w)`(dalmoori)로 페인트. `PUNCT_FIX={'!':[0x5f,0x5f]}` 등 수제보정 포함.
- `add_glyphs.py`(한글40 추가에 쓴 스크립트)와 동일한 구조로 **ASCII 전용 페인트 스크립트**를 만들면 됨:
  ```
  from nds_full_kr import glyph_cols, font_base, BIAS
  cmapbase = font_base(raw)+BIAS
  for ch in ASCII사용글자:  # 번역+원문의 0x21~0x7e
      code=ord(ch); w,fl,off=rec(code)
      if w<=0 or off<=0: continue
      cs=glyph_cols(ch,w)   # dalmoori
      # w-1 방식(main_font_kr_patch)인지 정방식인지 한글 페인트와 통일할 것
      페인트 raw[cmapbase+off+x]
  ```
- **주의 — 자간/폭 문제**: "Cognoscenti" 자간 과다는 ASCII 슬롯의 **advance(rec.w)**가 dalmoori 글리프보다 넓어서일 가능성. rec.w는 렌더 advance라 **수정 시 크래시 위험**([[ctw-recw-crash]] 참고 — 타이틀폰트 rec.w 수정=크래시). 본문폰트A의 rec.w도 신중히. 폭 안 맞으면 글리프를 좁게 그리되 advance는 유지하거나, dalmoori ASCII를 좁은 폭(예 5~6px)으로 렌더.
- 진단 스크립트 `diag_ascii.py` 이미 작성됨(현재 ASCII 글리프 vs dalmoori 비교 출력). 먼저 실행해 현재 상태 파악.

### 파이프라인 순서
1. 정본 `gtactw_jp_KR_149on.nds`(폰트영역=game.pak 앞부분)에 ASCII dalmoori 페인트
2. `repack_expand_final.py --apply`로 확장 ROM 재생성 (폰트는 정본에서 유지됨)
3. melonDS 실기 검증

---

## ✅ 이번 세션 완료 (용량확장 + 100% 반영)

- **game.pak 용량확장 완주**: 파일#193=TOC(리소스 오프셋 목차) 해독. 컨테이너를 game.pak 끝에 재배치 + TOC 오프셋/size in-place 갱신 + size table 고유값재구성(690슬롯). TOC·game.pak 시작 이동금지(hang). 저장=raw in-place+FAT 수동(ndspy save 금지). → **repack_expand_final.py**
- **폰트 40글자 추가**: 새 번역 미포함 글자(맬찜폰싹 등)를 빈 슬롯 배정+페인트. → **add_glyphs.py**
- **번역 반영률 100%** (5927/5927, 149제외). verify_expand.py로 검증.
- **최종본**: `GTACTW_KR_최종_확장_폰트40.nds` (=gtactw_jp_KR_149on_expand.nds)
- 상세: [[ctw-pak-expansion]] 메모리, CTW_라벨파편_인수인계.md §16

## 🔧 기타 실기 이슈 (영문/숫자 다음 우선순위)
1. **받은편지함 자간** — "받은 편 지 함" 처럼 벌어짐 (한글 advance)
2. **버튼 아이콘 오표기** — 튜토리얼 "옵션 바를 열고 [~로] 관심지점 강조" 의 방향키 아이콘 형태가 잘못됨. BTN_NDS 매핑(ffXX→0xa8~0xc3) 점검 필요
3. **149 무기데이터 무결성** — 149포함본(gtactw_test_149expand.nds, `--with149`)이 로고·타이틀·다이얼로그까지 정상부팅 확인. 단 무기상점·미션 화면 무결성은 실기 진행 검증 미완(melonDS 마우스터치 미전달로 세션 내 미완). 정상이면 149포함본 최종확정, 아니면 149제외본 사용.

## 환경 메모
- 에뮬: melonDS `E:\tools\melonds10\melonDS.exe` (ROM옆 .sav 사용). **마우스 하단스크린 터치가 이 세션에서 미전달됨** — 키보드 입력 매핑 확인 필요(Config>Input).
- 폰트빌드 KR_FONT=dalmoori. glyph_cols/font_base/BIAS = nds_full_kr.py.
- 149 관련은 [[ctw-kr-project-status]], rec.w 금지는 [[ctw-recw-crash]].
