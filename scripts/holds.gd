class_name Holds
extends RefCounted
## 무기를 쥔 자세. 무기와 팔을 따로 그려 두고, 두 손이 무기의 정해진 자리를 잡도록 이어 붙인다.
## 모든 자리는 어깨가 (0, 0)이고 오른쪽을 보는 것으로 셈한다. 왼쪽을 보면 그대로 뒤집는다.

const BONE := 9.5  ## 위팔과 아래팔의 길이
const POUCH := Vector2(-3, 21)  ## 허리의 탄띠
const RACK := 0.32  ## 샷건 펌프를 당기는 시간

## 잔상: c 안쪽과 바깥 색, w 두께(무기 길이의 몫), a 진하기, slim 양 끝이 뾰족한 초승달, line 가장자리의 가는 선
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
	"katana": {"c": [Color("8fb8e8"), Color("f4faff")], "w": 0.13, "a": 0.8, "slim": true, "line": Color("ffffff")},
	"katana2": {"c": [Color("08060c"), Color("16121e")], "w": 0.18, "a": 0.95, "slim": true, "line": Color("f4f0ff")},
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


## 노리쇠, 그리고 탄창을 꽂은 뒤 당기는 장전 손잡이의 자리
const BOLTS := {"sniper": Vector2(13, -3), "breaker": Vector2(13, -3.5)}
const SLIDES := {"pistol": Vector2(17, -3.5), "smg": Vector2(17, -3.5), "rifle": Vector2(16, -3), "sniper": Vector2(13, -3), "breaker": Vector2(13, -3.5), "lmg": Vector2(16, -5), "tesla": Vector2(16, -4)}
const HIP := {"lmg2": Vector2(-5, 13)}  ## 어깨에 대지 않고 허리춤에 드는 총


## 총을 겨눈 각도가 a일 때 총구의 한가운데 (어깨에서 잰 자리). 그림에서 뽑은 자리라 총과 늘 붙어 있다
static func muzzle(id: String, a: float, which := 0) -> Vector2:
	var spots: Array = Hitbox.MUZZLES[id]
	return (HIP.get(id, Vector2.ZERO) as Vector2) + (spots[which % spots.size()] as Vector2).rotated(a)


## 노리쇠를 당기는 동안 총이 들리는 각도
static func tug(id: String, rack: float) -> float:
	return -0.05 * sin(clampf(rack, 0.0, 1.0) * PI) if rack > 0.0 and BOLTS.has(base(id)) else 0.0


## 총구에서 곧게 나간 줄이 to(어깨에서 잰 자리)를 지나도록 하는 각도
static func aim(id: String, to: Vector2) -> float:
	var far := maxf(46.0, to.length())
	var a := to.angle()
	var spots: Array = Hitbox.MUZZLES[id]
	for i in 4:
		var side := Vector2.from_angle(a).orthogonal()
		var off := 0.0
		for k in spots.size():
			off += muzzle(id, a, k).dot(side) / spots.size()
		a = to.angle() + asin(clampf(off / far, -0.6, 0.6))
	return a


