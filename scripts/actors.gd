class_name Actors
extends Node2D
## 플레이어, 좀비, 장비를 도트 그림으로 그린다.

## 부서질 때 튀는 살과 옷 조각의 색
const SKIN := {"walker": Color("75896a"), "runner": Color("9c9478"), "bomber": Color("a06a50"),
	"spitter": Color("6d9488"), "armor": Color("7c8674"), "dog": Color("6a4a40"), "monkey": Color("8a5a50"), "brute": Color("8a8474"), "fused": Color("8a6460"), "bird": Color("4a4658"), "boss": Color("7c6c62"), "final": Color("84585c")}
const CLOTH := {"walker": Color("41465c"), "runner": Color("6e3a3a"), "bomber": Color("6a4a38"),
	"spitter": Color("3c3a4c"), "armor": Color("6d7686"), "dog": Color("5c2a2a"), "monkey": Color("5a4e40"), "brute": Color("5a5048"), "fused": Color("5c2a34"), "bird": Color("2c2936"), "boss": Color("403e4a"), "final": Color("a35227")}

var g: Game


func _process(_dt: float) -> void:
	queue_redraw()


func _box(x: float, y: float, w: float, h: float, c: Color) -> void:
	draw_rect(Rect2(x, y, w, h), c)


const MINE := preload("res://art/mine.png")  ## tools/gen_mine.py
const MINE_CELL := Vector2(32, 20)
const MINE_FOOT := Vector2(16, 13)


## 땅을 파고 묻은 뒤, 작은 불이 천천히 깜빡인다. 밟히면 판이 눌린다
func _mine(m: Dictionary) -> void:
	var t: float = m.get("t", 9.0)
	var n := int(t / Data.MINE_DIG * 6.0)
	if m.has("press"):
		n = 9
	elif t >= Data.MINE_DIG:
		var beat := fmod(t, 1.6)
		n = 8 if beat < 0.22 else 7 if beat < 0.4 or beat > 1.5 else 6
	draw_texture_rect_region(MINE, Rect2(Vector2(m.x, Data.GROUND + m.d).round() - MINE_FOOT, MINE_CELL), Rect2(Vector2(n * MINE_CELL.x, 0), MINE_CELL))


func _draw() -> void:
	for w in g.wires:
		Art.draw(self, "pieces", 0, 3 + _odd(w), Vector2(w.x, Data.GROUND + w.d))
	for m in g.mines:
		_mine(m)
	for c in g.pickups:
		var y: float = c.p.y + c.d
		var a := _cash_alpha(c)
		# 가라앉을 땐 바닥 아래로 내려간 만큼 잘라 그린다
		var sink := 0.0 if c.pull else roundf(7.0 * clampf((c.age - Data.CASH_LIFE) / Data.CASH_SINK, 0.0, 1.0))
		var tall := 9.0 - sink
		if tall > 0.0:
			draw_texture_rect_region(Fx.THINGS, Rect2(roundf(c.p.x) - 8.0, roundf(y) - 7.0 + sink, 16, tall), Rect2(160 + int(c.cash + int(c.get("look", 0))) % 3 * 16, 848, 16, tall), Color(1, 1, 1, a))
	if g.placing != "":
		_place_area()
	for c in g.decoys:
		_decoy(c)
	for s in g.sentries:
		_sentry(s)
	# 안쪽에 있는 것부터 그려야 앞뒤가 맞는다
	var order: Array = g.zombies + g.bars
	order.sort_custom(func(a, b): return a.d < b.d)
	var show_player := g.phase != "over"
	# 겨눈 범위에 든 적은 윤곽이 밝아진다
	var aimed: String = g.actives[g.aiming].id if g.aiming >= 0 and g.aiming < g.actives.size() else ""
	var spots: Array[Vector2] = []
	if aimed != "":
		spots = g.aim_spots(aimed)
	var show_pet := g.pet != null and show_player
	if show_pet and g.pet.state == "perch":  # 앉아 있는 부엉이는 싸움 뒤에 보인다
		_pet(g.pet)
		show_pet = false
	for z in order:
		if show_pet and not g.pet.flies() and g.pet.d < z.d:
			_pet(g.pet)
			show_pet = false
		if show_player and g.player.d < z.d:
			_draw_player()
			show_player = false
		if z is Dictionary:
			_barricade(z)
			continue
		_shadow(z.x, z.w * 1.3, z.y, z.d)
		rim = AimMark.tone(aimed) if aimed != "" and AimMark.covers(g, aimed, spots, z) else Color(0, 0, 0, 0)
		_zombie(z)
	if show_player:
		_draw_player()
	if show_pet:
		_pet(g.pet)
	if g.gear.has("turret") and g.phase != "over":
		_turret()
	if g.place_t > 0.0 and g.placing != "":
		_place_bar()
	if g.phase == "fight" or g.phase == "clear":
		if g.aiming >= 0:
			_aim_arc(g.actives[g.aiming].id)
		else:
			_pointer()
		_gather(g.player)
		_gauge(g.player)


## 고릴라가 길가의 차를 앞으로 끌어내 머리 위로 든다
func _car_in_hands(z: Zombie) -> void:
	var t := 1.0 - z.timer / z.state_len
	var pull := clampf(t / 0.3, 0.0, 1.0)
	var k := clampf((t - 0.3) / 0.42, 0.0, 1.0)
	k = k * k * (3.0 - 2.0 * k)
	var road := Vector2(z.x + z.face * lerpf(104.0, 58.0, pull * pull), lerpf(Data.GROUND - 12.0, z.y + z.d - 26.0, pull * pull))
	var at := road.lerp(Vector2(z.x, z.y + z.d - 172.0), k) - Vector2(0, sin(k * PI) * 10.0)
	if k >= 1.0:  # 무게에 눌려 휘청인다
		at += Vector2(sin(z.timer * 26.0) * 1.5, 2.0 + 2.0 * sin(z.timer * 13.0))
	draw_set_transform(at.round(), -z.face * (sin(k * PI) * 0.5 + 0.06 * sin(pull * 14.0) * (1.0 - pull)))
	draw_texture(Fx.CAR, Vector2(-67, -30), Color(1, 1, 1, clampf(t * 14.0, 0.0, 1.0)))
	draw_set_transform(Vector2.ZERO)


## 사라질 때가 가까운 달러는 깜빡인다. 처음엔 천천히, 나중엔 빠르게
func _cash_alpha(c: Dictionary) -> float:
	var t: float = c.age - Data.CASH_STILL
	if c.pull or t < 0.0 or c.age >= Data.CASH_LIFE:
		return 1.0
	var beat := 0.8 if t < Data.CASH_SLOW else 0.2
	return 0.2 if fmod(t, beat) < beat / 2.0 else 1.0


