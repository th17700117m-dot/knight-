# 30days

구조대가 올 때까지 30일을 버티는 2D 횡스크롤 로그라이크 좀비 게임. Godot 4.8로 만든다.

- 실행: Godot 4.8에서 `project.godot`를 열고 F5
- 숫자(무기, 좀비, 가격, 등급 확률) 고치기: `scripts/data.gd`
- 시험: `godot --headless res://tests/test.tscn`
- 윈도우 실행 파일: `godot --headless --export-release Windows build/30days.exe`
- 효과음 다시 만들기: `python3 tools/gen_sfx.py` (numpy 필요)

글꼴은 [Galmuri](https://github.com/quiple/galmuri) (SIL OFL 1.1, `fonts/OFL.md`).
