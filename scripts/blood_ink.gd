class_name BloodInk
extends RefCounted
## 피로 쓴 글자. 굵은 도트 글자가 다 써지고 나면 획 끝에 피가 고였다가 흘러내린다. 한 도트가 화면 한 칸이다

const FONT_SIZE := 12
const TONES := [Color("d0262c"), Color("a01620"), Color("80111a")]  ## 위에서 아래로 짙어진다
const EDGE := Color("14060a")

var text := ""
var glyphs: Array[Dictionary] = []  ## 글자마다 {x, dots, edge}
var runs: Array[Dictionary] = []  ## 흘러내리는 줄기 {at, long, speed, wait, big}
var wide := 0.0


func _init(what: String) -> void:
	text = what
	var x := 0
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(what)
	for ch in what:
		var got := _dots(ch)
		var dots := {}
		for q: Vector2i in got:
			dots[q] = true
		var edge := {}
		for q: Vector2i in got:
			for o in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				if not dots.has(q + o):
					edge[q + o] = true
		glyphs.append({"x": x, "dots": got, "edge": edge.keys()})
		# 아래가 끝까지 비어 있는 획의 끝에서만 흐른다
		var ends: Array[Vector2i] = []
		for q: Vector2i in got:
			if q.y >= -4 and dots.has(q + Vector2i(1, 0)) and not got.any(func(o): return o.y > q.y and absi(o.x - q.x) <= 1):
				ends.append(q)
		if ends.size() and got.size() > 8:
			var q: Vector2i = ends[rng.randi_range(0, ends.size() - 1)]
			runs.append({"at": Vector2i(x + q.x, q.y + 1), "long": rng.randf_range(4.0, 9.0), "speed": rng.randf_range(2.5, 5.0), "wait": rng.randf_range(0.0, 1.6), "rest": rng.randf_range(1.6, 3.4)})
		x += int(Ui.BIG.get_string_size(ch, HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE).x)
	wide = x
	for i in mini(4, runs.size()):  # 서너 줄기만 길게 흐른다
		var r: Dictionary = runs[int((i + 0.5) * runs.size() / minf(4.0, runs.size()))]
		r.long = rng.randf_range(17.0, 30.0)
		r.speed = rng.randf_range(6.0, 10.0)
		r.wait *= 0.5


## 글꼴에서 한 글자의 도트를 꺼낸다. 글자가 놓이는 줄이 y = 0
static func _dots(ch: String) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var ts := TextServerManager.get_primary_interface()
	var font: RID = Ui.BIG.get_rids()[0]
	var size := Vector2i(FONT_SIZE, 0)
	var id := ts.font_get_glyph_index(font, FONT_SIZE, ch.unicode_at(0), 0)
	ts.font_render_glyph(font, size, id)
	var page := ts.font_get_glyph_texture_idx(font, size, id)
	if page < 0:
		return out
	var im := ts.font_get_texture_image(font, size, page)
	var uv := ts.font_get_glyph_uv_rect(font, size, id)
	var from := ts.font_get_glyph_offset(font, size, id)
	for y in int(uv.size.y):
		for x in int(uv.size.x):
			if im.get_pixel(int(uv.position.x) + x, int(uv.position.y) + y).a > 0.5:
				out.append(Vector2i(roundi(from.x) + x, roundi(from.y) + y))
	return out


## 가운데가 at.x, 글자가 놓이는 줄이 at.y. t: 글자가 다 써진 뒤 지난 시간. more가 크면 더 길게 흐른다
func draw(c: CanvasItem, at: Vector2, n: int, t: float, a: float, more := 1) -> void:
	var from := (at - Vector2(wide / 2.0, 0)).round()
	for i in mini(n, glyphs.size()):
		var o := from + Vector2(glyphs[i].x, 0)
		for q: Vector2i in glyphs[i].edge:
			c.draw_rect(Rect2(o + Vector2(q), Vector2.ONE), Color(EDGE, a))
	if t > 0.0:
		for r in runs:
			_run(c, from, r, t - r.wait, a, more)
	for i in mini(n, glyphs.size()):
		var o := from + Vector2(glyphs[i].x, 0)
		for q: Vector2i in glyphs[i].dots:
			c.draw_rect(Rect2(o + Vector2(q), Vector2.ONE), Color(TONES[0 if q.y < -6 else 1 if q.y < -2 else 2], a))


func _run(c: CanvasItem, from: Vector2, r: Dictionary, t: float, a: float, more: int) -> void:
	if t <= 0.0:
		return
	var o := from + Vector2(r.at)
	var pool := clampf(t / 0.7, 0.0, 1.0)  # 먼저 획 아래에 고인다
	var far: float = r.long * (0.8 + 0.2 * more)
	var long := roundf(far * (1.0 - exp(-maxf(0.0, t - 0.5) * r.speed / far)))
	var rows: Array[Vector2] = [Vector2(-1, 4) if pool >= 1.0 else Vector2(0, 2)]  # 한 줄마다 [왼쪽, 폭]
	if pool >= 1.0:
		rows.append(Vector2(0, 2))
	for i in int(long):
		rows.append(Vector2(0, 2 if i < long * 0.45 else 1))
	# 끝에 맺힌 방울. 떨어지고 나면 다시 맺힌다
	var beat := fmod(maxf(0.0, t - 1.5), r.rest)
	var swell := t < 1.5 or beat > 0.9
	if long >= 3.0:
		rows.append_array([Vector2(-1, 3), Vector2(-1, 3), Vector2(0, 1)] if swell else [Vector2(0, 1)])
	for i in rows.size():
		c.draw_rect(Rect2(o + Vector2(rows[i].x - 1, i), Vector2(rows[i].y + 2, 1)), Color(EDGE, a))
	c.draw_rect(Rect2(o + Vector2(rows[-1].x, rows.size()), Vector2(rows[-1].y, 1)), Color(EDGE, a))
	for i in rows.size():
		c.draw_rect(Rect2(o + Vector2(rows[i].x, i), Vector2(rows[i].y, 1)), Color(TONES[2 if i < 2 else 1], a))
	if long >= 3.0 and swell:
		c.draw_rect(Rect2(o + Vector2(-1, rows.size() - 3), Vector2.ONE), Color("ee6a60", a))
	if long >= 3.0 and not swell and beat < 0.6:
		var y := roundf(rows.size() + 200.0 * beat * beat)
		c.draw_rect(Rect2(o + Vector2(0, y - 1), Vector2(1, 1)), Color(TONES[1], a))
		c.draw_rect(Rect2(o + Vector2(-1, y), Vector2(3, 2)), Color(TONES[1], a))