func _pet(p: Pet) -> void:
	var feet := Vector2(p.x, p.y + p.d)
	if p.id in ["crow", "owl"]:
		if p.state != "perch":
			var wide := 14.0 if p.state == "stand" else 9.0
			_box(p.x - wide / 2.0, Data.GROUND + (g.player.d if p.id == "owl" else p.d) - 1, wide, 2, Color(0, 0, 0, 0.3))
		Art.draw(self, p.id, 0, p.frame(), feet, p.face)
		return
	_shadow(p.x, 34 if p.id == "boar" else 20, p.y, p.d)
	var white := p.flash > 0.0
	var hand := p.id == "survivor" and p.up() and g.ally_melee != "" and (p.close or p.swing > 0.0 or p.strike_t > 0.0 or g.ally_gun == "")
	if hand:
		_ally_melee(p, feet, white)
	else:
		var empty: int = Hitbox.SETS.survivor.bare if p.up() and g.ally_gun == "" else 0  # 총이 없으면 두 팔까지 그려진 몸
		Art.draw(self, p.id, 0, p.frame() + empty, feet, p.face, 0.0, Color.WHITE, white)
	if p.id == "survivor" and not p.up():
		_dropped(g.ally_gun if g.ally_gun != "" else g.ally_melee, feet, p.face, p.down_t)
		return
	if p.id != "survivor":
		return
	if not hand and g.ally_gun != "":
		var ang := p.aim if absf(wrapf(p.aim - (0.0 if p.face > 0 else PI), -PI, PI)) < PI / 2.0 else (0.0 if p.face > 0 else PI)
		var q := 1.0 - fmod(p.reload_t, p.reload_len) / p.reload_len if p.reload_t > 0.0 else 0.0
		var left := int(p.reload_t / p.reload_len)  # 아직 넣을 탄
		var shells := int(Data.WEAPONS[g.ally_gun].mag) if Data.WEAPONS[g.ally_gun].has("shell") else 1
		Holds.draw(self, g.ally_gun, Holds.gun_pose(g.ally_gun, Holds.local(ang, p.face), p.tilt, q, 0.0, left == shells - 1, left == 0, p.recoil * Player.KICK), p.pivot(), p.face, white, 1)
	if p.hp < Data.ALLY_HP:
		_box(p.x - 13, feet.y - 78, 26, 4, Color("1b1a2b"))
		_box(p.x - 12, feet.y - 77, 24.0 * p.hp / Data.ALLY_HP, 2, Color("6fd08a"))


## 놓친 무기: 손에서 떨어져 한 번 튀고 옆에 눕는다
func _dropped(id: String, feet: Vector2, face: int, t: float) -> void:
	if id == "" or not Hitbox.ITEMS.has(id):
		return
	var k := clampf(t / 0.34, 0.0, 1.0)
	var hop := sin(clampf((t - 0.34) / 0.2, 0.0, 1.0) * PI) * 4.0
	var at := feet + Vector2(lerpf(8.0, 19.0, clampf(t / 0.54, 0.0, 1.0)) * face, lerpf(-34.0, 1.0, k * k) - hop)
	var turn := lerpf(-0.5, 0.06, k) + (0.12 * sin(clampf((t - 0.34) / 0.2, 0.0, 1.0) * PI))
	Art.draw(self, "items", 0, Hitbox.ITEMS.find(id), at, face, turn * face)


func _draw_player() -> void:
	_shadow(g.player.x, 20, g.player.y, g.player.d)
	g.fx.draw_mends(self, true)
	Fight.wash = wash()
	g.pact.back(self, g)
	_player(g.player)
	g.pact.front(self, g)
	Fight.wash = Color.WHITE
	g.fx.draw_mends(self, false)


## 빨간 레이저 포인터. 총알이 실제로 처음 닿을 곳에 점이 찍힌다
func _pointer() -> void:
	var p := g.player
	if p.melee_out or p.running or p.dash_t > 0.0:
		return
	if Data.WEAPONS[p.weapon].has("sink"):
		_arrow_line(p.muzzle())
		return
	# 쌍권총은 두 총구에서 한 줄씩 나간다
	for i in Hitbox.MUZZLES[p.weapon].size():
		_laser(p, p.muzzle_of(i), p.aim_of(i, g.input.aim), Hitbox.MUZZLES[p.weapon].size() > 1)


func _laser(p: Player, from: Vector2, angle: float, meet: bool) -> void:
	var to := g.ray_end(from, angle)
	var far := to
	for z in g.zombies:
		var hit := z.hit(from, to, 1.0)
		if not hit.is_empty():
			to = from.lerp(to, hit[0])
	var k := 0.35 if p.overheated and Data.WEAPONS[p.weapon].has("heat") else (1.0 - p.tilt) * (1.0 if p.drawn >= 1.0 else 0.0)  # 장전하느라 총을 세우면 꺼진다
	if k <= 0.0:
		return
	if meet and to == far:  # 두 줄은 조준점에서 만나고, 지나서는 흐려져 끝난다
		var mid := from + Vector2.from_angle(angle) * minf(from.distance_to(g.input.aim), from.distance_to(to))
		if from.distance_to(to) > from.distance_to(mid) + 1.0:
			to = mid
			for i in 5:
				var a := mid + Vector2.from_angle(angle) * i * 9.0
				draw_line(a, a + Vector2.from_angle(angle) * 9.0, Color(1.0, 0.14, 0.1, 0.5 * k * (1.0 - (i + 0.5) / 5.0)), 0.8, true)
	# 모니터 해상도로 부드럽게 그린다. 한 칸보다 가늘어서 계단이 안 보인다
	draw_line(from, to, Color(1.0, 0.1, 0.08, 0.16 * k), 2.4, true)
	draw_line(from, to, Color(1.0, 0.14, 0.1, 0.75 * k), 0.8, true)
	draw_circle(to, 3.2, Color(1.0, 0.1, 0.05, 0.3 * k), true, -1.0, true)
	draw_circle(to, 1.6, Color(1.0, 0.2, 0.14, k), true, -1.0, true)
	draw_circle(to, 0.7, Color(1.0, 0.85, 0.8, k), true, -1.0, true)


const AIM := Color("c8ecff")


## 화살이 떨어지며 날아갈 길
func _arrow_line(from: Vector2) -> void:
	var p := g.player
	var path := g.arrow_path(from, p.aim, Data.WEAPONS[p.weapon])
	if path.size() < 2:
		return
	var k := 0.35 if p.reload_t > 0.0 else 1.0
	draw_polyline(path, Color(1.0, 0.1, 0.08, 0.16 * k), 2.4, true)
	draw_polyline(path, Color(1.0, 0.14, 0.1, 0.75 * k), 0.8, true)
	var to := path[-1]
	draw_circle(to, 3.2, Color(1.0, 0.1, 0.05, 0.3 * k), true, -1.0, true)
	draw_circle(to, 1.6, Color(1.0, 0.2, 0.14, k), true, -1.0, true)


## 설치물이 놓일 자리. 못 놓는 자리는 빨갛다
func _place_area() -> void:
	var busy := g.place_t > 0.0
	var at := g.place_at if busy else g.place_spot()
	var ok := busy or g.can_place(g.placing, at)
	var c := AIM if ok else Color("ff5a48")
	var ghost := Color(c.lerp(Color.WHITE, 0.4), 0.6)
	var foot := Game.spot_rect(g.placing, at)
	foot.position.y += Data.GROUND
	if not busy:
		_grid(foot.get_center())
	draw_rect(foot, Color(c, 0.2))
	draw_rect(foot, Color(c, 0.9), false, 1.2)
	at.y += Data.GROUND
	match g.placing:
		"mine": draw_texture_rect_region(MINE, Rect2(at.round() - MINE_FOOT, MINE_CELL), Rect2(Vector2(6 * MINE_CELL.x, 0), MINE_CELL), ghost)
		"wire": Art.draw(self, "pieces", 0, 3, at, 1, 0.0, ghost)
		"barricade": Art.draw(self, "pieces", 0, 0, at, 1, 0.0, ghost)