## 총을 쥔 자세. tilt: 장전하려고 총을 세운 정도, q: 장전이 진행된 정도(0~1), rack: 펌프를 당긴 뒤 남은 몫(1~0)
## first, last: 한 발씩 넣는 총의 첫 발과 마지막 발. 그 사이에는 손이 탄띠와 총을 바로 오간다
## kick: 반동으로 밀린 거리. 총과 손만 밀리고 어깨는 그대로라 팔이 굽는다
## [무기의 원점, 각도, 뒤쪽 손, 앞쪽 손, 뒤쪽 손에 든 것]
static func gun_pose(id: String, a: float, tilt := 0.0, q := 0.0, rack := 0.0, first := true, last := true, kick := 0.0) -> Array:
	var kind := base(id)
	if kind == "rpg" and q > 0.0:
		return _rocket_pose(id, a, tilt, q)
	var g: Array = Hitbox.GRIPS[id]
	var up := {"shotgun": -0.62, "bow": 0.25, "rpg": -0.3, "pistol": -0.5, "lmg": 0.18}.get(kind, -0.42) as float
	var w := a + (clampf(up, -PI / 2.0 - a, PI / 2.0 - a)) * tilt
	var from: Vector2 = Vector2(-1.5, 3.0) * tilt + HIP.get(id, Vector2.ZERO) - Vector2.from_angle(a) * kick
	var rear: Vector2 = g[0]
	var near: Vector2 = g[1]
	var item := ""
	var bolt: Vector2 = BOLTS.get(kind, Vector2.ZERO)
	if rack > 0.0:
		var pull := sin(clampf(rack, 0.0, 1.0) * PI)
		if bolt != Vector2.ZERO:  # 노리쇠를 잡아 뒤로 당겼다 민다
			near = near.lerp(bolt - Vector2(4.0 * smoothstep(0.35, 0.65, 1.0 - rack) * (1.0 - smoothstep(0.65, 0.85, 1.0 - rack)), 0), clampf(pull * 2.2, 0.0, 1.0))
			w += tug(id, rack)
		else:  # 펌프를 당겼다 민다
			rear.x -= 5.5 * pull
	if tilt > 0.05 and q > 0.0 and last and bolt == Vector2.ZERO:
		w -= 0.07 * _bump(q, 0.06, 0.2)  # 탄창이 빠질 때 총이 들리고, 꽂을 때 눌린다
	if tilt > 0.05 and q > 0.0:
		w += 0.06 * _bump(q, 0.6, 0.78)
	var hand := from + rear.rotated(w)
	if tilt > 0.05 and q > 0.0:
		var load_at := from + port(id).rotated(w)
		var rest := hand
		var slide: Vector2 = SLIDES.get(kind, Vector2.ZERO)
		if q < 0.12 and first:  # 빈 탄창을 잡아 뺀다
			hand = hand.lerp(load_at, smoothstep(0.0, 0.1, q))
		elif q < 0.34:  # 허리로 손을 내린다
			hand = load_at.lerp(POUCH, smoothstep(0.12, 0.32, q)) if first else POUCH
		elif q < 0.62:
			hand = POUCH.lerp(load_at + Vector2.from_angle(w).orthogonal() * 3.0, smoothstep(0.36, 0.6, q))
			item = id
		elif q < 0.76:
			var push := smoothstep(0.62, 0.7, q)
			hand = load_at + Vector2.from_angle(w).orthogonal() * 3.0 * (1.0 - push) + Vector2.from_angle(w) * (3.0 * push if kind == "shotgun" else 0.0)
			item = id if q < 0.72 else ""
			from += Vector2(0, -1.8 * sin(clampf((q - 0.68) / 0.08, 0.0, 1.0) * PI))  # 넣는 순간 들썩인다
		elif not last:
			hand = load_at.lerp(POUCH, smoothstep(0.76, 1.0, q))
		elif slide != Vector2.ZERO:  # 장전 손잡이나 덮개를 당겼다 놓는다
			var grab := from + (slide - Vector2(4.5 * smoothstep(0.84, 0.9, q) * (1.0 - smoothstep(0.91, 0.94, q)), 0)).rotated(w)
			hand = load_at.lerp(grab, smoothstep(0.76, 0.83, q)) if q < 0.94 else grab.lerp(rest, smoothstep(0.94, 1.0, q))
		else:
			hand = load_at.lerp(rest, smoothstep(0.78, 1.0, q))
	return [from, w, hand, from + near.rotated(w), item]


## 발사관: 어깨에서 내려 옆구리에 끼고 앞을 낮춘다 -> 등 뒤에서 탄두를 꺼낸다 -> 앞 구멍에 맞춰 밀어 넣고 돌려 끼운다 -> 다시 멘다
const SEAT := 0.66  ## 탄두가 끝까지 들어간 때
const SEATED := 28.0  ## 끼운 탄두의 한가운데 (총의 원점에서 총구 쪽으로)
const BACK := Vector2(-9, 3)  ## 등 뒤의 탄두 주머니


## 지금 그릴 그림. 탄두는 끼운 뒤에야 총에 보인다
static func shown(id: String, loading: bool, q: float) -> String:
	if base(id) == "rpg":
		id = id.trim_suffix("_empty")
		return id + "_empty" if loading and q < SEAT else id
	return id


