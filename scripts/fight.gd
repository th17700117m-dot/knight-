class_name Fight
extends RefCounted
## 근접 무기를 든 몸. 동작마다 온몸을 그려 둔 칸(tools/fight.py)을 골라 그린다.
## 걸을 때는 다리만 걷는 그림으로 갈아 끼우고, 윗몸은 골반에 맞춰 얹는다.

const CELL := 29  ## moves.gd 의 한 칸이 쓰는 수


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


## 구워 둔 각도와 겨눈 각도의 차이만큼 마저 돌리는 셈 [윗몸, 두 팔과 무기]. 윗몸은 골반에서, 팔은 어깨에서 돈다
static func turns(who: String, move: String, line: int, cell: int, a: float) -> Array[Transform2D]:
	if is_nan(a) or Moves.START[who][move].size() == 1:
		return [Transform2D.IDENTITY, Transform2D.IDENTITY]
	var data: Array = Moves.CELLS[who]
	var k := (int(Moves.START[who][move][line]) + cell) * CELL
	var rest := clampf(a - float(Moves.AIMS[who][line]), -0.55, 0.55) * float(data[k + 28])
	var lean := rest * (0.34 if a > 0.0 else 0.3)
	var body := _about(Vector2(data[k + 24], data[k + 25]), lean)
	return [body, body * _about(Vector2(data[k + 26], data[k + 27]), rest - lean)]


static func _about(at: Vector2, angle: float) -> Transform2D:
	return Transform2D(angle, at - at.rotated(angle))


## legs가 0 이상이면 걷는 다리의 칸 번호. over: 주인공에 덧그리는 조각 [이름, 색] (marks.gd 의 wear). a: 겨눈 각도.
## 윗몸이 옮겨진 거리를 돌려준다
static func draw(c: CanvasItem, who: String, move: String, line: int, cell: int, feet: Vector2, face: int, legs := -1, white := false, over := [], a := NAN) -> Vector2:
	var data: Array = Moves.CELLS[who]
	var k := (int(Moves.START[who][move][line]) + cell) * CELL
	var id := "fight_" + who
	var tex: Texture2D = Art.SHEETS[id].tex
	var tint := Color(Art.WHITE, Art.WHITE, Art.WHITE) if white else Color.WHITE
	var shift := Vector2.ZERO
	var home := Transform2D(Vector2(face, 0), Vector2(0, 1), feet)
	if legs >= 0:
		var l: Array = Moves.LEGS[who][legs]
		shift = Vector2(l[6] - data[k + 24], l[7] - data[k + 25])
	var turn := turns(who, move, line, cell, a)
	var upper := home * Transform2D(0.0, shift)
	for part in 4:  # 뒤, 다리, 윗몸, 앞
		var j := k + part * 6
		c.draw_set_transform_matrix(home if part == 1 else upper * turn[0 if part == 2 else 1])
		if part == 1 and legs >= 0:
			_put(c, tex, Moves.LEGS[who][legs], 0, tint)
		elif data[j + 2] > 0:
			_put(c, tex, data, j, tint)
		for o: Array in over:
			if part == 2 and o[0] == "vest":
				Marks.wear(c, "vest_fight", k / CELL, Vector2.ZERO, tint)
			elif part in [0, 3] and o[0] != "vest":
				Marks.wear(c, o[0] + ("_back" if part == 0 else "_front"), k / CELL, Vector2.ZERO, o[1])
	c.draw_set_transform(Vector2.ZERO)
	return shift


static func _put(c: CanvasItem, tex: Texture2D, q: Array, k: int, tint: Color) -> void:
	var size := Vector2(q[k + 2] + 2, q[k + 3] + 2)
	c.draw_texture_rect_region(tex, Rect2(Vector2(q[k + 4] - 1, q[k + 5] - 1) / Cells.K, size / Cells.K), Rect2(Vector2(q[k] - 1, q[k + 1] - 1), size), tint)


## 동작의 때에 무기를 쥔 손과 무기 끝(발밑에서 잰 자리) [손, 끝, 몸 너머인가]. turn: 겨눈 각도만큼 마저 돌리는 셈(turns)
static func path(who: String, move: String, line: int, t: float, turn := Transform2D.IDENTITY) -> Array:
	var p: Array = Moves.PATHS[who][move][line]
	var k := clampf((t - p[0]) / maxf(0.001, p[1] - p[0]), 0.0, 1.0) * 24.0
	var i := mini(23, int(k))
	var a: Array = p[2]
	var f := k - i
	var j := i * 5
	return [turn * Vector2(a[j], a[j + 1]).lerp(Vector2(a[j + 5], a[j + 6]), f), turn * Vector2(a[j + 2], a[j + 3]).lerp(Vector2(a[j + 7], a[j + 8]), f), a[j + 4] > 0]


## 무기 끝이 지나간 길을 따라 남는 잔상
static func trail(c: CanvasItem, who: String, move: String, line: int, t: float, feet: Vector2, face: int, reach: float, shift: Vector2, turn := Transform2D.IDENTITY) -> void:
	var id := move.get_slice("_", 0)
	var look: Dictionary = Holds.TRAILS[id]
	var hit: float = Moves.LIST[move].hit
	var first := hit - 0.12
	var last := hit + (0.24 if id == "knife2" else 0.14)
	if t <= first or t >= last + 0.2:
		return
	var fade := 1.0 - clampf((t - last + 0.06) / 0.24, 0.0, 1.0)
	# 공격 범위가 늘면 잔상도 그만큼 멀리 간다
	var grow := clampf(reach / float(Data.MELEE[id].reach), 1.0, 1.8)
	var outer := PackedVector2Array()
	var inner := PackedVector2Array()
	var hidden := []
	var end := minf(t, last)
	for i in 25:
		var q := i / 24.0
		var p := path(who, move, line, maxf(first, end - (0.19 if look.has("slim") else 0.15) * (1.0 - q)), turn)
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


