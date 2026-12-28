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

들어 있는 것: 총 12종, 근접 무기 8종, 장비 8종, 펫 4종, 액티브 3종, 조합 6종, 특수한 밤 3종, 위험한 거래 4종, 보스 3마리, 장소 3곳, 난이도 10단계.

글꼴은 [Galmuri](https://github.com/quiple/galmuri) (SIL OFL 1.1, `fonts/OFL.md`).