## 설치가 얼마나 됐는지. 놓이는 것 바로 위에, 다른 것에 가리지 않게 맨 위에 그린다
func _place_bar() -> void:
	var wide := maxf(26.0, Game.spot_rect(g.placing, g.place_at).size.x)
	var top := Vector2(g.place_at.x - wide / 2.0, Data.GROUND + g.place_at.y - float({"mine": 14.0, "wire": 40.0, "barricade": 52.0}[g.placing])).round()
	var full := roundf((wide - 2.0) * (1.0 - g.place_t / Data.PLACE_TIME))
	_box(top.x, top.y, wide, 6, Color("14101c"))
	_box(top.x + 1, top.y + 1, wide - 2.0, 4, Color("2c3a4c"))
	_box(top.x + 1, top.y + 1, full, 4, AIM)
	_box(top.x + 1, top.y + 1, full, 1, AIM.lerp(Color.WHITE, 0.6))


## 놓을 자리 둘레에만 옅게 보이는 바닥 칸
func _grid(at: Vector2) -> void:
	var cell := Data.CELL
	var from := roundi((at.x - Data.WALL_X) / cell.x) - 4
	for i in 9:
		var x := Data.WALL_X + (from + i) * cell.x
		if x < Data.WALL_X:
			continue
		var fade := 1.0 - absf(x - at.x) / (cell.x * 5.0)
		draw_line(Vector2(x, Data.GROUND), Vector2(x, Data.GROUND + Data.DEPTH), Color(1, 1, 1, 0.16 * fade), 0.6)
		for r in Data.CELL_ROWS + 1 if i < 8 else 0:
			var y := Data.GROUND + r * cell.y
			draw_line(Vector2(x, y), Vector2(x + cell.x, y), Color(1, 1, 1, 0.16 * fade), 0.6)


## 손에서 떨어질 자리까지의 포물선. 공습과 포탑은 던지는 게 아니라서 없다
func _aim_arc(id: String) -> void:
	if id in ["strike", "sentry"]:
		return
	var spots := g.aim_spots(id)
	var path := g.throw_path((spots[0] + spots[-1]) / 2.0)
	var steps := 16
	var flow := fmod(g.time_played * 2.4, 1.0)
	var col := AimMark.tone(id)
	for i in steps:
		var k := (i + flow) / steps
		var t: float = path.t * k
		var at: Vector2 = path.p + path.v * t + Vector2(0, 0.5 * Game.SPIT_GRAVITY * t * t)
		at = (at + Vector2(0, path.d + path.vd * t)).round()
		var big := 4 if k < 0.34 else 3 if k < 0.68 else 2
		_box(at.x - big / 2 - 1, at.y - big / 2 - 1, big + 2, big + 2, Color(0.03, 0.03, 0.05, 0.75))
		_box(at.x - big / 2, at.y - big / 2, big, big, col)


const GAUGE := [[Color("70231f"), Color("a8402f")], [Color("8f5a1e"), Color("c98a3a")], [Color("44682f"), Color("84ac57")]]


## 꾹 누르기 게이지. 머리 바로 위의 작은 쇠틀에 빨강, 주황, 초록 세 칸이 찬다. 다 차면 세 칸이 모두 초록이다
func _gauge(p: Player) -> void:
	var k := g.ward_pool if p.melee_out and g.melee().has("burst") else p.charge  # 플라즈마 방패는 막아서 모은 피해를 보인다
	if k <= 0.0:
		return
	var at := Vector2(p.x - 12, p.y + p.d - 71).round()
	_box(at.x - 1, at.y - 2, 26, 7, Color("0b0b0e"))
	_box(at.x - 2, at.y - 1, 28, 5, Color("0b0b0e"))
	_box(at.x - 1, at.y - 1, 26, 5, Color("3c4148"))
	_box(at.x, at.y - 1, 24, 1, Color("5d646d"))
	_box(at.x, at.y, 24, 3, Color("15161a"))
	var x := at.x
	for i in 3:
		var wide: float = [9.0, 9.0, 4.0][i]
		var fill := clampf((k - i * 0.5) / 0.5, 0.0, 1.0) if i < 2 else float(k >= 1.0)
		var tone: Array = GAUGE[2 if k >= 1.0 else i]
		if fill > 0.0:
			var long := maxf(1.0, roundf(wide * fill))
			_box(x, at.y, long, 3, Color("f0e6cc") if p.lit > 0.0 else tone[0])
			_box(x, at.y, long, 1, Color("fffaf0") if p.lit > 0.0 else tone[1])
		x += wide + 1.0


## 모으는 동안 총구에 맺히는 전기공
func _gather(p: Player) -> void:
	if p.charge > 0.0 and not p.melee_out:
		Bolt.orb(self, p.muzzle() + Vector2.from_angle(p.aim) * (2.0 + 7.0 * p.charge), p.charge, g.time_played, p.charge >= 1.0 and p.lit > 0.0)


## 다 모은 근접 무기의 날 끝이 짧게 번쩍인다
func _glint(p: Player, tip: Vector2) -> void:
	if p.lit <= 0.0 or p.charge < 0.5:
		return
	var long := 5 if p.charge >= 1.0 else 3
	tip = tip.round()
	for i in range(-long, long + 1):
		var col := Color("fffdf4") if absi(i) < long - 1 else Color("c8d4dc")
		_box(tip.x + i, tip.y, 1, 1, col)
		_box(tip.x, tip.y + i, 1, 1, col)
	_box(tip.x - 1, tip.y - 1, 3, 3, Color("fffdf4"))


func _shadow(x: float, w: float, y: float, d: float) -> void:
	var s := w * clampf(1.0 - (Data.GROUND - y) / 130.0, 0.4, 1.0)
	_box(x - s / 2.0 - 3, Data.GROUND + d - 1, s + 6, 3, Color(0, 0, 0, 0.35))
	_box(x - s / 2.0, Data.GROUND + d - 2, s, 5, Color(0, 0, 0, 0.35))


