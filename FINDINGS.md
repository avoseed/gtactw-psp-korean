# GTA:CTW (JP) — live RE findings (render loop + cmap)

Captured via DeSmuME Lua trap (`ctw_trap_auto.lua`) + capstone disasm (`rd.py`),
validated against live RAM (`ctw_cmap_probe.lua`). ARM9 main is **ARM mode**, base 0x02000000.

## Dialogue glyph renderer (the "render loop")
Family of **height-specialized 4bpp transpose blitters** in ARM9 main, ~0x02000C80–0x020015F4:
- 8-row (full height, dialogue): inner load `ldrb r1,[fp],#1` @**0x02000D64** (logged PC 0x02000D6C, r15=instr+8). Dominant: 2245 reads during intro dialogue.
- 6-row @~0x020013xx, 4-row @~0x02000F18 / 0x020010xx, 2-row @~0x0200155C. (dispatch by glyph height)

Algorithm per glyph:
- read cmap rec, set glyph ptr `fp`, set column count `lr[31:24]=width-1`.
- loop over `width` columns: `ldrb`/`ldrh` one column (1 byte = 8 vertical pixels),
  distribute its 8 bits into 8 row-registers r2..r9, packing **4 bits per column** (`add rN,sl,rN,lsr#4` / `roreq`).
- every 8 columns: `stmeq ip!,{r2-r9}` writes an 8x8 4bpp tile (32B) and advances; partial tail flushed at end.
=> **read/pack is column-1:1**; no 5,6,7 drop here. The RULER-observed {5,6,7} drop must be a
downstream 4bpp-tile -> dialogue-band copy/scale (not yet traced).

## cmap (code -> glyph)  [SOLVED]
At 0x02000CD8: `ldr r0,[r1, code, lsl #2]` where `r1 = *(0x02000C60)` (runtime global).
- `rec = table[code & 0x3FFF]` = `(offset<<16) | (flags<<8) | width`
- glyph pixels at `tableBase + offset`; `width = rec & 0xff`; flags: 0x100/0x200 select byte/halfword column packing.
- Runtime table base observed = 0x023A6BA4 (font blob in EWRAM; built at load — absent from ROM, which is why static search failed).
- Validated: all 17 known codes resolve with width 9/10, flag 0x02. e.g. 0x4153->off0x29E4 w10; 0x44CD->off0x539C w10.
- NOTE: runtime offsets != ROM gtafontjp offsets (load-time repack; not a constant shift).

## How it was found
Boot ROM -> `ctw_trap_auto.lua` (auto-mash A to reach intro dialogue) -> read-watch on glyph-pixel
region logs the reading PC -> `analyze_log.py`/`rd.py` map PC->ARM9 function -> capstone disasm.

---

# METHODOLOGY §7 진행 산출물 (2026-06-29)

## §7-1 라운드트립 하네스 [L1 PASS] — `gxt_roundtrip.py`
- **L1 (코덱 무손실)**: DS_GXT 서브파일 **214/214 PASS, mismatch=0**. decode→encode 바이트동일.
  → 텍스트 교체의 전제(코덱 무손실) **증명 완료**. 수정 착수 가능.
- **L0 (ndspy 전체 ROM 재저장)**: MISMATCH — rebuilt 121,351,368 B vs 원본 134,217,728 B
  (ndspy가 말단 패딩 ~12.8MB 절삭 + 헤더/CRC 11바이트). **예상된 결과, 무관**:
  빌드법은 in-place 바이트 패치(크기·FAT·헤더 보존)이므로 L0 우회. ndspy 전체 재패킹은 사용 안 함.
- 증명: L1 무손실. 미증명/폐기: L0는 추구 안 함(in-place로 대체).

## §7-2 최소 가시성 PoC — 빌드 [DONE] / 라이브 확인 [PENDING] — `kr_poc.py`
- `python kr_poc.py one 470 가` → `gtactw_jp_KRPOC2.nds` (134,217,728 B, 크기 보존).
- **클린 in-place 검증**: 원본 대비 차이 = font off `0x79ef88` 의 **글리프 10바이트 영역만**
  (9바이트 변경 + DROP 컬럼 1바이트가 우연히 기존 0x00). 128MB 중 그 외 0바이트 변경.
  → 빌드 레벨 인코딩 운반 안전 **증명**.
- '가' 컬럼 패턴(survivors {0,1,2,3,4,8,9}): `20 13 0b 02 00 00 00 00 ff 08`.
- **미증명(PENDING)**: 실제 대사 화면 픽셀 도달은 DeSmuME GUI 1회 확인 필요(아래 병목).

## §7-2 보강 렌더 시뮬레이터 [DONE] — `render_sim.py`
- 라이브 에뮬레이터 없이 확정 가로변환({5,6,7}드롭, +5 빈칸, 세로1:1)을 패치 ROM 바이트에 적용.
- 출력 `render_slot470.png`: 화면 도달 모습 = `20 13 0b 02 00 00 ff 08` (8열), '가' 자형 식별 가능.
  ㄱ(좌)+ㅏ(우 세로획) 사이 +5 빈칸 갭 = 가독성 병목(§7-4가 해결 대상).
- 위상: 확정 변환의 **충실한 시뮬레이션**(예측). live-hardware 증명 아님.

## §7-3 인코딩 운반 게이트 [PASS] — `carriage_gate.py`
런타임 룩업 `table[code & 0x3FFF]` 기준 정적 분석 (cmap_full.bin 16384 슬롯, 전 코퍼스 214 sub/7257 str):
- **newline 0x000a**: cmap 슬롯 free인데 코퍼스 3640회 등장 → 엔진이 마스크 룩업 **이전에 가로챔**. 충돌 없음.
- **control 0xFFxx**: 코퍼스에 5종만(0xFF00/03/06/09/0C, 5672회). 0xFF00이 슬롯 0x3F00 글리프를
  렌더하지 않음 → 제어코드도 룩업 이전 가로챔. 보존 안전. **신설 한글 코드는 0xFFxx 영역 회피**.
- **마스크 alias**: 15 슬롯이 0x00xx↔0x80xx 쌍 → bit 0x8000 = 스타일 플래그(같은 글리프 의도).
  → 신설 코드는 **하위 14비트가 모든 라이브 코드와 유일**해야 함(이미 반영해 집계).
