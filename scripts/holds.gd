class_name Holds
extends RefCounted
## 무기를 쥔 자세. 무기와 팔을 따로 그려 두고, 두 손이 무기의 정해진 자리를 잡도록 이어 붙인다.
## 모든 자리는 어깨가 (0, 0)이고 오른쪽을 보는 것으로 셈한다. 왼쪽을 보면 그대로 뒤집는다.

const BONE := 9.5  ## 위팔과 아래팔의 길이
const POUCH := Vector2(-3, 21)  ## 허리의 탄띠
const CUT := 0.12  ## 장전을 끊었을 때 손이 총으로 돌아가는 시간
const RACK := 0.32  ## 샷건 펌프를 당기는 시간

## 잔상: c 어두운 것부터 네 색, w 두께(무기 길이의 몫), a 결이 메워진 정도, slim 양 끝이 뾰족한 초승달, wrap 날에 붙어 끝나고 몸 너머로도 이어진다
const TRAILS := {
	"knife": {"c": [Color("3c4454"), Color("7486a0"), Color("c4d0e0"), Color("ffffff")], "w": 0.12, "a": 0.4},
	"knife2": {"c": [Color("3c4454"), Color("7486a0"), Color("c4d0e0"), Color("ffffff")], "w": 0.24, "a": 0.75, "slim": true},
	"bat": {"c": [Color("4a3a2c"), Color("7c6248"), Color("b49a78"), Color("ece0c8")], "w": 0.3, "a": 0.35},
	"bat2": {"c": [Color("3a3438"), Color("74686a"), Color("aca4a4"), Color("f0eef2")], "w": 0.32, "a": 0.4},
	"spear": {"c": [Color("3c4454"), Color("7486a0"), Color("c4d0e0"), Color("ffffff")], "w": 0.12, "a": 0.4},
	"spear2": {"c": [Color("3c4454"), Color("7486a0"), Color("c4d0e0"), Color("ffffff")], "w": 0.24, "a": 0.7, "slim": true},
	"axe": {"c": [Color("5a1c10"), Color("a43a18"), Color("e07834"), Color("ffd8a4")], "w": 0.3, "a": 0.6, "slim": true},
	"axe2": {"c": [Color("5c140e"), Color("b02c16"), Color("f06a30"), Color("ffe0b0")], "w": 0.36, "a": 0.7, "slim": true},
	"shield": {"c": [Color("3c4454"), Color("7486a0"), Color("c4d0e0"), Color("ffffff")], "w": 0.1, "a": 0.4},
	"shield2": {"c": [Color("1c5a88"), Color("3c9cc8"), Color("8cdcf4"), Color("f0fdff")], "w": 0.14, "a": 0.5},
	"katana": {"c": [Color("4c6484"), Color("88a8cc"), Color("c8dcf0"), Color("ffffff")], "w": 0.14, "a": 0.95, "slim": true},
	"katana2": {"c": [Color("0a0710"), Color("1e1426"), Color("7a1228"), Color("f4f0ff")], "w": 0.4, "a": 0.9, "slim": true, "wrap": true},
	"hammer": {"c": [Color("3e342a"), Color("6e5e4c"), Color("a4927a"), Color("cbbfa6")], "w": 0.26, "a": 0.2},
	"hammer2": {"c": [Color("4a3018"), Color("8c5a28"), Color("d09448"), Color("f4cc84")], "w": 0.28, "a": 0.25},
	"saw": {"c": [Color("4a060c"), Color("8a0c14"), Color("c82428"), Color("ff8070")], "w": 0.3, "a": 0.4},
	"saw2": {"c": [Color("4a060c"), Color("9a0810"), Color("e02a24"), Color("ff9078")], "w": 0.36, "a": 0.5},
}
## 맞는 거리가 그려진 무기 끝보다 먼 만큼. 자국을 이만큼 더 내보내 보이는 데까지 맞게 한다
const GAP := {"bat": 9.0, "bat2": 8.0, "spear2": 20.0, "katana2": 4.0}
## 총마다 탄창이 들어가는 자리 (x는 총구 쪽, y는 아래쪽)
const PORTS := {"shotgun": Vector2(14, 5), "pistol": Vector2(17, 7), "rpg": Vector2(40, 0), "lmg": Vector2(24, 5), "flame": Vector2(14, 9), "smg": Vector2(17, 8), "rifle": Vector2(17, 8), "sniper": Vector2(16, 7)}


