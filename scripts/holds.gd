class_name Holds
extends RefCounted
## 무기를 쥔 자세. 무기와 팔을 따로 그려 두고, 두 손이 무기의 정해진 자리를 잡도록 이어 붙인다.
## 모든 자리는 어깨가 (0, 0)이고 오른쪽을 보는 것으로 셈한다. 왼쪽을 보면 그대로 뒤집는다.

const BONE := 9.5  ## 위팔과 아래팔의 길이
const POUCH := Vector2(-3, 21)  ## 허리의 탄띠
const RACK := 0.32  ## 샷건 펌프를 당기는 시간
const RECOVER := 0.16  ## 휘두른 뒤 자세로 돌아오는 시간

## 휘두르는 무기의 자세. rest: 겨눈 쪽에서 무기가 벌어진 각도, at: 아랫손 자리, from/to: 휘두르는 각도, out: 휘두를 때 손을 뻗는 거리
const SWINGS := {
	"bat": {"rest": -1.25, "at": Vector2(7, 6), "from": -2.3, "to": 1.0, "out": 11.0},
	"axe": {"rest": -0.95, "at": Vector2(2, 11), "from": -2.2, "to": 0.95, "out": 6.5},
	"hammer": {"rest": -1.15, "at": Vector2(2, 11), "from": -2.35, "to": 0.85, "out": 7.0},
	"halberd": {"rest": -0.4, "at": Vector2(9, 9), "from": -2.0, "to": 1.0, "out": 8.0},
	"katana": {"rest": -0.6, "at": Vector2(8, 7), "from": -2.0, "to": 1.1, "out": 11.0},
}
## 잔상: c 안쪽과 바깥 색, w 두께(무기 길이의 몫), a 진하기, line 가장자리의 가는 선
const TRAILS := {
	"knife": {"c": [Color("ffffff"), Color("e8ecf4")], "w": 0.1, "a": 0.4},
	"knife2": {"c": [Color("c8d0de"), Color("ffffff")], "w": 0.16, "a": 0.55, "line": Color("ffffff"), "twice": true},
	"bat": {"c": [Color("a8a49c"), Color("d8d4cc")], "w": 0.5, "a": 0.26},
	"bat2": {"c": [Color("a8a49c"), Color("d8d4cc")], "w": 0.46, "a": 0.28, "line": Color("eef0f6"), "scratch": true},
	"spear": {"c": [Color("d8dce6"), Color("ffffff")], "w": 0.1, "a": 0.4},
	"spear2": {"c": [Color("c0c8d8"), Color("ffffff")], "w": 0.2, "a": 0.5, "line": Color("ffffff")},
	"axe": {"c": [Color("c04c10"), Color("ff9838")], "w": 0.44, "a": 0.5},
	"axe2": {"c": [Color("b02410"), Color("ff6428")], "w": 0.46, "a": 0.55, "line": Color("ffd0a0")},
	"shield": {"c": [Color("b8c0d0"), Color("ffffff")], "w": 0.1, "a": 0.4},
	"shield2": {"c": [Color("5ac8f0"), Color("c8f4ff")], "w": 0.14, "a": 0.5},
	"katana": {"c": [Color("8fb8e8"), Color("f4faff")], "w": 0.3, "a": 0.5, "line": Color("ffffff")},
	"katana2": {"c": [Color("08060c"), Color("16121e")], "w": 0.42, "a": 0.85, "line": Color("f4f0ff")},
	"hammer": {"c": [Color("6a5c4c"), Color("b8a68c")], "w": 0.5, "a": 0.32, "dust": true},
	"hammer2": {"c": [Color("6a5040"), Color("d8a870")], "w": 0.5, "a": 0.34, "dust": true, "line": Color("ffb060")},
	"saw": {"c": [Color("8a0c14"), Color("d02028")], "w": 0.3, "a": 0.4},
	"saw2": {"c": [Color("9a0810"), Color("ff2a24")], "w": 0.36, "a": 0.5, "sparks": true},
}
## 총마다 탄창이 들어가는 자리 (x는 총구 쪽, y는 아래쪽)
const PORTS := {"shotgun": Vector2(14, 5), "pistol": Vector2(17, 7), "bow": Vector2(7, 0), "rpg": Vector2(40, 0), "lmg": Vector2(17, 9), "flame": Vector2(14, 9), "smg": Vector2(17, 8), "rifle": Vector2(17, 8), "sniper": Vector2(16, 7)}


