class_name Marks
extends Node2D
## 싸움이 남기는 작은 흔적: 발자국, 물 튐, 탄흔, 깨진 유리, 날에 묻은 피, 총구 연기, 손전등 빛 속의 먼지와 비.
## 보기만 하는 것이라 싸움의 규칙은 건드리지 않는다. 난수도 따로 쓴다. 밤이 바뀌면 모두 지운다.

const MAX_PRINTS := 44
const MAX_HOLES := 56
const MAX_SMOKE := 24
const MAX_RIPPLES := 10
const PRINT_TIME := 13.0  ## 핏자국 발자국이 남는 시간
const WET_TIME := 3.6  ## 젖은 발자국이 마르는 시간
const HOLE_TIME := 26.0
const FADE := 0.35  ## 이만큼 남았을 때부터 옅어진다
const FAR := 90.0  ## 화면 밖으로 이만큼까지만 그려 둔다
## 웅덩이가 있는 자리. 가로 8, 세로 4칸짜리 네모로 y 234부터 (tools/scene_city.py 의 ground 와 같은 셈)
const POOLS := "AAAAAAAAABgAAAAD/v8AcPz//38AAADw//8BAAAAAAAAAAAAAAAAAAAAAP7fA8D///9/APAAwP//AQAAAAAAAAAAAAAAAgAAAAD8HwAA/3P8+AHghwD/+QAAAAAAAGAAAAAAAOA/AAAA/n8AAPwDYAAAAB8D/z8AAAAAHgDMAQAAAADM/wAAAPh/AADwB4AAAAD8DPx/AAAAAP4C/AcAAAAc8B8BAAD3fwAA8A8ABAAA+D/g/wAAAAD8AxAAAAAAfIAfAAAAfP4BAMA/AHgAAOD/gP8DAAAA8A8AAAAAAP4BAAAAAOCBDwAA/wDAAQCA/wfw4wAAAAA/AAAAAPD/HwAAAGAAAgB8EPwD8A8AAP4/AMBnAA4A+AAAAAD///8BAADAHwAA8P/AP8B/AAD+/wMA/h9+APwBAAAA/v//BwAAAH8AAOD/D/8B/wHg//8PAPz//wfwBwAAAPz//x8AAAD8AQCAf/7/APgDAID//wD4//8fwD8AAAD4//9/AAAA4AcAAOL4AwCAAwAA8P8D4D8/fxzPARwAwP///wAAAMAHAAAA4wcAHAAAAADABwA/GAAAHgDwPwD+//8DAAAAB8wDAPAPAHgAAAAAAB4A/CAAAH/g4f8D8P/5DwAAAADgB8DHDwDwAAAAAAD+APwBAMD/gf//H8D/538AAAAAAB+AHz8A4AMAAAAAOAPwZwCA/wf5//vj////AAAAAGAAAHjgA4APACAAAGAAAA8AAP8/4P/A3///3wMAABwAAAD+hx8APgAAAACAAQA4AID//wAHAP7//z8AAAD4AAAE/P8jADwAAAAAAAAAAADw//8BAA=="
const POOL_CELL := Vector2(8, 4)
const POOL_SIZE := Vector2i(250, 20)
const POOL_TOP := 234.0
## 도시 가게의 유리. 앞에 선 차와 기둥에 가리지 않는 자리만 (art/city_near.png 의 가로 자리에서 100을 뺀 값)
const PANES := [Rect2(168, 163, 43, 29), Rect2(213, 163, 42, 29), Rect2(667, 155, 47, 35), Rect2(728, 155, 32, 14),
	Rect2(791, 158, 44, 26), Rect2(837, 158, 45, 40), Rect2(978, 158, 64, 27), Rect2(1066, 163, 58, 21), Rect2(1803, 158, 49, 30), Rect2(1854, 158, 26, 16)]
const PANE_HITS := 3  ## 이만큼 맞으면 깨져 내린다
const GLASS := [Color("cfe6ee"), Color("8fb4c4"), Color("5c7f92")]
const BLOOD_CELL := Vector2(8, 4)
const HEAVY := {"brute": true, "fused": true, "boss": true, "final": true}  ## 발자국을 남기는 큰 좀비
const NO_SMOKE := ["bow", "laser", "tesla", "flame"]
const BIG_SOLE := [Rect2(-7, -1, 5, 3), Rect2(-2, -2, 6, 4), Rect2(5, -2, 2, 1), Rect2(5, 0, 2, 1)]
const SOLE := [Rect2(-4, -1, 2, 2), Rect2(-1, -1, 4, 2)]

