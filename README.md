# 기동전사 건담 퍼펙트 원이어워 (PS1) 비공식 한글패치

PS1 일본판 **機動戦士ガンダム PERFECT ONE YEAR WAR (SLPS-00920)** 비공식 한국어 패치입니다. 모든 문장을 직접 번역했습니다. (v1.0, 2026-12-26)

**[패치 다운로드](../../releases/latest)** · [기술 설명](docs/TECHNICAL.md) · [재빌드](docs/BUILD.md) · [변경 기록](CHANGELOG.md) · [권리 안내](RIGHTS.md)

릴리즈에는 패치 파일 `Gundam_Perfect_One_Year_War_PS1_KO_v1.0.xdelta` (약 164MB, 무압축) 하나만 있습니다. 게임 원본과 완성 이미지는 제공하지 않습니다.

![타이틀](docs/images/00_title.png)

## 게임 소개

『기동전사 건담 퍼펙트 원이어워』는 1997년 7월 31일 반다이가 PS1로 발매한 택티컬 RPG입니다. TV 애니메이션 『기동전사 건담』의 일년전쟁을 화이트 베이스 부대의 시점에서 따라갑니다.

- **오리지널 모드** — 「건담 대지에 서다」부터 원작의 흐름을 30화로 따라갑니다. 이벤트는 음성으로 진행됩니다.
- **패러렐 모드** — 지구와 우주에서 진로를 고르며, 원작에 없던 전투를 치르는 분기형 이야기입니다.
- **컴플리트 모드** — 원하는 부대를 골라 컴퓨터나 친구와 겨룹니다.

## 적용할 원본

| 항목 | 값 |
| --- | --- |
| 원본 Track 1 크기 | 745,195,920 바이트 |
| 원본 Track 1 MD5 | `d3aafa84c379ac5032c47e0fc3dae866` |
| 원본 Track 1 SHA-1 | `06c7b9f9a2df375329f1ae011f298f9df4e82207` |
| 원본 Track 1 SHA-256 | `aa6423b1b9472f1ecd1e409f3f99be18215896a1055370812847afbab24e31c4` |
| xdelta 크기 | 171,806,650 바이트 |
| xdelta SHA-256 | `ab382b460fd857a595e87eeb8223836febb9de5692af6f870facc2da9280ffa1` |
| 결과 Track 1 크기 | 745,976,784 바이트 (원본보다 780,864 바이트 큼) |
| 결과 Track 1 MD5 | `0ac9e285a564946de1d21a1f2c409db3` |
| 결과 Track 1 SHA-256 | `6a52a50b8850779f70207e1607c3b53f5746ef0125ee09078d81fcd0abd9f22a` |

## 적용 방법
1. 위 해시와 일치하는 **원본 `.bin`/`.cue`** (트랙 2개)를 준비합니다. CHD·PBP·ECM 등으로 변환한 이미지에는 적용할 수 없습니다.
   ```powershell
   Get-FileHash -Algorithm MD5 -LiteralPath '.\Mobile Suit Gundam - Perfect One Year War (Japan) (Track 1).bin'
   ```
2. xdeltaUI 같은 도구로 **Track 1** 에 xdelta를 적용합니다. (Patch = xdelta, Source File = 원본 Track 1 BIN, Output File = 새 파일명)
   ```
   xdelta3 -d -s "Mobile Suit Gundam - Perfect One Year War (Japan) (Track 1).bin" Gundam_Perfect_One_Year_War_PS1_KO_v1.0.xdelta "Mobile Suit Gundam - Perfect One Year War (Korean) (Track 1).bin"
   ```
3. Track 2는 원본을 그대로 씁니다. 결과 파일을 원본과 같은 폴더에 두세요.
4. 원본 `.cue` 를 복사해 이름을 바꾸고, 첫 번째 `FILE "..."` 줄만 새 Track 1 파일명으로 고칩니다.
5. 만들어진 `.cue` 를 DuckStation 등 PS1 에뮬레이터에서 실행합니다.

