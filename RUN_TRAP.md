# 대사 렌더 루프 PC 잡기 — DeSmuME 실행 가이드

## 사전 준비 (1회)
1. `lua51.dll` (x64) 를 `desmume-0.9.13-win64\DeSmuME_0.9.13_x64.exe` 옆에 복사.
2. 어떤 ROM이든 OK — **베이스 `gtactw_jp.nds` 권장** (RULER/ROW 패치본도 동일 코드라 무관).

## 실행
1. DeSmuME 실행 → `File > Open ROM` → `gtactw_jp.nds`.
2. **대사가 화면에 나오는 지점까지 진행** (인트로 "親父が死んだ..." 또는 아무 대사나).
3. `Tools > Lua Scripting > New Lua Script Window` → `Browse` → `ctw_trap.lua` → `Run`.
4. 스크립트가 도는 ~10초 동안 **대사를 한 줄 더 띄우거나 진행**(타자기 효과로 폰트가 다시 읽힘).
   - 화면 좌상단에 `TRAP running .. hits=N` 표시. hits가 0보다 커지면 성공.
5. 끝나면 `E:\claude session\ctw_render_pc.log` 생성됨.

## 결과 전달
- `ctw_render_pc.log` 내용을 붙여넣기 (또는 그대로 두면 내가 디스크에서 읽음).
- 로그에는 상위 PC들 + 각 PC 주변 64바이트(스왑 오버레이 식별용)가 들어있음.
- 내가 `disasm.py pc2loc <PC>` / `matchbytes` 로 정확한 함수(arm9/overlay+offset)를 특정 →
  렌더 루프 디스어셈블 → src컬럼 {5,6,7} 누락 지점 분석 → 1:1 패치 설계.

## hits=0 이면
- 대사가 "한 번 그려서 캐시"되는 경우. 스크립트 도는 중에 **새 대사 줄을 띄우면서** 재실행.

## 보너스: 프로브 캡처 무인화
- `ctw_capture.lua` 를 같은 방식으로 로드하면, 대사 띠에 잉크가 안정되는 순간
  자동으로 스크린샷 저장 (ROW0..3 / RULER 반복 촬영을 손 안 대고).
