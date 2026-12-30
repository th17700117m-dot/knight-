class_name Pointer
extends Node
## 메뉴의 마우스 화살표. 안 되는 것을 누르면 "삑" 하고 좌우로 떤다. 그림만 흔들려서 누르는 자리는 그대로다

const SHAKE := 0.32
const REACH := 3.0  ## 좌우로 흔들리는 폭. 도트 수
const SHAPE := [
	"#           ", "##          ", "#.#         ", "#..#        ", "#...#       ", "#....#      ", "#.....#     ", "#......#    ",
	"#.......#   ", "#........#  ", "#.........# ", "#......#####", "#...#..#    ", "#..##..#    ", "#.#  #..#   ", "##   #..#   ", "#     #..#  ", "      #..#  ", "       ##   "]

static var me: Pointer
static var count := 0  ## 지금까지 울린 횟수. 시험에서 센다
var left := 0.0
var size := 0
var push := 999
var tex: ImageTexture


static func nope() -> void:
	count += 1
	Sfx.play("nope", 1.0, 0.0)
	if me:
		me.left = SHAKE


## 남은 시간에 따른 좌우 자리(도트). 갈수록 잦아든다
static func sway(t: float) -> float:
	return sin((SHAKE - t) / SHAKE * TAU * 3.0) * REACH * t / SHAKE if t > 0.0 else 0.0


func _ready() -> void:
	me = self
	process_mode = PROCESS_MODE_ALWAYS
	_fit()
	get_window().size_changed.connect(_fit)


func _exit_tree() -> void:
	if me == self:
		me = null


## 화면 크기에 맞춰 화살표를 다시 만든다. 떨 자리를 좌우에 비워 둔다
func _fit() -> void:
	var to := clampi(roundi(get_window().size.y / 540.0), 1, 4)
	if to == size:
		return
	size = to
	var im := Image.create((SHAPE[0].length() + int(REACH) * 2) * size, SHAPE.size() * size, false, Image.FORMAT_RGBA8)
	for y in SHAPE.size():
		for x in SHAPE[y].length():
			if SHAPE[y][x] != " ":
				im.fill_rect(Rect2i((x + int(REACH)) * size, y * size, size, size), Color("101014") if SHAPE[y][x] == "#" else Color("f4f2ec"))
	tex = ImageTexture.create_from_image(im)
	push = 999
	_process(0.0)


func _process(dt: float) -> void:
	left = maxf(0.0, left - dt)
	var to := roundi(sway(left) * size)
	if to != push:
		push = to
		Input.set_custom_mouse_cursor(tex, Input.CURSOR_ARROW, Vector2(int(REACH) * size - push, 0))
