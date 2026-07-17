# 인계 문서 — GDB · 인게임 조작 · 타이틀폰트 확장 (2026-07-17)

> **매번 까먹는 것 우선 정리**: ①GDB 라이브 디버깅 절차 ②인게임 조작/테스트 방법.
> 그다음 ③타이틀폰트 '큰글자 공간 확장' RE 계획 ④현재 상태.

---

## ① GDB 라이브 디버깅 — 완전 절차 (★자주 까먹음)

**결론: "GDB고장"은 틀렸다. melonDS 1.0 + JIT off 면 읽기·find 작동한다.**

### 어느 에뮬레이터
- **melonDS 1.0** = `E:\tools\melonds10\melonDS.exe` ← **이것만 GDB stub 정상**
- melonDS 1.1(`E:\tools\melonds`) = 화면 검음(안 씀). melonDS 0.9.5 = stub 실행제어 버그.

### 설정 (`E:\tools\melonds10\melonDS.toml`)
```
[Instance0.Gdb]        Enabled = true
[Instance0.Gdb.ARM9]   Port = 3333   BreakOnStartup = false
[JIT]                  Enable = false     ← ★GDB엔 JIT 반드시 off
```

### 기동 & 확인
```powershell
# PowerShell로 기동해야 config가 제대로 읽힘 (cmd start면 기본config=stub off 됨)
Start-Process "E:\tools\melonds10\melonDS.exe" -ArgumentList "`"E:\claude session\ROM.nds`""
Start-Sleep -Seconds 8
Get-NetTCPConnection -State Listen -LocalPort 3333   # 리슨 확인
```

### 접속 (Bash 도구에서)
gdb 경로: `/opt/devkitpro/devkitARM/bin/arm-none-eabi-gdb.exe` (Bash), `C:\devkitpro\devkitARM\bin\arm-none-eabi-gdb.exe` (PowerShell은 /opt 경로 못 씀 → Bash로 실행)
```bash
timeout 60 /opt/devkitpro/devkitARM/bin/arm-none-eabi-gdb.exe -batch -nx \
  -ex "set confirm off" -ex "set architecture armv5te" -ex "set remotetimeout 30" \
  -ex "target remote localhost:3333" \
  -ex "<명령>" \
  -ex "detach"
# 출력 필터: grep -viE "warning:|Ignoring|architecture is set|No executable|determining|Try using"
```

### 되는 것 / 안 되는 것
- ✅ **되는 것**: `info registers`, 메모리 읽기(`x/…`, `dump memory`), **`find /b1 START, END, byte, byte, …`** (RAM 패턴 검색)
- ❌ **안 되는 것**: `stepi`·`continue`·`break`·`hbreak` (vCont/패킷 버그). `"Ignoring packet error, continuing..."` 경고는 정상(무시).
- ❌ **raw Python GDB 클라이언트**: stub이 비표준 응답(qSupported에 `+`만, g 무응답) → 쓰지 말 것. arm-none-eabi-gdb 사용.
- **한 접속당 세션**: 이전 gdb가 안 끊기면 stub이 막힘. 꼬이면 melonDS 재기동.

### 실전 예 — RAM에서 데이터 위치 찾기 (find)
```bash
# ROM 0x7a3200(title폰트 rec테이블) 첫 16B를 패턴으로 RAM 검색
-ex "find /b1 0x02000000, 0x023fffff, 0x02, 0x00, 0x5b, 0x02, 0x07, 0x02, 0x58, 0x13, 0x03, 0x02, 0x64, 0x13, 0x06, 0x02, 0x68, 0x13"
# → 결과: 0x23adb20 (title폰트 rec테이블 RAM 주소, 세션마다 변동 가능)
```

---

## ② 인게임 조작 / 테스트 — ★내가 직접 melonDS 1.0으로 조작 (자주 까먹음)

**정정(2026-07-17, 사용자): 합성 입력으로 게임 조작 된다. 이전 실패는 창 포커스/터치좌표 문제였음.**
melonDS 1.0에서 **키보드 입력 + 하단화면 터치(마우스 클릭)로 직접 플레이**할 것. 폰(Delta)은 보조.

### 키 매핑 (melonDS 1.0)
- **빨리감기 = `` ` `` (백틱, 숫자 1 왼쪽 키)** ← 컷씬/로딩 빠르게
- **Enter = Start** (컷씬 스킵)
- **Shift = Select**
- 방향키/버튼: melonds10 toml 참고(A=X키 등). ★키 입력 전 **게임 창을 클릭해 포커스** 줘야 함.