var g: Game
var r := RandomNumberGenerator.new()
var wave := Node2D.new()  ## 물결. 몸보다 먼저 그린다
var air := Node2D.new()  ## 연기, 먼지, 비
var prints: Array[Dictionary] = []
var holes: Array[Dictionary] = []
var panes := {}  ## 맞은 유리: 번호 -> {n, dots, glint}
var smoke: Array[Dictionary] = []
var ripples: Array[Vector4] = []  ## (x, y, 나이, 크기)
var blades := {}  ## 근접 무기에 묻은 피: id -> {wet 양, fresh 마르지 않은 정도}
var heat := 0.0  ## 총구가 달아오른 정도
var tip := Vector2.ZERO  ## 그려진 총의 총구 자리. actors.gd 가 적는다
var gun := ""
var blood := {}  ## 바닥의 자리마다 핏자국이 몇이나 있는가
var feet := {}  ## 발을 딛는 것마다 [몇째 걸음, 피 묻은 걸음이 남은 수, 물 묻은 걸음이 남은 수, 마지막 x, 마지막 d]
var giants: Array = []
var look_at := 0.0
var landed := true
var last_swing := 9.0
var now := 0.0  ## 자국의 시계. 자국마다 사라질 때(end)를 적어 둔다
var clock := 0.0
var drawn_at := -9999.0
var drew := 0  ## 마지막에 그린 자국 수
var dirty := true
var busy := false
var wavy := false
var scene := -1
var solid: Image  ## 지금 무대의 가까운 그림. 빈 하늘에는 탄흔이 안 남는다

static var _pools := PackedByteArray()
static var _wear := {}


func setup(game: Game) -> void:
	g = game
	wave.draw.connect(_draw_wave)
	air.draw.connect(_draw_air)


## 새 밤: 모든 자국을 지운다
func reset() -> void:
	prints.clear()
	holes.clear()
	panes.clear()
	smoke.clear()
	ripples.clear()
	blades.clear()
	feet.clear()
	giants.clear()
	look_at = 0.0
	heat = 0.0
	if g.backdrop.stage != scene:
		scene = g.backdrop.stage
		solid = (Backdrop.SCENES[scene][3] as Texture2D).get_image()
	dirty = true


func tick(dt: float) -> void:
	now += dt
	while not prints.is_empty() and prints[0].end <= now:
		prints.pop_front()
	while not holes.is_empty() and holes[0].end <= now:
		holes.pop_front()
	if g.phase != "dying":
		_steps()
		_barrel(dt)
		_weapon(dt)
	for i in range(smoke.size() - 1, -1, -1):
		var s := smoke[i]
		s.t += dt
		s.p += s.v * dt
		s.v = Vector2(s.v.x * (1.0 - 1.4 * dt) + sin(s.t * 5.0 + s.turn) * 9.0 * dt, s.v.y * (1.0 - 0.7 * dt))
		if s.t >= s.life:
			smoke.remove_at(i)
	for i in range(ripples.size() - 1, -1, -1):
		ripples[i].z += dt
		if ripples[i].z >= 0.42:
			ripples.remove_at(i)
	if wavy or not ripples.is_empty():
		wave.queue_redraw()
	wavy = not ripples.is_empty()
	var more := not smoke.is_empty() or torch()
	if busy or more:
		air.queue_redraw()
	busy = more
	# 자국은 바뀌었거나 화면이 움직였을 때만 다시 그린다. 옅어지는 것은 1초에 네 번이면 된다
	clock += dt
	if dirty and clock > 0.08 or absf(g.cam_x - drawn_at) > FAR * 0.6 or (clock > 0.25 and not (prints.is_empty() and holes.is_empty())):
		clock = 0.0
		dirty = false
		drawn_at = g.cam_x
		queue_redraw()


func seen(x: float, more := 0.0) -> bool:
	return absf(x - g.cam_x) < 320.0 + more


# --- 발 ---------------------------------------------------------------