static func ease_out(k: float) -> float:
	return 1.0 - (1.0 - k) * (1.0 - k)


static func local(angle: float, face: int) -> float:
	return angle if face > 0 else wrapf(PI - angle, -PI, PI)


## 근접 무기의 자세. a: 겨누는 각도, t: 휘두르기 시작한 뒤 지난 시간, charge: 힘을 모은 정도
## [무기의 원점, 무기의 각도, 뒤쪽 손, 앞쪽 손]
static func melee_pose(id: String, a: float, t: float, charge := 0.0, sweep := false) -> Array:
	var kind := "halberd" if sweep and t < Data.SWING + RECOVER else id.trim_suffix("2")
	var g: Array = Hitbox.GRIPS[id]
	var g0: Vector2 = g[0]
	var g1: Vector2 = g[1]
	var k := clampf(t / Data.SWING, 0.0, 1.0)
	var back := clampf((t - Data.SWING) / RECOVER, 0.0, 1.0)
	back = back * back * (3.0 - 2.0 * back)
	if SWINGS.has(kind):
		var s: Dictionary = SWINGS[kind]
		var rest: float = a + s.rest
		var hold: Vector2 = s.at.rotated(a * 0.55)
		if charge > 0.0:
			var pull := ease_out(charge)
			rest = lerpf(rest, a + s.from - 0.25, pull)
			hold = hold.lerp(Vector2(-3, 1).rotated(a * 0.5), pull)
		var w := rest
		if t < Data.SWING + RECOVER:
			var turn := lerpf(s.from, s.to, ease_out(clampf((k - 0.08) / 0.62, 0.0, 1.0)))
			w = a + turn
			var out := Vector2.from_angle(a + clampf(turn, -1.5, 0.9) * 0.62) * float(s.out)
			if k < 0.08:
				w = a + lerpf(s.rest, s.from, k / 0.08)
			w = lerpf(w, rest, back)
			hold = out.lerp(hold, back)
		var low: float = g1.x
		var from := hold - Vector2.from_angle(w) * low
		return [from, w, from + Vector2.from_angle(w) * g0.x, hold]
	var dir := Vector2.from_angle(a)
	var jab := sin(minf(1.0, k * 1.35) * PI) if t < Data.SWING else 0.0
	match kind:
		"spear":
			var from: Vector2 = Data.GRIP + dir * jab * 16.0
			return [from, a, Data.GRIP + dir * 9.0, Data.GRIP + dir * (-9.0 + jab * 14.0)]
		"knife":
			var w := a - 0.2 + 0.2 * jab
			var hold := (dir * 9.0 + Vector2(0, 5)).lerp(dir * 17.5, jab)
			if id == "knife2":  # 낫처럼 긁어 내린다
				w = a + (lerpf(-1.5, 1.0, ease_out(k)) if t < Data.SWING else lerpf(1.0, -0.35, back))
				hold = (dir * 10.0 + Vector2(0, 4)).lerp(Vector2.from_angle(a + (w - a) * 0.5) * 16.0, jab)
			if charge > 0.0:
				hold = hold.lerp(Vector2(-4, 8), charge)
				w = lerpf(w, a + 0.5, charge)
			var from := hold - Vector2.from_angle(w) * g1.x
			return [from, w, dir.rotated(0.55) * 12.0 + Vector2(0, 3), hold]
		"shield":
			var push := lerpf(-6.0, 1.5, maxf(jab, charge))
			var w := a * 0.75
			var from := Vector2.from_angle(w) * push
			return [from, w, from + g0.rotated(w), from + g1.rotated(w)]
	# 전기톱
	var at := Vector2(-1, 5) + (Vector2(randf_range(-1, 1), randf_range(-1, 1)) + dir * 2.0 if t < 0.15 else Vector2.ZERO)
	return [at, a + 0.08, at + g0.rotated(a + 0.08), at + g1.rotated(a + 0.08)]


