class_name PauseMap
extends Control
## 일시정지 창의 구겨진 서울 지도와 그 위의 무전기, 30일 달력.
## 지나온 날은 핏빛 점으로 이어지고 오늘 자리는 깜빡인다. 달력도 같은 날을 따라간다

const MAP := preload("res://art/pause_map.png")
const PROPS := preload("res://art/pause_props.png")
## 도시에서 지하철을 타고 강을 건너 병원까지
const ROUTE: Array[Vector2] = [Vector2(28, 150), Vector2(52, 132), Vector2(84, 142), Vector2(104, 122), Vector2(126, 102), Vector2(122, 70), Vector2(136, 48), Vector2(160, 46), Vector2(178, 24)]
const PLACES := [[Vector2(28, 150), "도시", Vector2(0, 16)], [Vector2(118, 116), "지하철", Vector2(-24, -4)], [Vector2(178, 24), "병원", Vector2(0, 17)]]

## 소품 그림은 반 점짜리를 네 배로 키워 담아서, 논리 한 칸이 여덟 점이다. 아래 값은 gen_ui.py 와 같아야 한다
const DOT := 8.0
const RADIO := Rect2(0, 0, 64, 61)
const CAL := Rect2(64, 0, 76, 73)
const CELL := Vector2(19, 21)
const GRID := Vector2(9, 31)
const RADIO_AT := Vector2(-1, -9)
const CAL_AT := Vector2(139, 108)

var day := 1
var sheet := Control.new()
var props := Control.new()
var line := Curve2D.new()
var path := PackedVector2Array()  # 펜이 지나는 자리를 반 점 눈금에 맞춘 것


func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	texture_filter = TEXTURE_FILTER_NEAREST
	sheet.mouse_filter = MOUSE_FILTER_IGNORE
	sheet.texture_filter = TEXTURE_FILTER_LINEAR
	sheet.show_behind_parent = true
	sheet.draw.connect(func():
		sheet.draw_rect(Rect2(3, 4, 212, 176), Color(0, 0, 0, 0.45))
		sheet.draw_texture_rect(MAP, Rect2(0, 0, 212, 176), false))
	add_child(sheet)
	props.mouse_filter = MOUSE_FILTER_IGNORE
	props.texture_filter = TEXTURE_FILTER_LINEAR
	props.draw.connect(_props)
	add_child(props)
	for i in ROUTE.size():
		var way := (ROUTE[mini(i + 1, ROUTE.size() - 1)] - ROUTE[maxi(i - 1, 0)]) / 6.0
		line.add_point(ROUTE[i], -way, way)
	var far := line.get_baked_length()
	for i in int(far * 2.0):
		path.append((line.sample_baked(i / 2.0) * 2.0).round() / 2.0)


func _process(_dt: float) -> void:
	queue_redraw()
	props.queue_redraw()


func spot(n: int) -> Vector2:
	return line.sample_baked(line.get_baked_length() * (n - 1) / float(Data.LAST_NIGHT - 1))


func _draw() -> void:
	var t := Time.get_ticks_msec() / 1000.0
	# 앞으로 갈 길은 끊어 그은 먹 자국, 지나온 길은 붉은 펜으로 덧그은 자국이다
	var gone := int(path.size() * (day - 1) / float(Data.LAST_NIGHT - 1))
	for layer in 2:
		for i in path.size():
			var old := i <= gone
			if not old and i % 9 > 5:
				continue
			var w := 2.0 if old else 1.5
			if layer == 0:
				draw_rect(Rect2(path[i] - Vector2.ONE * (w / 2.0 + 0.5), Vector2.ONE * (w + 1.0)), Color("d2c39a"))
			else:
				draw_rect(Rect2(path[i] - Vector2.ONE * w / 2.0, Vector2(w, w)), Color("a3161f") if old else Color("2a1c16"))
	for n in range(1, Data.LAST_NIGHT + 1):
		if n != day:
			_dot(spot(n), 2.5 if n % 10 == 0 else 1.5, Color("a3161f") if n < day else Color("2a1c16"))
	for place in PLACES:
		_name(place[0] + place[2], place[1])
	draw_string_outline(Ui.FONT, Vector2(27, 78), "한강", HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE, 2, Color("33413f"))
	draw_string(Ui.FONT, Vector2(27, 78), "한강", HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE, Color("a9c0ba"))
	var here := spot(day)
	var beat := fmod(t, 1.4) / 1.4
	draw_arc(here, 3.0 + beat * 8.0, 0, TAU, 24, Color(Ui.HOT, 1.0 - beat), 1.4, true)
	draw_circle(here, 4.0, Color(0.05, 0.03, 0.02))
	draw_circle(here, 2.8, Ui.HOT)


