class_name Plate
extends StyleBox
## 모서리를 비스듬히 깎은 낡은 군용 금속판. 창, 버튼, 칸이 모두 이 모양을 쓴다

var base := Color("24282d")
var edge := Color("565c66")
var smear := false  ## 왼쪽에 핏자국이 묻는다 (마우스를 올렸을 때)
var gore := false  ## 구석에 옅은 피
var a := 1.0


static func make(bg: Color, border: Color, pad := 4.0) -> Plate:
	var p := Plate.new()
	p.base = bg
	p.edge = border
	p.a = bg.a
	p.content_margin_left = pad
	p.content_margin_right = pad
	p.content_margin_top = pad
	p.content_margin_bottom = pad
	return p


func _draw(to: RID, rect: Rect2) -> void:
	paint(to, rect, base, edge, smear, gore)


## 깎인 모서리의 크기. 작은 칸은 조금만, 큰 창은 크게 깎는다
static func cut(r: Rect2) -> float:
	return clampf(minf(r.size.x, r.size.y) * 0.26, 1.5, 9.0)


static func shape(r: Rect2, c: float) -> PackedVector2Array:
	var e := r.end
	var s := c * 0.45
	return PackedVector2Array([Vector2(r.position.x + c, r.position.y), Vector2(e.x - s, r.position.y), Vector2(e.x, r.position.y + s), Vector2(e.x, e.y - c),
		Vector2(e.x - c, e.y), Vector2(r.position.x + s, e.y), Vector2(r.position.x, e.y - s), Vector2(r.position.x, r.position.y + c)])


static func fill(to: RID, pts: PackedVector2Array, r: Rect2, top: Color, bottom: Color) -> void:
	var cols := PackedColorArray()
	for p in pts:
		cols.append(top.lerp(bottom, clampf((p.y - r.position.y) / maxf(1.0, r.size.y), 0.0, 1.0)))
	RenderingServer.canvas_item_add_polygon(to, pts, cols)


static func outline(to: RID, pts: PackedVector2Array, col: Color, width := 1.0) -> void:
	var loop := pts.duplicate()
	loop.append(pts[0])
	RenderingServer.canvas_item_add_polyline(to, loop, PackedColorArray([col]), width, true)


static func paint(to: RID, r: Rect2, bg: Color, line: Color, wet := false, blood := false) -> void:
	var c := cut(r)
	var pts := shape(r, c)
	var alpha := bg.a
	if r.size.y > 10.0:
		var low := Rect2(r.position + Vector2(1, 1.5), r.size)
		fill(to, shape(low, c), low, Color(0, 0, 0, 0.4 * alpha), Color(0, 0, 0, 0.4 * alpha))
	fill(to, pts, r, Color(bg.lightened(0.07), alpha), Color(bg.darkened(0.22), alpha))
	if r.size.y > 10.0:
		_wear(to, r, c, alpha, blood)
		# 안쪽 위는 빛을 받고 아래는 그늘진다
		RenderingServer.canvas_item_add_line(to, r.position + Vector2(c + 0.5, 1.4), Vector2(r.end.x - c * 0.45, r.position.y + 1.4), Color(1, 1, 1, 0.11 * alpha), 0.8)
		RenderingServer.canvas_item_add_line(to, Vector2(r.position.x + c * 0.5, r.end.y - 1.4), Vector2(r.end.x - c, r.end.y - 1.4), Color(0, 0, 0, 0.35 * alpha), 0.8)
	if wet:
		_smear(to, r)
	outline(to, pts, Color(0.02, 0.02, 0.03, 0.9 * alpha), 2.0)
	outline(to, pts, Color(line, line.a * alpha), 1.0)