- **예산**: JP 글리프 무손상 신설 안전 슬롯 = **1379개** (최대 연속 0x3BE7..0x3C36 80슬롯).
  KSX1001 상용 2350자엔 부족하나, JP 코드는 한국어 GXT에서 미참조 시 슬롯 재활용 가능(실예산 훨씬 큼) → §7-5 글리프예산에서 정밀산정.
- 판정: 신설 코드 운반 경로 **충돌 없음(PASS)**. 규칙: 0x000a/0xFFxx 회피 + 하위14비트 유일 + 미참조 JP슬롯 우선.

## 승격할 지식 (이 단계 확정)
- 코덱 무손실(L1) — 텍스트 교체 안전. 빌드는 in-place만(L0 우회).
- cmap 신설 규칙: 코드 ∉ {0x000a, 0xFF00..0xFFFF}, (code & 0x3FFF) 유일, 미참조 JP슬롯 재활용.
- 화면 가로변환 폭10 = [s0,s1,s2,s3,s4, blank, s8, s9] (render_sim에 코드화).

## §7-2 글리프 품질 개선 — 수작업 설계 전환 [DONE] — `krglyph.py`
- 피드백(사용자): TTF 자동축소 '가'는 ㄱ이 끊겨 불명확(가독성↓).
- 전환: **화면 8열 ASCII 아트로 직접 설계 → 살아남는 src 컬럼 역매핑** (x5 강제빈칸 제약 내장).
  역매핑: 화면 x0..4=src0..4, x6=src8, x7=src9, src5,6,7=0.
- '가' 재설계: ㄱ=연결된 Γ(상단 x0-4 + x4 수직강하 r1-4), ㅏ=x7 전체수직 + x6 가지(r2), x5 갭.
  src(10)=`01 01 01 01 1f 00 00 00 04 ff`, screen(8)=`01 01 01 01 1f 00 04 ff`.
- render_sim 역검증: ROM 바이트 → 정방향 변환 = 설계와 일치(역매핑 정확).
- 교훈(승격): **8px 한글은 TTF 자동축소 금지, 수작업 설계 필수**(획 연결성 유지). [[hangul-glyph-handdesign]]

## 승격 안 할 임시물
- `gtactw_jp_KRPOC2.nds`(단발 PoC 빌드), `render_slot470.png`/`render_glyph_가.png`(예측 미리보기), 실험 슬롯 470.

## §7-4 정적 추적 시도 [EXHAUSTED — 동적 BP 필요] (2026-06-29)
앵커=블리터(0x02000D64, ARM). 두 정적 경로 모두 막힘:
- **직접 BL 호출자 추적(`callers.py`)**: 블리터 패밀리(0x02000C00–0x020015F4)로 들어오는 ARM BL **0건**.
  → 블리터는 **간접 디스패치(글리프 높이별 함수 포인터)** 로 호출 → 정적 호출자 추적 불가(방법론 예측).
- **컬럼-드롭 idiom 스캔(`disasm.py scan`)**: 최상위 arm9 후보 0x02142730 디스어셈블 →
  cmp r0,#7/#8/#9 = **토큰 파서 디스패치**(ldrh+2/+4 u16 필드), 밴드 복사 아님. 기각.
  나머지 후보(ov001 등)도 범용 cmp 상수 오탐 가능성 높음.
- 결론: 밴드 복사/스케일 루프는 정적으로 특정 불가. **`ctw_band_trap.lua` 동적 쓰기-BP가 유일 경로**
  (대사밴드 쓰기 PC 로깅 → `analyze_log.py` → 지배 writer = 복사 루프). 에뮬레이터 필요.
- 폐기한 가정: "static capstone으로 드롭 명령 특정 가능" → 간접 디스패치로 반증됨.

## §7-2 라이브 데이터경로 [PROVEN] (2026-06-29, 사용자 라이브 캡처)
사용자가 패치 ROM을 DeSmuME 실구동 → 인트로 대사 밴드에 **우리 한글 글리프 바이트가 도달**(형태 변형 확인).
- 증명: cmap→글리프슬롯→블리터→하단화면 **전 경로가 우리 픽셀을 운반함**(데이터 경로 무결).
- 미증명(차단): 가독성 — 화면 출력이 정확히 `{5,6,7}` 드롭 시뮬레이션과 일치(달무리 자형 양호하나 가운데 3컬럼 손실로 판별 불가).
- 결론: **글리프/폰트 문제 아님. §7-4 드롭 제거가 가독성의 유일 차단요인**으로 최종 확정. 폰트 파이프라인은 정상.

## §7-4 심층 RE 결과 — 드롭은 OBJ 스프라이트 표시 계층 (2026-06-29~30, 라이브 트랩 다수)
동적 트랩(`ctw_band_trap2`/`ctw_dataflow`/`ctw_oam` + `analyze_shot2`)으로 대사 렌더 경로 완전 추적:

**파이프라인 (확정):**
1. 문자열 렌더 함수 0x02000C80~0x02000E80 (ARM): 각 글자 cmap 조회→글리프를 **8x8 4bpp 타일로 1:1 패킹**.
   blitter 내부 0x02000D64 `ldrb r1,[fp],#1`, 8컬럼마다 `stmeq ip!,{r2-r9}` 타일 flush. **드롭 없음**(컬럼 1:1).
   런타임 폰트 @0x023A6C20, 타일 출력버퍼(r12) ~0x023B7440.
2. memcpy 0x02137914 (ARM, 32B 블록복사 1:1): 타일버퍼 → **OBJ VRAM**. 관측: src=0x023B8140 → **dest=0x0661B800** cnt=0x60.
3. 표시: **하단화면 OBJ 스프라이트 6개, 각 32×16px, y=162, 자간 32px** (x=39,71,103,135,167,199), pal=0, tile 880~894.
   OBJ tile boundary = **128B** (tile 880×128 = 0x1B800 = memcpy dest와 일치).

