class_name Fight
extends RefCounted
## 근접 무기를 든 몸. 동작마다 온몸을 그려 둔 칸(tools/fight.py)을 골라 그린다.
## 걸을 때는 다리만 걷는 그림으로 갈아 끼우고, 윗몸은 골반에 맞춰 얹는다.

const CELL := 20  ## moves.gd 의 한 칸이 쓰는 수


static func has(id: String) -> bool:
	return Moves.LIST.has(id)


## 겨눈 각도(오른쪽을 볼 때의 값)에 가장 가까운 줄
static func row(who: String, move: String, a: float) -> int:
	var rows: Array = Moves.START[who][move]
	if rows.size() == 1:
		return 0
	var aims: Array = Moves.AIMS[who]
	var best := 0
	for i in aims.size():
		if absf(aims[i] - a) < absf(aims[best] - a):
			best = i
	return best


## 공격을 시작한 뒤 지난 시간으로 동작의 때(0~1)를 구한다. from: 모으던 자세에서 이어질 때의 첫 때
static func at(move: String, swung: float, pace: float, from := 0.0) -> float:
	var m: Dictionary = Moves.LIST[move]
	var wind := wait(move, pace, from)
	if swung < wind:
		return lerpf(from, m.hit, swung / wind)
	return minf(1.0, m.hit + (1.0 - m.hit) * (swung - wind) / maxf(0.001, float(m.rest) * pace))


## 휘두르기 시작해 맞을 때까지 걸리는 시간
static func wait(move: String, pace: float, from := 0.0) -> float:
	var m: Dictionary = Moves.LIST[move]
	return float(m.wind) * pace * (1.0 - from / maxf(0.001, m.hit)) if m.hit > 0.0 else 0.0


## 공격 주기가 동작보다 짧으면 그만큼 빨리 움직인다
static func pace(move: String, period: float) -> float:
	var m: Dictionary = Moves.LIST[move]
	return minf(1.0, period / (float(m.wind) + float(m.rest)))


## 동작의 때에 맞는 칸
static func frame(move: String, t: float) -> int:
	if t >= 1.0:
		return 0
	var times: Array = Moves.LIST[move].t
	var best := 0
	for i in times.size():
		if absf(times[i] - t) < absf(times[best] - t):
			best = i
	return best


## 숨 쉬는 칸(k: 숨의 어디쯤인가 0~1). k가 1이면 뛰는 칸
static func extra(move: String, k: float) -> int:
	var m: Dictionary = Moves.LIST[move]
	return m.t.size() + int(k * m.extra) if m.extra > 0 else 0


## legs가 0 이상이면 걷는 다리의 칸 번호. over: 주인공에 덧그리는 조각 [이름, 색] (marks.gd 의 wear). 윗몸이 옮겨진 거리를 돌려준다
static func draw(c: CanvasItem, who: String, move: String, line: int, cell: int, feet: Vector2, face: int, legs := -1, white := false, over := []) -> Vector2:
	var data: Array = Moves.CELLS[who]
	var k := (int(Moves.START[who][move][line]) + cell) * CELL
	var id := "fight_" + who
	var tex: Texture2D = Art.SHEETS[id].tex
	var tint := Color(Art.WHITE, Art.WHITE, Art.WHITE) if white else Color.WHITE
	var shift := Vector2.ZERO
	c.draw_set_transform(feet, 0.0, Vector2(face, 1))
	if legs >= 0:
		var l: Array = Moves.LEGS[who][legs]
		shift = Vector2(l[6] - data[k + 18], l[7] - data[k + 19])
	for part in 3:
		var j := k + part * 6
		if part == 1 and legs >= 0:
			var l: Array = Moves.LEGS[who][legs]
			_put(c, tex, l, 0, Vector2.ZERO, tint)
		elif data[j + 2] > 0:
			_put(c, tex, data, j, shift if part != 1 else Vector2.ZERO, tint)
		for o: Array in over:
			if part == 2 and o[0] == "vest":
				Marks.wear(c, "vest_fight", k / CELL, shift, tint)
			elif part != 1 and o[0] != "vest":
				Marks.wear(c, o[0] + ("_back" if part == 0 else "_front"), k / CELL, shift, o[1])
	c.draw_set_transform(Vector2.ZERO)
	return shift


static func _put(c: CanvasItem, tex: Texture2D, q: Array, k: int, shift: Vector2, tint: Color) -> void:
	var size := Vector2(q[k + 2] + 2, q[k + 3] + 2)
	c.draw_texture_rect_region(tex, Rect2(Vector2(q[k + 4] - 1, q[k + 5] - 1) / Cells.K + shift, size / Cells.K), Rect2(Vector2(q[k] - 1, q[k + 1] - 1), size), tint)


## 동작의 때에 무기를 쥔 손과 무기 끝(발밑에서 잰 자리) [손, 끝, 몸 너머인가]
static func path(who: String, move: String, line: int, t: float) -> Array:
	var p: Array = Moves.PATHS[who][move][line]
	var k := clampf((t - p[0]) / maxf(0.001, p[1] - p[0]), 0.0, 1.0) * 24.0
	var i := mini(23, int(k))
	var a: Array = p[2]
	var f := k - i
	var j := i * 5
	return [Vector2(a[j], a[j + 1]).lerp(Vector2(a[j + 5], a[j + 6]), f), Vector2(a[j + 2], a[j + 3]).lerp(Vector2(a[j + 7], a[j + 8]), f), a[j + 4] > 0]