static func ease_out(k: float) -> float:
	return 1.0 - (1.0 - k) * (1.0 - k)


## 처음 크기로 적어 둔 자리를 실제 비율로 줄인 그림에 맞춘다
static func fit(id: String, at: Vector2) -> Vector2:
	return at * (Hitbox.FIT.get(id.trim_suffix("_empty"), Vector2.ONE) as Vector2)


static func local(angle: float, face: int) -> float:
	return angle if face > 0 else wrapf(PI - angle, -PI, PI)


## 노리쇠, 그리고 탄창을 꽂은 뒤 당기는 장전 손잡이의 자리
const BOLTS := {"sniper": Vector2(13, -3), "breaker": Vector2(13, -3.5)}
const SLIDES := {"pistol": Vector2(17, -3.5), "smg": Vector2(17, -3.5), "rifle": Vector2(16, -3), "sniper": Vector2(13, -3), "breaker": Vector2(13, -3.5), "lmg": Vector2(20, -1), "tesla": Vector2(16, -4)}
const HIP := {"lmg2": Vector2(8, 13)}  ## 어깨에 대지 않고 허리춤에 드는 총


## 허리춤에 드는 총의 자리. 밑을 겨눌수록 총을 들어 올려 손이 손잡이에 닿게 한다
static func hip(id: String, a: float) -> Vector2:
	if not HIP.has(id):
		return Vector2.ZERO
	return HIP[id] - Vector2(4.5, 12.0) * maxf(0.0, sin(a))




## 총을 겨눈 각도가 a일 때 총구의 한가운데 (어깨에서 잰 자리). 그림에서 뽑은 자리라 총과 늘 붙어 있다
static func muzzle(id: String, a: float, which := 0) -> Vector2:
	var spots: Array = Hitbox.MUZZLES[id]
	return hip(id, a) + (spots[which % spots.size()] as Vector2).rotated(a)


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
	if kind == "bow":
		return _bow_pose(id, a, q, kick)
	var g: Array = Hitbox.GRIPS[id]
	var up := {"shotgun": -0.62, "rpg": -0.3, "pistol": -0.5, "lmg": 0.18}.get(kind, -0.42) as float
	var w := a + (clampf(up, -PI / 2.0 - a, PI / 2.0 - a)) * tilt
	var from: Vector2 = Vector2(-1.5, 3.0) * tilt + hip(id, a) - Vector2.from_angle(a) * kick
	var rear: Vector2 = g[0]
	var near: Vector2 = g[1]
	var item := ""
	var bolt := fit(id, BOLTS.get(kind, Vector2.ZERO))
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
	if kind == "shotgun":
		return _shell_pose(id, w, tilt, q, first, from, rear, near)
	var hand := from + rear.rotated(w)
	if tilt > 0.05 and q > 0.0:
		var load_at := from + port(id).rotated(w)
		var rest := hand
		var slide := fit(id, SLIDES.get(kind, Vector2.ZERO))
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


## 샷건: 손이 멈추지 않고 돈다. 탄띠에서 한 발을 꺼내 올려 -> 총 아래에서 밀어 넣고 -> 다시 탄띠로 내려간다.
## 한 발은 늘 넣는 구멍에서 시작해 거기서 끝나므로 여러 발이 이어진다. 다 넣으면 손이 펌프로 돌아간다
static func _shell_pose(id: String, w: float, tilt: float, q: float, first: bool, from: Vector2, rear: Vector2, near: Vector2) -> Array:
	var push := smoothstep(0.84, 1.0, q)
	var low := smoothstep(0.0, 0.42, q)
	var up := smoothstep(0.42, 0.84, q)
	w += 0.05 * sin(push * PI) - 0.03 * sin(low * PI)
	from += Vector2(0, -1.6 * sin(push * PI))
	var rest := from + rear.rotated(w)
	var slot := from + port(id).rotated(w)
	var under := slot + Vector2.from_angle(w).orthogonal() * 3.5 - Vector2.from_angle(w) * 2.0
	var fed := slot + Vector2.from_angle(w) * 2.5
	var hand := rest
	if q <= 0.0:
		hand = rest.lerp(fed, smoothstep(0.0, 1.0, tilt) if tilt > 0.05 else 0.0)
	elif q < 0.42:
		hand = (rest if first else fed).lerp(POUCH, low) + Vector2(-2.0 * sin(low * PI), 0)
	elif q < 0.84:
		hand = POUCH.lerp(under, up) + Vector2(3.0 * sin(up * PI), 0)
	else:
		hand = under.lerp(fed, push)
	return [from, w, hand, from + near.rotated(w), id if q > 0.4 and q < 0.95 else ""]


