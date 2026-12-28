class_name PauseMap
extends Control
## 일시정지 창의 구겨진 서울 지도. 지나온 날은 핏빛 점으로 이어지고 오늘 자리는 깜빡인다

const MAP := preload("res://art/pause_map.png")
const PROPS := preload("res://art/pause_props.png")
## 도시에서 지하철을 타고 강을 건너 병원까지
const ROUTE: Array[Vector2] = [Vector2(28, 150), Vector2(52, 132), Vector2(84, 142), Vector2(104, 122), Vector2(126, 102), Vector2(122, 70), Vector2(136, 48), Vector2(160, 46), Vector2(178, 24)]
const PLACES := [[Vector2(28, 150), "도시"], [Vector2(118, 116), "지하철"], [Vector2(178, 24), "병원"]]

var day := 1
var line := Curve2D.new()


func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	texture_filter = TEXTURE_FILTER_NEAREST
	for i in ROUTE.size():
		var way := (ROUTE[mini(i + 1, ROUTE.size() - 1)] - ROUTE[maxi(i - 1, 0)]) / 6.0
		line.add_point(ROUTE[i], -way, way)


func _process(_dt: float) -> void:
	queue_redraw()


func spot(n: int) -> Vector2:
	return line.sample_baked(line.get_baked_length() * (n - 1) / float(Data.LAST_NIGHT - 1))


func _draw() -> void:
	var t := Time.get_ticks_msec() / 1000.0
	draw_rect(Rect2(3, 4, 212, 176), Color(0, 0, 0, 0.45))
	draw_texture(MAP, Vector2.ZERO)
	for n in range(1, Data.LAST_NIGHT + 1):
		var at := spot(n)
		if n < Data.LAST_NIGHT:
			var to := spot(n + 1)
			draw_line(at.lerp(to, 0.3), at.lerp(to, 0.7), Color("8e141c") if n < day else Color(0.16, 0.13, 0.1, 0.55), 1.6 if n < day else 1.0)
		if n < day:
			draw_circle(at, 1.6, Color("a01820"))
		elif n > day:
			draw_circle(at, 2.0 if n % 10 == 0 else 1.1, Color(0.16, 0.13, 0.1, 0.8))
	for place in PLACES:
		_name(place[0] + Vector2(0, 14 if place[1] != "병원" else 15), place[1])
	draw_string_outline(Ui.SMALL, Vector2(26, 80), "한강", HORIZONTAL_ALIGNMENT_LEFT, -1, 10, 2, Color("33413f"))
	draw_string(Ui.SMALL, Vector2(26, 80), "한강", HORIZONTAL_ALIGNMENT_LEFT, -1, 10, Color("a9c0ba"))
	var here := spot(day)
	var beat := fmod(t, 1.4) / 1.4
	draw_arc(here, 3.0 + beat * 8.0, 0, TAU, 24, Color(Ui.HOT, 1.0 - beat), 1.4, true)
	draw_circle(here, 4.0, Color(0.05, 0.03, 0.02))
	draw_circle(here, 2.8, Ui.HOT)
	draw_texture_rect_region(PROPS, Rect2(156, 128, 62, 56), Rect2(62, 0, 62, 56))
	draw_texture_rect_region(PROPS, Rect2(-12, 0, 62, 56), Rect2(0, 0, 62, 56))
	if fmod(t, 2.2) < 0.25:  # 무전기 불빛
		draw_rect(Rect2(38, 20, 2, 2), Color("ff4030"))


func _name(at: Vector2, text: String) -> void:
	var w := Ui.SMALL.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 10).x
	at.x = maxf(at.x, w / 2.0 + 6.0)
	draw_string_outline(Ui.SMALL, at - Vector2(w / 2.0, 0), text, HORIZONTAL_ALIGNMENT_LEFT, -1, 10, 3, Color("d2c39a"))
	draw_string(Ui.SMALL, at - Vector2(w / 2.0, 0), text, HORIZONTAL_ALIGNMENT_LEFT, -1, 10, Color("2a1c16"))
