# GTA: Chinatown Wars (NDS, Japan) — 한글 번역 프로젝트 핸드오프

> Claude Code 세션에 이 문서 + `fontlib.py` + `probes.py`를 넣고 시작.
> ROM: `Grand Theft Auto - Chinatown Wars (Japan).nds` (YGXJ, 134,217,728 B). 작업 디렉토리에 `gtactw_jp.nds`로 복사해 사용.

## 목표
대사 폰트에 한글을 넣고 한국어 GXT를 작성해 일본판을 한글화.

---

## 검증 완료 사실 (재현 가능)

### 폰트/구조
- NDS 헤더: ARM9 RAM base `0x02000000`, size 1,547,800. FAT offset = 헤더 `0x48`의 u32.
- `ROM.WAD` = file[194]. 카트리지 시작 `wad_s` = u32 @ `fat_off+194*8` = `0x5ac200`.
- `game.pak` = file[192] (38,657,234 B), `ROM.TOC` = file[193].
- **대사 폰트 = `gtafontjp.bin`** = ROM.WAD sub[1405], 카트리지 절대 `0x79be00` = `wad_s+0x1efc00`.
  - 헤더: u16 type=2, u16 numGlyphs=1789. 이어 1789×4B 레코드 `{u8 width, u8 flag, u16 offset}`.
  - 글리프 저장: **8px 높이, 1 byte/col, bit y = row y (lsb=top), stride=align(width,4)**.
  - 글리프 데이터 = `fontBase + record.offset` (offset은 헤더/레코드 포함 절대).
  - 글리프 순서 ≠ code−0x20 (한자/가나 혼재).
- 보조 폰트 `helv_16x16.bin` = sub[663], `wad_s+0x1f7000`, 16px "halves" 저장. **대사 폰트 아님**(편집해도 대사 불변).

### GXT 텍스트
- ROM.WAD 내 DS_GXT 서브파일 196개, 문자열 7257개.
- 포맷: `"DS_GXT"`(6B) + u16 numStrings(@6); 각 문자열 = u16 strLen + strLen×u16 symbol.
- newline=`0x000a`, control=`0xFFxx`, 생략부호 "..."=ASCII `0x2e 0x2e 0x2e`.
- **엔진 동작(EU 툴 bin.h)**: `glyph_index = char_code − 0x20` (EU 한정). **JP는 별도 cmap f(code)→index 사용** (비선형 테이블).

### 인트로 대사 = sub[1284] str[21]
원문 "親父が死んだ... クーロンで暗殺された。" (6글자 + "..." + 11글자).

**검증된 17개 (GXT code → glyph index) 쌍** (ROW 프로브 디코드 → 클린 렌더가 원본 픽셀과 일치하여 확정):
```
0x4153→780  0x0119→781  0x016b→167  0x40d4→470  0x40e2→238  0x00e8→187
0x41cb→253  0x40e6→326  0x44cd→315  0x40e0→321  0x40dc→194  0x40eb→565
0x40e4→342  0x419e→176  0x4177→231  0x40d0→186  0x0172→328
```

### 대사 렌더 가로 변환 (RULER 프로브로 확정)
글리프(폭 10) → 화면: src 컬럼 **{0,1,2,3,4,8,9}만 출력, {5,6,7} 누락**. 셀 위치 무관 일관.
- 화면 셀 내 위치: +0..+4 = src 0..4 (1:1), +5 = 빈칸, +6 = src8, +7 = src9.
- **세로는 1:1** (8행 보존).
- → 자동 다운스케일 한글은 받침/세로줄이 중간 컬럼(5-7)에 놓이면 사라짐. 이것이 가독성 병목.

---

## 검증된 도구·방법

### in-place 바이트 패치 (유일하게 안정적인 빌드법)
원본 ROM 읽기 → `fa = wad_s+0x1efc00` → 레코드/헤더/폭 **그대로**, **글리프 픽셀 바이트만** 덮어쓰기 → 128MB 저장. DeSmuME 부팅 확인. (ndspy 전체 WAD 재패킹은 iOS Delta/melonDS에서 화이트스크린 — 사용 금지.)

### ROW 프로브 (code→index 디코드, 검증됨)
세로 1:1을 이용해 인덱스를 **행 위치**로 인코딩. ROM 4개(ROW0..3), 각 글리프 col0=세로 구분선 + 나머지 = 단일 행 r 채움, r=(index>>(3k))&7. 화면에서 셀별 채워진 행 = 3비트. 4개 결합 = 12비트 인덱스. → GXT 문자열 구조와 대조해 f 추출. (`probes.py` 참조)

### 검증 방법
디코드한 인덱스로 폰트 글리프를 클린 렌더 → 원본 대사 화면 크롭과 픽셀 대조. 일치하면 인덱스·문자 확정.

---

## 미해결 / 다음 단계

1. **cmap f 전체 추출**: 평면배열(`array[code]=index`)·(code,index) 쌍테이블 — arm9/arm7/전 188파일 전수 검색 **0건**. 계산식/압축/오버레이 코드 내 가능성. ARM9 오버레이 192개 미탐색(디스어셈블 필요). 대안: ROW 프로브로 텍스트 많은 화면들을 샘플링해 쌍 누적.
2. **가로 압축 제거 (가독성 해결의 정공법)**: 대사 렌더 루프를 찾아 src컬럼 {5,6,7} 누락(=가로 blit/스트라이드 처리)을 1:1로 패치. 정적 RE는 base-relative 주소라 리터럴 검색이 막힘 → **에뮬레이터 디버거가 효율적**. DeSmuME: 대사 VRAM(하단 화면) 쓰기 브레이크포인트, 또는 폰트 base 포인터 추적. 후보를 좁힌 뒤 해당 루프의 x-step 명령 패치.
   - 대안: 대사를 16px `helv` 폰트로 우회(렌더 라우팅 변경, 고난도).
3. **글리프 설계 우회(코드 패치 불필요)**: src 컬럼 {0,1,2,3,4,8,9}에만 ink 배치한 초압축 한글 글리프 수작업 설계. 5+2 컬럼, 중간 갭 → 가독 한계적이나 즉시 가능.

### 자동화 권장 (Claude Code 이점)
DeSmuME Lua 또는 melonDS로 "세이브스테이트 로드 → 프레임 진행 → 스크린샷 저장"을 스크립트화하면 프로브 반복 루프 전체를 무인 자동화 가능. 현재 유일한 수동 병목.

### 환경 메모
- `pip install capstone --break-system-packages`
- 오버레이 테이블: 헤더 `0x50`=OVT9 off(`0x17e000`), `0x54`=size(6144=192개×32B). 엔트리 32B: id,ramAddr,ramSize,bss,sis,sie,fileId,_ (모두 u32). fileId로 FAT에서 ROM 위치 산출.
- 오버레이 RAM base 예: ov0/ov1 `0x21fe2e0`, ov3+ `0x2221780` (다수 동일 주소 = 동적 스왑).
- 폰트 파일명 리터럴: arm9 `0x201ec58`(gtafontjp), `0x201ec5c`(helv). 레지스트리 직접 리터럴 xref 없음(base-relative).