## 활: 앞팔은 곧게 뻗어 줌통을 쥐고, 뒷손은 시위를 턱까지 당긴 채 기다린다.
## 쏘면 시위가 튕긴다 -> 등 뒤 화살통에서 한 대를 뽑는다 -> 시위에 건다 -> 끝까지 당긴다
const BOW := preload("res://art/bow.png")  ## tools/gen_bow.py
const BOW_GRIP := Vector2(19.5, 0)  ## 줌통
const BOW_TIPS := {"bow": [Vector2(-5.4, 21.5), Vector2(-11.7, 18.2)], "bow2": [Vector2(-8.0, 23.0), Vector2(-12.0, 19.5)]}  ## 줌통에서 잰 활 끝: 풀렸을 때, 다 당겼을 때
const BOW_REST := {"bow": 14.0, "bow2": 11.5}  ## 풀린 시위의 자리
const BOW_FULL := 1.5  ## 다 당긴 시위의 자리
const QUIVER := Vector2(-8, -9)  ## 화살통의 입


static func _bow_pose(id: String, a: float, q: float, kick: float) -> Array:
	var idle: float = BOW_REST[id.trim_suffix("_empty")]
	var nocked := 0.56  # 화살을 시위에 거는 때
	var pull := 0.0 if id.ends_with("_empty") else 1.0
	if q > 0.0:
		pull = smoothstep(nocked + 0.04, 0.96, q)
	var w := a + 0.16 * (smoothstep(0.04, 0.26, q) * (1.0 - smoothstep(nocked, 0.9, q)))  # 거는 동안 활을 조금 내린다
	var from := -Vector2.from_angle(a) * kick * 0.5
	var string := from + Vector2(lerpf(idle, BOW_FULL, pull), 0).rotated(w)
	var hand := string
	var bolt := pull > 0.0  # 화살이 보이는가
	var turn := w
	if q > 0.0 and q < nocked:
		var open := from + Vector2(BOW_FULL - 3.0 * _bump(q, 0.0, 0.14), 0).rotated(w)  # 놓은 손은 뒤로 튄다
		if q < 0.3:
			hand = open.lerp(QUIVER, smoothstep(0.08, 0.24, q))
		else:
			var up := smoothstep(0.3, nocked, q)
			bolt = true
			turn = lerpf(-1.9, w, smoothstep(0.36, 0.52, q))  # 뽑아 올려 눕힌다
			hand = QUIVER.lerp(string, up) + Vector2(0, -7.0 * sin(up * PI))
	return [from, w, hand, from + BOW_GRIP.rotated(w), "", turn, Vector2.ZERO, {"pull": pull, "bolt": bolt, "string": string if pull > 0.0 or q >= nocked else Vector2.INF, "buzz": maxf(0.0, 1.0 - q / 0.2) * sin(q * 150.0) if q > 0.0 else 0.0}]