func _player(p: Player) -> void:
	var feet := Vector2(p.x, p.y + p.d)
	if g.phase == "dying":
		var gone := Data.DYING - g.phase_t
		var s: Dictionary = Hitbox.SETS.hero
		_dropped(p.weapon if not p.melee_out else g.melee_id, feet, p.face, gone)
		_hero(s.kneel + clampi(int(gone * 21.0), 0, s.kneels - 1), feet, p.face)
		return
	if p.iframe > 0.0 and p.dash_t <= 0.0 and p.roll_safe <= 0.0 and fmod(p.iframe, 0.1) > 0.05:
		return
	var white := p.flash > 0.0
	if p.spin_t > 0.0:
		_spin(p, feet)
		return
	if p.weapon == "lmg2" and not p.melee_out and p.dash_t <= 0.0:
		_ammo_pack(p, feet)
	if p.weapon == "pistol2" and not p.melee_out and p.dash_t <= 0.0:
		_holster(p, feet, true)
	if Holds.base(p.weapon) == "bow" and not p.melee_out and p.dash_t <= 0.0:
		Holds.quiver(self, feet, Hitbox.SPINE[mini(p.frame(), Hitbox.SPINE.size() - 1)], p.face, p.weapon == "bow2")
	var way := p.roll_face if p.dash_t > 0.0 else p.face
	if p.roll_safe > 0.0:  # 구르기의 무적이 이어지는 동안만 몸에 하늘색 윤곽이 선다
		var glow := Color(40, 40, 40) if g.dodge_t > 0.0 else Color(5.0, 15.0, 24.0)
		for by: Vector2 in [Vector2.LEFT, Vector2.RIGHT, Vector2.UP, Vector2.DOWN]:
			Art.draw(self, "hero", 0, p.frame(), feet + by * (2.0 if g.dodge_t > 0.0 else 1.0), way, 0.0, glow)
	if not p.melee_out or p.dash_t > 0.0:
		_hero(p.frame(), feet, way, 0.0, white)
	if p.weapon == "lmg2" and not p.melee_out and p.dash_t <= 0.0:
		_pack_strap(p, feet)
	if p.dash_t > 0.0:
		return
	_guard(feet - Vector2(0, 31))
	if g.stance_t > 0.0:
		var c := Color("9fd8ff")
		Spray.stance(self, feet - Vector2(0, 31), p.face, Color(c, minf(1.0, g.stance_t * 3.0)), g.time_played)
	if p.melee_out:
		_hero_melee(p, feet, white)
		return
	var id := p.weapon
	if int(p.ammo[id]) <= 0 and Hitbox.ITEMS.has(id + "_empty"):
		id += "_empty"
	if p.reload_t > 0.0:
		id = Holds.shown(id, true, 1.0 - p.reload_t / p.reload_total)
	var at := gun_from(p)
	var pose := gun_now(p, id)
	if id == "lmg2":
		_belt(p, pose, at, feet)
		id = "lmg2_t%d" % int(p.turn * 4.0)
	if id == "pistol2":
		_holster(p, feet, false)
	if id == "pistol2" and p.reload_t > 0.0:
		Holds.draw_twin(self, Holds.local(p.aim, p.face), 1.0 - p.reload_t / p.reload_total, at, p.face, white)
	elif id == "pistol2":  # 방금 쏜 총만 튄다
		var push := p.recoil * Player.KICK
		Holds.draw_twin(self, pose[1], 1.0, at + Vector2((pose[0].x + push * cos(pose[1])) * p.face, pose[0].y + push * sin(pose[1])), p.face, white, 0, Vector2(push * 1.6, 0) if p.hand == 0 else Vector2(0, push * 1.6))
	else:
		Holds.draw(self, id, pose, at, p.face, white)
	g.fx.marks.tip = gun_tip(p, p.hand)
	if p.hot > 0.02:  # 오래 쏘면 총열이 달아오른다
		var tip := Vector2(57, 0)
		for i in 5:
			var a: Vector2 = pose[0] + Vector2(34 + i * 4.8, 0).rotated(pose[1])
			var b: Vector2 = pose[0] + tip.rotated(pose[1])
			draw_line(at + Vector2(a.x * p.face, a.y), at + Vector2(b.x * p.face, b.y), Color(0.7, 0.16, 0.06, 0.09 * p.hot), 6.0)


## 쌍권총을 쓰는 동안 허리에 찬 권총집. 칸마다의 골반 자리에 매달려 걸음을 따라 흔들린다.
## far: 몸 너머의 것(몸보다 먼저, 어둡게 그린다)
func _holster(p: Player, feet: Vector2, far: bool) -> void:
	var l: Array = Moves.LEGS.hero[p.frame()]
	var hip := Vector2(l[6], l[7])
	var sway := 0.0
	if not p.on_ground():
		sway = clampf(p.vy / 900.0, -0.35, 0.35)
	elif p.moving:
		sway = (0.26 if p.running else 0.16) * sin(p.anim * TAU / 8.0 + (PI if far else 0.0))
	var dim := 0.62 if far else 1.0
	draw_set_transform_matrix(Transform2D(Vector2(p.face, 0), Vector2(0, 1), feet) * Transform2D(sway + (0.3 if p.running else 0.0), hip + (Vector2(5.0, -0.5) if far else Vector2(-3.0, 0.0))))
	Spray.prop(self, "holster", Vector2(-4, -2), Color(dim, dim, dim))
	draw_set_transform(Vector2.ZERO)


## 총을 쥔 어깨
func gun_from(p: Player) -> Vector2:
	return p.pivot() + (Vector2(4.0 * p.face, 2.0 + 1.5 * sin(p.anim * 2.0)) if p.running else Vector2.ZERO)  # 총구를 내리고 뛴다


## 지금 화면에 그리는 총의 자세
func gun_now(p: Player, id: String) -> Array:
	var ang := p.aim
	if p.running:
		ang = 0.75 if p.face > 0 else PI - 0.75
	var q := clampf(1.0 - p.reload_t / p.reload_total, 0.0, 1.0) if p.reload_t > 0.0 else 0.0
	if p.drawn < 1.0:  # 바꿔 든 총이 아래에서 올라온다
		ang += (1.0 - Holds.ease_out(p.drawn)) * 1.1 * p.face
	var last: bool = not Data.WEAPONS[p.weapon].has("shell") or int(p.ammo[p.weapon]) + 1 >= g.mag_size(p.weapon)
	var a := Holds.local(ang, p.face)
	var pose := Holds.gun_pose(id, a, p.tilt, q, p.rack(), p.loads == 0, last, p.recoil * Player.KICK)
	if p.cut_t > 0.0 and q <= 0.0:
		pose[2] = (pose[2] as Vector2).lerp(Holds.gun_pose(id, a, 1.0, p.cut_q, 0.0, p.loads == 0, last)[2], smoothstep(0.0, 1.0, p.cut_t / Holds.CUT))
	return pose


## 그려진 총의 총구가 있는 자리
func gun_tip(p: Player, which: int) -> Vector2:
	var pose := gun_now(p, p.weapon)
	var v: Vector2 = pose[0] - Holds.hip(p.weapon, pose[1]) + Holds.muzzle(p.weapon, pose[1], which)
	return gun_from(p) + Vector2(v.x * p.face, v.y)


## 주인공의 몸. 방탄조끼를 샀으면 그 위에 덧그린다
## 구급상자를 쓴 직후 몸이 초록으로 물들었다가 천천히 돌아온다
func wash() -> Color:
	return Color.WHITE.lerp(Color(0.62, 1.55, 0.86), minf(1.0, g.fx.mend_t * 1.6)) if g.fx.mend_t > 0.0 else Color.WHITE


func _hero(cell: int, feet: Vector2, face: int, rot := 0.0, white := false) -> void:
	Art.draw(self, "hero", 0, cell, feet, face, rot, wash(), white)
	if g.gear.has("vest"):
		draw_set_transform(feet, rot, Vector2(face, 1))
		Marks.wear(self, "vest", cell, Vector2.ZERO, Color(Art.WHITE, Art.WHITE, Art.WHITE) if white else Color.WHITE)
		draw_set_transform(Vector2.ZERO)


## 근접 무기를 든 몸에 덧그릴 것: 방탄조끼와 날에 묻은 피
func _worn(white := false) -> Array:
	return ([["vest", Color.WHITE]] if g.gear.has("vest") else []) + g.fx.marks.smears(white)