## 무기 끝. 잔상이 지나는 자리다
static func tip(pose: Array, reach: float) -> Vector2:
	var p: Vector2 = pose[0] + Vector2.from_angle(pose[1]) * 40.0
	return p.normalized() * reach


## 총을 쥔 자세. tilt: 장전하려고 총을 세운 정도, q: 장전이 진행된 정도(0~1), rack: 펌프를 당긴 뒤 남은 몫(1~0)
## first, last: 한 발씩 넣는 총의 첫 발과 마지막 발. 그 사이에는 손이 탄띠와 총을 바로 오간다
## [무기의 원점, 각도, 뒤쪽 손, 앞쪽 손, 뒤쪽 손에 든 것]
static func gun_pose(id: String, a: float, tilt := 0.0, q := 0.0, rack := 0.0, first := true, last := true) -> Array:
	var kind := id.trim_suffix("_empty").trim_suffix("2")
	var g: Array = Hitbox.GRIPS[id]
	var up := {"shotgun": -0.62, "bow": 0.25, "rpg": -0.3, "pistol": -0.5}.get(kind, -0.42) as float
	var w := a + (clampf(up, -PI / 2.0 - a, PI / 2.0 - a)) * tilt
	var from := Vector2(-1.5, 3.0) * tilt
	var rear: Vector2 = g[0]
	var port: Vector2 = PORTS.get(kind, Vector2(15, 7))
	var item := ""
	if rack > 0.0:  # 펌프를 당겼다 민다
		rear.x -= 5.5 * sin(clampf(rack, 0.0, 1.0) * PI)
	var hand := from + rear.rotated(w)
	if tilt > 0.05 and q > 0.0:
		var load_at := from + port.rotated(w)
		if q < 0.34:  # 허리로 손을 내린다
			hand = hand.lerp(POUCH, smoothstep(0.0, 0.3, q)) if first else POUCH
		elif q < 0.68:
			hand = POUCH.lerp(load_at, smoothstep(0.36, 0.66, q))
			item = kind
		else:
			var push := smoothstep(0.68, 0.8, q)
			hand = (load_at + Vector2.from_angle(w) * 3.5 * push * (1.0 if kind != "bow" else 0.0)).lerp(hand if last else POUCH, smoothstep(0.82, 1.0, q))
			item = kind if q < 0.76 else ""
			from += Vector2(0, -1.8 * sin(clampf((q - 0.68) / 0.16, 0.0, 1.0) * PI))  # 넣는 순간 들썩인다
	return [from, w, hand, from + (g[1] as Vector2).rotated(w), item]


## 자세대로 그린다. at: 어깨의 화면 자리
static func draw(c: CanvasItem, id: String, pose: Array, at: Vector2, face: int, white := false, who := 0, empty := false) -> void:
	_arm(c, Vector2(1.5, 0), pose[2], at, face, white, who)
	if pose.size() > 4 and pose[4] != "":
		_held(c, pose[4], pose[2], at, face)
	var mid := Vector2(20.5 if id.begins_with("spear") else 27.0, 0.0).rotated(pose[1])
	if not empty:
		Art.draw(c, "items", Hitbox.ITEMS.find(id), _step(pose[1]), at + _flip(pose[0] + mid, face), face, 0.0, Color.WHITE, white)
	_arm(c, Vector2(-0.5, 0), pose[3], at, face, white, who)


static func _step(a: float) -> int:
	return posmod(roundi(rad_to_deg(a) / 5.0), 72)


static func _flip(v: Vector2, face: int) -> Vector2:
	return Vector2(v.x * face, v.y)


## 어깨에서 손까지. 팔꿈치는 아래로 굽는다
static func _arm(c: CanvasItem, from: Vector2, to: Vector2, at: Vector2, face: int, white: bool, who: int) -> void:
	var v := to - from
	var bend := acos(clampf(v.length() / (BONE * 2.0), 0.0, 1.0))
	var a := v.angle()
	var upper := a + bend if sin(a + bend) > sin(a - bend) else a - bend
	var elbow := from + Vector2.from_angle(upper) * BONE
	var fore := (to - elbow).angle()
	for pass_ in 2:
		for part in [[0, upper, from], [1, fore, elbow]]:
			Art.draw(c, "limbs", who * 4 + pass_ * 2 + part[0], _step(part[1]), at + _flip(part[2], face), face, 0.0, Color.WHITE, white)