## 도시의 이 자리에 물이 고여 있는가. at은 화면에 보이는 자리
func puddle(at: Vector2) -> bool:
	if g.backdrop.stage != 0:
		return false
	if _pools.is_empty():
		_pools = Marshalls.base64_to_raw(POOLS)
	var c := Vector2i(((at - Vector2(0, POOL_TOP)) / POOL_CELL).floor())
	if c.x < 0 or c.y < 0 or c.x >= POOL_SIZE.x or c.y >= POOL_SIZE.y:
		return false
	var i := c.y * POOL_SIZE.x + c.x
	return _pools[i >> 3] >> (i & 7) & 1 == 1


## 바닥에 핏자국이 생기거나(1) 지워졌다(-1). 자리별로 세어 두어 밟을 때마다 다 뒤지지 않는다
func stained(at: Rect2, c: Color, n: int) -> void:
	if c.r > c.g * 2.5 and c.r > c.b * 1.6:
		var k := Vector2i((at.get_center() / BLOOD_CELL).floor())
		blood[k] = int(blood.get(k, 0)) + n
		if blood[k] <= 0:
			blood.erase(k)


## 바닥의 핏자국을 밟았는가
func bloody(at: Vector2, wide: float) -> bool:
	var a := Vector2i(((at - Vector2(wide / 2.0, 3)) / BLOOD_CELL).floor())
	var b := Vector2i(((at + Vector2(wide / 2.0, 3)) / BLOOD_CELL).floor())
	var n := 0
	for y in range(a.y, b.y + 1):
		for x in range(a.x, b.x + 1):
			n += int(blood.get(Vector2i(x, y), 0))
	return n >= 3


func _steps() -> void:
	var p := g.player
	_foot(p, 0, int(p.anim / PI), p.on_ground() and p.dash_t <= 0.0, p.face if p.vx == 0.0 else int(signf(p.vx)), 1.6 if p.running else 1.0)
	if p.on_ground() and not landed and puddle(Vector2(p.x, p.y + p.d)):
		_splash(Vector2(p.x, p.y + p.d), 2.2)
	landed = p.on_ground()
	if now >= look_at:  # 큰 놈이 있는지는 가끔만 살핀다
		look_at = now + 0.2
		giants = g.zombies.filter(func(z): return HEAVY.has(z.type))
	for z: Zombie in giants:
		if not z.dead:
			_foot(z, z.get_instance_id(), int(z.anim / PI), z.y >= Data.GROUND, z.face, 2.4)
	if feet.size() > 12:
		var here := g.zombies.map(func(z): return z.get_instance_id())
		for k in feet.keys():
			if k != 0 and not here.has(k):
				feet.erase(k)


func _foot(who: RefCounted, key: int, step: int, down: bool, face: int, weight: float) -> void:
	if not feet.has(key):
		feet[key] = [step, 0, 0, who.x, who.d]
	var f: Array = feet[key]
	if f[0] == step:
		return
	f[0] = step
	# 제자리에서 버둥거리는 것은 걸음이 아니다
	if not down or absf(who.x - f[3]) + absf(who.d - f[4]) < 5.0:
		return
	f[3] = who.x
	f[4] = who.d
	var big := key != 0
	var at := Vector2(who.x + face * (8.0 if big else 4.0), Data.GROUND + who.d + (2.0 if step % 2 == 0 else -1.0)).round()
	if not seen(at.x, FAR):
		return
	if bloody(at, 22.0 if big else 11.0):
		f[1] = 8 if big else 6
	if puddle(at):
		_splash(at, weight)
		f[2] = 5
		f[1] = maxi(0, int(f[1]) - 2)  # 물에 씻긴다
		return
	if f[1] > 0:
		_print(at, face, big, true, f[1] / (8.0 if big else 6.0))
		f[1] -= 1
	elif f[2] > 0 or g.backdrop.stage == 0:
		_print(at, face, big, false, 1.0 if f[2] > 0 else 0.5)
		f[2] = maxi(0, int(f[2]) - 1)


func _print(at: Vector2, face: int, big: bool, blood: bool, k: float) -> void:
	if prints.size() >= MAX_PRINTS:
		prints.pop_front()
	# 젖은 발자국은 금세 마른다. 목록은 늘 먼저 지워질 것부터 놓인다
	var a := {"p": at, "face": face, "big": big, "blood": blood, "k": k, "end": now + (PRINT_TIME if blood else WET_TIME)}
	var i := prints.size()
	while i > 0 and prints[i - 1].end > a.end:
		i -= 1
	prints.insert(i, a)
	dirty = true


