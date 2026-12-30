class_name Plate
extends StyleBox
## 모서리를 비스듬히 깎은 낡은 군용 금속판. 창, 버튼, 칸이 모두 이 모양을 쓴다

var base := Color("24282d")
var edge := Color("565c66")
var smear := false  ## 왼쪽에 피 묻은 손자국이 찍힌다 (마우스를 올렸을 때)
var room := 99.0  ## 글자 앞의 빈 폭
var gore := false  ## 구석에 옅은 피
var a := 1.0
var down := false  ## 눌려서 들어간 모양
const CALM := -1  ## 녹과 흠집이 없는 판. 글자가 끝까지 차는 낮은 칸에 쓴다
var grain := 0  ## 흠집 자리를 고르는 수. 같은 크기라도 판마다 다르다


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
	paint(to, rect, base, edge, smear, gore, room, grain, down)


## 깎인 모서리의 크기. 작은 칸은 조금만, 큰 창은 크게 깎는다
static func cut(r: Rect2) -> float:
	return clampf(minf(r.size.x, r.size.y) * 0.26, 1.5, 9.0)


## 귀를 계단으로 깎은 테두리. 도트 하나가 논리 반 칸이다
static func shape(r: Rect2, c: float) -> PackedVector2Array:
	return _edge(r, c, null)


## rng가 있으면 변이 군데군데 한두 도트 찌그러진다
static func _edge(r: Rect2, c: float, rng: RandomNumberGenerator) -> PackedVector2Array:
	var big := maxi(1, roundi(c * 2.0))
	var few := maxi(1, roundi(c * 0.9))
	var size := (r.size * 2.0).round()
	var out := PackedVector2Array()
	# 네 변을 시계 방향으로. 변마다 시작점, 나아가는 쪽, 안쪽, 길이, 그 끝의 깎인 크기
	var sides := [[Vector2(big, 0), Vector2(1, 0), Vector2(0, 1), size.x - big - few, few], [Vector2(size.x, few), Vector2(0, 1), Vector2(-1, 0), size.y - few - big, big],
		[Vector2(size.x - big, size.y), Vector2(-1, 0), Vector2(0, -1), size.x - big - few, few], [Vector2(0, size.y - few), Vector2(0, -1), Vector2(1, 0), size.y - few - big, big]]
	for s in sides:
		var at: Vector2 = s[0]
		var go: Vector2 = s[1]
		var in_: Vector2 = s[2]
		var long: float = s[3]
		out.append(at)
		if rng != null:
			var x := rng.randf_range(4.0, 40.0)
			while x < long - 14.0:
				var n := roundf(rng.randf_range(3.0, 10.0))
				x = roundf(x)
				var deep := 1.0 if rng.randf() < 0.75 else 2.0
				if deep > 1.0:
					out.append_array([at + go * x, at + go * x + in_, at + go * (x + 1.0) + in_, at + go * (x + 1.0) + in_ * 2.0, at + go * (x + n) + in_ * 2.0, at + go * (x + n) + in_, at + go * (x + n + 1.0) + in_, at + go * (x + n + 1.0)])
				else:
					out.append_array([at + go * x, at + go * x + in_, at + go * (x + n) + in_, at + go * (x + n)])
				x += n + rng.randf_range(16.0, 90.0)
		at += go * long
		out.append(at)
		for i in int(s[4]):  # 귀: 한 칸 들어가고 한 칸 나아간다
			at += in_
			out.append(at)
			at += go
			if i < int(s[4]) - 1:
				out.append(at)
	return Transform2D(0.0, Vector2(0.5, 0.5), 0.0, r.position) * out


static func fill(to: RID, pts: PackedVector2Array, r: Rect2, top: Color, bottom: Color) -> void:
	var cols := PackedColorArray()
	for p in pts:
		cols.append(top.lerp(bottom, clampf((p.y - r.position.y) / maxf(1.0, r.size.y), 0.0, 1.0)))
	RenderingServer.canvas_item_add_polygon(to, pts, cols)


static func outline(to: RID, pts: PackedVector2Array, col: Color, width := 1.0) -> void:
	var loop := pts.duplicate()
	loop.append(pts[0])
	RenderingServer.canvas_item_add_polyline(to, loop, PackedColorArray([col]), width)


## 판에 얹는 도트 그림. 자리는 gen_plate.py 와 같아야 한다
const SKIN := preload("res://art/plate.png")
const TILE := Vector2(256, 128)
static var made := {}  ## 크기와 흠집 번호마다 한 번만 만든 모양