static func _rocket_pose(id: String, a: float, tilt: float, q: float) -> Array:
	var g: Array = Hitbox.GRIPS[id]
	var k := smoothstep(0.0, 0.15, q) * (1.0 - smoothstep(0.84, 1.0, q))
	var w := lerpf(a, 0.26, k)
	var dir := Vector2.from_angle(w)
	var axis := -2.3 if id.begins_with("rpg2") else -1.3
	var shake := 1.6 * _bump(q, 0.6, 0.7)  # 밀어 넣는 순간 총이 뒤로 밀린다
	var from: Vector2 = (Vector2(-1.5, 3.0) * tilt).lerp(Vector2(-19.0, 5.0), k) - dir * shake
	var near := from + (g[1] as Vector2).lerp(Vector2(20.0, 3.0), k).rotated(w)
	var grip := from + (g[0] as Vector2).rotated(w)
	var turn := w
	var hand := grip
	var item := ""
	var hold := Vector2(-3.0, 1.0)  # 탄두를 쥔 자리 (탄두의 한가운데에서)
	var ahead := from + Vector2(SEATED + 13.0, axis).rotated(w)
	var home := from + Vector2(SEATED, axis).rotated(w)
	if q < 0.3:
		hand = grip.lerp(BACK, smoothstep(0.1, 0.27, q))
	elif q < SEAT:
		item = "rocket2" if id.begins_with("rpg2") else "rocket"
		var up := smoothstep(0.3, 0.5, q)
		turn = lerpf(-1.35, w, up)  # 세워서 뽑아 앞으로 눕힌다
		hand = BACK.lerp(ahead + hold.rotated(w), up) + Vector2(0, -7.0 * sin(up * PI))
		if q > 0.5:
			hand = ahead.lerp(home, smoothstep(0.54, SEAT, q)) + hold.rotated(w)
	else:
		hand = home + hold.rotated(w) + dir.orthogonal() * 2.2 * sin(clampf((q - SEAT) / 0.1, 0.0, 1.0) * TAU)  # 돌려 잠근다
		hand = hand.lerp(grip, smoothstep(0.77, 0.88, q))
	return [from, w, hand, near, item, turn, hold]


## 쌍권총 장전: 쓰던 두 자루를 앞뒤로 던져 버리고, 허리에서 새 두 자루를 한꺼번에 뽑아 한 바퀴 돌려 겨눈다
const TOSS := 0.14  ## 두 총이 손을 떠나는 때
const GRAB := 0.44  ## 새 총을 쥐는 때
const TWIN := [Vector2(22.6, -7.2), Vector2(18.6, 1.4)]  ## 겨눈 총의 한가운데
const BUTT := Vector2(-3.6, 3.2)  ## 그 총의 손잡이
const HOLSTER := [Vector2(3.5, 17.5), Vector2(-4.0, 17.0)]


## [[총의 자리, 각도, 총이 보이는가, 손]] 둘. 0은 뒤쪽 팔, 1은 앞쪽 팔
static func twin(a: float, q: float) -> Array:
	var out := []
	for i in 2:
		var at: Vector2 = (TWIN[i] as Vector2).rotated(a)
		var turn := a
		var held := true
		var hand := Vector2.ZERO
		if q < GRAB:
			var fling := smoothstep(0.0, TOSS, q)
			at += [Vector2(-3, -9), Vector2(-7, 5)][i] * fling
			turn += [-0.9, 1.0][i] * fling
			held = q < TOSS
			hand = (at + BUTT.rotated(turn)).lerp(HOLSTER[i], smoothstep(TOSS + 0.02, GRAB - 0.06, q))
		else:
			var up := smoothstep(GRAB, 0.72, q)
			var spin := smoothstep(0.56, 0.86, q)
			turn = lerpf(1.35, a, up) - TAU * spin  # 뽑아 올리며 손가락에 걸어 돌린다
			hand = (HOLSTER[i] as Vector2).lerp(at + BUTT.rotated(a), up) + Vector2(4.0 * sin(up * PI), 0)
			at = hand - BUTT.rotated(turn)
		out.append([at, turn, held, hand])
	return out


static func draw_twin(c: CanvasItem, a: float, q: float, at: Vector2, face: int, white := false) -> void:
	var two := twin(a, q)
	for i in 2:
		if i == 0:
			_arm(c, Vector2(1.5, 0), two[0][3], at, face, white, 0)
		if two[i][2]:
			Art.draw(c, "drops", 0, Hitbox.DROPS.find("twin%d" % (i + 1)), at + _flip(two[i][0], face), face, two[i][1] * face, Color.WHITE, white)
	_arm(c, Vector2(-0.5, 0), two[1][3], at, face, white, 0)