func _splash(at: Vector2, weight: float) -> void:
	if not seen(at.x, 20.0):
		return
	if ripples.size() >= MAX_RIPPLES:
		ripples.pop_front()
	ripples.append(Vector4(at.x, at.y, 0.0, 4.0 + 4.0 * weight))
	for i in int(4 + 4 * weight):
		var side := r.randf_range(-1.0, 1.0)
		g.fx.part(at + Vector2(side * 4.0 * weight, -1), Vector2(side * 42.0 * weight, r.randf_range(-62, -28) * (0.7 + 0.3 * weight)),
			Color(0.66, 0.76, 0.9, r.randf_range(0.6, 0.95)), 2.0 if weight > 1.4 and i % 3 == 0 else 1.0, r.randf_range(0.26, 0.42), {"grav": 330.0, "floor": at.y + 1.0})


# --- 탄흔과 유리 ------------------------------------------------------

## 총알이 바닥에 박혔다. 보이는 자리는 길을 따라 조금 앞뒤로 흩는다
func hit_floor(at: Vector2, v: Vector2) -> void:
	var p := at - v.normalized() * r.randf_range(0.0, 34.0)
	if p.y < Data.GROUND + 2.0 or p.x < Data.WALL_X or not seen(p.x, 40.0):
		return
	if puddle(p):
		_splash(p, 0.6)
		return
	_hole(p, false)


## 왼쪽 끝의 벽에 박혔다
func hit_wall(at: Vector2) -> void:
	if at.y > 84.0 and at.y < Data.GROUND + Data.DEPTH and seen(Data.WALL_X, 30.0):
		var p := Vector2(r.randf_range(6.0, 24.0), at.y)
		_hole(p, true)
		_chips(p, 1.0)


## 아무도 못 맞힌 총알이 거리 앞을 지나간다. 겨눈 자리의 벽이나 유리가 맞는다
func pass_by(b: Dictionary, a: Vector2, e: Vector2) -> void:
	if b.flame or b.arrow or b.blast > 0.0 or b.has("slash") or b.has("shell") or b.has("chipped") or minf(a.y, e.y) > 206.0:
		return
	var aim: Vector2 = g.input.aim
	var on_aim: bool = g.hover == null and aim.y < 204.0 and (aim.x - a.x) * (aim.x - e.x) <= 0.0
	if g.backdrop.stage == 0:
		for i in PANES.size():
			var pane: Rect2 = PANES[i]
			if e.x < pane.position.x or a.x > pane.end.x or not seen(pane.get_center().x, 60.0) or panes.has(i) and panes[i].n >= PANE_HITS:
				continue
			var at := a.lerp(e, r.randf())
			if on_aim:
				at = a.lerp(e, clampf((aim.x - a.x) / (e.x - a.x), 0.0, 1.0)) if e.x != a.x else e
			if pane.has_point(at) and r.randf() < (0.8 if on_aim else 0.1):
				b.chipped = true
				hit_glass(i, at)
				return
	if on_aim and r.randf() < 0.5:
		var at := a.lerp(e, clampf((aim.x - a.x) / (e.x - a.x), 0.0, 1.0)) if e.x != a.x else e
		if at.y > 40.0 and at.y < 204.0 and _is_wall(at):
			b.chipped = true
			_hole(at, true)
			_chips(at, 0.7)


func _is_wall(at: Vector2) -> bool:
	if solid == null:
		return false
	var c := Vector2i(int(at.x) + 100, int(at.y) + (0 if scene == 0 else int(Backdrop.TOP)))
	return Rect2i(Vector2i.ZERO, solid.get_size()).has_point(c) and solid.get_pixelv(c).a > 0.9


func _hole(at: Vector2, wall: bool) -> void:
	if holes.size() >= MAX_HOLES:
		holes.pop_front()
	holes.append({"p": at.round(), "wall": wall, "end": now + HOLE_TIME, "turn": r.randi() % 4})
	dirty = true