static func _draw_bow(c: CanvasItem, id: String, pose: Array, at: Vector2, face: int, white: bool, who: int, bare: bool) -> void:
	var kind := id.trim_suffix("_empty")
	var how: Dictionary = pose[7]
	var w: float = pose[1]
	var pull: float = how.pull
	_arm(c, Vector2(1.5, 0), pose[3], at, face, white, who)
	if not bare:
		var tint := Color(Art.WHITE, Art.WHITE, Art.WHITE) if white else Color.WHITE
		c.draw_set_transform(at + _flip(pose[3], face), w * face, Vector2(face, 1))
		c.draw_texture_rect_region(BOW, Rect2(-34, -30, 48, 60), Rect2(roundi(pull * 4.0) * 48, 60 if kind == "bow2" else 0, 48, 60), tint)
		c.draw_set_transform(at, 0.0, Vector2(face, 1))
		var ends: Array = BOW_TIPS[kind]
		var end: Vector2 = (ends[0] as Vector2).lerp(ends[1], roundf(pull * 4.0) / 4.0)
		var mid: Vector2 = how.string if how.string != Vector2.INF else (pose[0] as Vector2) + Vector2(float(BOW_REST[kind]) + 2.4 * float(how.buzz), 0).rotated(w)
		var line := PackedVector2Array([pose[3] + (end * Vector2(1, -1)).rotated(w), mid, pose[3] + end.rotated(w)])
		if kind == "bow2":  # 도르래 사이를 잇는 쇠줄
			c.draw_line(pose[3] + ((end + Vector2(3, 0)) * Vector2(1, -1)).rotated(w), pose[3] + (end + Vector2(3, 0)).rotated(w), Color("4a5262"), 1.0)
		c.draw_polyline(line, Color("0e0c14"), 2.0)
		c.draw_polyline(line, Color("ece8dc"), 0.9)
		if how.bolt:
			arrow(c, at + _flip(pose[2], face), pose[5], face, kind == "bow2", 0.0, tint)
	# 시위를 당긴 팔. 다 당기면 팔꿈치가 뒤로 빠진다
	_arm(c, Vector2(-0.5, 1.0), pose[2], at, face, white, who, smoothstep(0.55, 1.0, pull), w + PI + 0.16)


## 화살 한 대. at: 오늬의 화면 자리. ahead: 촉까지의 몫(1이면 at이 촉 끝이다)
static func arrow(c: CanvasItem, at: Vector2, angle: float, face: int, bomb: bool, ahead := 0.0, tint := Color.WHITE, spin := 0.0) -> void:
	c.draw_set_transform(at, angle * face, Vector2(face, 1))
	var cell := int(spin * 16.0) % 2 + (2 if bomb else 0)
	c.draw_texture_rect_region(BOW, Rect2(-4.0 - 33.0 * ahead, -7.5, 40, 15), Rect2(cell * 40, 120, 40, 15), tint)
	c.draw_set_transform(Vector2.ZERO)


## 등에 멘 화살통. 몸보다 먼저 그린다. spine: 어깨와 골반. 등에 붙어 몸과 함께 기운다
static func quiver(c: CanvasItem, feet: Vector2, spine: Vector4, face: int, bomb: bool) -> void:
	var up := Vector2(spine.x - spine.z, spine.y - spine.w)
	var at := Vector2(spine.x, spine.y) - up * 0.34 + up.normalized().rotated(-PI / 2.0) * 7.6
	c.draw_set_transform((feet + Vector2(at.x * face, at.y)).round(), (up.angle() + PI / 2.0 - 0.36) * face, Vector2(face, 1))
	c.draw_texture_rect_region(BOW, Rect2(-19, -20, 40, 40), Rect2(40 if bomb else 0, 135, 40, 40))
	c.draw_set_transform(Vector2.ZERO)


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
	var axis := (-2.3 if id.begins_with("rpg2") else -1.3) * fit(id, Vector2.ONE).y
	var seat := SEATED * fit(id, Vector2.ONE).x
	var shake := 1.6 * _bump(q, 0.6, 0.7)  # 밀어 넣는 순간 총이 뒤로 밀린다
	var from: Vector2 = (Vector2(-1.5, 3.0) * tilt).lerp(Vector2(-19.0, 5.0), k) - dir * shake
	var near := from + (g[1] as Vector2).lerp(Vector2(20.0, 3.0), k).rotated(w)
	var grip := from + (g[0] as Vector2).rotated(w)
	var turn := w
	var hand := grip
	var item := ""
	var hold := Vector2(-3.0, 1.0)  # 탄두를 쥔 자리 (탄두의 한가운데에서)
	var ahead := from + Vector2(seat + 11.0, axis).rotated(w)
	var home := from + Vector2(seat, axis).rotated(w)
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
const TWIN := [Vector2(35.0, -3.4), Vector2(26.5, 0.6)]  ## 겨눈 총의 한가운데. 두 팔을 쭉 뻗고, 먼 어깨를 앞으로 내밀어 먼 총이 더 나가 있다
const REACH := [Vector2(5.0, -0.5), Vector2(-1.0, 0.5)]  ## 두 어깨
const BUTT := Vector2(-2.9, 2.4)  ## 그 총의 손잡이
const HOLSTER := [Vector2(3.5, 17.5), Vector2(-4.0, 17.0)]


