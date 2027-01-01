class_name BloodBand
extends Control
## 상점 목록의 계약 줄. 핏자국 위로 맥박이 지나간다.

var age := 0.0


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _process(dt: float) -> void:
	age += dt
	queue_redraw()


func _draw() -> void:
	draw_texture_rect_region(Pact.ART, Rect2(Vector2.ZERO, Vector2(300, 20)), Pact.smear(age))