## 미니건의 탄약통. 등에 메고 있어 몸보다 먼저 그린다
func _ammo_pack(p: Player, feet: Vector2) -> void:
	var at := _back(p, feet)
	draw_set_transform(at[0], at[1], Vector2(p.face, 1))
	draw_texture_rect_region(PACK, Rect2(-20, -12, 28, 34), Rect2(0, 0, 28, 34))
	draw_set_transform(Vector2.ZERO)


## 가슴을 두르는 멜빵은 몸 위에 그린다
func _pack_strap(p: Player, feet: Vector2) -> void:
	var at := _back(p, feet)
	draw_set_transform(at[0], at[1], Vector2(p.face, 1))
	draw_texture_rect_region(PACK, Rect2(-7, -6, 20, 26), Rect2(28, 0, 20, 26))
	draw_set_transform(Vector2.ZERO)


## 등에 멘 것이 닿는 자리와 기울기. 그 칸의 머리와 몸통을 따라간다
func _back(p: Player, feet: Vector2) -> Array:
	var s: Vector4 = Hitbox.SPINE[mini(p.frame(), Hitbox.SPINE.size() - 1)]
	var up := Vector2(s.x - s.z, s.y - s.w)
	var lean := atan2(up.x, -up.y)
	var at := Vector2(s.x, s.y) + Vector2(-4.6, 6.0).rotated(lean)
	return [feet + Vector2(at.x * p.face, at.y), lean * p.face]


## 탄약통에서 총으로 이어지는 탄띠. 쏘는 동안 총 쪽으로 빨려 들어간다
func _belt(p: Player, pose: Array, at: Vector2, feet: Vector2) -> void:
	var back := _back(p, feet)  # 통의 목에서 나온다
	var a: Vector2 = (back[0] as Vector2) - at
	a = Vector2(a.x * p.face, a.y) + Vector2(3.0, 14.0).rotated(float(back[1]) * p.face)
	var d: Vector2 = pose[0] + Vector2(11, 5).rotated(pose[1])
	var sag := 9.0 + sin(p.anim * 2.0) * (1.2 if p.moving else 0.0) - p.whirl * 2.0
	var b := a + Vector2(3, sag)
	var c := d + Vector2(-4, sag * 0.8)
	var n := 17
	var flow := fmod(g.time_played * 9.0, 1.0) * p.whirl
	for i in n:
		var t := (i + flow) / n
		var q := a.bezier_interpolate(b, c, d, t)
		var u := a.bezier_derivative(b, c, d, t).normalized()
		draw_set_transform(at + Vector2(q.x * p.face, q.y), atan2(u.y, u.x) * p.face, Vector2(p.face, 1))
		draw_texture_rect_region(PACK, Rect2(-2, -4, 4, 7), Rect2(48, 0, 4, 7))
	draw_set_transform(Vector2.ZERO)


const PACK := preload("res://art/pack.png")  ## tools/gen_pack.py
const SPIN := preload("res://art/spin.png")  ## tools/gen_spin.py


## 휠윈드: 24방향으로 그린 몸이 도끼에 끌려 돈다. 날의 궤적은 몸 너머와 몸 앞으로 나눠 그린다
func _spin(p: Player, feet: Vector2) -> void:
	var turn := p.spin_turn()
	var far := maxf(53.0, g.melee_reach(g.melee()) * 0.92)
	var mid := feet - Vector2(0, 31)
	var cell := posmod(roundi(turn / TAU * 24.0), 24)
	_sweep(mid, turn, far, p.spin_face, p.spin_speed(), true)
	draw_set_transform(feet, 0.0, Vector2(p.spin_face, 1))
	draw_texture_rect_region(SPIN, Rect2(-84, -86, 168, 104), Rect2(cell % 8 * 168, (cell / 8 + (3 if g.gear.has("vest") else 0)) * 104, 168, 104), Color(Art.WHITE, Art.WHITE, Art.WHITE) if p.flash > 0.0 else Color.WHITE)
	draw_set_transform(Vector2.ZERO)
	_sweep(mid, turn, far, p.spin_face, p.spin_speed(), false)


## 도끼날이 지나간 자리: 날에서 굵고 뒤로 갈수록 찢어지는 강철빛 자국. back: 몸 너머 쪽
func _sweep(mid: Vector2, turn: float, far: float, face: int, speed: float, back: bool) -> void:
	var outer := PackedVector2Array()
	var inner := PackedVector2Array()
	var hidden := []
	for i in 37:
		var q := i / 36.0
		var a := turn - 0.12 - 2.9 * speed * (1.0 - q)
		var way := Vector2(cos(a), sin(a) * 0.42)
		outer.append(way * (far - (1.0 - q) * 5.0))
		inner.append(way * (far - (1.0 - q) * 5.0 - 24.0 * (0.7 + 0.3 * speed) * pow(q, 0.8)))
		hidden.append((sin(a) < 0.0) != back)
	draw_set_transform(mid.round(), 0.0, Vector2(face, 1))
	Swath.draw(self, "spin%d" % int(back), int(turn * 14.0), outer, inner, hidden, SWEEP_FAR if back else SWEEP, 0.75, 1.0 - speed)
	draw_set_transform(Vector2.ZERO)


const TURN := preload("res://art/turn.png")  ## tools/gen_turn.py


const SWINGS := {"katana2_turn": [0.3, 0.6], "bat_turn": [0.31, 0.58], "bat2_turn": [0.31, 0.58], "bat2_launch": [0.29, 0.6]}  ## 자국이 남기 시작하는 때와 다 휘두른 때
static var _cells := {}


## 흑도 베기와 배트 타격: 온몸을 돌리는 그림. 무기가 지나간 자국은 몸 너머와 몸 앞으로 나눠 그린다. t: 동작의 때
func _turn(p: Player, move: String, feet: Vector2, t: float, a: float, white: bool) -> void:
	var set: Dictionary = Turns.SETS[move]
	var rows: int = Turns.AIMS.size() if SWINGS.has(move) else 1
	var row := 0
	var cell := 0
	for i in rows:
		if absf(deg_to_rad(Turns.AIMS[i]) - a) < absf(deg_to_rad(Turns.AIMS[row]) - a):
			row = i
	for i in set.at.size():
		if absf(set.at[i] - t) < absf(set.at[cell] - t):
			cell = i
	if not _cells.has(move):
		_cells[move] = Art.unpack(set.cells)
	var q: PackedInt32Array = _cells[move]
	var k: int = ((row + (rows if g.gear.has("vest") else 0)) * set.at.size() + cell) * 6
	var tall := Vector2(q[k + 2] + 2, q[k + 3] + 2)
	_wake(move, row, t, feet, p.face, true)
	draw_set_transform(feet.round(), 0.0, Vector2(p.face, 1))
	draw_texture_rect_region(TURN, Rect2(Vector2(q[k + 4] - 97, q[k + 5] - 101), tall), Rect2(Vector2(q[k] - 1, q[k + 1] - 1), tall), Color(Art.WHITE, Art.WHITE, Art.WHITE) if white else wash())
	draw_set_transform(Vector2.ZERO)
	_wake(move, row, t, feet, p.face, false)


