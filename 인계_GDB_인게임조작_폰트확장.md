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
- ROM `TCB=0x7a3200`: rec테이블 604엔트리(2416B) → 글리프영역 `0x7a3b70~0x7a7f60`(17392B, **꽉 참**). GLYPH_HI 이후 다른데이터=**제자리 확장 불가**.
- **GBIAS -0x8c**: 글리프주소=TCB+off-0x8c. 저슬롯(0~334)은 이 계산이 rec테이블 침범 → 한글 페인트 불가. 그래서 valid 한글슬롯=**335~638**(title_valid_codes.json, 304개).
- **RAM 로드 위치(GDB find 확정)**: rec테이블 = **RAM 0x023adb20**(세션 변동 가능). rec테이블로의 직접 포인터는 RAM에 없음 → 렌더가 **WAD RAM base + 고정오프셋**으로 TCB 계산 추정.

### 남은 단계 (다음 세션)
1. **WAD RAM base 찾기**: 게임데이터(ROM.WAD)가 RAM 어디에 로드되는지. 0x23adb20이 그 안. WAD base 알면 TCB=base+오프셋 관계 확정.
2. **렌더 용량참조 코드위치 특정**: N=604(rec개수), valid코드 범위체크, GBIAS 0x8c가 ARM9 어디서 쓰이는지. (find로 상수 검색 or 정적 디스어셈블 arm9.bin objdump.) 참고: 대사폰트 2차렌더=0x2000e84.
3. **재배치**: 폰트(rec+글리프)를 더 큰 free 영역으로 이동 + 코드 참조 갱신. (game.pak 확장 기법 참고: ctw-pak-expansion.)
4. **리빌드**: title_syllables.txt에 UI 189자 추가 → nds_full_kr 전체리빌드(kr_assign 재생성, 342자 한도 주의) → title_kr_patch(HISHIFT는 OFF 유지) → repack → 폰 실기검증.
- **고위험**: 타이틀폰트 코드 참조 손상 시 부팅 크래시(메모리 ctw-recw-crash, ctw-title-planar-shift). rec.w 수정 금지. 반드시 백업 후 단계별 검증.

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
