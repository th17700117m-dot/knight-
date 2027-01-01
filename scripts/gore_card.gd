class_name GoreCard
extends Control
## 위험한 거래 카드. 피가 흐르고 살점이 꿈틀거리고 뼈가 튀어나온다. 그림은 art/pact.png

var age := 0.0


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _process(dt: float) -> void:
	age += dt
	queue_redraw()


func _draw() -> void:
	draw_texture_rect_region(Pact.ART, Rect2(Vector2.ZERO, size), Pact.card(age))