원본에서 만든 **상태저장(세이브 스테이트)** 은 불러오지 마세요. 이어 하기는 게임 안 메모리 카드 저장을 쓰세요.

## 한글화 범위
- 음성 약 2,590개에 한글 자막 추가 (이벤트, 내레이션, 전투 중 대사, 화 제목. 원본에는 자막이 없음)
- 영상 자막 205개
- 오리지널·패러렐·컴플리트 모드의 메뉴, 브리핑, 승리 조건, 안내 문구
- 유닛·파일럿·무기·부대 이름, 화 제목
- 패러렐 모드 내레이션 전체, 스태프롤
- 단추·이름표·승리 화면 등 그림 글자 (원본 글자의 위치·크기를 재서 다시 그림)
- 모든 문장 직접 번역 (기계 번역 사용하지 않음)

### 그대로 둔 것
- 타이틀 로고는 가리지 않고, 로고 안 아래쪽 빈 곳에 「기동전사 건담 퍼펙트 원이어워」를 작게 넣었습니다.
- 음악과 음성, 원본이 영어로 표시하는 항목(HP, Att, TEAM SELECT 등)은 그대로입니다.
- 메모리 카드 관리 화면(본체)에 보이는 저장 파일 이름은 본체가 한글을 표시하지 못해 원래 글자로 두었습니다.

## 확인 범위와 알려진 한계
- 오리지널 모드 1~30화와 엔딩·스태프롤, 패러렐 모드의 두 경로 전체, 컴플리트 모드 팀 선택, 브리핑, 전투 지도와 3D 전투, 저장·복사·삭제, 옵션, 달성률 화면을 에뮬레이터에서 직접 확인했습니다.
- 각 화의 승리는 메모리 조작으로 처리하며 진행했습니다. 모든 전투를 정상 플레이로 끝까지 싸워 본 것은 아닙니다.
- 음성 자막은 음성 인식으로 받아쓴 대사를 직접 번역한 것이라, 잘못 들린 대사가 일부 있을 수 있습니다. 비명·웃음 같은 소리에는 자막이 없습니다.
- 위 해시와 같은 이미지에만 적용하세요.
- **PS1 실기에서는 확인하지 않았습니다.**

문제를 발견하면 Issues에 상황과 화면을 함께 알려 주세요.

## 스크린샷
| | |
| --- | --- |
| ![오프닝 영상 자막](docs/images/01_mv.png)<br>오프닝 영상 자막 | ![영상 자막: 가르마의 최후](docs/images/02_mv.png)<br>영상 자막: 가르마의 최후 |
| ![영상 자막: 검은 삼연성](docs/images/03_mv.png)<br>영상 자막: 검은 삼연성 | ![화 제목](docs/images/04_ev5.png)<br>화 제목 |
| ![이벤트 음성 자막](docs/images/05_ev5.png)<br>이벤트 음성 자막 | ![이벤트 음성 자막](docs/images/06_ev5.png)<br>이벤트 음성 자막 |
| ![이벤트 음성 자막](docs/images/07_ev29.png)<br>이벤트 음성 자막 | ![작전 회의 음성 자막](docs/images/08_ev29.png)<br>작전 회의 음성 자막 |
| ![브리핑](docs/images/09_brief.png)<br>브리핑 | ![유닛 명령과 능력](docs/images/10_save.png)<br>유닛 명령과 능력 |
| ![무기 목록](docs/images/11_weapon.png)<br>무기 목록 | ![전투 중 음성 자막](docs/images/12_b8.png)<br>전투 중 음성 자막 |
| ![3D 전투](docs/images/13_v14.png)<br>3D 전투 | ![컴플리트 모드 팀 선택](docs/images/14_c1.png)<br>컴플리트 모드 팀 선택 |

## 재빌드
번역문(`text/ko`)과 제작 도구(`tools`)를 공개합니다. 방법은 [docs/BUILD.md](docs/BUILD.md), 글꼴은 [docs/FONT_CREDITS.md](docs/FONT_CREDITS.md)를 보세요. 게임 원본·일본어 대사 원문·글꼴 파일은 넣지 않았습니다.
