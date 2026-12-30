class_name FloorWarn
extends Node2D
## 곧 맞을 바닥과 얼어붙은 바닥. 시체와 좀비보다 아래에 납작하게 깔리고, 바닥 밖으로는 안 올라간다

enum {ACID, BLOOD, HIT, OURS, ICE, PATH, CRACK}

var g: Game
var busy := false


func _init(game: Game) -> void:
	g = game
	material = ShaderMaterial.new()
	material.shader = preload("res://scripts/floor_warn.gdshader")


func _process(_dt: float) -> void:
	var some := not list().is_empty()
	if some or busy:
		queue_redraw()
	busy = some


## 지금 깔릴 것들 [무늬, 바닥 자리(x, 깊이), 반지름, 차오른 정도 0~1]. 반지름은 실제로 맞는 거리와 같다
func list() -> Array:
	var out := []
	for p in g.pools:
		if p.has("ice"):
			out.append([ICE, p.at, p.r, clampf(p.t * 2.0, 0.0, 1.0)])
	for c in g.fx.cracks:
		out.append([CRACK, c.at, 58.0, clampf((Fx.CRACK_TIME - c.t) / 1.2, 0.0, 1.0)])
	for a in g.acids:
		out.append([ACID, a.to, Data.ACID_RADIUS, a.t / Data.ACID_TIME])
	for z in g.zombies:
		if z.fuse > 0.0:
			out.append([BLOOD, Vector2(z.x, z.d), Data.BURST_RADIUS, 1.0 - z.fuse / Data.FUSE])
		if z.sheet() == "boss10" and z.state in ["pre_charge", "charge"]:  # 돌진이 지나갈 길
			var p := z.charge_path()
			out.append([PATH, Vector2(p[0], p[2]), p[1] - p[0], 1.0 - z.timer / z.state_len if z.state == "pre_charge" else 1.0, p[3], z.face])
		if z.sheet() == "boss20":
			if z.state == "pounce" or z.state == "dive":  # 머리 위에서 떨어질 자리
				out.append([HIT, z.slam_at, Data.DIVE_RADIUS, 1.0 if z.state == "dive" else 1.0 - z.timer / z.state_len])
			elif z.state == "mark":
				out.append([HIT, z.slam_at, Data.DIVE_RADIUS, 1.0 - z.timer / Data.DIG_WAIT])
			elif z.state in ["pre_charge", "charge"]:
				var p := z.charge_path()
				out.append([PATH, Vector2(p[0], p[2]), p[1] - p[0], 1.0 - z.timer / z.state_len if z.state == "pre_charge" else 1.0, p[3], z.face])
		if z.sheet() == "final2":
			if z.state == "air":
				out.append([HIT, z.leap_to, Zombie.LEAP_HIT, 1.0 - z.timer / z.state_len])
			elif z.state == "whip" and z.timer > z.state_len * 0.32:
				out.append([PATH, Vector2(z.x if z.face > 0 else z.x - Data.WHIP_REACH, z.d), Data.WHIP_REACH, clampf((1.0 - z.timer / z.state_len) / 0.53, 0.0, 1.0), Data.WHIP_LANE, z.face])
		if z.state == "slam":
			out.append([HIT, z.slam_at, Data.SLAM_RADIUS, 1.0 - z.timer / Data.SLAM_WAIT])
		elif z.state == "hurled":
			out.append([HIT, z.slam_at, Data.HURL_RADIUS, 1.0 - z.timer / Data.HURL_TIME])
	for n in g.nades:
		if n.has("foe") and n.foe > 0.0:
			out.append([HIT, n.to, Data.BIRD_BLAST, 1.0 - n.t / Data.BIRD_FALL])
	for v in g.vials:
		out.append([HIT, v.to, Data.MIST_R, v.t])
	for c in g.cars:
		out.append([HIT, c.to, Data.CAR_BLAST, c.t])
	for b in g.bombs:
		if b.t < Data.BOMB_WAIT:
			out.append([OURS, b.to, 40.0, 1.0 - b.t / Data.BOMB_WAIT])
	# 폭발하는 총으로 바닥을 겨누면 터질 넓이가 보인다
	var p := g.player
	var w: Dictionary = Data.WEAPONS[p.weapon]
	if g.phase in ["fight", "clear"] and w.base == "rpg" and not p.melee_out and not p.running and g.aiming < 0 and g.placing == "" and g.hover == null and g.input.aim.y > Data.GROUND:
		out.append([OURS, Vector2(g.input.aim.x, g.input.aim.y - Data.GROUND), w.blast, 0.0])
	return out


func _draw() -> void:
	for w in list():
		var at := Vector2(w[1].x, Data.GROUND + w[1].y).floor()
		var r: float = w[2]
		if w[0] == PATH:
			var a := Vector2(at.x, maxf(at.y - w[4], Data.GROUND))
			var b := Vector2(at.x + r, minf(at.y + w[4], Data.GROUND + Data.DEPTH + 14.0))
			var box := PackedVector2Array([a, Vector2(b.x, a.y), b, Vector2(a.x, b.y)])
			var q := PackedVector2Array()
			for v in box:  # 가로는 달려 나가는 쪽이 앞이 되게 잰다
				q.append(Vector2(v.x - a.x if w[5] > 0 else b.x - v.x, v.y - a.y))
			var tone := Color(r / 512.0, w[3], w[0] / 8.0, (b.y - a.y) / 128.0)
			draw_polygon(box, PackedColorArray([tone, tone, tone, tone]), q)
			continue
		var up := maxf(-ceilf(r / 1.5) - 2.0, Data.GROUND - at.y)
		var down := minf(ceilf(r / 1.5) + 2.0, Data.GROUND + Data.DEPTH + 14.0 - at.y)
		if down <= up:
			continue
		var uv := PackedVector2Array([Vector2(-r - 2, up), Vector2(r + 2, up), Vector2(r + 2, down), Vector2(-r - 2, down)])
		var pts := PackedVector2Array()
		for q in uv:
			pts.append(at + q)
		# 색 칸에 반지름, 차오른 정도, 무늬를 실어 보낸다
		var c := Color(r / 256.0, clampf(w[3], 0.0, 1.0), w[0] / 8.0, 1.0)
		draw_polygon(pts, PackedColorArray([c, c, c, c]), uv)