## 플라즈마 방패의 막. 육각 무늬가 비치고, 막은 순간(hit) 물결이 퍼진다
static func plasma(c: CanvasItem, pose: Array, at: Vector2, face: int, hit: float, now: float) -> void:
	c.draw_set_transform_matrix(Transform2D(Vector2(face, 0), Vector2(0, 1), at) * Transform2D(pose[1], pose[0]))
	var edge := PackedVector2Array()
	for i in 13:
		var a := lerpf(-1.0, 1.0, i / 12.0)
		edge.append(Vector2(4.0 + 27.0 * cos(a), 31.0 * sin(a) / sin(1.0) + 1.0))
	var body := edge.duplicate()
	for i in 13:
		body.append(edge[12 - i] - Vector2(6.0, 0))
	c.draw_colored_polygon(body, Color(0.25, 0.7, 1.0, 0.3 + 0.35 * hit + 0.04 * sin(now * 9.0)))
	for i in 12:
		c.draw_line(edge[i], edge[i + 1], Color(0.75, 0.96, 1.0, 0.85), 1.5)
		if i % 2 == 0:  # 육각 무늬
			var m := edge[i].lerp(edge[i + 1], 0.5) - Vector2(3, 0)
			c.draw_line(m - Vector2(2, 2), m + Vector2(1, 0), Color(0.7, 0.95, 1.0, 0.5), 1.0)
			c.draw_line(m + Vector2(1, 0), m + Vector2(-2, 2), Color(0.7, 0.95, 1.0, 0.5), 1.0)
	if hit > 0.0:
		for i in 12:
			c.draw_line(edge[i] + Vector2(12.0 * (1.0 - hit), 0), edge[i + 1] + Vector2(12.0 * (1.0 - hit), 0), Color(0.7, 0.95, 1.0, hit), 2.0)
	c.draw_set_transform(Vector2.ZERO)


## 장전하는 손에 든 것
static func _held(c: CanvasItem, kind: String, hand: Vector2, at: Vector2, face: int) -> void:
	c.draw_set_transform((at + _flip(hand, face)).round(), 0.0, Vector2(face, 1))
	match kind:
		"shotgun":
			c.draw_rect(Rect2(0, -3, 7, 4), Color("14101c"))
			c.draw_rect(Rect2(1, -2, 4, 2), Color("b03028"))
			c.draw_rect(Rect2(5, -2, 1, 2), Color("d8b050"))
		"bow":
			c.draw_line(Vector2(-4, 1), Vector2(17, -1), Color("14101c"), 3.0)
			c.draw_line(Vector2(-3, 1), Vector2(16, -1), Color("b89868"), 1.0)
		"rpg":
			c.draw_rect(Rect2(-4, -4, 13, 7), Color("14101c"))
			c.draw_rect(Rect2(-3, -3, 9, 5), Color("6b7450"))
			c.draw_rect(Rect2(6, -2, 3, 3), Color("a03426"))
		"flame", "lmg":
			c.draw_rect(Rect2(-3, -5, 9, 9), Color("14101c"))
			c.draw_rect(Rect2(-2, -4, 7, 7), Color("5c6340"))
		_:
			c.draw_rect(Rect2(-1, -6, 5, 9), Color("14101c"))
			c.draw_rect(Rect2(0, -5, 3, 7), Color("4a4e5c"))
	c.draw_set_transform(Vector2.ZERO)