func _wake(move: String, row: int, t: float, feet: Vector2, face: int, back: bool) -> void:
	if not SWINGS.has(move):
		return
	var first: float = SWINGS[move][0]
	var last: float = SWINGS[move][1]
	if t < first or t > last + 0.14:
		return
	var id := move.get_slice("_", 0)
	var set: Dictionary = Turns.SETS[move]
	var path: Array = set.paths[row]
	var look: Dictionary = Holds.TRAILS[id]
	var grow := clampf(g.melee_reach(g.melee()) / _base_reach(id), 1.0, 1.8)
	var gone := clampf((t - last + 0.05) / 0.17, 0.0, 1.0)
	var end := minf(t, last)
	var outer := PackedVector2Array()
	var inner := PackedVector2Array()
	var hidden := []
	for i in 41:
		var q := i / 40.0
		var k := clampf((maxf(first - 0.01, end - 0.16 * (1.0 - q)) - set.from) / (set.to - set.from), 0.0, 1.0) * 60.0
		var j := mini(59, int(k))
		var f := k - j
		j *= 5
		var hand := Vector2(path[j], path[j + 1]).lerp(Vector2(path[j + 5], path[j + 6]), f)
		var tip := Vector2(path[j + 2], path[j + 3]).lerp(Vector2(path[j + 7], path[j + 8]), f)
		var far := hand + (tip - hand) * grow + (tip - hand).normalized() * float(Holds.GAP[id])
		outer.append(far)
		inner.append(far.lerp(hand, float(look.w) * (1.0 if id == "katana2" else 1.5) * sin(minf(1.0, q * 1.12) * PI * 0.62)))
		hidden.append((int(path[j + 4]) == 1) != back)
	draw_set_transform(feet.round(), 0.0, Vector2(face, 1))
	Swath.draw(self, move + str(int(back)), int(t * 60.0) + row * 1000, outer, inner, hidden, look.c, look.a, gone)
	draw_set_transform(Vector2.ZERO)


const SWEEP := [Color("3c4454"), Color("74829a"), Color("bac6d6"), Color("ffffff")]
const SWEEP_FAR := [Color("2a303c"), Color("515b6c"), Color("828b98"), Color("b4b8be")]


## 근접 무기를 든 주인공. 서 있으면 다리까지 동작대로, 움직이면 걷는 다리에 윗몸을 얹는다
func _hero_melee(p: Player, feet: Vector2, white: bool) -> void:
	if p.charge >= 1.0:
		feet.x += sin(Time.get_ticks_msec() * 0.06)
	var s := p.stance(g)
	var a := Holds.local(p.stab(), p.face)
	if Turns.SETS.has(s[0]):
		_turn(p, s[0], feet, s[1], a, white)
		if p.charge > 0.0 and s[2] < 0:
			_glint(p, feet + Vector2(-24 * p.face, -58))
		return
	if Turns.SETS.has(s[0] + "_wait") and s[2] >= 0.0 and s[2] < 1.0 and p.slam == Vector2.ZERO and not p.moving and p.on_ground():
		_turn(p, s[0] + "_wait", feet, s[2], a, white)
		return
	var line := Fight.row("hero", s[0], a)
	var legs := p.frame() if p.slam == Vector2.ZERO and (p.moving or not p.on_ground()) else -1
	var cell := Fight.extra(s[0], s[2]) if s[2] >= 0 else Fight.frame(s[0], s[1])
	var m := g.melee()
	if p.swept and m.has("combo"):
		m = m.merged(m.combo, true)
	var shift := _melee_body("hero", s, line, cell, feet, p.face, legs, a, g.melee_reach(m), white)
	if p.charge > 0.0 and s[2] < 0:
		var tip: Vector2 = Fight.path("hero", s[0], line, s[1], Fight.turns("hero", s[0], line, cell, a)[1])[1]
		_glint(p, feet + (tip + shift) * Vector2(p.face, 1))
	if g.melee_id == "shield2" and p.warding(g):
		var hold := Fight.path("hero", "shield2", line, s[1], Fight.turns("hero", s[0], line, cell, a)[1])
		var w := ((hold[1] as Vector2) - (hold[0] as Vector2)).angle()
		Holds.plasma(self, [hold[0] + shift - Vector2.from_angle(w) * 17.4 * Holds.fit("shield2", Vector2.ONE).x, w], feet, p.face, g.ward_t / 0.3, g.time_played, g.ward_y)


func _ally_melee(p: Pet, feet: Vector2, white: bool) -> void:
	var id: String = g.ally_melee
	var a := Holds.local(p.stab(), p.face)
	var saw := id.begins_with("saw")
	var move := id + "_cut" if saw and p.swung < 0.2 else id
	var t := fmod(g.time_played * (18.0 if move != id else 5.0), 1.0 if move != id else 0.5) if saw else Fight.at(id, p.swung, 1.0)
	var line := Fight.row("cop", move, a)
	var shift := _melee_body("cop", [move, t, -1], line, Fight.frame(move, t), feet, p.face, p.frame() if p.moving else -1, a, float(Data.MELEE[id].reach), white)
	if id == "shield2":
		var hold := Fight.path("cop", id, line, 0.0)
		Holds.plasma(self, [hold[0] + shift - Holds.fit("shield2", Vector2(17.4, 0)), 0.0], feet, p.face, 0.0, g.time_played)


func _melee_body(who: String, s: Array, line: int, cell: int, feet: Vector2, face: int, legs: int, a: float, reach: float, white: bool) -> Vector2:
	var move: String = s[0]
	var id := move.get_slice("_", 0)
	var shift := Fight.draw(self, who, move, line, cell, feet, face, legs, white, _worn(white) if who == "hero" else [], a)
	var turn: Transform2D = Fight.turns(who, move, line, cell, a)[1]
	var t: float = s[1]
	var hit: float = Moves.LIST[move].hit
	if id.begins_with("saw"):  # 자를 때는 빠르게, 들고만 있을 때는 천천히 도는 톱날
		var bar := Fight.path(who, move, line, t if s[2] < 0 else 0.0, turn)
		var cut := move.ends_with("_cut")
		Holds.chain(self, id, bar[0] + shift, bar[1] + shift, feet, face, g.time_played, cut, maxf(0.0, reach - _base_reach(id)))
		return shift
	if s[2] >= 0 or id == "shield2" or move.ends_with("_throw"):
		return shift
	if id in ["knife", "spear", "shield"] or move == "spear2":
		if t > 0.0 and t < 1.0:
			Fight.stab(self, who, move, line, cell, feet, face, maxf(0.0, reach - _base_reach(id)), shift, turn)
	elif hit > 0.0 and t > 0.0 and t < 1.0:
		Fight.trail(self, who, move, line, t, feet, face, reach, shift, turn)
	return shift


## 강화하지 않았을 때의 공격 범위
static func _base_reach(id: String) -> float:
	return float(Data.MELEE[id].reach)


var rim := Color(0, 0, 0, 0)  ## 지금 그리는 좀비의 윤곽을 밝히는 색


## 좀비의 몸. 겨눈 범위에 들었으면 밝은 윤곽을 먼저 깐다
func _body(id: String, row: int, frame: int, at: Vector2, face: int, tint: Color, white: bool, size := 1.0) -> void:
	if rim.a > 0.0:
		for by: Vector2 in [Vector2.LEFT, Vector2.RIGHT, Vector2.UP, Vector2.DOWN]:
			Art.draw(self, id, row, frame, at + by, face, 0.0, Color(rim.r * 40.0, rim.g * 40.0, rim.b * 40.0, 0.6), false, size)
	Art.draw(self, id, row, frame, at, face, 0.0, tint, white, size)


