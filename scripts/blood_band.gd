class_name BloodBand
extends Control
## 상점 목록의 계약 줄. 핏빛 띠가 심장처럼 뛴다.

var age := 0.0


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _process(dt: float) -> void:
	age += dt
	queue_redraw()


## 두근, 두근, 쉬고
func _beat() -> float:
	var t := fmod(age, 2.4)
	return maxf(exp(-pow((t - 0.35) / 0.16, 2.0)), 0.65 * exp(-pow((t - 0.8) / 0.22, 2.0)))


func _draw() -> void:
	var col := Color("26060a").lerp(Color("4c0b12"), _beat())
	draw_rect(Rect2(Vector2.ZERO, size), col)
	draw_rect(Rect2(0, size.y - 1, size.x, 1), Color("6a1018"))