## 반 점 눈금에 맞춘 둥근 점
func _dot(at: Vector2, r: float, col: Color) -> void:
	at = (at * 2.0).round() / 2.0
	for y in range(-int(r * 2.0), int(r * 2.0) + 1):
		var half := floorf(sqrt(maxf(r * r * 4.0 + 0.8 - y * y, 0.0))) / 2.0
		draw_rect(Rect2(at + Vector2(-half, y / 2.0), Vector2(half * 2.0 + 0.5, 0.5)), col)


func _name(at: Vector2, text: String) -> void:
	var w := Ui.FONT.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE).x
	at.x = maxf(at.x, w / 2.0 + 6.0)
	draw_string_outline(Ui.FONT, at - Vector2(w / 2.0, 0), text, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE, 5, Color("d2c39a"))
	draw_string(Ui.FONT, at - Vector2(w / 2.0, 0), text, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE, Color("2a1c16"))


func _put(part: Rect2, at: Vector2) -> void:
	props.draw_texture_rect_region(PROPS, Rect2(at, part.size), Rect2(part.position * DOT, part.size * DOT))


## 달력에서 그 날 숫자의 한가운데
static func date(n: int) -> Vector2:
	var at := GRID + Vector2((n - 1) % 7, (n - 1) / 7) * CELL
	at += Vector2(at.y * 0.05, at.x * 0.03) + Vector2(4.5, 6.5)
	return CAL_AT + at / 2.0


func _props() -> void:
	var t := Time.get_ticks_msec() / 1000.0
	props.draw_rect(Rect2(CAL_AT + Vector2(3, 4), Vector2(71, 68)), Color(0, 0, 0, 0.35))
	_put(CAL, CAL_AT)
	for n in range(1, mini(day, Data.LAST_NIGHT + 1)):
		_put(Rect2(n * 5 % 6 * 12, 73, 12, 12), date(n) - Vector2(6, 6))
	if day <= Data.LAST_NIGHT:
		_put(Rect2(72, 73, 14, 14), date(day) - Vector2(6.75, 6.75))
	props.draw_rect(Rect2(RADIO_AT + Vector2(6, 22), Vector2(56, 37)), Color(0, 0, 0, 0.35))
	_put(RADIO, RADIO_AT)
	# 주파수 창의 불빛이 약하게 일렁이고 가끔 신호등이 켜진다
	var glow := 0.10 + 0.05 * sin(t * 2.1) + (0.06 if fmod(t, 3.7) < 0.08 else 0.0)
	for i in 3:
		props.draw_rect(Rect2(RADIO_AT + Vector2(33, 27), Vector2(19.5, 7.5)).grow(i * 1.5), Color(1.0, 0.72, 0.25, glow / (i + 1)))
	if fmod(t, 2.2) < 0.25:
		props.draw_rect(Rect2(RADIO_AT + Vector2(52.5, 38), Vector2(3, 3)), Color(1.0, 0.2, 0.15, 0.35))
		props.draw_rect(Rect2(RADIO_AT + Vector2(53.5, 39), Vector2(1.5, 1.5)), Color("ff5040"))
