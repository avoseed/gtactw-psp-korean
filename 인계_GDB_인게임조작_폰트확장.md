# 인계 문서 — GDB · 인게임 조작 · 타이틀폰트 확장 (2026-07-17)

> **매번 까먹는 것 우선 정리**: ①GDB 라이브 디버깅 절차 ②인게임 조작/테스트 방법.
> 그다음 ③타이틀폰트 용량확장(★완료 v1.2.13 — 구조·rec B 규칙·렌더 함정 4종) ④현재 상태.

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

### 되는 것 / 안 되는 것 (★2026-07-18 대폭 정정 — v1.2.37 잘림 규명전에서 실증)
- ✅ **되는 것**: 메모리 읽기(`m` RSP), 레지스터(`g`), **하드웨어 브레이크포인트 `Z1,addr,2`**(THUMB, 완벽 작동 — 히트 시 T05/S05), 라이브 메모리 쓰기(`M addr,len:hex`), `c`(continue).
- ❌ **안 되는 것**: **Z2(쓰기워치)/Z3(읽기워치) — "OK"라고 답하지만 실제로 안 울린다(수차례 실증)**. 단일스텝도 불안정.
- ✅ **raw Python GDB 클라이언트 = 사용 가능**(과거 "쓰지 말 것"은 오판): ack(+) 처리와 `$...#cs` 파싱만 제대로 하면 됨. **접속을 유지하는 데몬 방식**이 정답 — scratchpad `gdbhunt*.py`/`gdbdump.py` 패턴(자유실행 + 파일명령으로 ARM/HOLD/BYE, catch 후 command-serve, BYE 시 bp 제거+resume 필수 — 안 하면 melonDS 프리즈).
- **한 접속당 세션**: 첫 접속만 안정. 끊기면 melonDS 재기동. **824KB 벌크 덤프도 1초**(0x200 단위 m 반복).
- **★세이브스테이트는 컨테이너 재배치 빌드와 비호환**(RAM에 옛 TOC 캐시) — 빌드 바뀌면 fresh boot+SRAM 이어하기로 검증.
- **★조작 자동화(전부 실증)**: 포커스=PowerShell SetForegroundWindow, 키=keybd_event(**scan코드+EXT 플래그 필수** — vk만으론 게임이 무시. 위=vk 0x26 scan 0x48), 메뉴=SetCursorPos+mouse_event(File>Load state>슬롯N), 캡처=BitBlt.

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
- 타이틀폰트(planar): **★TCB는 하드코딩 금지** — v1.2.13부터 컨테이너 #663이 game.pak 끝으로 재배치됨. **`titlefont_loc.locate(raw)`로 동적 조회**(미확장 ROM이면 0x7a3200 그대로 반환).
  파이프라인 관례: slot=code-0x4023, rec at TCB+slot*4, 글리프 b=TCB+off-xshift(w)(w>=16→3,else 0), col x: lo=raw[b+x], hi=raw[b+x+15], 16bit=lo|(hi<<8). (이 관례는 헤더를 slot0으로 세는 off-by-one이지만 일관돼서 정상 동작 — 실제 rec index는 k=(code&0x3fff)-0x24.)
  ★**오프라인 디코드가 정상이어도 화면은 깨질 수 있다**(이웃 슬롯이 폰트·그림자를 좌우). 실기 확인 필수 — [[ctw-title-font-container]] 함정 4종.

---

## ③ 타이틀폰트 용량확장 — ★완료 (v1.2.13, 2026-07-17)

**결과: 타이틀 한글 291 → 549자.** 누락 UI 188자 중 186자 큰폰트화. 컨테이너 #663 603→1023슬롯.
**상세·전체 규칙은 메모리 [[ctw-title-font-container]] 참조** (이 문서는 요약).

### 확정 구조 (렌더로 검증)
title폰트 = **game.pak 컨테이너 #663**(원본 pak-off 0x1f7000 / file 0x7a3200 / size 0x4cce), 통째로 RAM 로드.
```
[0x0   ..0x4  ) 헤더 u16 ver=2, u16 글리프수 N(원본 603)
[0x4   ..0x970) rec A  N×4B (w, fl, off)   ← off = 컨테이너-상대 글리프주소(bias 없음)
[0x970 ..0x12dc) rec B  N×4B  w/fl는 A와 동일, off만 다름  ← ★렌더에 실제로 쓰임
[0x12dc..0x1358) 124B 미규명
[0x1358..0x4d4a) 글리프 planar 2면×(w-1)B,  패킹 off[k+1]-off[k]=2*(w[k]-1)
```
- **파이프라인의 `TCB`/`N=604`는 off-by-one**(헤더를 rec[0]으로 셈). 실제 rec index `k=(code&0x3fff)-0x24`.
- ~~GBIAS -0x8c~~ 는 **오진**(bias 없음). `-0x7c`는 메인폰트 상수.
- ARM9에 **슬롯상한 cmp 전무** → **순수 데이터 확장**으로 됨(코드패치 불필요).

### ★rec B 규칙 (몇 주간의 진범)
- **B.off 기준 = rec B 테이블 시작(recB_start)**. 실측 `recB_start + B.off = A.off + BD`, **BD 최빈 19**.
- 확장 시 recB_start는 `EXTRA*4`, 글리프는 `SHIFT(=EXTRA*8)` 이동 →
  **기존: `B.off += EXTRA*4`** / **신규: `B.off = A.off + BD - nRECB`**