## 찌르거나 미는 무기의 자국. 그려진 칸의 무기 끝에서 나오고, 무기가 놓인 각도를 그대로 따른다. 모두 도트 덩어리로 찍는다
static func stab(c: CanvasItem, who: String, move: String, line: int, cell: int, feet: Vector2, face: int, more: float, shift: Vector2, turn := Transform2D.IDENTITY) -> void:
	var id := move.get_slice("_", 0)
	var m: Dictionary = Moves.LIST[move]
	if cell >= m.t.size():
		return
	var t: float = m.t[cell]
	var past := t - float(m.hit)
	if past < -0.11 or past > 0.34:
		return
	var p := path(who, move, line, t, turn)
	var dir := ((p[1] as Vector2) - (p[0] as Vector2)).normalized()
	var tip: Vector2 = p[1] + shift + dir * more
	c.draw_set_transform_matrix(Transform2D(Vector2(face, 0), Vector2(0, 1), feet) * Transform2D(dir.angle(), tip))
	if id.begins_with("shield"):
		_shove(c, clampf(past / 0.34, 0.0, 1.0), 1.0 + more / 60.0)
	elif past >= -0.05:
		_spike(c, clampf(past / 0.3, 0.0, 1.0), (13.0 if id == "knife" else 30.0) + more, 2 if id == "knife" else 3, id == "spear2")
	c.draw_set_transform(Vector2.ZERO)


const STEEL := [Color("ffffff"), Color("c4d0e0"), Color("7c8aa4"), Color("414a62")]  ## 미는 힘의 도트 색: 안쪽부터


## 방패 앞면을 따라 휜 두꺼운 충격파. 앞으로 밀려 나가며 얇아지고 군데군데 끊긴다. k: 0에서 1까지, big: 공격 범위
static func _shove(c: CanvasItem, k: float, big: float) -> void:
	var half := int((20.0 + 6.0 * k) * big)
	var out := 2.0 + 17.0 * (1.0 - (1.0 - k) * (1.0 - k)) * big
	var thick := lerpf(9.0, 2.0, k)
	for y in range(-half, half + 1, 2):
		var v := float(y) / half
		if k > 0.35 and _hash(y) < (k - 0.35) * 1.5:  # 끊기며 사라진다
			continue
		var x := roundf(out - 9.0 * big * v * v)
		var w := roundf(thick * (1.0 - v * v * 0.75))
		if w < 1.0:
			continue
		c.draw_rect(Rect2(x - w - 1.0, y, w + 2.0, 2), STEEL[3])
		c.draw_rect(Rect2(x - w, y, w, 2), STEEL[2])
		c.draw_rect(Rect2(x - ceilf(w * 0.6), y, ceilf(w * 0.6), 2), STEEL[1])
		if k < 0.6:
			c.draw_rect(Rect2(x - ceilf(w * 0.3), y, ceilf(w * 0.3), 2), STEEL[0])
	if k < 0.7:  # 뒤따르는 짧은 겹
		for y in range(-int(half * 0.6), int(half * 0.6) + 1, 2):
			var v := float(y) / half
			c.draw_rect(Rect2(roundf(out - 12.0 - 5.0 * k - 9.0 * big * v * v), y, 2, 2), STEEL[2])


## 줄마다 정해진 0~1
static func _hash(n: int) -> float:
	return fposmod(sin(n * 12.9898) * 43758.5453, 1.0)


## 찌른 자리에 남는 뾰족한 도트 자국. 끝이 날 끝이고 뒤로 갈수록 끊긴다
static func _spike(c: CanvasItem, k: float, long: float, half: int, twin: bool) -> void:
	var from := roundf(-long * (1.0 - 0.65 * k))
	for y in range(-half, half + 1):
		var side := absf(y) / (half + 1.0)
		var front := -roundf(side * 9.0)
		var back := lerpf(from, front, side * 0.55)
		var tone: Color = STEEL[0 if y == 0 and k < 0.7 else 1 if absi(y) < half else 2]
		var x := front
		var n := 0
		while x > back:  # 뒤로 갈수록 짧은 토막
			var piece := maxf(2.0, 9.0 - n * 1.6)
			c.draw_rect(Rect2(maxf(back, x - piece), y, minf(piece, x - back), 1), tone)
			x -= piece + n * (0.6 + k * 2.0)
			n += 1
	if k < 0.4:  # 끝점에서 한 번 번쩍이는 십자
		var arm := roundf(5.0 * (1.0 - k * 1.8))
		c.draw_rect(Rect2(-arm, 0, arm * 2.0 + 1.0, 1), STEEL[0])
		c.draw_rect(Rect2(0, -arm, 1, arm * 2.0 + 1.0), STEEL[0])
		c.draw_rect(Rect2(-1, -1, 3, 3), STEEL[0])
	for y: int in [-half - 3, half + 3]:  # 날 곁으로 갈라지는 바람
		c.draw_rect(Rect2(-12.0 - 6.0 * k, y, 7.0 * (1.0 - k) + 1.0, 1), STEEL[1])
		if twin:
			c.draw_rect(Rect2(-22.0 - 8.0 * k, y + signi(y) * 2, 9.0 * (1.0 - k) + 1.0, 1), STEEL[2])
