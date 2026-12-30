class_name Gore
extends RefCounted
## 피와 살점: 날아가는 핏방울, 한 번 튕기고 눕는 조각, 터지는 핏줄기. 그림은 tools/gen_gore.py

const SHEET := preload("res://art/gore.png")
const KINDS := ["meat", "bone", "skin", "cloth", "metal", "fur", "feather"]
const MAX_DROPS := 260
const MAX_BITS := 110
const MAX_SPURTS := 36
const BIT_TIME := 7.0
const SPLAT_TOP := 48 + 16 * 7
const SPURT_TOP := SPLAT_TOP + 36
const SPURT := Vector2(80, 64)
const SPURT_AT := [Vector2(16, 34), Vector2(40, 44), Vector2(40, 34), Vector2(16, 34)]  ## 옆으로, 위로, 사방으로, 맞을 때 작게
const SPURT_ROWS := [[0, 1, 2], [3, 4], [5, 6], [7, 8]]
const SPURT_TIME := 0.3
const RED := Color(0.42, 0.06, 0.09, 0.85)

var fx: Fx
var drops: Array[Dictionary] = []
var bits: Array[Dictionary] = []
var spurts: Array[Dictionary] = []


func _init(owner: Fx) -> void:
	fx = owner


func clear() -> void:
	for list: Array in [drops, bits, spurts]:
		list.clear()


func drop(at: Vector2, v: Vector2, size: int, floor_y: float) -> void:
	if drops.size() >= MAX_DROPS:
		drops.pop_front()
	drops.append({"p": at, "v": v, "s": size, "floor": floor_y + randf_range(-4, 5)})


func bit(kind: String, at: Vector2, v: Vector2, floor_y: float, tint := Color.WHITE) -> void:
	if bits.size() >= MAX_BITS:
		bits.pop_front()
	bits.append({"row": KINDS.find(kind), "shape": randi() % 4, "p": at, "v": v, "turn": randf() * 4.0, "spin": signf(v.x + 0.01) * randf_range(9.0, 20.0),
		"floor": floor_y + randf_range(-9, 11), "c": tint, "t": 0.0, "hits": 0, "wet": kind in ["meat", "skin"], "light": kind == "feather"})


## kind 0 옆으로(dir 쪽), 1 위로, 2 사방으로
func spurt(at: Vector2, kind: int, dir: int, more := 0) -> void:
	for i in more:  # 큰 몸은 도트를 키우지 않고 여러 곳에서 터진다
		spurt(at + Vector2(randf_range(-20, 20), randf_range(-18, 18)), kind, dir)
	if spurts.size() >= MAX_SPURTS:
		spurts.pop_front()
	spurts.append({"p": at.round(), "kind": kind, "row": SPURT_ROWS[kind].pick_random(), "dir": dir if kind != 1 else [-1, 1].pick_random(), "t": 0.0})


func tick(dt: float) -> void:
	for q in drops:
		q.v.y += 520.0 * dt
		q.p += q.v * dt
		if q.p.y >= q.floor:
			fx._stain(Vector2(q.p.x, q.floor), RED, Vector2([3, 4, 9][q.s] + randi() % 3, [1, 2, 3][q.s]))
	drops = drops.filter(func(q): return q.p.y < q.floor)
	for q in bits:
		q.t += dt
		if q.hits > 1:
			continue
		q.v.y += (130.0 if q.light else 560.0) * dt
		if q.light:
			q.v *= 1.0 - 2.2 * dt
		q.p += q.v * dt
		q.turn += q.spin * dt * (0.35 if q.light else 1.0)
		if q.wet and q.hits == 0 and randf() < dt * 16.0:  # 살점은 피를 흘리며 난다
			drop(q.p, q.v * 0.3, 0, q.floor)
		if q.p.y >= q.floor and q.v.y > 0.0:
			q.p.y = q.floor
			if q.wet or q.hits == 0 and randf() < 0.4:
				fx._stain(q.p, RED, Vector2(randi_range(6, 11), 3))
			q.hits += 2 if q.light or q.v.y < 60.0 else 1
			q.v = Vector2(q.v.x * 0.45, -q.v.y * 0.32)
			q.spin *= 0.6
	bits = bits.filter(func(q): return q.t < BIT_TIME)
	for q in spurts:
		q.t += dt
	spurts = spurts.filter(func(q): return q.t < SPURT_TIME)


## 바닥에 누운 조각은 인물 아래에, 나는 것은 위에 그린다
func draw_bits(on: CanvasItem, lying: bool) -> void:
	for q in bits:
		if (q.hits > 1) == lying:
			var c: Color = q.c
			if lying:
				c = Color(c.r * 0.78, c.g * 0.76, c.b * 0.8, clampf(BIT_TIME - q.t, 0.0, 1.0))
			on.draw_texture_rect_region(SHEET, Rect2((q.p - Vector2(8, 10)).round(), Vector2(16, 16)), Rect2((q.shape * 4 + posmod(int(q.turn), 4)) * 16, 48 + q.row * 16, 16, 16), c)


func draw_air(on: CanvasItem) -> void:
	for q in spurts:
		on.draw_set_transform(q.p, 0.0, Vector2(q.dir, 1))
		on.draw_texture_rect_region(SHEET, Rect2(-SPURT_AT[q.kind], SPURT), Rect2(Vector2(int(q.t / SPURT_TIME * 6.0) * SPURT.x, SPURT_TOP + q.row * SPURT.y), SPURT))
	on.draw_set_transform(Vector2.ZERO)
	for q in drops:
		var turn := posmod(roundi(q.v.angle() / TAU * 16.0), 16)
		on.draw_texture_rect_region(SHEET, Rect2((q.p - Vector2(8, 8)).round(), Vector2(16, 16)), Rect2(turn * 16, q.s * 16, 16, 16))
	draw_bits(on, false)


## 바닥 핏자국 한 장. r은 자국의 넓이를 정한 네모다
static func splat(on: CanvasItem, s: Dictionary) -> void:
	var size := 0 if s.r.size.x <= 6.0 else 1 if s.r.size.x <= 13.0 else 2
	on.draw_texture_rect_region(SHEET, Rect2((s.r.get_center() - Vector2(16, 6)).round(), Vector2(32, 12)), Rect2(s.look * 32, SPLAT_TOP + size * 12, 32, 12), s.c)