## [[총의 자리, 각도, 총이 보이는가, 손]] 둘. 0은 뒤쪽 팔, 1은 앞쪽 팔
static func twin(a: float, q: float) -> Array:
	var out := []
	for i in 2:
		var at := fit("pistol2", TWIN[i]).rotated(a)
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


## kick: 두 총이 저마다 밀린 거리
static func draw_twin(c: CanvasItem, a: float, q: float, at: Vector2, face: int, white := false, who := 0, kick := Vector2.ZERO) -> void:
	var two := twin(a, q)
	for i in 2:
		var back := -Vector2.from_angle(a - 0.35) * kick[i]
		two[i][0] += back
		two[i][3] += back
		two[i][1] -= kick[i] * 0.05
	for i in 2:
		if i == 0:
			_arm(c, REACH[0], two[0][3], at, face, white, who)
		if two[i][2]:
			Art.draw(c, "drops", 0, Hitbox.DROPS.find("twin%d" % (i + 1)), at + _flip(two[i][0], face), face, two[i][1] * face, Color(0.74, 0.74, 0.8) if i == 0 else Color.WHITE, white)
	_arm(c, REACH[1], two[1][3], at, face, white, who)


static func base(id: String) -> String:
	return id.trim_suffix("_empty").trim_suffix("2")


static func port(id: String) -> Vector2:
	return fit(id, PORTS.get(base(id), Vector2(15, 7)))


static func _bump(q: float, a: float, b: float) -> float:
	return sin(clampf((q - a) / (b - a), 0.0, 1.0) * PI)


## 자세대로 그린다. at: 어깨의 화면 자리
static func draw(c: CanvasItem, id: String, pose: Array, at: Vector2, face: int, white := false, who := 0, empty := false) -> void:
	if id == "pistol2":
		draw_twin(c, pose[1], 1.0, at + _flip(pose[0], face), face, white, who)
		return
	if base(id) == "bow":
		_draw_bow(c, id, pose, at, face, white, who, empty)
		return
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


## 어깨에서 손까지. 팔꿈치는 아래로 굽는다. back: 팔꿈치가 behind 쪽으로 빠진 정도
static func _arm(c: CanvasItem, from: Vector2, to: Vector2, at: Vector2, face: int, white: bool, who: int, back := 0.0, behind := 0.0) -> void:
	var v := to - from
	var bend := acos(clampf(v.length() / (BONE * 2.0), 0.0, 1.0))
	var a := v.angle()
	var upper := a + bend if sin(a + bend) > sin(a - bend) else a - bend
	if back > 0.0:
		upper = lerp_angle(upper, behind, back)
	var elbow := from + Vector2.from_angle(upper) * BONE
	var fore := (to - elbow).angle()
	if back > 0.0:
		elbow = to - Vector2.from_angle(fore) * BONE
	for pass_ in 2:
		for part in [[0, upper, from], [1, fore, elbow]]:
			var turn := _step(part[1])
			# 5도마다 그려 둔 팔을 남은 각도만큼 더 돌려 끊김 없이 움직인다
			Art.draw(c, "limbs", who * 4 + pass_ * 2 + part[0], turn, at + _flip(part[2], face), face, wrapf(part[1] - deg_to_rad(turn * 5.0), -PI, PI) * face, Color.WHITE, white)


