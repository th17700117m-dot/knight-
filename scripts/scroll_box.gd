class_name ScrollBox
extends Control
## 휠로 안쪽만 굴리는 창. 넘칠 때만 오른쪽에 얇은 막대가 보이고, 더 있는 쪽 가장자리가 어두워진다

var inside := Control.new()
var over := Control.new()
var tall := 0.0
var goal := 0.0
var moved := Callable()


static func lay(parent: Node, r: Rect2, at: float, on_move: Callable) -> ScrollBox:
	var s := ScrollBox.new()
	s.clip_contents = true
	parent.add_child(s)
	s.position = r.position
	s.size = r.size
	s.inside.mouse_filter = MOUSE_FILTER_IGNORE
	s.over.mouse_filter = MOUSE_FILTER_IGNORE
	s.add_child(s.inside)
	s.add_child(s.over)
	s.over.size = r.size
	s.over.draw.connect(s._draw_over)
	s.goal = at
	s.moved = on_move
	return s


## 내용을 다 넣은 뒤 부른다
func fit(height: float) -> void:
	tall = height
	goal = clampf(goal, 0.0, room())
	inside.position.y = -goal
	over.queue_redraw()


func room() -> float:
	return maxf(0.0, tall - size.y)


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
		var step := minf(28.0, size.y)  # 휠 한 칸에 두 줄
		goal = clampf(goal + (step if e.button_index == MOUSE_BUTTON_WHEEL_DOWN else -step), 0.0, room())
		if moved.is_valid():
			moved.call(goal)
		accept_event()


func _process(dt: float) -> void:
	if inside.position.y != -goal:
		var y := lerpf(inside.position.y, -goal, 1.0 - exp(-22.0 * dt))
		inside.position.y = -goal if absf(y + goal) < 0.4 else y
		over.queue_redraw()


func _draw_over() -> void:
	if room() <= 0.0:
		return
	var at := -inside.position.y
	var edge := minf(12.0, size.y * 0.25)
	for side in 2:
		var more := at if side == 0 else room() - at
		if more > 0.5:
			for i in int(edge):
				var y := float(i) if side == 0 else size.y - 1.0 - i
				over.draw_rect(Rect2(0, y, size.x, 1), Color(0.05, 0.05, 0.065, 0.85 * (1.0 - i / edge)))
	var long_ := maxf(10.0, size.y * size.y / tall)
	over.draw_rect(Rect2(size.x - 2, 0, 2, size.y), Color(1, 1, 1, 0.08))
	over.draw_rect(Rect2(size.x - 2, roundf((size.y - long_) * at / room()), 2, long_), Color("a8a294"))
