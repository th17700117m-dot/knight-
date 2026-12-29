class_name Bars
extends Node2D
## 다친 좀비의 작은 체력 막대. 앞에 선 놈의 막대가 위에 그려지고, 겹치면 위로 밀려 세 줄까지 쌓인다. 보스는 화면 위에 따로 있다

const SHOW := 2.6  ## 마지막으로 맞은 뒤 보이는 시간
const FADE := 0.35
const ROWS := 3
const STEP := 5.0
const LONG := {"dog": 14, "bird": 12, "monkey": 13, "armor": 20, "brute": 34, "fused": 34}

var g: Game
var busy := false


func _init(game: Game) -> void:
	g = game


func _process(_dt: float) -> void:
	if g.zombies.is_empty() and not busy:
		return
	queue_redraw()


static func seen(z: Zombie, g: Game) -> bool:
	return not z.dead and z.entered and not z.is_boss() and not z.under() and z.hp < z.max_hp and z.hp > 0.0 and (z.bar_t > 0.0 or g.hover == z) and z.state != "hurled"


func tick(dt: float) -> void:
	var list: Array[Zombie] = []
	for z in g.zombies:
		z.bar_t = maxf(0.0, z.bar_t - dt)
		if g.hover == z:
			z.bar_t = maxf(z.bar_t, FADE * 2.0)
		z.bar_lost = maxf(z.hp, move_toward(z.bar_lost, z.hp, z.max_hp * dt * 0.9))
		if seen(z, g):
			list.append(z)
		else:
			z.bar_row = -1.0
	if list.is_empty():
		return
	# 겨눈 놈, 방금 맞은 놈, 앞에 선 놈 순서로 제자리를 차지한다
	list.sort_custom(func(a: Zombie, b: Zombie) -> bool: return _rank(a) > _rank(b))
	var taken: Array[Rect2] = []
	for z in list:
		z.bar_at = _spot(z)
		var row := 0
		var box := Rect2()
		while row < ROWS:
			box = Rect2(z.bar_at.x - wide(z) / 2.0 - 1.0, z.bar_at.y - row * STEP - 1.0, wide(z) + 2.0, 5.0)
			var free := true
			for r in taken:
				if r.intersects(box):
					free = false
					break
			if free:
				break
			row += 1
		z.bar_full = row >= ROWS
		if z.bar_full:
			continue
		taken.append(box)
		z.bar_row = float(row) if z.bar_row < 0.0 else move_toward(z.bar_row, row, dt * 9.0)


func _rank(z: Zombie) -> float:
	return (1000.0 if g.hover == z else 0.0) + (400.0 if z.bar_t > SHOW - 0.5 else 0.0) + z.d


static func wide(z: Zombie) -> float:
	return float(LONG.get(z.type, 16))


## 막대가 놓이는 자리: 그 순간의 머리 바로 위. 기는 놈은 낮아진다
static func _spot(z: Zombie) -> Vector2:
	var head: Rect2 = z.parts()[0]
	return Vector2(roundf(lerpf(z.x, head.get_center().x, 0.6)), roundf(head.position.y) - 6.0)


func _draw() -> void:
	var list: Array[Zombie] = []
	for z in g.zombies:
		if seen(z, g) and not z.bar_full and z.bar_row >= 0.0:
			list.append(z)
	busy = not list.is_empty()
	list.sort_custom(func(a: Zombie, b: Zombie) -> bool: return a.d < b.d)
	for z in list:
		var a := clampf(z.bar_t / FADE, 0.0, 1.0)
		var w := wide(z)
		var at := Vector2(z.bar_at.x - floorf(w / 2.0), z.bar_at.y - roundf(z.bar_row * STEP))
		var full := maxf(1.0, ceilf(w * z.hp / z.max_hp))
		var lost := ceilf(w * z.bar_lost / z.max_hp)
		draw_rect(Rect2(at - Vector2(1, 0), Vector2(w + 2, 2)), Color(0.05, 0.03, 0.05, a))
		draw_rect(Rect2(at - Vector2(0, 1), Vector2(w, 4)), Color(0.05, 0.03, 0.05, a))
		draw_rect(Rect2(at, Vector2(w, 2)), Color(0.2, 0.1, 0.12, a))
		if lost > full:
			draw_rect(Rect2(at + Vector2(full, 0), Vector2(lost - full, 2)), Color(0.86, 0.66, 0.5, a))
		draw_rect(Rect2(at, Vector2(full, 1)), Color(0.85, 0.26, 0.24, a))
		draw_rect(Rect2(at + Vector2(0, 1), Vector2(full, 1)), Color(0.55, 0.1, 0.13, a))