## 크기가 같으면 모양도 같다: 겹겹의 테두리와, 얹을 그림 조각들
static func _forge(size: Vector2, grain: int, blood: bool) -> Dictionary:
	var key := [size, grain, blood]
	if made.has(key):
		return made[key]
	if made.size() > 400:
		made.clear()
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([int(size.x * 2), int(size.y * 2), grain])
	var r := Rect2(Vector2.ZERO, size)
	var c := cut(r)
	var big := size.y > 100.0
	var card := size.y > 44.0 and not big  ## 글이 가득 차는 칸. 안쪽은 비워 둔다
	var wide := size.y > 15.0
	var outer := _edge(r, c, rng if wide else null)
	var ring := _in(outer, 0.5)
	var lit := _cross(ring, Transform2D(0.0, Vector2(-0.5, -0.5)) * ring)
	var mid := _cross(lit, Transform2D(0.0, Vector2(0.5, 0.5)) * ring)
	var groove := _in(outer, 2.0 if wide else 1.0)
	var face := _in(outer, 2.5 if wide else 1.5)
	var out := {"outer": outer, "ring": ring, "lit": lit, "mid": mid, "groove": groove, "face": face, "bands": [], "bits": []}
	if size.y > 8.0:
		# 위는 빛을 받고 아래로 갈수록 그늘지는 것을 네 단계로 끊는다
		for band in [[0.0, 0.14, Color(1, 1, 1, 0.055)], [0.0, 0.42, Color(1, 1, 1, 0.03)], [0.66, 1.0, Color(0, 0, 0, 0.13)], [0.86, 1.0, Color(0, 0, 0, 0.14)]]:
			for part in Geometry2D.intersect_polygons(face, _strip(size, band[0], band[1], rng)):
				out.bands.append([part, band[2]])
	var from := Vector2(rng.randi_range(0, 511), rng.randi_range(0, 255)) / 2.0
	for y in ceili((size.y + from.y) / TILE.y):
		for x in ceili((size.x + from.x) / TILE.x):
			_bit(out, face, Vector2(x, y) * TILE - from, Rect2(Vector2.ZERO, TILE))
	if not wide or grain == CALM:
		made[key] = out
		return out
	var many := clampi(int((size.x + size.y) / 75.0), 1, 9)
	for i in many:  # 변을 따라 벗겨진 칠과 눌린 자국
		var small := size.y < 34.0 or rng.randf() < 0.5
		var part := Rect2(rng.randi_range(0, 7) * 16, 136 if small else 128, 9 if small else 15, 4.5 if small else 7)
		var at := Vector2(rng.randf_range(2.0, size.x - part.size.x - 2.0), 1.0 - rng.randf_range(0.0, 2.0) if rng.randf() < 0.5 else size.y - part.size.y + rng.randf_range(-1.0, 1.0))
		if big and rng.randf() < 0.45:
			at = Vector2(rng.randf_range(-2.0, 1.0) if rng.randf() < 0.5 else size.x - part.size.x + 1.0, rng.randf_range(8.0, size.y - 14.0))
		_bit(out, ring, at, part)
	for i in 0 if card else clampi(int(size.x / 90.0), 0, 5):  # 글자가 놓이는 가운데는 비운다
		var x := rng.randf_range(6.0, size.x - 20.0) if big else rng.randf_range(size.x * 0.68, size.x - 20.0) if rng.randf() < 0.6 else rng.randf_range(16.0, size.x * 0.25)
		_bit(out, face, Vector2(x, rng.randf_range(3.0, maxf(3.5, size.y - 10.0))), Rect2(rng.randi_range(0, 7) * 16, 142, 14, 7))
	for i in 0 if card else clampi(int(size.x / 80.0), 1, 5):  # 녹물은 윗변에서 흘러내린다
		_bit(out, groove, Vector2(rng.randf_range(c + 1.0, size.x - 9.0), 1.5), Rect2(128 + rng.randi_range(0, 7) * 8, 128, 6, 20))
	if big:
		var ends := [Vector2(c + 1, 4), Vector2(size.x - 10, 5), Vector2(4, size.y - 10), Vector2(size.x - c - 6, size.y - 9.5)]
		for i in 4:
			_bit(out, groove, ends[i] + Vector2(0.5, 4.0), Rect2(128 + (i * 3 + grain) % 8 * 8, 128, 6, 20))
			_bit(out, face, ends[i], Rect2(192 + i % 2 * 8, 128, 6, 6))
		_bit(out, outer, Vector2(rng.randf_range(size.x * 0.12, size.x * 0.3), -1.0), Rect2(192, 136, 30, 4.5))
		_bit(out, outer, Vector2(rng.randf_range(size.x * 0.55, size.x * 0.8), size.y - 3.5), Rect2(192, 142, 30, 4.5))
	elif size.x > 60.0 and size.y > 21.0 and not card:
		for at in [Vector2(size.x - 7.5, 4), Vector2(size.x - c - 4.5, size.y - 7), Vector2(c + 1.0, 4), Vector2(4.5, size.y - 7)]:
			_bit(out, face, at, Rect2(208, 128, 3, 3))
	if blood:
		_bit(out, face, Vector2(size.x - (38.0 if size.x > 550.0 else 72.0), -4.0), Rect2(0, 152, 64, 50))
		if size.x > 400.0:
			_bit(out, face, Vector2(4.0, size.y - 42.0), Rect2(64, 152, 64, 50))
	made[key] = out
	return out


static func _in(pts: PackedVector2Array, by: float) -> PackedVector2Array:
	return _most(Geometry2D.offset_polygon(pts, -by, Geometry2D.JOIN_MITER), pts)