## 무기 끝이 지나간 길을 따라 남는 잔상
static func trail(c: CanvasItem, who: String, move: String, line: int, t: float, feet: Vector2, face: int, reach: float, shift: Vector2) -> void:
	var id := move.get_slice("_", 0)
	var look: Dictionary = Holds.TRAILS[id]
	var hit: float = Moves.LIST[move].hit
	var first := hit - 0.12
	var last := hit + (0.24 if id == "knife2" else 0.14)
	if t <= first or t >= last + 0.2:
		return
	var fade := 1.0 - clampf((t - last + 0.06) / 0.24, 0.0, 1.0)
	var top: Array = path(who, move, line, hit)
	# 공격 범위가 늘면 잔상도 그만큼 멀리 간다
	var grow := clampf(reach / maxf(1.0, (top[1] as Vector2).distance_to(Vector2(0, -43))), 1.0, 1.8)
	var outer := PackedVector2Array()
	var inner := PackedVector2Array()
	var hidden := []
	var end := minf(t, last)
	for i in 25:
		var q := i / 24.0
		var p := path(who, move, line, maxf(first, end - (0.19 if look.has("slim") else 0.15) * (1.0 - q)))
		var hand: Vector2 = p[0]
		var far: Vector2 = hand + (p[1] - hand) * grow
		outer.append(far + shift)
		inner.append(far.lerp(hand, float(look.w) * (sin(q * PI) if look.has("slim") else 0.15 + 0.85 * q)) + shift)
		hidden.append(p[2])
	c.draw_set_transform(feet, 0.0, Vector2(face, 1))
	for i in 24:
		if hidden[i] or outer[i].distance_squared_to(outer[i + 1]) < 0.2:
			continue
		var q := (i + 0.5) / 24.0
		if look.has("slim"):
			q = 0.35 + 0.65 * q
		var near := Color(look.c[0], look.a * fade * q * (0.6 if not look.has("slim") else 1.0))
		var far := Color(look.c[1], look.a * fade * q)
		c.draw_primitive(PackedVector2Array([outer[i], outer[i + 1], inner[i + 1], inner[i]]), PackedColorArray([far, far, near, near]), PackedVector2Array())
		if look.has("line"):
			c.draw_line(outer[i], outer[i + 1], Color(look.line, 0.85 * fade * q), 1.0, true)
		if look.has("scratch"):
			for j in 3:
				if (i + j * 2) % 6 > 1 and i > 7:
					var k := 0.25 + j * 0.22
					c.draw_line(outer[i].lerp(inner[i], k), outer[i + 1].lerp(inner[i + 1], k), Color(look.line, 0.5 * fade * q), 1.0)
	c.draw_set_transform(Vector2.ZERO)


## 찌르거나 미는 무기의 자국. 그려진 칸의 무기 끝에서 나오고, 무기가 놓인 각도를 그대로 따른다
static func stab(c: CanvasItem, who: String, move: String, line: int, cell: int, feet: Vector2, face: int, more: float, shift: Vector2) -> void:
	var id := move.get_slice("_", 0)
	var look: Dictionary = Holds.TRAILS[id]
	var m: Dictionary = Moves.LIST[move]
	if cell >= m.t.size():
		return
	var t: float = m.t[cell]
	var past := t - float(m.hit)
	if past < -0.11 or past > 0.34:
		return
	var p := path(who, move, line, t)
	var dir := ((p[1] as Vector2) - (p[0] as Vector2)).normalized()
	var n := dir.orthogonal()
	var tip: Vector2 = p[1] + shift + dir * more
	var fade := 1.0 - clampf(past / 0.34, 0.0, 1.0)
	c.draw_set_transform(feet, 0.0, Vector2(face, 1))
	if id.begins_with("shield"):
		for j in 5:
			var side := n * (j - 2) * 9.0
			var from := tip + side + dir * (3.0 - absf(j - 2) * 1.5)
			c.draw_line(from, from + dir * (5.0 + 4.0 * absf(2 - j)) + side * 0.12, Color(look.c[1], look.a * fade), 1.5)
	else:
		var long := (16.0 if id == "knife" else 40.0) * (0.5 + 0.5 * fade) + more
		var half := 2.6 if id == "knife" else 4.0
		var col := Color(look.c[1], look.a * fade)
		c.draw_primitive(PackedVector2Array([tip - dir * long, tip - dir * 6.0 + n * half, tip, tip - dir * 6.0 - n * half]), PackedColorArray([Color(look.c[0], 0.0), col, col, col]), PackedVector2Array())
		for side: float in [-1.0, 1.0]:  # 칼날 곁으로 스치는 가는 줄
			var near := tip - dir * 5.0 + n * side * (half + 2.5)
			c.draw_line(near, near - dir * long * 0.7, Color(look.c[1], look.a * 0.8 * fade), 1.0)
		if absf(past) < 0.04:  # 가장 멀리 뻗은 순간 칼끝이 번쩍인다
			for q: Vector2 in [dir * 5.0, n * 3.5]:
				c.draw_line(tip - q, tip + q, Color(1, 1, 1, 0.85), 1.0)
		if look.has("line"):
			var hand: Vector2 = p[0] + shift
			var bow := PackedVector2Array()
			for i in 9:
				bow.append(hand + dir.rotated(lerpf(-0.4, 0.28, i / 8.0)) * hand.distance_to(tip))
			c.draw_polyline(bow, Color(look.line, 0.6 * fade), 2.0, true)
	c.draw_set_transform(Vector2.ZERO)