static func base(id: String) -> String:
	return id.trim_suffix("_empty").trim_suffix("2")


static func port(id: String) -> Vector2:
	return PORTS.get(base(id), Vector2(15, 7))


static func _bump(q: float, a: float, b: float) -> float:
	return sin(clampf((q - a) / (b - a), 0.0, 1.0) * PI)


## 자세대로 그린다. at: 어깨의 화면 자리
static func draw(c: CanvasItem, id: String, pose: Array, at: Vector2, face: int, white := false, who := 0, empty := false) -> void:
	_arm(c, Vector2(1.5, 0), pose[2], at, face, white, who)
	if pose.size() > 4 and pose[4] != "":
		if pose.size() > 5:
			Art.draw(c, "drops", 0, Hitbox.DROPS.find(pose[4]), at + _flip(pose[2] - (pose[6] as Vector2).rotated(pose[5]), face), face, pose[5] * face, Color.WHITE, white)
		else:
			var full: String = pose[4].trim_suffix("_empty")
			var mag: String = Data.FULL_MAG.get(full, Data.DROPS.get(full, [""])[0])
			if mag != "":  # 총에 달린 것과 같은 탄창. 끼우는 쪽이 총을 향한다
				var turn: float = pose[1] + (PI / 2.0 if base(full) in ["pistol", "smg", "rifle", "sniper"] and full != "smg2" else 0.0)
				Art.draw(c, "drops", 0, Hitbox.DROPS.find(mag), at + _flip(pose[2] + Vector2(0, 3).rotated(turn - pose[1]), face), face, turn * face, Color.WHITE, white)
			else:
				_held(c, base(full), pose[2], at, face)
	var mid := Vector2(20.5 if id.begins_with("spear") else 27.0, 0.0).rotated(pose[1])
	if not empty:
		Art.draw(c, "items", 0, Hitbox.ITEMS.find(id), at + _flip(pose[0] + mid, face), face, pose[1] * face, Color.WHITE, white)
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
			var turn := _step(part[1])
			# 5도마다 그려 둔 팔을 남은 각도만큼 더 돌려 끊김 없이 움직인다
			Art.draw(c, "limbs", who * 4 + pass_ * 2 + part[0], turn, at + _flip(part[2], face), face, wrapf(part[1] - deg_to_rad(turn * 5.0), -PI, PI) * face, Color.WHITE, white)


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
	c.draw_set_transform(at + _flip(hand, face), 0.0, Vector2(face, 1))
	match kind:
		"shotgun":
			c.draw_rect(Rect2(0, -3, 7, 4), Color("14101c"))
			c.draw_rect(Rect2(1, -2, 4, 2), Color("b03028"))
			c.draw_rect(Rect2(5, -2, 1, 2), Color("d8b050"))
		"bow":
			c.draw_line(Vector2(-4, 1), Vector2(17, -1), Color("14101c"), 3.0)
			c.draw_line(Vector2(-3, 1), Vector2(16, -1), Color("b89868"), 1.0)
		"flame", "lmg":
			c.draw_rect(Rect2(-3, -5, 9, 9), Color("14101c"))
			c.draw_rect(Rect2(-2, -4, 7, 7), Color("5c6340"))
		_:
			c.draw_rect(Rect2(-1, -6, 5, 9), Color("14101c"))
			c.draw_rect(Rect2(0, -5, 3, 7), Color("4a4e5c"))
	c.draw_set_transform(Vector2.ZERO)


## 찌르거나 미는 무기의 잔상. 휘두르는 무기의 것은 fight.gd 에 있다
static func trail(c: CanvasItem, id: String, a: float, t: float, at: Vector2, face: int, reach: float) -> void:
	var look: Dictionary = TRAILS[id]
	var kind := id.trim_suffix("2")
	if t > Data.SWING + 0.06:
		return
	var fade := 1.0 - clampf((t - 0.12) / 0.14, 0.0, 1.0)
	c.draw_set_transform(at, 0.0, Vector2(face, 1))
	if kind == "saw":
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
