# 직접 빌드하기

## 준비물
- 원본 디스크 이미지(README의 해시와 일치). 원본이 있는 폴더에 이 저장소의 `tools` 를 두고, 모든 명령은 그 폴더에서 실행합니다.
- Python 3.12 이상, `pip install pillow numpy scipy opencv-python capstone keystone-engine`
- 글꼴: `FONT_CREDITS.md` 참고
- xdelta3

## 번역문
`text/ko` 의 파일을 `work/tr/` 에 둡니다.
- `v0.txt` ~ `v9.txt` : 음성 자막. `파일번호.음성번호 본문`, `/` 는 줄바꿈
- `mov.txt` : 영상 자막. `영상 시작초 끝초 본문`, `|` 는 줄바꿈
- `narr.txt` : 패러렐 모드 내레이션. `@` 뒤는 자료 위치
- `sys.txt`, `stg.txt`, `win.py`, `save.py`, `names.py` : 안내 문구, 화별 문구, 창·세이브 화면 문구, 이름
- `staff.txt` : 스태프롤
- `times.jsonl` : 음성 낱말별 시각(원문 글자는 x 로 가림). `work/asr/turbo_0.jsonl` 로 둡니다.

## 순서
1. `iso.py` — 원본에서 파일 추출 (`work/f/`)
2. `build.py 출력이름` — 글자(`text.py`), 그림(`img.py`), 음성 자막(`kvoice.py`, `voice.py`), 영상 자막(`kmov.py`)을 넣어 한글판 Track 1 작성
3. `xdelta3 -e -0 -S none -f -s 원본.bin 결과.bin 패치.xdelta`

## 검수 도구
- `host.py`, `boot.py`, `emu.py`, `play.py` — 에뮬레이터 코어를 화면 없이 띄워 키 입력·메모리 접근·화면 저장. 코어 위치는 환경변수 `CORE` 로 지정
- `thru.py`, `thr2.py` — 처음부터 엔딩까지 진행하며 자막과 새 화면 모으기

도구는 제작 과정에서 쓴 그대로라 다른 환경에서는 손질이 필요할 수 있습니다.