### 세이프하우스 = 하단화면 터치 조작 (d-pad 아님)
- **소파 터치 = 세이브**
- **노트북 터치 = 이메일 / 멀티플레이**
- **출입문 터치 = 필드로 나가기**
- (내 이전 door-touch 실패는 좌표/포커스 문제 → 하단화면(=게임 터치스크린) 정확 좌표로 클릭. BitBlt 캡처로 좌표 확인.)

### ★미션1 차량 물에 빠짐 — 탈출 루프 주의 (과거 실수 반복 금지)
- 차가 물에 빠지면 **유리창을 빠르게 ~10회 터치**해 탈출.
- **20초 내 탈출 실패 시 미션이 반복(루프)돼 빠져나올 수 없음** — 과거에 이 루프에 갇혔던 사례. **잊지 말고 반복하지 말 것.**

### 화면 캡처 (조작하며 확인)
- **캡처=BitBlt**: `Graphics.CopyFromScreen(윈도우 screen rect)`, 스크래치패드 `shot.ps1`. **PrintWindow는 OpenGL/Qt라 검음(안 씀)**.
- melonDS 1.0/0.9.5 렌더됨(60fps). 1.1은 검음.
- 입력 스크립트: `click.ps1`(SetCursorPos+mouse_event 클릭=터치), `keyhold.ps1`(SendInput 스캔코드=키), `front.ps1`(AttachThreadInput 전면화). ★클릭으로 창 포커스 준 뒤 키 보낼 것.

### 폰(아이폰 Delta) = 보조 테스트 경로
```powershell
Copy-Item "E:\claude session\GTACTW_KR_vX.Y.Z.nds" "C:\Users\Shin\iCloudDrive\GTACTW_KR_vX.Y.Z.nds"
```
아이폰 Files>iCloud Drive에서 받아 **Delta**로 로드(BIOS 물으면 설정>Nintendo DS>Direct Boot 켜기). 사용자 제보용.

### 오프라인 폰트 검증 (게임 없이) — 아래 유지

### 오프라인 폰트 검증 (게임 없이) — ★강력
게임 조작이 안 되니, 폰트/글리프 검증은 **정본 ROM에서 글리프를 직접 디코드해 PIL로 렌더**해 확인.
- 메인폰트: `nds_full_kr.font_base()+BIAS(=-0x7c)` = cmapbase, rec `struct '<BBH'`(w,fl,off), 글리프 `raw[cmapbase+off+x]`.
- 타이틀폰트(planar): TCB=0x7a3200, slot=code-0x4023, rec at TCB+slot*4, 글리프 b=TCB+off-xshift(w)(w>=16→3,else 0), col x: lo=raw[b+x], hi=raw[b+x+15], 16bit=lo|(hi<<8). **캐러셀 렌더=하단면 그대로**, **대화상자 렌더=하단면+1px 오른쪽**.

---

## ③ 타이틀폰트 '큰글자 공간 확장' RE — 진행 중 (사용자 지시)

### 문제
UI(헤더·라벨·미션타이틀)에 **title폰트(큰)+메인폰트(작은) 혼재** → 크기 불균일. title폰트 한글용량 한계(~304슬롯)로 **UI 고슬롯 한글 189자가 메인폰트(작게)** 렌더됨(등·워·넥·미션타이틀 일부). 예: "친구 등록"의 등, "네트워크"의 워, "커넥션"의 넥.
- 배정 로직: `title_syllables.txt`(현 294자)에 든 음절이 title폰트 우선배정(nds_full_kr.py ~332행). 누락 UI글자 189개.