## 휘두른 자리에 짧게 남는 잔상. 무기마다 색과 모양이 다르다
static func trail(c: CanvasItem, id: String, a: float, t: float, at: Vector2, face: int, reach: float, sweep := false) -> void:
	var look: Dictionary = TRAILS[id]
	var kind := "halberd" if sweep else id.trim_suffix("2")
	if t > Data.SWING + 0.06:
		return
	var fade := 1.0 - clampf((t - 0.12) / 0.14, 0.0, 1.0)
	c.draw_set_transform(at.round(), 0.0, Vector2(face, 1))
	if SWINGS.has(kind) or id == "knife2":
		for copy in 2 if look.has("twice") else 1:
			var outer := PackedVector2Array()
			var inner := PackedVector2Array()
			var cols := PackedColorArray()
			var back := PackedColorArray()
			var far := reach - copy * 7.0
			for i in 25:
				var q := i / 24.0
				var old := maxf(0.008, t - (1.0 - q) * 0.13)
				var p := melee_pose(id, a, old, 0.0, sweep)
				var dir: Vector2 = (p[0] + Vector2.from_angle(p[1]) * 40.0).normalized()
				outer.append(dir * far)
				inner.append(dir * far * (1.0 - float(look.w) * (0.15 + 0.85 * q)))
				cols.append(Color(look.c[1], look.a * fade * q))
				back.append(Color(look.c[0], look.a * fade * q * 0.6))
			for i in 24:
				if outer[i].distance_squared_to(outer[i + 1]) > 0.4:
					c.draw_primitive(PackedVector2Array([outer[i], outer[i + 1], inner[i + 1], inner[i]]), PackedColorArray([cols[i], cols[i + 1], back[i + 1], back[i]]), PackedVector2Array())
			if look.has("line"):
				for i in 24:
					c.draw_line(outer[i], outer[i + 1], Color(look.line, 0.85 * fade * i / 24.0), 1.0, true)
			if look.has("scratch"):
				for j in 3:
					for i in range(8, 24):
						var r := 0.72 + j * 0.09
						if (i + j * 2) % 6 > 1:
							c.draw_line(outer[i] * r, outer[i + 1] * r, Color(look.line, 0.5 * fade * i / 24.0), 1.0)
	elif kind == "saw":
		var dir := Vector2.from_angle(a + 0.08)
		for side in [-1.0, 1.0]:  # 톱날 위아래로 번지는 핏빛
			var smear := PackedVector2Array()
			for i in 9:
				smear.append(Vector2(-1, 5) + dir * reach * lerpf(0.42, 1.05, i / 8.0) + dir.orthogonal() * side * (3.0 + 6.5 * sin(i / 8.0 * PI)))
			c.draw_colored_polygon(smear, Color(look.c[1], look.a * fade))
		for i in 9:
			var side := dir.orthogonal() * randf_range(-9.0, 9.0)
			var u := randf_range(0.45, 0.8) * reach
			c.draw_line(Vector2(-1, 5) + dir * u + side, Vector2(-1, 5) + dir * (u + reach * randf_range(0.12, 0.3)) + side * 0.6, Color(look.c[i % 2], look.a), randf_range(1.0, 2.5))
	else:
		var dir := Vector2.from_angle(a)
		var n := dir.orthogonal()
		var from: Vector2 = Data.GRIP if kind == "spear" else Vector2(0, 3)
		var k := ease_out(clampf(t / 0.09, 0.0, 1.0))
		if kind == "shield":
			for j in 5:
				var side := n * (j - 2) * 10.0
				var u := reach * (0.62 + 0.3 * k)
				c.draw_line(from + dir * u + side, from + dir * (u + 7.0 + 5.0 * absf(2 - j)) + side * 1.15, Color(look.c[1], look.a * fade), 1.5)
		else:
			var end := from + dir * reach * k
			var start := from + dir * reach * maxf(0.25, k - 0.55)
			var half: float = reach * float(look.w) * 0.32
			c.draw_primitive(PackedVector2Array([start, end - dir * 8.0 + n * half, end, end - dir * 8.0 - n * half]), PackedColorArray([Color(look.c[0], 0.0), Color(look.c[1], look.a * fade), Color(look.c[1], look.a * fade), Color(look.c[1], look.a * fade)]), PackedVector2Array())
			if look.has("line"):
				var bow := PackedVector2Array()
				for i in 9:
					bow.append(from + Vector2.from_angle(a + lerpf(-0.45, 0.3, i / 8.0)) * reach * (0.7 + 0.28 * k))
				c.draw_polyline(bow, Color(look.line, 0.6 * fade), 2.0, true)
	c.draw_set_transform(Vector2.ZERO)