**결론:** blitter도 memcpy도 1:1 → **VRAM엔 온전한 글자**가 들어감. `{5,6,7}` 단편화(width-8 solid→5컬럼 실측,
width-10→[0-4,갭,8,9])는 **타일→스프라이트 표시 매핑**에서 발생. 워크어라운드 전부 실패:
- width=8 단일타일: 여전히 5컬럼 (드롭 회피 못함).
- 2셀 렌더(좌4+우4): 글자로 안 모임 (자간/배치가 예측대로 안 됨).
→ **어떤 글리프 데이터 트릭으로도 못 피함. 표시계층(스프라이트 타일배열/매핑) 명령을 고쳐야만 해결.**

**막힌 지점(정적 한계):** 단편화를 일으키는 정확한 명령을 정적으로 특정 불가 —
문자열렌더 호출자는 간접 디스패치, memcpy 호출자 단서(r3)는 데이터였음, idiom 스캔은 오탐.
**남은 유일 경로 = 디버거로 표시루틴 single-step** (타일→스프라이트 매핑/자간 산출을 실행 추적).
DeSmuME 0.9.13 릴리스는 GDB 스텁(`--arm9gdb`) 미포함, Lua CLI 자동실행 없음 → 현 도구로는 불가.
재개 시: **melonDS GDB 스텁** 또는 **no$gba** 또는 **DeSmuME 디버그 빌드**로 0x02000C80 실행BP→단계실행,
타일 dest/자간 산출 명령 특정 → in-place 패치 → `dalmoori_extract.py build` 재투입.

**준비 완료:** 드롭만 풀리면 `gtactw_jp_DALMOORI.nds`(달무리 8px 전폭)가 즉시 또렷한 한글로 표시됨(시뮬레이션 검증).

## 현재 병목 (에뮬레이터 게이트)
DeSmuME 0.9.13 CLI Lua 자동실행 없음 + 데스크톱 접근 불가(2026-06-29) → 아래 둘 다 대기:
- §7-2 라이브 가시성 확인: `gtactw_jp_KRPOC2.nds`(인트로 17자 패치 완료) 부팅 → `ctw_drive.lua` 자동 캡처.
- §7-4 가독성: `ctw_band_trap.lua` 동적 쓰기-BP → 복사 루프 특정 → in-place 패치.
데스크톱 복귀 시 위 2개가 즉시 실행 가능하도록 산출물 준비 완료. 그 전까지 글리프 품질은
{5,6,7} 드롭에 상한이 걸림(받침·가로모음 음절은 §7-4 전엔 근본적으로 깨짐).

## 글리프 소스 연구 & 달무리 파이프라인 [DONE] (2026-06-29)
외부 레퍼런스 조사 → `RESEARCH_small_hangul.md` (인용 10+). 확증:
- 8px 한글은 전용 픽셀폰트 1:1 이식만 가능(다운스케일 금지). 갈무리도 한글은 9px(Galmuri9)부터.
- ~7px 유효폭(5+갭+2)엔 한글 불가 → **§7-4 드롭 제거가 물리적 선결조건**.
- 조합형 벌식(초성8/중성4/종성4) = 검증된 소형한글 기법(선택규칙 RESEARCH 문서에).

**채택: 달무리(Dalmoori) 8×8, Apache 2.0, 한글 11172/11184 전체.** (`fonts/dalmoori/dalmoori.ttf`)
- 추출 파이프라인 `dalmoori_extract.py`: TTF를 native 8px로 1:1 렌더 → 게임 글리프 포맷(1B/col).
  - 셀 보정: 행별 잉크 히스토그램으로 최적 8행창 자동(=행 1~8). top=1.
  - `preview` = 클린 vs {5,6,7}드롭 비교(PNG). `build` = 인트로 17자 전폭 1:1 → `gtactw_jp_DALMOORI.nds`.
- `gtactw_jp_DALMOORI.nds`: clean in-place(150B, 폰트영역 내, 크기보존). **§7-4 후에만 정상 표시**(현재 드롭으로 깨짐).
- 검증: 인트로 17자 native 8px 전부 가독(아버지가죽다쿠룽에서암살당한거였다). 드롭 적용 시 깨짐 실증.
- 승격 지식: 한글 글리프는 달무리 native 8px 이식(다운스케일·수작업 금지). [[hangul-glyph-handdesign]]
- 라이선스: Apache 2.0 → ROM 패치 재배포 OK, `fonts/dalmoori/LICENSE`+저작권 표기 유지.
- 승격 안 할 임시물: `gtactw_jp_DALMOORI.nds`(§7-4 후 재빌드 예정), 프리뷰 PNG들.

---

## §7-5 NDS 재개 (2026-07-04) — Ghidra 도입 + 정적 호출자 추적 최종 배제

이전 세션(§7-4) 이후 PSP 작업에서 확보한 **Ghidra 12.1.2**를 NDS ARM9에 적용해 재개.