func _chips(at: Vector2, k: float) -> void:
	for i in int(4 * k):
		g.fx.part(at, Vector2(r.randf_range(-34, 34), r.randf_range(-60, 0)), Color(0.5, 0.48, 0.47, 0.8), 1.0, r.randf_range(0.25, 0.5), {"grav": 380.0, "floor": Data.GROUND + 4.0})
	_puff(at, Vector2(r.randf_range(-4, 4), -7), Color(0.55, 0.53, 0.54, 0.3), 2.0, 0.6)


## 유리가 맞았다: 금이 가고, 거듭 맞으면 깨져 내린다
func hit_glass(i: int, at: Vector2) -> void:
	var pane: Rect2 = PANES[i]
	if not panes.has(i):
		panes[i] = {"n": 0, "dots": [], "glint": []}
	var s: Dictionary = panes[i]
	if s.n >= PANE_HITS:
		return
	s.n += 1
	dirty = true
	if s.n < PANE_HITS:
		_crack(s.dots, pane, at.round())
		Sfx.play("clank", 0.12, 0.3)
		for k in 4:
			g.fx.part(at, Vector2(r.randf_range(-30, 30), r.randf_range(-40, 10)), GLASS[k % 2], 1.0, 0.4, {"grav": 420.0, "floor": Data.GROUND + 3.0})
		return
	s.dots.clear()
	for k in 7:  # 길에 남아 반짝이는 조각
		s.glint.append(Vector2(r.randf_range(pane.position.x - 5.0, pane.end.x + 5.0), Data.GROUND + r.randf_range(2.0, 13.0)).round())
	Sfx.play("clank", 0.4, 0.5)
	for k in 26:
		var p := pane.position + Vector2(r.randf(), r.randf()) * pane.size
		g.fx.part(p, Vector2((p.x - at.x) * r.randf_range(0.3, 1.6), r.randf_range(-50, 20)), GLASS[k % 3], 2.0 if k % 4 == 0 else 1.0, r.randf_range(0.6, 1.3), {"bounce": true, "grav": 480.0, "floor": Data.GROUND + r.randf_range(1.0, 12.0)})


## 맞은 자리에서 뻗는 금. 도트로 찍어 둔다 [자리, 색 번호]
func _crack(dots: Array, pane: Rect2, at: Vector2) -> void:
	for d in [Vector2(0, 0), Vector2(1, 0), Vector2(0, 1), Vector2(1, 1)]:
		dots.append([at + d, 3])
	for i in 7:
		var a := i * TAU / 7.0 + r.randf_range(-0.3, 0.3)
		var p := at + Vector2.from_angle(a) * 2.0
		for k in r.randi_range(7, 17):
			if k % 4 == 3:
				a += r.randf_range(-0.5, 0.5)
			p += Vector2.from_angle(a)
			if not pane.has_point(p):
				break
			dots.append([p.round(), 0 if k < 6 else 1])
			if k == 5:  # 금 사이를 잇는 거미줄
				for q in 4:
					var w := at + Vector2.from_angle(a + 0.2 * (q + 1)) * 7.0
					if pane.has_point(w):
						dots.append([w.round(), 1])


# --- 무기 -------------------------------------------------------------

## 연사 뒤에 총구에서 오르는 연기. 뜨거울수록 진하다
func _barrel(dt: float) -> void:
	var p := g.player
	if gun != p.weapon:
		gun = p.weapon
		heat = 0.0
	if NO_SMOKE.has(Holds.base(gun)):
		return
	if p.shot_t == 0.0:
		heat = minf(1.0, heat + 0.42 / float(Data.WEAPONS[gun].rate) + 0.012)
		tip = p.muzzle()
	elif p.shot_t > 0.2:
		heat = maxf(0.0, heat - dt * 0.34)
	if gun == "lmg2":
		heat = maxf(heat, p.hot)
	if p.melee_out or p.dash_t > 0.0 or p.shot_t < 0.12 or heat < 0.2 or r.randf() > dt * (6.0 + 22.0 * heat):
		return
	_puff(tip, Vector2(r.randf_range(-3, 3) + p.vx * 0.25, r.randf_range(-24, -15)), Color(0.74, 0.74, 0.78, 0.14 + 0.4 * heat), 1.0 + 2.0 * heat, 0.7 + 0.7 * heat)