## 플라즈마 방패의 막. 방패 앞면에 붙은 고른 두께의 얇은 막에 육각 결이 천천히 흐르고, 막은 자리(from)에서 물결이 퍼진다(hit)
static func plasma(c: CanvasItem, pose: Array, at: Vector2, face: int, hit: float, now: float, from := 2.0) -> void:
	c.draw_set_transform_matrix(Transform2D(Vector2(face, 0), Vector2(0, 1), at) * Transform2D(pose[1], pose[0]))
	const THICK := 4
	var k := fit("shield2", Vector2.ONE)
	from *= k.y
	var tall := 32.0 * k.y
	for i in int(63.0 * k.y):
		var y := i - roundf(29.0 * k.y)
		var bow := sqrt(maxf(0.0, 1.0 - pow((y - 2.0) / tall, 2.0)))
		var x := roundf(19.5 * k.x + 4.0 + 8.0 * bow)
		var near := 0.0
		if hit > 0.0:  # 맞은 자리에서 위아래로 번지는 물결
			near = maxf(0.0, 1.0 - absf(absf(y - from) - (1.0 - hit) * tall) / 4.0) * minf(1.0, hit * 2.0)
		c.draw_rect(Rect2(x - THICK, y, THICK, 1), Color(Color("2f9fe0").lerp(Color("c8f8ff"), maxf(near, hit * 0.35)), 0.42 + 0.4 * near + 0.15 * hit))
		var row := posmod(int(y + 40.0 - floorf(now * 7.0)), 8)  # 흐르는 육각 결
		if row == 0 or row == 4:
			c.draw_rect(Rect2(x - (4 if row == 0 else 3), y, 2, 1), Color(0.72, 0.96, 1.0, 0.75))
		elif row in [1, 7]:
			c.draw_rect(Rect2(x - 2, y, 1, 1), Color(0.72, 0.96, 1.0, 0.45))
		elif row in [3, 5]:
			c.draw_rect(Rect2(x - 4, y, 1, 1), Color(0.72, 0.96, 1.0, 0.45))
		var side := maxf(1.0, absf(x - roundf(19.5 * k.x + 4.0 + 8.0 * sqrt(maxf(0.0, 1.0 - pow((absf(y - 2.0) + 1.0) / tall, 2.0))))))
		c.draw_rect(Rect2(x - side + 1.0 + roundf(near * 2.0), y, side, 1), Color("eaffff") if near > 0.3 else Color("9be8ff"))
		c.draw_rect(Rect2(x - THICK, y, 1, 1), Color("2a78b8"))
	c.draw_set_transform(Vector2.ZERO)


## 장전하는 손에 든 것
static func _held(c: CanvasItem, kind: String, hand: Vector2, at: Vector2, face: int) -> void:
	c.draw_set_transform(at + _flip(hand, face), 0.0, Vector2(face, 1))
	match kind:
		"shotgun": Spray.prop(c, "shell", Vector2(-3, -4))
		"flame", "lmg": Spray.prop(c, "box", Vector2(-4, -5))
		_: Spray.prop(c, "mag", Vector2(-2, -6))
	c.draw_set_transform(Vector2.ZERO)


## 도는 톱날. 그려진 톱의 날을 따라 이빨이 흐른다. cut: 자르는 중이면 빠르게 돌고 짧은 회전 잔상이 붙는다
## hand, tip: 쥔 손과 톱 끝(발밑에서 잰 자리)
static func chain(c: CanvasItem, id: String, hand: Vector2, tip: Vector2, at: Vector2, face: int, now: float, cut: bool, more := 0.0) -> void:
	var dir := (tip - hand).normalized()
	var long := hand.distance_to(tip)
	var look: Array = SAW_BAR[id]  # 날이 시작하는 자리, 위 날과 아래 날까지의 거리
	c.draw_set_transform_matrix(Transform2D(Vector2(face, 0), Vector2(0, 1), at) * Transform2D(dir.angle(), hand))
	look = [float(look[0]) * fit(id, Vector2.ONE).x, roundf(float(look[1]) * fit(id, Vector2.ONE).y), roundf(float(look[2]) * fit(id, Vector2.ONE).y)]
	var step := 4.0
	var go := fposmod(now * (150.0 if cut else 24.0), step)
	for side in 2:
		var y: float = look[1 + side]
		var x: float = look[0] + (go if side == 0 else step - go)
		while x < long - 1.0:  # 위로 나가 아래로 돌아온다
			c.draw_rect(Rect2(roundf(x), y, 2, 1), Color("f0f2f6"))
			c.draw_rect(Rect2(roundf(x) + 2.0, y, 2, 1), Color("3a3e4a"))
			x += step
	if cut:
		for i in 7:  # 날 위아래로 스치는 짧은 도트 토막
			var side := 1 if i % 2 == 0 else -1
			var x := fposmod(now * 210.0 * side + i * 13.7, long - look[0] + more) + float(look[0])
			var y: float = (look[1] - 3.0 - i % 3) if side > 0 else (look[2] + 2.0 + i % 3)
			c.draw_rect(Rect2(roundf(x), roundf(y), 6.0 - i % 3, 1), [Color("ffffff"), Color("b8c0ce"), Color("727c90")][i % 3])
	c.draw_set_transform(Vector2.ZERO)


const SAW_BAR := {"saw": [15.0, -5.6, 1.6], "saw2": [16.6, -7.2, 3.2]}
