GTA:CTW (NDS 일본판, gtactw_jp.nds) 한글패치의 마지막 관문인 대사 글자 컬럼드롭 §7-4를 끝내려 한다. 이전 세션에서 렌더 파이프라인을 디버거로 완전히 규명했고, 이제 대사 화면의 OAM/OBJ-VRAM을 실제로 떠서 {5,6,7} 컬럼드롭의 정확한 원인 명령을 특정→in-place 패치→dalmoori 재빌드만 남았다. 이 세션은 computer-use가 되니 네가 직접 에뮬레이터를 조작해 마무리해라.

## 목표
대사 글자가 화면에서 각 8px 글리프의 컬럼 5,6,7이 드롭돼(width-8→5컬럼, width-10→[0-4,갭,8,9]) 밀집한글이 깨진다. 블리터·memcpy는 1:1(VRAM엔 온전한 글자)이므로 드롭은 **OBJ 스프라이트 표시계층**에 있다. 그 명령을 특정해 패치하면 `gtactw_jp_DALMOORI.nds`(달무리 8px 전폭)가 또렷한 한글로 표시된다(시뮬 검증됨).

## 확보된 것 (전부 준비됨)
- **전체 렌더 콜체인 (동적 확정, ARM9 base 0x02000000)**:
  입력폴링(KEYINPUT 0x04000130 읽기 = `ldrh r1,[r0]` @0x0213759e) → 텍스트렌더러 0x02006d36(Thumb) → 오케스트레이터 0x02006638(Thumb, 정렬 좌/중/우 flag 0x0000/0x4000/0x8000) → 글리프레이아웃 0x020064fc(Thumb, 글자당 버퍼 2회렌더) → 블리터 진입 **0x02000c68**(ARM, 0x02000c80은 내부; 컬럼 1:1). cmap: `rec=*(DAT_02000c60+(char&0xffff3fff)*4)`, width=rec&0xff, off=rec>>0x10, 플래그0x100/0x200.
- **드롭 유력단서**: memcpy 0x02137914가 글자당 96바이트(0x60)를 OBJ VRAM 0x0661B800(=tile 880×128)에 복사. DISPCNT sub=0x211a10 → OBJ 1D매핑 **타일경계 128바이트**. 96 vs 128 = 32바이트(=1타일=8컬럼) 갭 = 드롭 후보. §7-4: 대사=하단 OBJ 6스프라이트 32×16, y=162, 자간32px, x=39/71/103/135/167/199, tile 880~894, pal0.
- **도구**:
  - melonDS **1.0** `E:\tools\melonds10\melonDS.exe` (GDB 스텁 port 3333/ARM9, JIT off·Gdb Enabled 설정됨. **단 반복연결 시 스텁 죽음** → 신선한 인스턴스서 소수 연산만). 키매핑 완료(X=A, Enter=Start, 방향키). melonDS **1.1은 GDB버그**(연결즉시 닫음), 0.9.5는 GDB없음 → 반드시 1.0.
  - **arm-none-eabi-gdb** `C:\devkitPro\devkitARM\bin\arm-none-eabi-gdb.exe` 로 헤드리스: `set architecture arm; target remote 127.0.0.1:3333; break *ADDR; continue; dump binary memory FILE(공백없는경로) START END`. (파이썬 클라 nds_gdb.py도 있음)
  - **DeSmuME 0.9.13** `E:\claude session\desmume-0.9.13-win64\DeSmuME_0.9.13_x64.exe` + Lua `E:\claude session\ctw_oam2.lua`(OAM+어파인+모자이크+자간 → ctw_oam2.log). **DeSmuME Lua가 melonDS GDB보다 안정적**(이전 세션 검증). 배터리세이브 gtactw_jp.dsv 있음.
  - **Ghidra 12.1.2** `E:\tools\ghidra_12.1.2_PUBLIC`, 프로젝트 `E:\tools\ghproj\CTW_NDS`(ARM9 임포트완료), 헤드리스 Java스크립트 `E:\tools\ghidra_scripts\*.java` (JAVA_HOME=`C:\Program Files\Java\jdk-26`). ARM9 압축해제본 `E:\claude session\nds_arm9_decompressed.bin`(ndspy codeCompression). 오버레이192 `nds_overlays/`.
  - **세이브스테이트** `E:\claude session\gtactw_jp.ml2`(슬롯2, 대사 근처). MELN v1.12, NDSG@0x10(메인RAM=NDSG오프0xc=va0x02000000), GPUG@0x102afbc(VRAM+OAM+PAL, 676KB). ARM9코드 sig로 메인RAM 위치검증됨.
- **상세**: `E:\claude session\FINDINGS.md` §7-4/§7-5(a~e). 메모리 [[ctw-kr-project-status]] [[ctw-native-font-feasibility]].

## 다음 액션 (이 순서로)
1. **대사 OAM+OBJ VRAM 실제 덤프** — 아래 중 택1:
   - (권장) DeSmuME 켜고 대사 도달 → ctw_oam2.lua 실행 → ctw_oam2.log 읽기. 필요시 Lua에 OBJ VRAM(0x06600000~) 타일덤프 추가.
   - 또는 melonDS 1.0 신선 인스턴스 + arm-gdb로 `dump 0x07000000 0x07000800`(OAM) + `dump 0x0661B800 0x0661C000`(OBJ VRAM 대사타일). 컷신은 스텁 불안정하니 세이브스테이트 슬롯2 로드(System→Load state→Slot 2)로 정적상태 만든 뒤 첫 연결에 덤프.
2. **디코드**: OAM 스프라이트(어파인 PA≠0x100면 가로스케일=드롭원인) + OBJ VRAM 타일(4bpp 8x8)을 렌더해 글자가 온전한지/어디서 잘리는지 확인. 파이썬 디코더는 이전 세션 스크립트 참고(SZ표, 어파인매트릭스 OAM+affidx*32+0x6/0xE/0x16/0x1E).
3. **드롭 명령 특정**: 96 vs 128 갭이 원인이면 memcpy cnt 계산코드, 또는 OAM 타일할당/자간 코드. Ghidra로 memcpy 0x02137914 호출자(대사경로) 또는 0x02006d36 상위(스프라이트 셋업) 디컴파일.
4. **in-place 패치** → `dalmoori_extract.py build`로 재빌드 → 부팅 검증(대사 한글 또렷).

먼저 FINDINGS.md §7-4/§7-5를 읽고 현 상태를 파악한 뒤, DeSmuME(또는 melonDS 1.0)로 대사 OAM/VRAM을 실제로 떠서 시작해라. computer-use 승인이 필요하면 요청해라(이 세션은 인터랙티브라 승인 가능).