func _puff(at: Vector2, v: Vector2, c: Color, size: float, life: float) -> void:
	if not seen(at.x, 20.0):
		return
	if smoke.size() >= MAX_SMOKE:
		smoke.pop_front()
	smoke.append({"p": at, "v": v, "c": c, "s": size, "life": life, "t": 0.0, "turn": r.randf() * TAU})


## 근접 무기로 베었다. actors.gd 가 묻은 피를 날에 덧그린다
func cut(id: String, killed: bool) -> void:
	if not blades.has(id):
		blades[id] = {"wet": 0.0, "fresh": 0.0}
	var b: Dictionary = blades[id]
	var saw := id.begins_with("saw")
	b.wet = minf(1.0, b.wet + (0.2 if killed else 0.13) * (0.4 if saw else 1.0))
	b.fresh = minf(1.0, b.fresh + (0.1 if saw else 0.35))


func _weapon(dt: float) -> void:
	for id in blades:
		var b: Dictionary = blades[id]
		b.fresh = maxf(0.0, b.fresh - dt / 7.0)
		if b.fresh <= 0.0:
			b.wet = maxf(0.0, b.wet - dt / 26.0)
	var p := g.player
	if not p.melee_out:
		last_swing = p.swung
		return
	var at := Vector2(p.x, p.y + p.d)
	if p.spin_t > 0.0:  # 도는 도끼날에서 튀는 불꽃
		var far := g.melee_reach(g.melee())
		var turn := p.spin_t * 26.0
		var n := dt * 260.0
		for i in int(n) + int(r.randf() < fmod(n, 1.0)):
			var a := turn + 4.4 - r.randf() * r.randf() * 3.0
			var o := Vector2(cos(a), sin(a) * 0.42)
			g.fx.part(at + Vector2(0, -34) + o * far * r.randf_range(0.8, 1.0), Vector2(-sin(a), cos(a) * 0.42) * -r.randf_range(30, 90) + Vector2(0, r.randf_range(-50, -12)),
				[Color("ffe08a"), Color("ff9a30"), Color("e8501c"), Color("a82a14")][r.randi() % 4], r.randf_range(1.0, 4.6), r.randf_range(0.14, 0.36), {"grav": -70.0, "drag": 2.0})
	if p.act.begins_with("hammer2") and g.melee_id == "hammer2":  # 뜨거운 망치 머리에서 새는 김
		if p.act.ends_with("_land"):
			if p.swung < last_swing:
				_steam(at + Vector2(p.face * 30.0, -4), 20, 60.0)
		else:
			var wait := Fight.wait("hammer2", p.pace)
			var head := func(t: float) -> Vector2:
				var tipped: Vector2 = Fight.path("hero", "hammer2", Fight.row("hero", "hammer2", Holds.local(p.stab(), p.face)), t)[1]
				return at + Vector2(tipped.x * p.face, tipped.y)
			if p.swung >= wait and last_swing < wait:
				_steam(head.call(Moves.LIST.hammer2.hit), 15, 34.0)
			elif p.swung < wait and p.swung > wait * 0.3 and r.randf() < dt * 34.0:
				_puff(head.call(Fight.at("hammer2", p.swung, p.pace)), Vector2(r.randf_range(-6, 6), -10), Color(0.86, 0.88, 0.9, 0.4), 2.0, 0.4)
	last_swing = p.swung


func _steam(at: Vector2, n: int, wide: float) -> void:
	for i in n:
		var side := r.randf_range(-1.0, 1.0)
		_puff(at + Vector2(side * 13.0, r.randf_range(-9, 4)), Vector2(side * wide * 2.0, r.randf_range(-46, -14)), Color(0.88, 0.9, 0.93, r.randf_range(0.45, 0.8)), r.randf_range(2.0, 4.6), r.randf_range(0.45, 0.9))


## 지금 무기에 묻은 피 [덧그릴 조각 이름, 색]. 마르면 갈색이 되고 옅어진다
func smears(white := false) -> Array:
	var out := []
	var b: Dictionary = blades.get(g.melee_id, {})
	if b.is_empty() or white:
		return out
	var c := Color(0.52, 1.7, 1.1).lerp(Color(1.05, 1.0, 1.0), b.fresh)
	if b.wet > 0.2:
		out.append(["blood1", Color(c, clampf((b.wet - 0.2) * 5.0, 0.0, 1.0))])
	if b.wet > 0.55:
		out.append(["blood2", Color(c, clampf((b.wet - 0.55) * 4.0, 0.0, 1.0))])
	return out