func _zombie(z: Zombie) -> void:
	_zombie_body(z)
	if z.state != "hurled" and not z.under():
		Status.draw(self, z, g)
	for n: Array in z.nails:  # 몸에 박힌 못
		var low: float = 0.3 if z.down > 0.0 or z.crawl else 1.0
		Fx.nail(self, Vector2(z.x, z.y + z.d) + (n[0] as Vector2) * Vector2(1.0, low), n[1], n[2])


func _zombie_body(z: Zombie) -> void:
	if z.under():
		return
	var id := z.sheet()
	var skin := z.skin()
	var row := z.row()
	var white := z.flash > 0.0
	var tint := Color.WHITE
	if z.ice_t > 0.0:
		tint = Color(0.75, 1.25, 1.75)
	elif z.burn > 0.0:
		tint = Color(1.28, 0.9, 0.68)
	elif z.chill_t > 0.0:
		tint = Color(0.8, 1.0, 1.4)
	elif z.poison_t > 0.0:
		tint = Color(0.84, 1.16, 0.6)
	var windup := z.state in ["windup", "crouch"] or z.fuse > 0.0 or z.state.begins_with("pre_") or z.state == "aim"
	if z.fuse > 0.0:  # 깜빡임이 점점 빨라진다
		var k := 1.0 - z.fuse / Data.FUSE
		if sin(k * k * 46.0) > 0.0:
			tint = Color(2.1, 0.75, 0.7).lerp(Color(2.6, 1.7, 1.6), k)
	elif windup and fmod(z.timer, 0.16) > 0.08:
		tint = Color(1.35, 0.8, 0.76) if z.big() or z.is_boss() else Color(1.7, 0.65, 0.6)
	var feet := Vector2(z.x + (roundf(sin((z.zap_t + z.jolt_t) * 95.0) * 1.4) if z.zap_t + z.jolt_t > 0.0 else 0.0), z.y + z.d)
	if z.down > 0.0 and not z.crawl and not z.shy():
		# 넘어지는 쪽에 맞춰 쓰러졌다가, 손을 짚고 일어선다
		var hop := maxf(0.0, sin((z.fall_t - 0.45) / 0.16 * PI)) * 3.0 if z.fall_dir != z.face and z.fall_t > 0.45 and z.fall_t < 0.61 else 0.0
		var low := z.type + "_low"
		var s: Dictionary = Hitbox.SETS[low]
		var front := z.fall_dir == z.face
		var cell: int = s.fall + z.along(s.falls, z.fall_t / Data.FALL_TIME) if front else s.back + z.along(s.backs, z.fall_t / Data.BACK_TIME)
		if z.down < Data.RISE_TIME:
			cell = (s.rise if front else s.wake) + z.along(s.rises, 1.0 - z.down / Data.RISE_TIME)
		_body(low + ("_a%d" % z.arms if z.arms < 2 else ""), row, cell, feet - Vector2(0, hop), z.face, tint, white)
		return
	if z.state == "hurled":  # 몸 한가운데를 축으로 돈다
		var turn := z.whirl()
		var mid := feet - Vector2(0, 26.0)
		Art.draw(self, skin, row, z.frame(), mid + Vector2(0, 26.0).rotated(turn), z.face, turn, tint, white)
		return
	var size := 1.0
	if id == "boss10" and z.state == "pre_stomp":  # 버티는 동안 떨고, 뛰어올라 찍는다
		var k := 1.0 - z.timer / z.state_len
		if k > 0.5 and k < 0.84:
			feet.x += sin(z.timer * 90.0)
		feet.y -= 16.0 * sin(clampf((k - 0.62) / 0.38, 0.0, 1.0) * PI)
	if z.fuse > 0.0:
		var k := 1.0 - z.fuse / Data.FUSE
		feet.x += sin(z.fuse * 70.0) * (0.4 + 1.6 * k)
		if z.crawl:
			size = 1.0 + 0.35 * k
	if z.arm != "" and not z.guarding():
		var hand := z.hand()
		Art.draw_held(self, z.arm, Vector2(hand.x, hand.y), hand.z, z.face, tint, white)
	var car := id == "boss10" and z.state == "pre_throw"
	if car and z.timer > z.state_len * 0.7:
		_car_in_hands(z)  # 아직 뒤쪽 길가에 있다
		car = false
	_body(skin, row, z.frame(), feet, z.face, tint, white, size)
	if id == "final2":
		_rake(z, feet)
	if car:
		_car_in_hands(z)
	if z.loot > 0:  # 훔친 돈다발을 꼭 쥐고 뛴다
		var hand := z.hand()
		Spray.prop(self, "cash", Vector2(hand.x - 5.0, hand.y - 3.0).round())
	if id == "final1" and z.state != "roll" and z.state != "morph":
		if z.state == "aim":  # 곧 쏠 줄. 내 빨간 점과 헷갈리지 않게 주황색이다
			draw_line(z.gun_at(), z.gun_at() + Vector2.from_angle(z.aim) * 460.0, Color(1.0, 0.65, 0.15, 0.6), 1.0, true)
		Holds.draw(self, Zombie.RIFLE, z.rifle_pose(), z.gun_at(), z.face, white, 2)
	if windup and z.state != "pre_leap":
		Ui.outlined(self, Vector2(z.x, z.y + z.d - z.h - 8), "!", Color("ff5040"), Ui.FONT, Ui.SIZE)


const SAWED := [Color("4a1018"), Color("8c8f98"), Color("c4ccd4"), Color("ffffff")]
const RAKED := [Color("3a0c14"), Color("7e1c26"), Color("c08870"), Color("f8ecd0")]


## 반반 좀비의 톱날과 손톱이 지나간 자국. 길은 tools/half.py 가 자세에서 그대로 잰 것이다
func _rake(z: Zombie, feet: Vector2) -> void:
	var now := z.half_beat()
	if not HalfTrail.PATHS.has(now[0]):
		return
	var way: Dictionary = HalfTrail.PATHS[now[0]]
	var at: float = now[1]
	var rate: float = now[2]  # 1초에 지나는 칸 수
	var last: float = way.to
	if at < way.from or at > last + 0.13 * rate:
		return
	var gone := clampf((at - last) / (0.13 * rate), 0.0, 1.0)
	var end := minf(floorf(at) + 0.2, last)  # 몸 그림은 칸마다 끊어 움직이므로 자국도 손보다 앞서지 않는다
	draw_set_transform(feet.round(), 0.0, Vector2(z.face, 1))
	for n in way.paths.size():
		var path: Array = way.paths[n]
		var outer := PackedVector2Array()
		var inner := PackedVector2Array()
		var hidden := []
		for i in 41:
			var q := i / 40.0
			var k := clampf((maxf(way.from, end - (0.1 if now[0] == "whip" else 0.085) * rate * (1.0 - q)) - way.from) / (last - way.from), 0.0, 1.0) * 48.0
			var j := mini(47, int(k))
			var a := Vector2(path[j * 4], path[j * 4 + 1]).lerp(Vector2(path[j * 4 + 4], path[j * 4 + 5]), k - j)
			var b := Vector2(path[j * 4 + 2], path[j * 4 + 3]).lerp(Vector2(path[j * 4 + 6], path[j * 4 + 7]), k - j)
			outer.append(Vector2(b.x, minf(b.y, 3.0)))
			inner.append(b.lerp(a, (1.0 if way.paths.size() == 1 else 0.8) * sin(minf(1.0, q * 1.12) * PI * 0.62)))
			inner[-1].y = minf(inner[-1].y, 3.0)
			hidden.append(b.y > 1.0 and a.y > -8.0)  # 바닥에 눌린 토막은 긁힌 자국이 대신한다
		Swath.draw(self, "half%d" % n, int(at * 8.0) + n * 997, outer, inner, hidden, SAWED if way.paths.size() == 1 else RAKED, 0.7, gone)
	draw_set_transform(Vector2.ZERO)


