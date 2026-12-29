class_name BeastView
extends Control
## 도감 속 좀비 그림. 걷는 모습을 칸에 맞춰 보여 주고, 아직 못 잡았으면 검은 실루엣이다

var id := "walker"
var row := 0:
	set(v):
		row = v
		box = Rect2()
var known := true
var face_up := false  ## 작은 칸: 크기를 줄이지 않고 머리 쪽만 보인다
var box := Rect2()  ## 걷는 동안 그림이 차지하는 자리 (발끝 기준)


func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	clip_contents = true
	Art.sharpen(self)


func _process(_dt: float) -> void:
	if known or box.size == Vector2.ZERO:
		queue_redraw()


func _steps() -> int:
	return int(Hitbox.SETS[id].walk)


## 실제 걸음 빠르기로 넘긴다
func _frame() -> int:
	if not known:
		return 0
	var t := Time.get_ticks_msec() / 1000.0
	var kind := "final" if id.begins_with("final") else "boss" if id.begins_with("boss") else id
	var turns := 2.0 if id == "bird" else float(Data.ZOMBIES[kind].speed) / float(Hitbox.SETS[id].cycles[0])
	return posmod(int(t * turns * _steps()), _steps())


## 걷는 칸들을 모두 담는 네모. 도트 배율(Cells.K)이 바뀌어도 자리표에서 다시 잰다
func _measure() -> void:
	var s := Art.info(id)
	var list := [s] if s.under == "" else [s, Art.info(s.under)]
	for q: Dictionary in list:
		for i in _steps():
			var k := (row * int(q.cols) + i) * 6
			if q.cells[k + 2] == 0:
				continue
			var r := Rect2(Vector2(q.cells[k + 4], q.cells[k + 5]) / Cells.K - q.foot, Vector2(q.cells[k + 2], q.cells[k + 3]) / Cells.K)
			box = r if box.size == Vector2.ZERO else box.merge(r)


## 머리의 자리. 작은 칸은 여기에 맞춘다
func _head() -> Vector2:
	var list: Array = Hitbox.PARTS[id][row]
	return (list[0][0] as Rect2).get_center()


func _draw() -> void:
	row = mini(row, Art.rows(id) - 1) if row >= Art.rows(id) else row
	if box.size == Vector2.ZERO:
		_measure()
	var zoom := 1.0
	var at := Vector2.ZERO
	if face_up:
		var eye := _head()
		at = Vector2(size.x / 2.0 - eye.x, maxf(6.0 - box.position.y, size.y * 0.42 - eye.y))
		if box.size.y < size.y - 6.0:  # 작은 놈은 다 들어간다
			at = Vector2(size.x / 2.0 - box.get_center().x, size.y - 4.0 - box.end.y)
	else:
		var room := size - Vector2(56 if Art.rows(id) > 1 else 16, 12)
		zoom = minf(room.x / box.size.x, room.y / box.size.y)
		zoom = floorf(zoom * 2.0) / 2.0 if zoom >= 1.0 else zoom
		zoom = minf(zoom, 2.0)
		at = Vector2(size.x / 2.0 - box.get_center().x * zoom, size.y - 6.0 - box.end.y * zoom)
	if not known:
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.34, 0.37, 0.42, 0.34))
	elif not face_up:
		draw_rect(Rect2(size.x * 0.16, size.y - 8.0, size.x * 0.68, 3), Color(0, 0, 0, 0.35))
	at = at.round()
	draw_set_transform(at, 0.0, Vector2(zoom, zoom))
	if known or not Bestiary.BOSSES.has(id):  # 못 만난 보스는 실루엣도 안 보인다
		Art.stamp(self, id, row, _frame(), Color.WHITE if known else Color(0.02, 0.02, 0.025))
	draw_set_transform(Vector2.ZERO)
	if not known:
		Ui.outlined(self, Vector2(size.x / 2.0, size.y / 2.0 + (8.0 if face_up else 12.0)), "?", Color("b8bcc4"), Ui.FONT, 20 if face_up else 32)
