# PPSSPP WebSocket 디버거 — 작동 확인 (2026-07-04)

## 연결 (핵심: 재시작 직후 단일 연결만 서비스됨)
1. ppsspp.ini: `RemoteDebuggerOnStartup = True` (이게 WS 웹서버 포트도 염)
2. PPSSPP 재시작 → 게임 부팅 (스테일 CLOSE_WAIT 연결이 있으면 디버거 무응답 → 반드시 재시작)
3. 포트 = 동적(예: 13709). `netstat`로 PPSSPP PID의 LISTEN 포트 확인
4. `wslib.py` WS(host,port,"/debugger"). **한 스크립트 = 한 연결에서 모든 작업** (2번째 연결은 무응답)

## 작동하는 명령 (전부 검증)
- `{"event":"version"}` / `{"event":"cpu.status"}` — 항상 응답
- `{"event":"cpu.stepping"}` — **일시정지**(ticks 정지). memory.read는 이 상태 아니어도 됨
- `{"event":"cpu.resume"}`
- `{"event":"memory.read","address":A,"size":N}` → base64 (64KB씩 청크)
- `{"event":"memory.read_u32","address":A}` → value
- `{"event":"cpu.breakpoint.add","address":A,"enabled":true}` / `cpu.breakpoint.remove`
- `{"event":"memory.breakpoint.add","address":A,...}` (읽기/쓰기 watchpoint)
- `{"event":"cpu.getAllRegs"}` → categories[0]=GPR
- `{"event":"gpu.record.dump"}` → **GE 프레임 덤프**(PPSSPPGE v6, zstd 다중블록) data URI
- `{"event":"gpu.buffer.texture"}` — GPU/CPU 스테핑 중에만
- `{"event":"hle.func.list"}` → 함수목록
- 주의: `gpu.status`,`gpu.stepping` 등은 unknown event

## 확인된 폰트 상태 (live RAM, 결정론적 로드)
- 디스크립터배열 0x08da4048, 폰트ID×12B [param u32, blob u32, hgt u8, flag u8]
- font4 = PSP_Hel12x12: blob(메트릭스 w,x,y) @ **0x09c696a0**, ng=1789 hgt=12
- font0~4 유효(blob 0x09xxxxxx). 픽셀 풀은 메트릭스 인접 아님(직후는 CASCTY 리소스)
- 글리프 픽셀 = 런타임 GPU 텍스처(VRAM, CLUT4). 소스 미특정 = 남은 과제

## 남은 과제 (다음 세션)
1. GE 덤프(PPSSPPGE v6) 정확 파싱 OR gpu.buffer.texture(GE스텝) → 폰트 텍스처 TEXADDR/포맷/CLUT
2. TEXADDR RAM주소 → memory.read로 실제 CLUT4 바이트 → GAME.PAK 압축해제와 정확 대조(실바이트)
3. or 메모리 write watchpoint를 폰트텍스처 주소에 → 로드 시 소스 읽는 코드 포착(재시작해 로드 캐치)
