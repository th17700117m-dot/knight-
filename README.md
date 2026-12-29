# 30days

구조대가 올 때까지 30일을 버티는 2D 횡스크롤 로그라이크 좀비 게임. Godot 4.8로 만든다.

- 실행: Godot 4.8에서 `project.godot`를 열고 F5
- 숫자(무기, 좀비, 가격, 등급 확률) 고치기: `scripts/data.gd`
- 시험: `godot --headless res://tests/test.tscn`
- 윈도우 실행 파일: `godot --headless --export-release Windows build/30days.exe`
- 그림 다시 만들기: `python3 tools/gen_sprites.py`, `python3 tools/gen_scenes.py`. 맞는 자리(`scripts/hitbox.gd`)도 같이 만들어진다
- 효과음 다시 만들기: `python3 tools/gen_sfx.py` (numpy 필요)
- 좀비 목소리, 신음, 발소리 다시 만들기: `python3 tools/gen_voices.py` (`--check`는 크기만 잰다)
- 시작 연출과 메뉴, 아이콘: `python3 tools/gen_menu.py`, `python3 tools/gen_intro_sfx.py`
- 그림이나 소리를 바꾼 뒤: `godot --headless --import`

들어 있는 것: 총 12종과 근접 무기 8종(각각 진화 하나씩), 장비 8종, 동료 4종, 상점 물건 60종, 조합 18종, 계약 6종, 특수한 밤 3종, 보스 3마리, 장소 3곳과 마지막 지하 실험실. 30일이 챕터 1 "구조 신호"다.

밤 음악은 저장소에 없다. 실행 파일 옆 `music/` 폴더에 mp3를 넣으면 마지막 웨이브와 보스전에 나온다.

주인공이나 근접 무기의 그림을 바꾸면 `tools/fight.py`, `tools/wear.py`도 돌린다.

화면 글꼴은 [Galmuri11](https://github.com/quiple/galmuri) 하나다 (SIL OFL 1.1, `fonts/OFL.md`). 간판 그림을 굽는 데 쓰는 글꼴은 `tools/fonts`에 있다.