### 신규 자산
- **ARM9 압축해제 RAM 이미지**: `nds_arm9_decompressed.bin` (ndspy `codeCompression.decompress`, base 0x02000000). 코드검증 OK (0x02000D64 = `0xe4db1001` ldrb r1,[fp],#1, FINDINGS와 일치).
- **Ghidra NDS 프로젝트**: `E:/tools/ghproj/CTW_NDS` (ARM:LE:32:v5 임포트+분석 완료). 스크립트 `E:/tools/ghidra_scripts/Nds*.java`.
- **전 오버레이 추출**: `nds_overlays/ov000~191_*.bin` (192개, ndspy). ram 0x21fe2e0(OV0-1)/0x2221780/0x2235860.

### Ghidra 디컴파일 확정 — 블리터 FUN_02000c80 (기존 capstone보다 명확)
- **비례폭 서브타일 글리프 패커**: `param_1 & 7` = 시작컬럼(x&7), (x&7)*4비트 로테이트로 타일 내 임의 x에 글리프 배치. `param_3,param_4,r4~r9` = 8행 누산기. cmap `*(DAT_02000c60 + (char & 0xffff3fff)*4)`, 글리프ptr = base+(rec>>0x10), 플래그 0x100/0x200=byte/halfword 패킹. **컬럼 1:1, 드롭 없음 재확인.**

### ★정적 호출자 추적 최종 배제 (§7-4 "동적 필요" 결론 확정)
- Ghidra 참조: 0x02000c80로의 참조 **0건**.
- ARM9 전체 + **오버레이 192개 전수**에서 워드 0x02000c80/0x02000f18/0x0200155c(블리터주소) **어디에도 없음**.
- → 블리터는 **주소가 저장되지 않은 계산된 분기/런타임 포인터**로 호출. 정적으로 호출자·표시(OAM)로직 특정 **불가 확정**. {5,6,7}드롭은 여전히 표시계층(OAM 스프라이트 매핑/자간).

### 남은 유일 경로 = 동적 트레이스 (도구 준비 완료)
- **melonDS 1.1** 다운로드·설치: `E:/tools/melonds/melonDS.exe` (GDB 스텁 내장).
- **다음 단계**: melonDS Config→Emu settings→**GDB 스텁 켜기(ARM9 :3333) + JIT off** → DALMOORI ROM 부팅 → **파이썬 ARM GDB RSP 클라이언트**(PSP의 wslib.py처럼 구현)로 블리터 0x02000c80 실행BP → 히트시 **LR/스택 = 호출자**(로드된 오버레이) 읽기 → 그 오버레이 Ghidra 로드·디컴파일 → 자간/OAM 산출 명령 특정 → in-place 패치 → `dalmoori_extract.py build` 재투입.
- OAM 참조 오버레이 후보(mem_7000000): OV73,87,88,106,112,114,145,148,153,154,168,170,172,173,176,190.

### §7-5b 동적 트레이스 시도 — melonDS GDB 스텁 버그 (2026-07-04)
- **ARM GDB RSP 클라이언트 구현 완료**: `nds_gdb.py` (PSP wslib.py의 NDS판; interrupt/read_regs/read_mem/add_bp/cont/step). 작동준비.
- **melonDS 1.1 설정**: TOML `[JIT] Enable=false` + `[Instance0.Gdb] Enabled=true` + `[Instance0.Gdb.ARM9] Port=3333, BreakOnStartup=true`. 포트 3333/3334 LISTENING 확인.
- **★블로커: melonDS 1.1 GDB 스텁이 모든 TCP 연결을 즉시 닫음.** 내 파이썬 클라 + **실제 arm-none-eabi-gdb 둘 다 "Target disconnected"** = 에뮬레이터 빌드 버그(strings에 `[GDB] winsock could not be initialized` 존재). 설정은 정확. 이 melonDS 빌드 자체 문제.
- **대안 준비**: `ctw_blitcaller.lua` (DeSmuME 0.9.13 Lua, `memory.registerexec(0x02000C80)`→호출자 LR/스택 로깅→blitcaller_log.txt). 이전 세션서 DeSmuME Lua는 검증됨.
- **다음 (하이브리드)**: ①DeSmuME GUI로 ctw_blitcaller.lua 실행→대사화면 진행→블리터 **호출자 오버레이 PC 획득** ②그 오버레이(nds_overlays/ovNNN)를 Ghidra 로드(base=해당 ramAddr)·디컴파일→자간전진/OAM 스프라이트 셋업 로직 특정→{5,6,7}드롭 명령 확정→in-place 패치. **or** 다른 GDB지원 NDS에뮬(no$gba, melonDS 타버전) 확보 후 nds_gdb.py 재사용.

### §7-5c ★동적 디버거 돌파 — melonDS 1.0 GDB + arm-gdb 헤드리스 (2026-07-04)
**이전 세션의 근본 블로커("작동하는 NDS 디버거 없음")를 해결.**
- **melonDS 버전별 GDB 스텁**: 0.9.5=**GDB 없음**(1.0부터 추가), **1.1=버그**(모든 연결 즉시 닫음, arm-gdb로도 재현), **1.0=작동!** (E:/tools/melonds10). 설정: `melonDS.toml` `[JIT] Enable=false`+`[Instance0.Gdb] Enabled=true`+`[Instance0.Gdb.ARM9] Port=3333`. 포트 3333(ARM9)/3334(ARM7).
- **arm-none-eabi-gdb로 헤드리스 트레이스**(GUI 불필요! 소켓만): `arm-none-eabi-gdb -batch -x script.gdb`, `target remote 127.0.0.1:3333`, `break *addr`/`continue`/`dump binary memory`/레지스터. `nds_gdb.py`(파이썬 RSP)는 재접속 시 스텁 flaky — **arm-gdb 배치가 안정적**. 실행: `melonDS.exe <rom>` 자동부팅.
- **★블리터 호출자 = 레이아웃 함수 0x020064fc (THUMB, 메인 ARM9)**. 동적 캡처(LR=0x0200653f 홀수=Thumb). 정적 참조 0건이었던 이유=간접호출. 블리터 실제진입=**0x02000c68**(0x02000c80은 내부). 높이별 디스패치: h0→blx 0x2000c68+0x2000e84, h2→0x20012f8+0x20014d8, h4→0x2000fcc+0x2001164.
- **레이아웃 동작(트레이스 확인)**: 각 글리프를 **버퍼 r5(0x02378240)와 r5+r6(r6=0x60=96B) 두 곳에 렌더**(메인/서브화면 등 이중버퍼). r0=char ptr(0x0217222c), r7=글리프소스. cmap `rec=*(DAT_02000c60+(char&0xffff3fff)*4)`, width=rec&0xff, off=rec>>0x10, 플래그0x100/0x200. **블리터 1:1 재확인 → 드롭은 OAM 표시계층**(FINDINGS §7-4 결론 유지).
- **OAM 덤프 능력 확립**: arm-gdb `dump binary memory oam.bin 0x07000000 0x07000800`(메인+서브). 디코더=파이썬(어파인매트릭스/크기/타일). MOSAIC=0. 단 **부팅화면엔 텍스트 OBJ 스프라이트 없음**(대사만 OBJ). 
- **남은 단계(입력 필요)**: 대사 화면 도달 → OAM 덤프 → 스프라이트 타일→화면 매핑/자간/어파인 디코드 → {5,6,7}드롭 명령 확정 → in-place 패치 → dalmoori 재빌드. **대사 도달엔 A버튼 입력 필요**(인트로가 입력대기; ctw_trap_auto.lua식 자동매시). 현 스케줄실행은 computer-use 승인 불가라 입력 막힘 → **인터랙티브 세션에서 대사 도달 후 OAM 덤프가 다음 액션.** 도구 전부 작동확인.

### §7-5d OAM 라이브 덤프 성공 + 입력게이트 (2026-07-04)
- **arm-gdb로 라이브 OAM 덤프 성공**: 타이틀/메뉴 화면서 서브OAM 26 스프라이트 확보(메인0). 어파인 없음(aff=0), MOSAIC=0.
- **★이중렌더가 OAM에도 확인**: 다수 스프라이트가 **x와 x+1에 중복**(tile856@x10,11 / tile860@x40,41 / tile832@x16,17 / tile880@x80,81). = 레이아웃함수 0x020064fc의 2회렌더(버퍼r5+r5·0x60)가 표시레벨서 볼드/섀도로 나타남.
- **한계**: ①{5,6,7}드롭은 **인트로 대사 밴드(6스프라이트 32×16 @y162)** 특정 — 타이틀엔 없음. 대사도달=A버튼(인트로 입력대기). 현 스케줄실행=computer-use 승인불가→입력막힘. ②melonDS 1.0 스텁이 **대용량(128KB) dump에 packet error** — 소용량(≤수KB) 덤프·레지스터·BP는 안정.
- **인터랙티브 세션 재개절차(전부 검증됨)**: ①melonDS 1.0(E:/tools/melonds10) + gtactw_jp_DALMOORI.nds 부팅 ②computer-use로 New Game→인트로 대사 도달(A매시) ③arm-gdb `dump binary memory oam.bin 0x07000000 0x07000800`(2KB, 안정) + 소용량 OBJVRAM청크 ④파이썬 디코더로 대사스프라이트 타일→화면 매핑 분석→{5,6,7}드롭 명령(자간/타일스트라이드/어파인) 확정 ⑤in-place 패치→dalmoori 재빌드. 스크립트: r6.gdb/oam4.gdb, nds_gdb.py, ctw_oam2.lua.

### §7-5e ★전체 텍스트렌더 콜체인 동적 규명 (2026-07-04, melonDS 1.0 GDB)
입력 없이도 타이틀/메뉴 텍스트가 같은 시스템을 쓰므로 arm-gdb 실행BP+LR로 전 체인 특정:
```
입력폴링 0x021375xx (KEYINPUT 0x04000130 읽기, 게임이 여기서 입력대기)
  → 텍스트렌더러 0x02006d36 (Thumb; r0=출력구조체0x027e3190, r1=문자열0x0217222c, r2=버퍼0x027e31ec, r3=dest0x0237e468)
    → 오케스트레이터 0x02006638 (Thumb; 정렬 좌/중/우[flag 0x0000/0x4000/0x8000], 문자열루프, cmap width, 타일컬럼 경계체크)
      → 글리프레이아웃 0x020064fc (Thumb; 글리프당 버퍼 r5·r5+0x60 2회렌더, 높이디스패치)
        → 블리터 0x02000c68 (ARM; 컬럼 1:1 패킹, stmeq 8컬럼=8x8 4bpp타일 32B) — 드롭없음 재확인
```
- **입력주입 불가 확정**: KEYINPUT(0x04000130) GDB write 안먹힘(하드웨어백드, 프론트엔드 덮음), rwatch 미발화. computer-use=스케줄실행 승인불가. → **대사도달엔 인터랙티브 입력 필수.**
- **드롭 유력단서(§7-4 재확인)**: memcpy 0x02137914가 글리프당 **96바이트(=3타일)** 를 OBJ VRAM에 복사, 그러나 **DISPCNT sub=0x211a10 → OBJ 1D매핑 타일경계=128바이트**(bit4=1, bit20-21=2 → 32<<2). **96 vs 128 = 32바이트(1타일=8컬럼) 갭** = {5,6,7}드롭의 표시계층 원인 후보. (대사 OAM 덤프로 확정 필요.)
- **인터랙티브 재개 즉시절차**: melonDS 1.0 부팅→computer-use A매시로 대사도달→`dump binary memory oam.bin 0x07000000 0x07000800`(2KB) + OBJ VRAM 소청크→96/128 매핑·스프라이트 타일번호 확인→드롭명령(memcpy cnt or OAM 타일할당) 확정→패치. 스크립트 orch.gdb/orch2.gdb/oam4.gdb/keyfmt.gdb.

---

## §7-6 ★★★ §7-4 최종 해결 — "컬럼 드롭"은 존재하지 않음 (2026-07-05, computer-use + melonDS 1.0 GDB 라이브)

이 세션에서 대사 화면에 실제로 도달(슬롯2 세이브스테이트 로드)해 OAM/OBJ-VRAM/글리프소스를
라이브로 떠서 §7-4를 **완전히 규명·수정·검증**. 결론: **{5,6,7} 컬럼 드롭은 애초에 존재하지 않았다.**

### 실기 덤프로 드롭 부재 증명
- **대사 도달**: DeSmuME 아닌 melonDS 1.0 + `gtactw_jp.ml2`(슬롯2, 인트로 비행기 컷신). F2로 로드→arm-gdb/nds_gdb 단일연결로 OAM(0x07000000) + OBJ VRAM(0x06600000) + 글리프소스 덤프.
- **OAM 확정**: 대사밴드 = **서브(엔진B) OBJ**. 텍스트 스프라이트 = 64×32(shape1,size3) 또는 32×16, y=162, pal0/9, prio0. 타일 704~952 영역. 어파인 없음(aff=0, PA=0x100 정배율), MOSAIC=0, hflip=0. **가로스케일 없음 → 드롭원인 아님.**
- **★solid 프로브(결정타)**: 런타임 폰트 글리프 비트맵을 전부 `0xFF`로 채우고(`solid_probe.py`) 대사 렌더 → VRAM 스프라이트가 **컬럼 손실 없이 꽉 찬 solid 블록**으로 표시(`band_solid.png`에 온전한 일본어). **드롭이 있었다면 5,6,7 컬럼이 비어야 하나 완전히 참.** → 표시계층 드롭 **부재 확정**.
- **★한글 라이브 주입**: dalmoori 8px 한글을 런타임 폰트에 주입→대사가 **풀폭(모든 8컬럼) 한글**로 또렷이 렌더(`kr_pages.png`, 실기 스크린샷). 받침·가로모음 온전.

### 블리터 재해석 — 대사 글리프는 1bpp (2bpp 아님)
- 블리터 0x02000c68 정밀 디스어셈블: `tst r0,#0x100; bne 0x2000d88`(halfword 경로) / `tst r0,#0x200; ldrbeq`(위상조정). 실제 픽셀로드 = **0x2000d64 `ldrb r1,[fp],#1` = 컬럼당 1바이트(1bpp)**.
- 레코드 flag byte `0x02` = 워드 `0x200` = **1bpp**(위상 스킵), `0x100`이 halfword(2bpp) 경로. 즉 **대사폰트=1bpp, 1 byte/col, bit y=row y** — kr_poc/dalmoori의 원래 인코딩이 맞았음.

### ★진짜 버그 = 글리프 쓰기주소 0x7c 오프셋
- **런타임 대사폰트 ROM 소스 = cmapbase = fa − 0x7c**. 블리터 glyphptr = `cmapbase + off`. (fa=0x0079be00=헤더 0200fd06, cmapbase=0x0079bd84.)
- 실기 검증: `raw[cmapbase+off]` 의 ROM 바이트가 **런타임 글리프와 정확히 일치**(い=`7e8000c0…`, え=`04040202…` MATCH). 시그니처 `7e8000c0`가 ROM 0x0079e0f0 = cmapbase+0x236c 에서 발견돼 base 확정.
- **kr_poc/이전 dalmoori는 글리프를 `fa+off` 에 기록** = **cmapbase+off 보다 0x7c(124B) 높은 위치** → 매 글리프가 엉뚱한 슬롯을 덮어써 화면엔 "형태 변형"(파편)으로 나타남. **이 0x7c 오프셋이 §7-2의 "형태 변형"과 §7-4 "드롭"으로 오진된 현상의 진짜 원인.**

### 수정 & 검증
- `dalmoori_extract.py build`에 `BITMAP_BASE_BIAS=-0x7c` 추가 → `raw[fa-0x7c+off]` 기록. 재빌드 → `gtactw_jp_DALMOORI.nds`.
- **전파 검증(실기 GDB)**: 부팅한 DALMOORI ROM의 런타임 폰트를 읽으니 패치 슬롯이 **dalmoori 한글로 정확히 로드**됨(아/버/죽/가 풀폭 확인, `prop_check.py`). ROM→런타임 전파 정상.

### 남은 작업 (§7-4와 무관, 번역-통합 계층)
- 인트로 **화면 표시**를 한글로 만들려면 인트로가 쓰는 **실제 문자코드→한글** 위치매핑 필요. kr_poc의 `INTRO` 슬롯목록은 실제 인트로 코드(예: 라인1 "親父が死んだ… クーロンで暗殺された")와 불일치(추정치). 이는 GXT 스크립트 번역/코드매핑 작업으로, 렌더링·드롭 규명과 별개.
- **도구/방법 확립**: 블리터 BP로 실제 코드 포착(`cap_line1.py`), 코드→한글 매핑 주입(`inject_known.py`는 슬롯2 대사에서 풀폭 한글 실기표시 성공). 이 매핑을 인트로 전 라인에 적용→ROM 슬롯 패치하면 완결.
- **melonDS 1.0 GDB 스텁 주의**: 반복 TCP 연결 시 스텁 사망(프롬프트 기록과 일치). 세션당 **단일 연결** 권장. halt 후 반드시 `c`(continue) 보내야 에뮬 재개(안 하면 화면 프리즈).

## §7-7 ★ NDS 인트로 한글 실기 렌더 성공 — 엔드투엔드 파이프라인 완결 (2026-07-05)

§7-6(드롭 없음, 글리프쓰기 cmapbase=fa-0x7c) 수정 위에 **번역-통합 파이프라인을 붙여 인트로가 실기에서 한글로 재생**됨을 확인.

### 파이프라인 (`nds_intro_kr.py`)
- **GXT 위치**: NDS의 GXT 컨테이너는 jp/ROM.WAD(압축해제본)와 오프셋/코드가 다름. NDS 파일 직접 스캔으로 인트로 컨테이너 = **0x007ed200**(nstr89) 특정. 코드가 실기 실측(inject_known)과 일치. 다음 컨테이너 0x7ee800 → 용량 5632B.
- **번역 재사용**: `translations.json['36']`(PSP 작업의 한글 번역 89문장)을 그대로 사용. 문자열 인덱스는 JP/NDS 공통.
- **음절→폰트슬롯 배정**: 본문 고유음절 347개를 width10 rec-index에 배정(이름/ASCII/제어 슬롯 제외). GXT 코드=`0x4000|idx`, rec=`cmapbase+idx*4`, 글리프=`cmapbase+off`.
- **재인코딩**: 각 문자열 = `ff0c ff00`(마커) + `20 0a` + 본문코드(한글=0x4000|idx, ASCII구두점=raw). **화자명 코드(4153 119 16b) 제거로 89×3코드 절약** → 5296B(≤5632, 무재배치 in-place).
- **글리프 페인트**: dalmoori 8px 1bpp를 배정 슬롯 off에 기록.
- 산출: `gtactw_jp_KRINTRO.nds`.

### 검증
- **오프라인**: 빌드 ROM의 폰트/컨테이너 바이트만으로 인트로 재구성 → 89문장 또렷한 한글("아버지가 돌아가셨다. 카오룽에서 살해당하셨지." 등). scratchpad/intro_kr_render.png.
- **★실기**: melonDS 1.0 부팅→New Game→인트로 컷신이 **네이티브 한글로 재생**("아버지는 늘 말씀하셨어. 갱스터의 삶은 보스라도 짧을 수 있다고." / "사실 아버지는 다른 신을 섬기고 있었지…"). 컬럼드롭 없이 풀폭. 오프라인 렌더와 일치.

### 알려진 부작용(의도된 중간상태)
- 347개 폰트 슬롯을 한글로 repaint → 그 슬롯을 공유하는 **다른 초반 텍스트(오토세이브 다이얼로그·슬롯라벨)가 부분 깨짐**. 전 게임 번역 시 모든 글리프가 일관 한글화되어 해소. 인트로 데모 목적엔 무해(기능 정상).
- 구두점(.)이 JP 폰트 네이티브 글리프라 형태 약간 상이(가독 무해).

### 남은 작업 (전체 패치)
1. 전 208 컨테이너 번역(translations.json 대부분 확보) → 전 게임 고유음절(~1000-1500, 폰트 1789슬롯 내 수용) 전역 배정표.
2. 컨테이너별 재인코딩 + 용량초과분 ROM.WAD 재배치([[ctw-relocation-wadsize-bug]] 인프라).
3. 전 음절 dalmoori 글리프 페인트 → 일관 한글(부작용 해소).

## §7-8 ★ NDS 전체 한글화(in-place) 실기 부팅·플레이 성공 (2026-07-05)

§7-7(인트로) 파이프라인을 **전 컨테이너로 확장** → 전체 게임이 한글로 부팅·플레이됨(실기 검증).

### 컨테이너 매핑 (`nds_map_containers.py` → `nds_container_map.json`)
- **문제**: jp/ROM.WAD(번역 추출원)와 NDS 임베드 GXT가 **코드 테이블이 완전히 다름**(구두점도 0x157 vs 0x170 등). 스켈레톤/길이 지문 매칭 실패.
- **해법**: **nstr 시퀀스 LCS 정렬**(NDS 196 vs json 208, 12개는 NDS에 없음). 175/208 매핑. 컨테이너 내부는 문자열 인덱스로 대응(원본 메시지는 버리므로 길이차 무관). 인트로 json36→NDS 0x7ed200 정확.

### 전체 빌더 (`nds_full_kr.py`)
- **전역 음절 배정**: 전 매핑 컨테이너의 고유음절 **1058개**를 width10 폰트슬롯(1523개 가용)에 배정. dalmoori 8px 1bpp를 cmapbase+off에 페인트.
- **제어코드 보존**: `<XXXX>`→코드, 한글→0x4000|slot, ASCII→raw. **초기 버전이 제어코드를 스트립해 부팅 hang** → 태그 보존으로 수정.
- **★용량 버그(부팅 hang 진짜 원인)**: 용량을 매핑된 175개 간격으로 계산 → 사이 낀 **미매핑 컨테이너를 덮어써 손상**. **수정: 파일순서상 다음 DS_GXT(전체 196개 기준)까지가 용량.** 이후 정상 부팅.
- **트림**: in-place 초과분(30컨테이너)은 최장 문자열 끝의 **비제어 코드부터** 제거해 수용(재배치 회피).

### 검증
- **오프라인**: 빌드 ROM에서 인트로·미션 컨테이너 렌더 → 또렷한 한글("빠른 차량을 찾아 출발", "이 레이스에 참가하려면" 등).
- **★실기**: melonDS 1.0 부팅→R*로고→슬롯선택→**인트로 컷신 한글 재생**("아버지는 늘 말씀하셨어. 갱스터의 삶은 보스라도 짧을 수 있다고."). 메뉴 이동 정상.

### 남은 한계 (문서화)
1. **미매핑 33 컨테이너**(오토세이브 다이얼로그 등)는 원본 JP 코드 유지 → 리페인트된 슬롯 참조로 **깨져 보임**. → nstr-LCS 개선 or 컨테이너별 정밀 매칭 필요.
2. **트림 30 컨테이너**(~3358코드 손실): 긴 UI/대사 일부 잘림. → **ROM.WAD 컨테이너 재배치**로 무손실화(디렉터리 구조 RE 필요, [[ctw-relocation-wadsize-bug]] PSP 사례 참고).
3. 구두점 등 일부는 JP 폰트 네이티브 글리프.
- 산출: `gtactw_jp_KR.nds`(전체 in-place 한글, 부팅·스토리 플레이 가능).

## §7-9 매핑 개선: 196/196 컨테이너 정렬 + 부팅안전 (2026-07-05)

§7-8의 175→**195 컨테이너 번역**(json149 1개만 제외). 오토세이브 다이얼로그 등 이전 깨짐 텍스트가 한글로.

### 매핑 v4 (`nds_map_containers.py`)
- **nstr-LCS 앵커** + **gap 구간 순서보존 DP정렬**(nstr 근접도, 15%→45% 완화) + **강제 order 1:1** + nstr근접 폴백 → **196/196 NDS 컨테이너 매핑**.
- **컨테이너 내부 문자열 정렬**: json/NDS nstr 다르면(인코딩차) **길이수열 정렬 + 앵커 선형보간**으로 `strmap`(nds_si→json_si) 생성. 맵에 `nstr_json`,`strmap` 저장.

### ★부팅 hang 범인 = json149 (이분탐색 확정)
- 196 전체 번역 시 화이트스크린 hang. **이분탐색으로 json149(무기/아이템, 1391 vs NDS 1215)** 단독 범인 확정.
- 원인: strmap 오정렬(nstr 176 차이)이 **게임이 부팅초기 로드하는 무기데이터 문자열**을 엉뚱하게 채워 파서 hang. (구조는 정상 파싱되나 내용이 게임 기대와 불일치.)
- **해결**: json149만 원본 유지(`KR_SKIP=149` 기본). 나머지 195 번역·부팅OK. 무기명은 JP(리페인트로 깨짐) — task#2 재배치+정밀정렬로 복원 예정.

### 검증(실기)
- 부팅→R*로고→**오토세이브 다이얼로그 본문 한글**("오토세이브를 켠 채로 새 게임을 시작하면 진행 상황이 자동으로 저장됩니다…")→슬롯선택→**인트로 한글**("아버지가 돌아가셨다. 카오룽에서 살해당하셨지.").
- 잔여: 일부 버튼라벨/제목(注意)이 다른 문자열/스킵컨테이너 참조로 드리프트. json149 무기명 JP.

## §7-10 글리프 품질/폰트 조사 (2026-07-05, task#3)

**결론: 8px 제약에서 dalmoori가 최적이며 추출도 정확. 더 나은 폰트/타 방법 없음.**

### 폰트 비교(8px, 1byte/col 게임포맷)
- dalmoori(8px 전용) vs Galmuri9/11, neodgm 밀집음절 렌더 비교(`font_compare.py`).
- **dalmoori 최적**: 밀집음절(쨌/릴/밖/관/광) 가독. Galmuri9=약간 열등(가↔기 혼동), Galmuri11=8px서 뭉개짐(11px설계), neodgm=완전깨짐(16px설계). → **8px엔 dalmoori뿐.**

### 높이 한계 = 하드웨어
- 대사 블리터 높이모드: **h0=8px(0x2000c68, 8누산기/8행), h2=6px(0x20012f8, 6누산기), h4=?**. h0(8px)가 최대. **16px 한글 렌더 경로 없음** → 더 큰 글자는 대사렌더 전면 교체 필요(고위험, 범위외).

### 추출 정확성 확인
- dalmoori 네이티브 ppem = **size 8**(gray비율 0.227, 인접크기 0.6~0.97 대비 최저; ink높이 정확히 8px). size16도 정렬(0.127)이나 대사는 8px.
- **글리프별 창 == 전역 창(top=1)**: 렌더오프셋(1,1)로 전 글리프 ink가 rows1-8 일관정렬 → 클리핑 없음. 현 `dalmoori_extract.cols_of`(measure_cell top=1) 이미 최적. 튜닝 여지 없음.

### 남은 가독성 레버(선택, 미적용)
- **이중렌더(볼드)**: 레이아웃 0x020064fc가 글리프를 버퍼 r5·r5+0x60 두 곳 렌더 + OAM서 x/x+1 중복(§7-5d) = 볼드/섀도. 오프라인(단일렌더)은 crisp, 화면(이중)은 다소 볼드. 볼드는 소형화면서 가독 도움일 수도(양날). 제거하려면 표시계층 코드패치(위험). → 사용자 선택 시 시도.

## §7-11 재배치 조사 (2026-07-05, task#2) — 해시 디렉터리, 스코프드 후속

**결론: 트림 손실 제거엔 ROM.WAD 컨테이너 재배치가 필요하나, 게임이 해시기반 디렉터리로
컨테이너를 찾아(단순 오프셋 테이블 없음) 안전한 재배치엔 디렉터리 크래킹이 필요. 고위험 대비
가치가 장문(이메일/편지) 꼬리 복원에 한정 → 작동 패치 보전 위해 미적용, 후속 과제로 문서화.**

### 트림 영향 정량(`trim_impact.py`)
- in-place 오버플로 = **35 컨테이너 / 11254B**. 대부분 **장문 텍스트**: json98(리얼리티뉴스 이메일, 문자열 323자), json95(스팸/파산 이메일 545자), json94(영수증), json96/92(편지) — 꼬리 잘림. 미션 라디오힌트("켄우스 창고에서" 등)는 경미.
- 스토리 대사(nstr100: json85/78/87/86)는 소폭 오버플로.

### WAD 디렉터리 조사
- ROM.WAD: FAT start=0x5ac200 size=0x484dc00. 컨테이너는 WAD-상대 오프셋 0x234400+ 에 직접 저장(무압축).
- **오프셋 테이블 부재**: 컨테이너 rel-offset이 연속 배열로 존재하지 않음(`find_offtable.py`: 연속런 0). → **해시기반 룩업**([[ctw-font-system-cracked]] Jenkins해시).
- 인트로 rel-offset 0x241000 참조 29곳(대부분 미정렬=우연). 정렬 후보 0x8a49ec/0x8ab1f0(뒤에 0). 단일 디렉터리 엔트리 특정·size필드 미확정 → 안전 갱신 불가.

### 재배치 후속 절차(권장)
1. ROM.WAD 해시 디렉터리 포맷 완전 해독(엔트리 {hash,offset,size?}, 버킷구조).
2. 컨테이너별 디렉터리 엔트리 특정 → 오버플로분을 WAD 여유공간/확장영역 재배치 → offset 갱신.
3. json149도 정밀 per-string 정렬로 복원(재배치와 별개, strmap 개선 필요).
- 현재: in-place 195/196 번역(트림 5627코드), json149 스킵. 부팅·플레이 정상.

## §7-12 공통 한글 NDS 폰트 조사·적용·비교 (2026-07-05)

사용자 관찰("한글 NDS 게임들이 공통 폰트 사용") 조사 → **공통 폰트 = Galmuri(갈무리) 계열**
(닌텐도 DS 본체/SW 폰트 기반, 2008 한식구 커뮤니티 '갈무리M' 유래; 한국닌텐도 공식=HY둥근고딕).

### 적용·비교 (`nds_full_kr.py` KR_FONT 환경변수로 폰트 교체 가능)
- **dalmoori @8px vs Galmuri9 @9px(잉크 8px)** 두 ROM 빌드·실기 부팅·동일 대사 비교.
- **높이 재확인**: 대사 블리터 h0=8px/h2=6px/**h4=4px** → 8px가 하드웨어 최대. Galmuri11/HY둥근고딕(12px+)은 재현 불가.
- **Galmuri9 잉크높이 = size9에서 정확히 8px** → 클리핑 없이 적재 가능(빌드도 size9).

### ★비교 결과
- **dalmoori**: 8px 네이티브 → **가/기(ㅏ↔ㅣ) 구분 명확**, 획 균일. "아버지가" 정확.
- **Galmuri9**: DS 계열 친숙한 형태이나 8px서 **ㅏ 모음 tick 약화 → 가/기 혼동**("아버지가"→"아버지기", "돌아가셨다"→"돌아기셨다"). 실기 오토세이브 다이얼로그는 둘 다 가독(가/기 케이스 적음).
- **결론**: 사용자 게임들이 Galmuri류로 잘 보이는 건 그 게임들이 **9~12px 렌더**이기 때문. **CTW 대사는 8px 하드락**이라 8px 네이티브 dalmoori가 정확도 우위. Galmuri9는 친숙하나 8px서 가/기 소프트닝 트레이드오프.
- 산출: `gtactw_jp_KR.nds`(dalmoori), `gtactw_jp_KR_galmuri9.nds`(비교용). 사용자 선택 가능.