## 보호막: 몸을 감싸는 얇은 막. 두 번 남으면 노랑, 한 번 남으면 파랑
func _guard(mid: Vector2) -> void:
	if g.guard_hit > 0.0:  # 막 깨진 겹이 조각나 흩어진다
		Spray.shatter(self, mid, Data.GUARD_COLORS[mini(g.guard, 3)], 1.0 - g.guard_hit)
	if g.guard > 0:
		Spray.dome(self, mid, Data.GUARD_COLORS[mini(g.guard, 4) - 1], g.time_played)


## 바리케이드 한 조각. 다친 뒤에만 남은 체력을 보인다
func _barricade(b: Dictionary) -> void:
	var k: float = b.hp / g.bar_max
	var at := Vector2(b.x, Data.GROUND + b.d)
	Art.draw(self, "pieces", 0, 0 if k > 0.66 else 1 if k > 0.33 else 2, at, 1, 0.0, Color.WHITE, b.flash > 0.0)
	if k < 1.0:
		_box(at.x - 11, at.y - 50, 22, 3, Color("1b1a2b"))
		_box(at.x - 10.5, at.y - 49.5, 21.0 * k, 2, Color("e0a050"))


## 이웃한 조각끼리 다른 그림이 되게 한다
func _odd(o: Dictionary) -> int:
	return posmod(roundi(o.x / Data.CELL.x / 2.0) + roundi(o.d / Data.CELL.y / 2.0), 2)


## 빨간 불이 깜빡이며 소리를 내는 장치. 퍼지는 원이 끌어당기는 거리다
func _decoy(c: Dictionary) -> void:
	var at := Vector2(c.x, Data.GROUND + c.d)
	var beat := fmod(c.t, 0.8) / 0.8
	Spray.ring(self, at, maxf(3.0, c.r * (1.0 - beat)), 0.35, 0.3 + 0.5 * (1.0 - beat), Color(1.0, 0.45, 0.3), 7)  # 끌어당기는 만큼 안으로 모여든다
	_box(at.x - 6, at.y - 1, 14, 2, Color(0, 0, 0, 0.4))
	g.fx.thing(2, at - Vector2(0, 6), 0.0, self)
	if beat < 0.5:  # 꺼진 등
		_box(at.x - 4, at.y - 11, 2, 2, Color("5a1c1c"))


## 바닥에 세운 포탑: 모래주머니를 두른 삼각대 위에서 낡은 기관총이 적을 따라 돈다 (tools/gen_sentry.py)
const SENTRY := preload("res://art/sentry.png")
const SENTRY_CELL := 64.0
const SENTRY_FOOT := Vector2(32, 57)
const SENTRY_STEP := 7.5  ## 총 그림 사이의 각도. -90도부터


## 총의 각도를 [그림 칸, 보는 쪽]으로 바꾼다
static func sentry_look(aim: float) -> Array:
	var side := 1 if absf(wrapf(aim, -PI, PI)) <= PI / 2.0 else -1
	var turn := rad_to_deg(wrapf(aim if side > 0 else PI - aim, -PI, PI))
	return [2 + clampi(roundi((turn + 90.0) / SENTRY_STEP), 0, 24), side]


func _sentry(s: Dictionary) -> void:
	var at := Vector2(s.x, Data.GROUND + s.d).round()
	if s.t < 1.5 and fmod(s.t, 0.2) < 0.08:
		return  # 곧 꺼진다
	_box(at.x - 28, at.y - 1, 57, 3, Color(0, 0, 0, 0.4))
	var spot := Rect2(at - SENTRY_FOOT, Vector2(SENTRY_CELL, SENTRY_CELL))
	draw_texture_rect_region(SENTRY, spot, Rect2(0, 0, SENTRY_CELL, SENTRY_CELL))
	var look := sentry_look(s.aim)
	var way := Vector2.from_angle(s.aim)
	var hit: bool = s.flash > 0.0
	var pivot := (at - Vector2(0, 25) - (way * 3.0 if hit else Vector2.ZERO)).round()  # 쏠 때마다 뒤로 밀린다
	draw_set_transform(pivot, 0.0, Vector2(look[1], 1))
	draw_texture_rect_region(SENTRY, Rect2(-32, -32, SENTRY_CELL, SENTRY_CELL), Rect2(look[0] * SENTRY_CELL, 0, SENTRY_CELL, SENTRY_CELL))
	draw_set_transform(Vector2.ZERO)
	if hit:
		var tip := (pivot + way * 32.0).round()
		_box(tip.x - 4, tip.y - 1, 9, 3, Color("ff9a30"))
		_box(tip.x - 1, tip.y - 4, 3, 9, Color("ff9a30"))
		_box(tip.x - 2, tip.y - 2, 5, 5, Color("ffe08a"))
		_box(tip.x - 1, tip.y - 1, 3, 3, Color("fffbe8"))
	draw_texture_rect_region(SENTRY, spot, Rect2(SENTRY_CELL, 0, SENTRY_CELL, SENTRY_CELL))


const DRONE := preload("res://art/drone.png")  ## tools/gen_drone.py
var drone_at := Vector2.ZERO
var drone_lean := 0.0
var drone_face := 1


## 머리 위를 따라다니는 전투 드론. 움직이는 쪽으로 기울고, 총은 겨눈 쪽으로 돌며 쏠 때 밀린다
func _turret() -> void:
	var now := g.time_played
	var p := (g.turret + Vector2(0, sin(now * 4.0) * 2.0)).round()
	drone_lean = lerpf(drone_lean, clampf((g.turret.x - drone_at.x) * 0.09, -0.3, 0.3), 0.15)
	drone_at = g.turret
	var a := g.turret_aim
	if absf(cos(a)) > 0.12:
		drone_face = 1 if cos(a) > 0.0 else -1
	var kick := roundf(5.0 * clampf(g.turret_flash / 0.09, 0.0, 1.0))
	draw_set_transform(p, drone_lean, Vector2(drone_face, 1))
	for side: int in [-1, 1]:
		draw_texture_rect_region(DRONE, Rect2(side * 16 - 13, -11, 26, 6), Rect2(80 + posmod(int(now * 34.0) + side, 4) * 26, 0, 26, 6))
	draw_texture_rect_region(DRONE, Rect2(-24, -18, 48, 36), Rect2(0, 0, 48, 36))
	draw_set_transform(p + Vector2(0, 11).rotated(drone_lean), a, Vector2(1, drone_face))
	draw_texture_rect_region(DRONE, Rect2(9 - kick, -4, 22, 6), Rect2(48, 16, 22, 6))
	draw_texture_rect_region(DRONE, Rect2(-9 - kick * 0.3, -6, 24, 15), Rect2(48, 0, 24, 15))
	draw_set_transform(Vector2.ZERO)