## 긁힘과 녹. 같은 칸은 늘 같은 자리에 생긴다
static func _wear(to: RID, r: Rect2, c: float, alpha: float, blood: bool) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(r.size.x * 131.0 + r.size.y * 977.0) + 7
	var n := clampi(int(r.size.x * r.size.y / 700.0), 2, 26)
	for i in n:
		var at := Vector2(rng.randf_range(r.position.x + c + 2, r.end.x - c - 2), rng.randf_range(r.position.y + 2.5, r.end.y - 2.5))
		var long := rng.randf_range(2.0, minf(16.0, r.size.x * 0.2))
		var by := Vector2(long, rng.randf_range(-0.5, 0.35) * long)
		var end := at + by
		if end.x > r.end.x - 3.0 or end.y < r.position.y + 2.0 or end.y > r.end.y - 2.0:
			continue
		var bright := rng.randf() < 0.6
		RenderingServer.canvas_item_add_line(to, at, end, Color(0.8, 0.84, 0.9, 0.09 * alpha) if bright else Color(0, 0, 0, 0.24 * alpha), 0.6, true)
	# 모서리부터 스는 녹
	for i in 2 + int(r.size.y > 40.0) * 2:
		var side := i % 2
		var x := r.position.x + rng.randf_range(c, c + 8.0) if side == 0 else r.end.x - rng.randf_range(c, c + 8.0)
		var y := r.end.y - rng.randf_range(1.5, 4.0) if i < 2 else r.position.y + rng.randf_range(2.0, 5.0)
		for k in 5:
			var p := Vector2(x + rng.randf_range(-7, 7), y + rng.randf_range(-2.0, 1.2))
			if Rect2(r.position + Vector2(2, 1.5), r.size - Vector2(5, 3)).has_point(p):
				RenderingServer.canvas_item_add_rect(to, Rect2(p, Vector2(rng.randf_range(0.5, 2.5), 0.5)), Color(0.5, 0.27, 0.13, rng.randf_range(0.2, 0.5) * alpha))
	if r.size.y > 60.0:  # 네 귀의 나사
		for p in [Vector2(r.position.x + c + 1, r.position.y + 5), Vector2(r.end.x - 6, r.position.y + 6), Vector2(r.position.x + 6, r.end.y - 6), Vector2(r.end.x - c - 1, r.end.y - 5)]:
			RenderingServer.canvas_item_add_circle(to, p, 1.6, Color(0, 0, 0, 0.5 * alpha))
			RenderingServer.canvas_item_add_circle(to, p - Vector2(0.2, 0.3), 1.1, Color(0.42, 0.45, 0.5, alpha))
			RenderingServer.canvas_item_add_line(to, p - Vector2(0.8, 0.5), p + Vector2(0.5, 0.0), Color(0, 0, 0, 0.6 * alpha), 0.4)
	if blood:
		var from := Vector2(r.end.x - r.size.x * 0.16, r.position.y + r.size.y * 0.12)
		for i in 26:
			var far := rng.randf() * rng.randf() * 46.0
			var p := from + Vector2.from_angle(rng.randf() * TAU) * far * Vector2(1.0, 0.6)
			if r.grow(-3.0).has_point(p):
				RenderingServer.canvas_item_add_circle(to, p, rng.randf_range(0.4, 2.6 - far * 0.04), Color(0.36, 0.03, 0.05, 0.34 * alpha))


## 손가락으로 문지른 핏자국
static func _smear(to: RID, r: Rect2) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(r.position.y * 13.0 + r.size.x)
	var tall := r.size.y - 5.0
	for i in 4:
		var y := r.position.y + 3.0 + tall * (i + 0.4) / 4.0
		var long := rng.randf_range(0.55, 1.0) * minf(26.0, r.size.x * 0.2)
		var x := r.position.x + 2.5 + cut(r) * (0.7 if i == 0 else 0.1)
		for k in 4:
			var q := k / 4.0
			RenderingServer.canvas_item_add_line(to, Vector2(x + long * q, y + sin(q * 3.0) * 0.6), Vector2(x + long * (q + 0.27), y + sin((q + 0.27) * 3.0) * 0.6),
				Color(0.62, 0.05, 0.07, 0.8 * (1.0 - q)), tall / 5.2 * (1.0 - 0.35 * q), true)