static func _cross(p: PackedVector2Array, q: PackedVector2Array) -> PackedVector2Array:
	return _most(Geometry2D.intersect_polygons(p, q), p)


static func _most(all: Array[PackedVector2Array], other: PackedVector2Array) -> PackedVector2Array:
	var best := other
	var n := 0
	for p in all:
		if p.size() > n:
			n = p.size()
			best = p
	return best


## 끝이 울퉁불퉁한 가로 띠
static func _strip(size: Vector2, from: float, to: float, rng: RandomNumberGenerator) -> PackedVector2Array:
	var top := from <= 0.0
	var out := PackedVector2Array([Vector2(size.x, 0.0 if top else size.y), Vector2(0.0, 0.0 if top else size.y)])
	var y := size.y * (to if top else from)
	var x := 0.0
	while x < size.x:
		var at := roundf((y + rng.randf_range(-0.05, 0.05) * minf(size.y, 60.0)) * 2.0) / 2.0
		var next := minf(size.x, x + roundf(rng.randf_range(6.0, 50.0)) / 2.0)
		out.append(Vector2(x, at))
		out.append(Vector2(next, at))
		x = next
	return out


## 그림 한 조각을 판 안쪽만 남기고 얹는다
static func _bit(out: Dictionary, inside: PackedVector2Array, at: Vector2, part: Rect2) -> void:
	at = (at * 2.0).round() / 2.0
	var all := SKIN.get_size() / 2.0
	var e := at + part.size
	for poly in Geometry2D.intersect_polygons(inside, PackedVector2Array([at, Vector2(e.x, at.y), e, Vector2(at.x, e.y)])):
		var uv := PackedVector2Array()
		for p in poly:
			uv.append((p - at + part.position) / all)
		out.bits.append([poly, uv])


static func paint(to: RID, r: Rect2, bg: Color, line: Color, wet := false, blood := false, room := 99.0, grain := 0, down := false) -> void:
	r = Rect2((r.position * 2.0).round() / 2.0, (r.size * 2.0).round() / 2.0)
	if r.size.x < 5.0 or r.size.y < 5.0:
		RenderingServer.canvas_item_add_rect(to, r, line)
		RenderingServer.canvas_item_add_rect(to, r.grow(-0.5), bg)
		return
	var m := _forge(r.size, grain, blood)
	var at := Transform2D(0.0, r.position + (Vector2(0, 1) if down else Vector2.ZERO))
	var alpha := bg.a
	var rim := Color(bg, 1.0).blend(line)
	var flat := func(pts: PackedVector2Array, col: Color):
		RenderingServer.canvas_item_add_polygon(to, at * pts, PackedColorArray([col]))
	if r.size.y > 10.0 and not down:
		RenderingServer.canvas_item_add_polygon(to, Transform2D(0.0, r.position + Vector2(0.5, 1.5)) * (m.outer as PackedVector2Array), PackedColorArray([Color(0, 0, 0, 0.5 * alpha)]))
	flat.call(m.outer, Color(0.025, 0.027, 0.035, alpha))
	flat.call(m.ring, Color(rim.darkened(0.45), alpha))
	flat.call(m.lit, Color(rim.darkened(0.6) if down else rim.lightened(0.3), alpha))
	flat.call(m.mid, Color(rim, alpha))
	flat.call(m.groove, Color(bg.darkened(0.62), alpha))
	flat.call(m.face, bg)
	for b in m.bands:
		flat.call(b[0], Color(b[1], b[1].a * alpha))
	var skin := SKIN.get_rid()
	var shade := PackedColorArray([Color(1, 1, 1, alpha)])
	for b in m.bits:
		RenderingServer.canvas_item_add_polygon(to, at * (b[0] as PackedVector2Array), shade, b[1], skin)
	if wet:
		_smear(to, Rect2(r.position + at.origin - r.position, r.size), room)


const HANDS := preload("res://art/smear.png")
const HAND := Vector2(13, 28)  ## 손자국 하나의 크기. 한 도트가 반 칸이다


## 왼쪽 끝을 짚은 피 묻은 손자국. room은 글자 앞의 빈 폭이라, 좁으면 손이 판 밖으로 밀려나 글자를 가리지 않는다
static func _smear(to: RID, r: Rect2, room: float) -> void:
	var at := Vector2(r.position.x + minf(4.0, room - HAND.x), r.position.y + clampf((r.size.y - 25.0) * 0.4, -3.0, 5.0)).round()
	var which := posmod(int(r.size.x * 3.0 + r.size.y), 3)
	var inside := shape(r.grow(-1.0), cut(r))
	for part in Geometry2D.intersect_polygons(inside, PackedVector2Array([at, at + Vector2(HAND.x, 0), at + HAND, at + Vector2(0, HAND.y)])):
		var uv := PackedVector2Array()
		for p in part:
			uv.append(Vector2((which + (p.x - at.x) / HAND.x) / 3.0, (p.y - at.y) / HAND.y))
		RenderingServer.canvas_item_add_polygon(to, part, PackedColorArray([Color.WHITE]), uv, HANDS.get_rid())
