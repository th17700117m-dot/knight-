class_name Slab
extends Control
## 테두리 없는 어두운 판. 뒤가 비쳐 보이고, 고른 것만 왼쪽에 색 띠가 붙는다

var tone := Color(0.035, 0.04, 0.05, 0.66)
var bar := Color(0, 0, 0, 0)
var corner := Color(0, 0, 0, 0)  ## 네 귀의 꺾쇠. 진화한 무기에 붙는다


static func lay(parent: Node, r: Rect2, alpha := 0.66, side := Color(0, 0, 0, 0)) -> Slab:
	var s := Slab.new()
	s.mouse_filter = MOUSE_FILTER_IGNORE
	s.tone.a = alpha
	s.bar = side
	parent.add_child(s)
	s.position = r.position
	s.size = r.size
	return s


func _draw() -> void:
	var r := Rect2(Vector2.ZERO, size)
	var c := minf(5.0, size.y * 0.3)
	draw_colored_polygon(Plate.shape(r, c), tone)
	if size.y > 30.0:
		draw_rect(Rect2(c, 0, size.x - c * 1.5, 1), Color(1, 1, 1, 0.07))
		draw_rect(Rect2(c * 0.5, size.y - 1, size.x - c * 1.5, 1), Color(0, 0, 0, 0.35))
	if bar.a > 0.0:
		draw_rect(Rect2(0, c + 1, 2, size.y - c - 4), bar)
	if corner.a > 0.0:
		for k: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(0, 1), Vector2(1, 1)]:
			var at := Vector2(k.x * size.x, k.y * size.y)
			var to := Vector2(1.0 - 2.0 * k.x, 1.0 - 2.0 * k.y)
			for q in [[0.0, 11.0, corner], [2.0, 6.0, corner.darkened(0.35)]]:
				draw_rect(Rect2(at + to * q[0], Vector2(to.x * q[1], to.y)).abs(), q[2])
				draw_rect(Rect2(at + to * q[0], Vector2(to.x, to.y * q[1])).abs(), q[2])