- **진단 리트머스 = 시계(원본 ASCII 숫자)**. 한글만 보면 못 잡는다.

### ★렌더 함정 4종 — 전부 "코드 재배정"만으로 발동
폰트 파이프라인 재실행 시 kr_assign이 바뀌며 자동으로 터진다(v1.2.8~12는 repack만 돌려 운좋게 피했던 것).
1. **narrow** — "다음 슬롯이 LABELCHARS"면 그 글자를 Galmuri9(작게) 렌더 ('통계'의 '계'만 작음)
2. **그림자** — 2차렌더가 이웃 슬롯 글리프를 그림자로 그림 (헤더 파편)
3. **w≠16 슬롯** — STRIDE=15로 쓰는데 원본 alloc은 2*(w-1) → 상/하단면 어긋남
4. **저슬롯 오염** — 비-타이틀 글자가 저슬롯에 앉아 원본 글리프를 덮음

### ★해법 = 불변식 강제 (증상별 대응 금지)
narrow와 그림자는 **같은 뿌리(이웃 슬롯)**. title_kr_patch는 이웃이 미배정이면 clear → **보호글자(LABELCHARS ∪ '주의')의 slot±1을 비우면 둘 다 소멸.**
- `nds_full_kr` 사전조치 패스: 보호-보호 분리 → 금지구역(보호글자 ±1) 점유자를 안전 빈슬롯으로 이주 → **검증 print `narrow 0 / 이웃있는 보호글자 0`**
- `title_valid_codes.json` = **w16 슬롯만**. 비-타이틀은 `idx > max(valid idx)`로 밀어냄.
- **슬롯 여유 필수**: EXTRA=420(valid 693, 음절 551, 여유 142)에서 수렴. 340은 미수렴.
- ★**v1.2.12 설정 건드리지 말 것**: `KR_HEADER_CHARS='주의'`, `KR_MARGIN_CHARS=''`, `KR_TITLE_FONT` 기본. (손대면 경·고 크기 불일치 등 새 버그)

### 빌드 (폰트 변경 시)
```
py nds_full_kr.py                              # ★'사전조치:' print에서 narrow 0 / 이웃 0 확인
py expand_titlefont.py gtactw_jp_KR.nds _e.nds 420 && mv _e.nds gtactw_jp_KR.nds
py title_kr_patch.py gtactw_jp_KR.nds
py fix_ye_branches.py / ascii_dalmoori.py / fix_ae_spacing.py / fix_baseline_norm.py / fix_overlay_col0.py  (각각 gtactw_jp_KR.nds)
cp gtactw_jp_KR.nds gtactw_jp_KR_149on.nds && py repack_expand_final.py --apply --with149
py fix_leadcolor.py gtactw_test_149expand.nds
cp gtactw_test_149expand.nds gtactw_jp_KR_149on_expand.nds   # ★verify_expand가 이 파일을 읽음
py verify_expand.py                            # ★5927/0 확인
py release.py "요약"
```
도구: `expand_titlefont.py`(재구축+재배치+TOC) / `titlefont_loc.py`(컨테이너 동적조회) / `verify_titlefont.py`(독립 검증)

## ④ 현재 상태 (v1.2.13, 2026-07-17 릴리스)

### 폰트 구성
- **한글=dalmoori**(8px 메인), **영문·숫자=galmuri7**(i/l/I/1은 2px 볼드), **타이틀=Galmuri11/14**(v1.2.12 설정 유지).
- **타이틀 한글 549자**(v1.2.12는 291자). 컨테이너 #663 = 1023슬롯(size 0x8ba2), game.pak 끝 재배치, ROM 128MB 유지.

### 품질 지표 (v1.2.12 → v1.2.13)
| 불변식 | v1.2.12 | v1.2.13 |
|---|---|---|
| narrow(제멋대로 작아짐) | 36자 | **0** |
| 보호글자에 이웃(그림자원) | 30자 | **0** |
| w≠16 슬롯(STRIDE 깨짐) | 18자 | **0** |
| 저슬롯 오염 | 120자 | **0** |
| verify_expand | 5924/3 | **5927/0** |
- v1.2.12 대비 **빠진 글자 0**. 실기: 브리핑·헤더"경 고"·시계·이메일 본문 정상.

### 잔여 이슈
- 컨테이너 #663의 **[0x12dc..0x1358) 124B 미규명**(원본 보존 중, 문제 없음).
- 라벨 파편(이웃 col≥9 그림자) 일부, 이메일 하단 잘림(c96 케니) — 기존 잔여.
- strmap 오배치 스캔: c149·c162·c64·c90·c165 등 비순차 점프(대부분 NDS/PSP 개수차, 개별검증 필요).
- ★**폰트 파이프라인을 다시 돌릴 땐 §3의 함정 4종을 반드시 확인**(재배정만으로 터짐).

### 빌드 파이프라인 (폰트 안 바꾸면 repack만)
```
py repack_expand_final.py --apply --with149   # → gtactw_test_149expand.nds
py verify_expand.py                            # 149제외 일치(override 있으면 그만큼 불일치 정상)
py fix_leadcolor.py gtactw_test_149expand.nds
py release.py "요약"                            # → GTACTW_KR_v1.2.NN.nds, 직전본 backups/
```
폰트 바꾸면: nds_full_kr → title_kr_patch → fix_ye_branches → ascii_dalmoori → fix_ae_spacing → fix_baseline_norm → fix_overlay_col0 → repack (인수인계_전면감수_NDS번역.md §7).