## 몸에 덧그리는 조각 하나 (wear.gd). 지금 놓인 자리에 그대로 찍는다
static func wear(c: CanvasItem, key: String, i: int, shift := Vector2.ZERO, tint := Color.WHITE) -> void:
	if not _wear.has(key):
		_wear[key] = Marshalls.base64_to_raw(Wear.DATA[key])
	var b: PackedByteArray = _wear[key]
	var k := i * 12
	var w := b.decode_s16(k + 4)
	if w == 0:
		return
	var size := Vector2(w + 2, b.decode_s16(k + 6) + 2)
	c.draw_texture_rect_region(preload("res://art/wear.png"), Rect2(Vector2(b.decode_s16(k + 8) - 1, b.decode_s16(k + 10) - 1) / Cells.K + shift, size / Cells.K),
		Rect2(Vector2(b.decode_s16(k) - 1, b.decode_s16(k + 2) - 1), size), tint)


# --- 그리기 -----------------------------------------------------------

func _dot(p: Vector2, w: float, h: float, c: Color) -> void:
	draw_rect(Rect2(p, Vector2(w, h)), c)


func _draw() -> void:
	drew = 0
	if g.backdrop.stage == 0:
		for i in PANES.size():
			if seen(PANES[i].get_center().x, FAR + 32.0):
				_pane(i, PANES[i])
	for h in holes:
		if not seen(h.p.x, FAR):
			continue
		drew += 1
		var a := clampf((h.end - now) / (HOLE_TIME * FADE), 0.0, 1.0)
		var p: Vector2 = h.p
		if h.wall:
			_dot(p + Vector2(-1, -1), 4, 4, Color(0.4, 0.38, 0.38, 0.3 * a))
			_dot(p, 2, 2, Color(0.03, 0.03, 0.04, 0.95 * a))
			_dot(p + [Vector2(3, 1), Vector2(-2, 2), Vector2(1, 3), Vector2(0, -2)][h.turn], 1, 1, Color(0.05, 0.05, 0.06, 0.8 * a))
		else:
			_dot(p + Vector2(-2, -1), 5, 1, Color(0.5, 0.5, 0.54, 0.4 * a))
			_dot(p + Vector2(-1, 0), 3, 1, Color(0.02, 0.02, 0.03, 0.95 * a))
			_dot(p + Vector2(-3 if h.turn < 2 else 2, h.turn % 2), 2, 1, Color(0.04, 0.04, 0.05, 0.7 * a))
	for q in prints:
		if not seen(q.p.x, FAR):
			continue
		drew += 1
		var life := PRINT_TIME if q.blood else WET_TIME
		var a: float = q.k * clampf((q.end - now) / (life * FADE), 0.0, 1.0)
		var c := Color(0.36, 0.03, 0.05, 0.8 * a) if q.blood else Color(0.62, 0.7, 0.84, 0.24 * a)
		for s: Rect2 in BIG_SOLE if q.big else SOLE:
			var x := s.position.x if q.face > 0 else -s.end.x
			_dot(q.p + Vector2(x, s.position.y), s.size.x, s.size.y, c)


func _pane(i: int, pane: Rect2) -> void:
	var s: Dictionary = panes.get(i, {})
	if s.is_empty() or s.n < PANE_HITS:
		for k in 2:  # 유리에 비스듬히 비치는 빛
			for y in range(0, int(pane.size.y), 2):
				var x := pane.size.x * (0.62 + 0.18 * k) - y * 0.55
				var w := 5.0 - 3.0 * k
				if x > 0.0 and x + w < pane.size.x:
					_dot((pane.position + Vector2(x, y)).round(), w, 2, Color(0.8, 0.92, 1.0, 0.13))
		if s.is_empty():
			return
		for d in s.dots:
			_dot(d[0], 1, 1, [Color(0.86, 0.95, 1.0, 0.85), Color(0.7, 0.84, 0.92, 0.5), Color.WHITE, Color(0.02, 0.03, 0.05, 0.95)][d[1]])
		return
	_dot(pane.position, pane.size.x, pane.size.y, Color(0.01, 0.015, 0.03, 0.42))
	for x in int(pane.size.x):  # 창틀에 남은 뾰족한 조각
		for side in 2:
			var tooth := (x + i * 5 + side * 7) % 11
			var h := maxf(0.0, [2, 4, 6, 8, 6, 3, 1, 0, 1, 3, 1][tooth] - (x * 7 + i) % 3)
			if h > 0.0:
				var y := pane.position.y if side == 0 else pane.end.y - h
				_dot(Vector2(pane.position.x + x, y), 1, h, Color(0.36, 0.52, 0.6, 0.8))
				_dot(Vector2(pane.position.x + x, y + h - 1.0 if side == 0 else y), 1, 1, Color(0.8, 0.92, 0.97, 0.85))
	for q in s.glint:
		_dot(q, 2, 1, Color(0.78, 0.9, 0.96, 0.7))


