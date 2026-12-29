class_name Bolt
extends RefCounted
## 테슬라 건의 번개. 가늘게 꺾인 줄기와 잔가지. 흰 심에 얇은 하늘색 가장자리만 두고 번지는 빛은 없다

const RIM := Color("1c3f9c")
const BLUE := Color("3f8cf0")
const SKY := Color("9fe4ff")
const HOT := Color("ffffff")
const LOOK := 0.035  ## 모양이 바뀌는 간격


## a에서 b까지 꺾인 줄기. wide: 굵기(도트), seed: 이 번개의 번호, now: 지난 시간, fade: 남은 몫(1에서 0)
## 번개만은 도트보다 가는 선을 쓴다. 시작이 굵고 끝으로 갈수록 가늘며, 잔가지가 앞으로 갈라진다
static func draw(c: CanvasItem, a: Vector2, b: Vector2, wide: float, seed_: int, now: float, fade: float) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_ * 7919 + int(now / LOOK) * 31
	var far := a.distance_to(b)
	if far < 2.0:
		return
	var trunk := path(a, b, rng, clampf(far * 0.05, 3.0, 9.0 + wide * 1.5))
	var thick := wide * (0.35 + 0.65 * fade)
	var tint := Color(SKY.lerp(BLUE, 0.35), 0.35 + 0.65 * fade)
	var twigs := []  # [길, 굵기]
	for i in clampi(int(far / 34.0) + int(wide), 1, 18):
		var n := rng.randi_range(0, trunk.size() - 2)
		var left := 1.0 - float(n) / trunk.size()
		var way := (b - a).angle() + rng.randf_range(0.3, 0.85) * (1.0 if rng.randf() < 0.5 else -1.0)
		var tip := trunk[n] + Vector2.from_angle(way) * rng.randf_range(8.0, 18.0 + wide * 6.0) * (0.5 + 0.5 * left)
		var twig := path(trunk[n], tip, rng, 4.0)
		twigs.append([twig, maxf(0.6, thick * 0.32)])
		if twig.size() > 6 and rng.randf() < 0.6:  # 가지에서 한 번 더
			var m := twig.size() / 2
			twigs.append([path(twig[m], twig[m] + Vector2.from_angle(way + rng.randf_range(-0.9, 0.9)) * rng.randf_range(5.0, 11.0), rng, 2.5), 0.5])
	var gaps := rng.randi() & rng.randi() if fade < 0.75 else 0  # 끝날 때는 토막토막 끊긴다
	if fade < 0.4:
		gaps |= rng.randi()
	for t in twigs:
		ribbon(c, t[0], t[1] + 0.9, 0.3, tint, gaps)
	ribbon(c, trunk, thick + 1.3, maxf(0.9, thick * 0.4) + 0.9, tint, gaps)
	for t in twigs:
		ribbon(c, t[0], t[1], 0.1, HOT, gaps)
	ribbon(c, trunk, thick, maxf(0.7, thick * 0.35), HOT, gaps)


## 굵기가 from에서 to로 줄어드는 꺾은선. gaps: 비울 토막(비트)
static func ribbon(c: CanvasItem, pts: PackedVector2Array, from: float, to: float, col: Color, gaps: int) -> void:
	var n := pts.size()
	var up := PackedVector2Array()
	var down := PackedVector2Array()
	for i in n:
		var dir := (pts[mini(n - 1, i + 1)] - pts[maxi(0, i - 1)]).normalized().orthogonal()
		var half := lerpf(from, to, float(i) / (n - 1)) * 0.5
		up.append(pts[i] + dir * half)
		down.append(pts[i] - dir * half)
	var cols := PackedColorArray([col, col, col, col])
	for i in n - 1:
		if gaps != 0 and (gaps >> (i / 3 % 31)) & 1:
			continue
		c.draw_primitive(PackedVector2Array([up[i], up[i + 1], down[i + 1], down[i]]), cols, PackedVector2Array())


## 가운데를 거듭 꺾어 만든 번개 길
static func path(a: Vector2, b: Vector2, rng: RandomNumberGenerator, jag: float) -> PackedVector2Array:
	var out := PackedVector2Array([a, b])
	while out[0].distance_to(out[1]) > 5.0 and out.size() < 260:
		var next := PackedVector2Array([a])
		for i in out.size() - 1:
			var side := (out[i + 1] - out[i]).orthogonal().normalized()
			next.append(out[i].lerp(out[i + 1], rng.randf_range(0.38, 0.62)) + side * rng.randf_range(-jag, jag))
			next.append(out[i + 1])
		out = next
		jag *= 0.62
	return out


## 몸에 튀는 짧은 전기. box: 몸의 자리
static func crackle(c: CanvasItem, box: Rect2, n: int, seed_: int, now: float) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_ + int(now / 0.045) * 97
	for i in n:
		var at := box.position + box.size * Vector2(rng.randf_range(0.1, 0.9), rng.randf_range(0.08, 0.85))
		var pts := path(at, at + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(7.0, 13.0), rng, 4.0)
		ribbon(c, pts, 1.9, 0.7, SKY.lerp(BLUE, 0.35), 0)
		ribbon(c, pts, 1.0, 0.3, HOT, 0)


## 모으는 전기 구슬. k: 모은 정도
static func orb(c: CanvasItem, at: Vector2, k: float, now: float) -> void:
	var r := 2.0 + 7.0 * k + sin(now * 30.0) * 0.6 * k
	at = at.round()
	for layer in [[r + 1.0, RIM], [r, BLUE], [r * 0.72, SKY], [r * 0.4, HOT]]:
		var far: float = layer[0]
		for y in range(-int(far), int(far) + 1):
			var half := floorf(sqrt(maxf(0.0, far * far - y * y)))
			c.draw_rect(Rect2(at.x - half, at.y + y, half * 2.0 + 1.0, 1), layer[1])
	crackle(c, Rect2(at - Vector2.ONE * r * 1.3, Vector2.ONE * r * 2.6), 1 + int(k * 3.0), 5, now)
