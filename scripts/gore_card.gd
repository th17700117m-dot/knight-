class_name GoreCard
extends Control
## 위험한 거래 카드. 피가 흐르고 살점이 꿈틀거리고 뼈가 튀어나온다.

const BLOOD := Color("8a0f18")
const DARK := Color("4a060c")
const FLESH := Color("a8434a")
const BONE := Color("d8cfb4")

var age := 0.0


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	clip_contents = true


func _process(dt: float) -> void:
	age += dt
	queue_redraw()


func _draw() -> void:
	var w := size.x
	var h := size.y
	draw_rect(Rect2(Vector2.ZERO, size), Color("1a0508"))
	# 꿈틀거리는 살점 테두리
	for i in int(w / 7.0) + 1:
		var a := 3.0 + 2.0 * sin(age * 2.5 + i * 1.3)
		draw_rect(Rect2(i * 7, h - a - 1, 8, a + 2), FLESH if i % 3 else DARK)
	for i in int(h / 8.0):
		var a := 2.0 + 1.5 * sin(age * 2.0 + i * 1.7)
		draw_rect(Rect2(0, i * 8, roundf(a), 9), FLESH if i % 2 else DARK)
		draw_rect(Rect2(w - roundf(a), i * 8, 4, 9), FLESH if i % 3 else DARK)
	# 위에서 흘러내리는 피
	for i in int(w / 6.0) + 1:
		var speed := 0.25 + fmod(i * 0.37, 0.3)
		var drop := fmod(age * speed + i * 0.61, 1.0)
		var long := 3.0 + fmod(i * 5.3, 7.0) + drop * 5.0
		draw_rect(Rect2(i * 6, 0, 6, roundf(long * 0.5)), BLOOD)
		draw_rect(Rect2(i * 6 + 1, 0, 3, roundf(long)), BLOOD)
		if i % 4 == 0:
			draw_rect(Rect2(i * 6 + 1, roundf(long + drop * h * 0.8), 2, 3), Color(BLOOD, 1.0 - drop))
	# 양옆에서 물고 있는 갈비뼈
	for i in 3:
		var y := 20 + i * 14
		var poke := roundf(6.0 + 2.0 * sin(age * 1.5 + i))
		draw_rect(Rect2(0, y, poke, 3), BONE)
		draw_rect(Rect2(poke, y + 1, 2, 3), BONE.darkened(0.2))
		draw_rect(Rect2(w - poke, y, poke, 3), BONE)
		draw_rect(Rect2(w - poke - 2, y + 1, 2, 3), BONE.darkened(0.2))