func _draw_wave() -> void:
	for q in ripples:
		var k := q.z / 0.42
		var w := roundf(2.0 + q.w * k)
		var h := roundf(w * 0.32)
		var c := Color(0.72, 0.82, 0.96, 0.8 * (1.0 - k))
		var at := Vector2(q.x, q.y).round()
		for s in [-1.0, 1.0]:  # 도트로 끊은 타원
			wave.draw_rect(Rect2(at.x - w * 0.55, at.y + s * h, w * 1.1, 1), c)
			wave.draw_rect(Rect2(at.x + s * w - 1.0, at.y - h * 0.5, 2, maxf(1.0, h)), c)


## 정전된 밤인가. 손전등 빛은 sight.gdshader 가 뚫어 준다
func torch() -> bool:
	return g.event == "dark" and g.phase == "fight" and g.dark_t <= 0.0


func _draw_air() -> void:
	for s in smoke:
		var k: float = s.t / s.life
		var c: Color = s.c
		c.a *= [1.0, 0.8, 0.55, 0.28][mini(3, int(k * 4.0))]
		var w := maxf(1.0, roundf(s.s * (0.7 + 1.3 * k)))
		air.draw_rect(Rect2((s.p - Vector2(w, w) / 2.0).round(), Vector2(w, w)), c)
	if not torch():
		return
	var from := g.player.pivot()
	var dir := Vector2.from_angle(g.player.aim)
	var t := g.time_played
	for i in 96:  # 세계에 떠 있는 먼지. 빛에 든 것만 보인다
		var x := from.x - 330.0 + fposmod(i * 407.9 + t * (3.0 + i % 5) + sin(t * 0.7 + i) * 6.0 - from.x, 660.0)
		var y := 20.0 + fposmod(i * 165.2 + t * (2.0 + i % 3), 290.0)
		if (x - from.x) * dir.x + (y - from.y) * dir.y < 24.0:
			continue
		var a := _lit(Vector2(x, y) - from, dir)
		if a > 0.0:
			var s := 1.0 + float(i % 4 == 0)
			air.draw_rect(Rect2(roundf(x), roundf(y), s, s), Color(1.0, 0.97, 0.84, a * (0.65 + 0.3 * sin(t * 2.0 + i * 2.0))))
	if g.backdrop.stage != 0:
		return
	for i in 40:
		var y := -10.0 + fposmod(i * 249.1 + t * (430.0 + i % 4 * 40.0), 330.0)
		var x := from.x - 330.0 + fposmod(i * 407.9 + 90.0 * floorf((i * 249.1 + t * (430.0 + i % 4 * 40.0)) / 330.0) - y * 0.17 - from.x, 660.0)
		if (x - from.x) * dir.x + (y - from.y) * dir.y < 24.0:
			continue
		var a := _lit(Vector2(x, y) - from, dir)
		if a > 0.0:
			air.draw_rect(Rect2(roundf(x), roundf(y), 1, 4), Color(0.8, 0.88, 1.0, a * 0.6))
			air.draw_rect(Rect2(roundf(x) - 1.0, roundf(y) + 4.0, 1, 4), Color(0.8, 0.88, 1.0, a * 0.6))


## 손전등 빛이 이 자리에 얼마나 닿는가
func _lit(v: Vector2, dir: Vector2) -> float:
	var l := v.length()
	if l < 24.0 or l > 330.0:
		return 0.0
	return smoothstep(0.915, 0.97, v.dot(dir) / l) * (1.0 - smoothstep(190.0, 330.0, l))