### 구조 (확정)
- ROM `TCB=0x7a3200`: rec테이블 604엔트리(2416B) → 글리프영역 `0x7a3b70~0x7a7f60`(17392B). GLYPH_HI 이후 다른데이터 → **컨테이너 제자리(in-place) 확장은 불가**(하지만 재배치는 아래대로 쉬움).
- **★★2026-07-17 대발견 — title폰트 = game.pak 독립 컨테이너 #663.** (re_container.py)
  - game.pak = FAT#194(파일 0x5ac200~, 75MB). 내부 TOC = **FAT#193**(엔트리 1505, size테이블 690슬롯, sto=0x2f10). TOC엔트리 = `off=(u32@eo+3 & 0xffffff)<<8`(pak-상대, 256B단위), `sp=u16@eo+6`(size테이블 인덱스), `size=u32@sto+sp*4`.
  - **컨테이너 #663: pak-off 0x1f7000, size 0x4cce(19662B), 파일 0x7a3200~0x7a7ece.** rec테이블이 **컨테이너 오프셋 0**(=맨 앞). 즉 **컨테이너 전체(rec+글리프)가 통째로 RAM에 로드**되고 그 로드주소 = rec base = **RAM 0x023adb20**. → "직접 포인터 없음"은 **틀림**. 렌더는 리소스매니저가 준 컨테이너 로드포인터를 그대로 rec base로 씀.
  - **의미: 확장 = 이미 검증된 pak 컨테이너 확장기법**([[ctw-pak-expansion]], repack_expand_final.py: 컨테이너를 game.pak 끝으로 재배치 + TOC off/size in-place 갱신). 타이틀폰트는 그냥 "덩치 큰 컨테이너 #663"일 뿐 → **from-scratch 코드 재배치 대공사 아님**.
- **valid 한글슬롯 304개 = 원본 미사용 한자영역 코드**(0x414F~0x427E = slot 300~603, title_valid_codes.json). slot 0~299는 원본 라틴/가나/기호 글리프가 점유 → 재활용 불가(기술적 한계 아니라 **원본 텍스트 보존** 제약). 확장하려면 rec를 604엔트리 **너머로** 늘려 새 코드(0x427F~) 추가 필요.
- **GBIAS 서술 정정**: "TCB+off-0x8c"는 오프라인 off값 분석 표현이지 렌더 코드의 리터럴 `sub #0x8c` 아님(ARM9의 `subs #0x8c` 7곳 모두 무관한 구조체 필드접근). 실제 글리프 주소식은 title_kr_patch의 `pb=base+off-xshift(w)`(w>=16→3, else 0)가 검증본.

### ★★재설계 — 확장이 아예 불필요할 수도 (저슬롯 발굴)
- **rec테이블 = 정확히 604엔트리** 확정(slot604서 off 0x4d2c→0x9f2 급락 = glyph데이터 시작. re_slot_harvest.py). glyph영역 = slot1~603 off 0x1358~0x4d2c+. (참고: TOC size 0x4cce와 실 glyph끝 ~0x4d60에 ~0x92 불일치 → 재배치 시 실측 필요.)
- **현 KR빌드 문자열이 참조하는 title슬롯 = 164~603 뿐.** slot **1~163(163개)** + 산발 = **총 183 미사용 슬롯**. 현 valid_codes(300~603, 304개) **밖에 172개 추가 여유**. → rec를 604 너머로 안 늘리고도 189자 거의 수용.
- 단 slot1~163은 전부 조밀잉크(일본어 한자 추정) 글리프 보유. 원본 JP가 쓰던 걸 번역제거로 free된 것으로 보임. **문자열外 하드코딩UI/버튼 사용여부는 실기검증 필요**(ARM9 즉시값 참조 저·고슬롯 차이없음=뚜렷한 위험無, 단 오버레이 192개 미확인). 이전에 300~603만 쓴 근거=title_valid_codes.json 생성스크립트 없어 불명(보수적 추정).

### ★★진짜 용량 계산 (re_capacity.py) — 병목 = title rec 604엔트리
`assign[ch]=idx`, 코드=`0x4000|idx`, **title슬롯=idx-0x23 → idx가 메인폰트 rec인덱스와 공유**. 배정된 모든 글자는 메인폰트 rec[idx]에도 페인트되므로 `reserved=range(0,0x80)`(ASCII) idx 사용불가.
| 항목 | 값 |
|---|---|
| 메인폰트 | n_recs=**1789**, width10 pool=**1523**(idx199~1788) → **제약 아님** |
| title슬롯 604 | 문자열참조 420(우리한글 293 + 원본실사용 127) / free 183 |
| free 183 중 가용 | **91** (92개=title슬롯1~92는 idx<0x80=ASCII 파괴라 폐기) |
| **총 가용 / 필요 / 부족** | **384 / 477(현294+신규183) / ★부족 93** |
→ **title rec 604→697(+93) 확장 필수.** 신규 idx 639~731은 메인폰트에 존재(92/93 pool 소속). 저슬롯 발굴 단독은 183자 중 90자만 해결. 목록=`title_missing_ui.txt`(188자, 신규183).

