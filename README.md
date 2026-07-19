# GTA: 차이나타운 워즈 (PSP) 한글패치

소니 PSP판 **Grand Theft Auto: Chinatown Wars**의 한글화 패치입니다.
게임 내 텍스트 전체를 한국어로 옮기고 **한글 폰트를 게임에 직접 내장**했습니다 — 텍스처팩 없이도 한글이 표시되며, **실기(CFW)·PPSSPP 공통**입니다.

> ⚠️ **이 패치는 일본판(JP, `ULJM05604`) 디스크 이미지를 베이스로 제작되었습니다.**
> **일본판 PSP ISO에만 적용됩니다** — 미국판·유럽판에는 적용되지 않습니다.
> (아래 원본 검증값과 일치하는 일본판 ISO가 필요합니다.)

## 다운로드
👉 **[Releases](../../releases)** 에서 최신 파일을 받으세요.

| 파일 | 용도 |
|---|---|
| `gtactw-psp-korean-native-v1.0.xdelta` | **네이티브 한글판** 패치 (권장, 실기·에뮬 공통) |
| `gtactw-psp-korean-texturepack-v1.0.zip` | (선택) PPSSPP용 **HD 그래픽 + HD 한글 폰트** 텍스처팩 |

## 적용법

패치는 **일본판 PSP ISO**(본인이 소유·덤프한 디스크)에 적용합니다.

### 준비물
1. **일본판 GTA:CTW ISO** — 본인 UMD에서 덤프한 `.iso` (아래 검증값과 일치해야 함)
2. **패치 파일** — 이 저장소 Releases의 `gtactw-psp-korean-native-v1.0.xdelta`
3. **패치 프로그램** — `Delta Patcher`(무료 GUI) 권장

### 단계 (Delta Patcher 기준)
1. **Delta Patcher**를 실행합니다.
2. **Original file** 칸에 일본판 ISO(`.iso`)를 선택합니다.
3. **XDelta patch** 칸에 다운받은 `.xdelta` 파일을 선택합니다.
4. **Apply patch** 를 누르면 한글이 적용된 `.iso` 가 생성됩니다.

> 명령줄(CLI)을 선호하면:
> ```
> xdelta3 -d -s "GTACTW_JP.iso" gtactw-psp-korean-native-v1.0.xdelta "GTACTW_KR.iso"
> ```

생성된 한글 ISO는 **실기(CFW) PSP** 또는 **PPSSPP**에서 바로 실행할 수 있습니다. EBOOT를 수정하지 않아 재서명이 필요 없습니다.

### HD 텍스처팩 (선택 · PPSSPP 전용)
더 선명한 폰트·UI를 원하면 `...-texturepack-v1.0.zip` 을 받아 PPSSPP의
`PSP/TEXTURES/` 폴더에 풀고, PPSSPP 그래픽 설정에서 **"교체 텍스처 사용"** 을 켜세요.
(실기에서는 사용할 수 없습니다. 네이티브 한글은 텍스처팩 없이도 표시됩니다.)

### 잘 안 될 때
- "원본 파일이 맞지 않다"는 오류가 나면, 가진 ISO가 일본판(`ULJM05604`)이 아니거나 다른 버전입니다.
  아래 **검증값(MD5/SHA-1)** 과 대조하세요.

## 검증값

| 파일 | MD5 | SHA-1 |
|---|---|---|
| 원본 일본판 ISO | `39369dd4699041a00832aeca8b8ed870` | `eae841fb5ac4149f13bae25298c634bc41a0b3cc` |
| 패치 후 한글 ISO | `4a9b4688ebc2b9de403b81c2ba4f9cd9` | `ad7ca23f9dce23213d73e2aa0376d56cc2131585` |

## 한글화 범위
대사·컷신·미션 브리핑 / 이메일·PDA·연락처·상점 / UI·설정·통계·튜토리얼 전문.
미션 배너·고유명사(차량명 등)는 원작 유지. 오프닝 저작권 고지에 제작 크레딧 삽입.

## 폰트
달무리(Dalmoori, Apache-2.0) / Galmuri(OFL) / S-Core Dream

## 제보 / 문의
버그·오역 제보나 요청사항은 이 저장소의 **[Issues](../../issues)** 에 남겨주세요.
(제보 시 어떤 상황·어느 장면인지 적어주시면 반영에 도움이 됩니다.)

## 크레딧
한글화 by **사파리얼룩말**

## 안내
정식 제품 소유 상태에서 본인이 덤프한 파일로 합법적인 사용을 전제로 제작하였습니다.
게임 콘텐츠·ISO·게임 코드·원본 폰트는 포함하지 않으며, `.xdelta`는 원본과 한글판의 차이(diff)만 담고 있습니다.
