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