### ★★★컨테이너 #663 완전해독 (re_header/re_gap2/re_packing.py — 글리프 렌더로 검증)
```
[0x0   ..0x4  ) 헤더: u16=2, u16=603(글리프수)    ← 0x4 + 603*4 = 0x970 정확일치
[0x4   ..0x970) rec A 603개 (w, fl, off)
[0x970 ..0x12dc) rec B 603개 — w/fl가 A와 100%(603/603) 동일, off만 다름
[0x12dc..0x1358) 124B ???  (미규명)
[0x1358..0x4d4a) 글리프(A) 14834B — planar 2면 × (w-1)B
```
- **rec A의 off = 컨테이너-상대 글리프주소 직접(bias 없음)** — 검증: rec[0]@0x1358 = `+`, rec[1] = `,`, rec[2] = `-` (ASCII 0x2B,0x2C,0x2D **연속**, 또렷하게 렌더됨).
  - **BIAS -0x7c 가설 반증**: 0x12dc는 공백/노이즈. `0x7c`는 **메인폰트**(nds_full_kr `BIAS=-0x7c`) 상수이지 title 것이 아님. (TOC size 0x4cce가 A글리프끝 0x4d4a보다 작은 건 size테이블 슬롯 공유 탓 — TOC size는 신뢰 불가. #663 실가용은 다음 컨테이너(0x1fbe00)까지 **0x4e00**.)
- **패킹법칙: off[k+1] - off[k] = 2*(w[k]-1)** (601/602 일치, 예외=w15 s33 = title_kr_patch가 이미 아는 특수슬롯).
- **★파이프라인의 `TCB`/`N=604`는 off-by-one** — 헤더(4B)를 rec[0]으로 세고 있었음. 실제 글리프 603개, rec는 `TCB+4`부터. (기존 산출물이 정상 동작한 건 이 오프셋이 일관되게 적용돼서.)
- **rec B 정체 (미완)**: 증분에 홀수 다수(7,15,17,9,5,11) → planar(항상 짝수 2S) **아님**. 같은 폭인데 크기 상이(w7→8/12/8, w3→7/5/7/6) → **크기가 w의 함수가 아님 = 가변길이(컬럼팩/압축) 인코딩**([[ctw-native-font-feasibility]]의 "컬럼팩 글리프(무압축)"과 일치). B블롭 ~14843B는 #663에 자리가 없음 → **다른 컨테이너 소재, base 미확정**.
  - ★유용한 선례: **B는 off 중복(증분 0)이 28개** = 여러 엔트리가 **같은 글리프를 공유해도 됨** → 신규 93엔트리를 기존 off에 공유시켜 B 블롭 확장을 회피할 여지.

### (구) 레이아웃 메모 (re_gap.py 1차 관찰 — 위 완전해독으로 대체됨)
```
[0x0   ..0x970 ) rec A 604엔트리   ← KR 파이프라인이 쓰는 것(TCB)
[0x970 ..0x1358) rec B 634엔트리   ← 메모리 ctw-title-render-format의 "폰트B"
[0x1358..~0x4d60) 글리프 영역
```
- 근거: gap BBH해석 시 w1~17 95.9% / fl==2 95.0% / off단조증가 97.8%(바이트 `2`가 정확히 603회=fl필드), **0x970+634*4=0x1358 = 첫글리프 위치 정확일치**.
- **B[k] 폭 = A[k+1] 폭 완전일치**(w7,3,6,11,8,12,8,3 연속8개) → 같은 문자·같은 메트릭, 다른 글리프 가리키는 **2번째 레이어/변형 폰트**.
- **★미해결: B의 off 기준(base).** off가 0x9f2부터 시작하는데 `0x970+off`(0x1362)도 `off-0x8c`(0x966)도 자기 테이블 안/모순. **다음 세션 1순위.**
- **∴ rec A 제자리 확장 불가**(뒤가 곧 rec B). +93은 **컨테이너 전체 재구축(A확장 + B이동 + 글리프 재배치 + 양 테이블 off 갱신) + pak 재배치**가 필요하고 **B off 해독이 선결**.
- 이전 세션의 "GBIAS -0x8c가 rec테이블 침범" 혼란 = A/B 두 테이블 혼동에서 비롯.

### 두 경로 (참고 — 위 4차 발견으로 A 단독은 불충분 판명)
**경로 A — 저슬롯 발굴 (최소공수, 재배치·코드패치 全無)**
1. re_slot_harvest.py free슬롯(≥40번대부터 안전빵)으로 title_valid_codes.json 확장 → vall 304→~480.
2. 누락 UI 189자 title_syllables.txt 추가 → nds_full_kr 리빌드 → title_kr_patch(HISHIFT OFF) → repack → release.
3. **melonDS 실기검증(필수)**: (a)UI자(등/워/넥 등) 큰폰트 렌더 (b)라틴 헤더·버튼아이콘·부팅 무손상. 깨지면 그 슬롯대역 제외하고 재시도.

**경로 B — 컨테이너 #663 pak확장 (원본 무간섭, 공수↑, A 실패시)**
- 컨테이너 #663을 pak기법([[ctw-pak-expansion]], repack_expand_final)으로 키워 신규 slot 604+ 추가. rec테이블 확장분만큼 glyph영역 재배치 + off 갱신 + TOC #663 off/size 갱신. 신규코드라 원본 슬롯 무간섭.
- **미확정**: 렌더가 slot 604+를 그리는가(현 게임은 ≤603만 사용). ARM9에 슬롯상한 cmp는 전무(re_find_render.py)라 그릴 가능성 높으나 실기확인 요.

- 공통 저위험: rec.w 불변([[ctw-recw-crash]]). 반드시 백업+단계검증. 분석스크립트: re_container/re_slot_harvest/re_find_render/re_recstats/re_decode_lowslots.py.

---

## ④ 현재 상태 (v1.2.12, 안정)

### 이번 세션 확정 폰트 구성
- **한글=dalmoori** (fill baseline 정규화 + ㅕ/ㅖ 곁가지 수정). 획 굵기 불균일=8px 본질적 한계로 현행유지.
- **영문·숫자=galmuri7**. 단 **i/l/I/1은 2px 볼드**(galmuri7 얇은 1px가 실기 비가시, KEEP_BOLD, ascii_dalmoori.py).
- **title폰트 HISHIFT=OFF**(v1.2.10): 캐러셀 밀림 우선(대화상자 planar 1px 계단 감수). title_kr_patch KR_HISHIFT 기본 0.

### 버전 이력 (요약)
- v1.2.4 HISHIFT ON / v1.2.6 fill / v1.2.7 galmuri7영문+ㅕ / v1.2.8 i/l/I볼드 / v1.2.9 숫자1볼드 / v1.2.10 HISHIFT OFF(캐러셀) / v1.2.11 미션보드 안내 오배치(c166/62 override) / **v1.2.12 설정 레이더/체력 '숨기기'→'표시'**

### 잔여 이슈
- **[진행중] 타이틀폰트 확장**(위 ③) — UI 크기불균일 근본해결.
- **대화상자 planar 1px 계단**(HISHIFT-off 트레이드오프) — ③ 확장 or 렌더코드 패치로 해결.
- 설정 "표시" 라벨 — 게임동작(켬=표시) 실기 재확인 필요(반대면 되돌림).
- 라벨 파편(이웃 col≥9 그림자), 이메일 하단 잘림(c96 케니) — 기존 잔여.
- strmap 오배치 스캔 결과: c149·c162·c64·c90·c165 등에 비순차 점프 다수(대부분 NDS/PSP 개수차, 개별검증 필요).

### 빌드 파이프라인 (폰트 안 바꾸면 repack만)
```
py repack_expand_final.py --apply --with149   # → gtactw_test_149expand.nds
py verify_expand.py                            # 149제외 일치(override 있으면 그만큼 불일치 정상)
py fix_leadcolor.py gtactw_test_149expand.nds
py release.py "요약"                            # → GTACTW_KR_v1.2.NN.nds, 직전본 backups/
```
폰트 바꾸면: nds_full_kr → title_kr_patch → fix_ye_branches → ascii_dalmoori → fix_ae_spacing → fix_baseline_norm → fix_overlay_col0 → repack (인수인계_전면감수_NDS번역.md §7).
