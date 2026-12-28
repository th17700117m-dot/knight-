class_name Actors
extends Node2D
## 플레이어, 좀비, 장비를 네모로 그린다. 나중에 도트 그림으로 바꿀 자리.

const SKIN := {"walker": Color("75896a"), "runner": Color("9c9478"), "bomber": Color("a06a50"),
	"spitter": Color("6d9488"), "armor": Color("7c8674"), "dog": Color("7a6a5c"), "bird": Color("8a8494"), "boss": Color("7d6a80"), "final": Color("a8a0a8")}
const CLOTH := {"walker": Color("41465c"), "runner": Color("6e3a3a"), "bomber": Color("6a4a38"),
	"spitter": Color("51436e"), "armor": Color("4b5160"), "dog": Color("5c3a34"), "bird": Color("625c70"), "boss": Color("382e40"), "final": Color("1c1822")}
const GUN := Color("3a3d4c")
const GUN_HI := Color("6d7288")

var g: Game


func _process(_dt: float) -> void:
	queue_redraw()


func _box(x: float, y: float, w: float, h: float, c: Color) -> void:
	draw_rect(Rect2(roundf(x), roundf(y), roundf(w), roundf(h)), c)


func _draw() -> void:
	if Save.aim_line and g.phase == "fight":
		_aim_line()
	if g.gear.has("wire"):
		_wire()
	if g.gear.has("turret"):
		_turret()
	for c in g.pickups:
		var y: float = c.p.y + c.d
		_box(c.p.x - 4, y - 3, 8, 5, Color("2f7d46"))
		_box(c.p.x - 3, y - 2, 6, 3, Color("7fdc8c"))
	# 안쪽에 있는 것부터 그려야 앞뒤가 맞는다
	var order := g.zombies.duplicate()
	order.sort_custom(func(a, b): return a.d < b.d)
	var show_player := g.phase != "dying" and g.phase != "over"
	for z: Zombie in order:
		if show_player and g.player.d < z.d:
			_draw_player()
			show_player = false
		_shadow(z.x, z.w, z.y, z.d)
		_zombie(z)
	if show_player:
		_draw_player()


func _draw_player() -> void:
	for z in g.zombies:
		if z.state == "air":  # 덮칠 자리
			_box(z.leap_to.x - 28, Data.GROUND + z.leap_to.y - 8, 56, 16, Color(1.0, 0.2, 0.15, 0.25))
	_shadow(g.player.x, 12, g.player.y, g.player.d)
	_player(g.player)


## 총알이 날아갈 길. 처음 맞을 좀비에서 끊긴다
func _aim_line() -> void:
	var p := g.player
	if p.melee_out or p.running:
		return
	var from := p.muzzle()
	var to := from + Vector2.from_angle(p.aim) * 420.0
	var k := 1.0
	for z in g.zombies:
		var hit := Game.segment_hit(from, to, z.rect().grow(1.5))
		if hit >= 0.0:
			k = minf(k, hit)
	draw_line(from, from.lerp(to, k), Color(0.75, 0.75, 0.8, 0.22 if p.reload_t <= 0.0 else 0.08), 1.0)


func _shadow(x: float, w: float, y: float, d: float) -> void:
	var s := w * clampf(1.0 - (Data.GROUND - y) / 90.0, 0.4, 1.0)
	_box(x - s / 2.0 - 2, Data.GROUND + d - 1, s + 4, 3, Color(0, 0, 0, 0.4))


func _legs(x: float, y: float, anim: float, length: float, thick: float, c: Color, air: bool) -> void:
	for i in 2:
		var ph := anim + i * PI
		var off := sin(ph) * length * 0.45
		var lift := maxf(0.0, cos(ph)) * 2.0
		if air:
			off = 3.0 if i == 0 else -3.0
			lift = 2.0
		_box(x + off - thick / 2.0, y - length - 1, thick, length + 1 - lift, c if i == 0 else c.darkened(0.25))


func _player(p: Player) -> void:
	if p.iframe > 0.0 and p.dash_t <= 0.0 and fmod(p.iframe, 0.1) > 0.05:
		return
	var white := p.flash > 0.0
	var coat := Color.WHITE if white else Color("4a6478")
	var skin := Color.WHITE if white else Color("f0c090")
	var x := roundf(p.x)
	var bob := absf(sin(p.anim)) if p.on_ground() else 0.0
	var feet := roundf(p.y + p.d)
	var y := feet - roundf(bob)
	_legs(x, feet, p.anim, 8, 4, Color.WHITE if white else Color("2c3350"), not p.on_ground())
	_box(x - 5, y - 19, 10, 11, coat)
	_box(x - 5, y - 11, 10, 2, coat.darkened(0.4))
	_box(x - 5 if p.face > 0 else x + 3, y - 18, 2, 7, coat.darkened(0.3))
	_box(x - 4, y - 27, 9, 8, skin)
	_box(x - 5, y - 28, 10, 3, Color.WHITE if white else Color("7e2f2a"))
	_box(x + 2 if p.face > 0 else x - 7, y - 26, 5, 1, Color("7e2f2a"))
	_box(x + (2 if p.face > 0 else -3), y - 24, 2, 2, Color("20202c"))
	if p.swing > 0.0 or p.melee_out:
		_melee(p, Vector2(x, y - 15))
	else:
		_gun(p, Vector2(x, y - 15), skin)


func _melee(p: Player, at: Vector2) -> void:
	var k := 1.0 - p.swing / 0.16 if p.swing > 0.0 else 0.35
	var axe := g.gear.has("axe")
	var reach: float = g.melee().reach
	draw_set_transform(at, 0.0, Vector2(p.face, 1))
	if p.swing > 0.0:
		draw_arc(Vector2.ZERO, reach - 4.0, -1.5, lerpf(-1.5, 0.9, k), 12, Color(1, 1, 1, 0.35), 4.0)
	draw_set_transform(at, lerpf(-1.5, 0.9, k) * p.face + (PI if p.face < 0 else 0.0), Vector2(1, p.face))
	_box(3, -1, reach - 10, 2, Color("7a5a3c") if axe else Color("8a90a0"))
	if axe:
		_box(reach - 14, -3, 6, 9, Color("c0c6d4"))
	draw_set_transform(Vector2.ZERO)


func _gun(p: Player, at: Vector2, skin: Color) -> void:
	var ang := p.aim
	if p.reload_t > 0.0:
		ang += sin(p.reload_t / p.reload_total * PI) * 0.9 * p.face
	draw_set_transform(at, ang, Vector2(1, p.face))
	var o := 4.0 - p.recoil * 0.6
	var n := float(Data.WEAPONS[p.weapon].len)
	match p.weapon:
		"pistol":
			_box(o, -3, n, 3, GUN_HI)
			_box(o, 0, 3, 3, GUN)
		"smg":
			_box(o, -3, n, 4, GUN)
			_box(o + 5, 1, 2, 5, GUN_HI)
			_box(o, 1, 2, 3, GUN)
		"shotgun":
			_box(o - 4, -2, 6, 4, Color("7a4a2c"))
			_box(o + 2, -3, n - 2, 2, GUN_HI)
			_box(o + 5, -1, 7, 2, Color("7a4a2c"))
		"rifle":
			_box(o - 5, -2, 5, 4, GUN)
			_box(o, -3, 10, 4, GUN)
			_box(o + 10, -2, n - 10, 2, GUN_HI)
			_box(o + 5, 1, 3, 5, Color("5a5f74"))
		"sniper":
			_box(o - 6, -2, 7, 4, Color("4f6040"))
			_box(o, -2, 10, 3, Color("4f6040"))
			_box(o + 10, -1, n - 10, 1, GUN_HI)
			_box(o + 2, -5, 6, 2, GUN)
		"rpg":
			_box(o - 10, -4, n + 4, 5, Color("5a6048"))
			_box(o - 12, -5, 4, 7, GUN)
			_box(o + 3, 1, 3, 4, GUN)
			if int(p.ammo["rpg"]) > 0:
				_box(o + n - 6, -4, 6, 5, Color("6a7450"))
				_box(o + n, -3, 3, 3, Color("c8402f"))
		"bow":
			draw_arc(Vector2(o - 1, 0), 9.0, -1.2, 1.2, 10, Color("8a5a34"), 2.0)
			var pull := -5.0 if int(p.ammo["bow"]) > 0 else 0.0
			draw_line(Vector2(o + 2, -8), Vector2(o + 2 + pull, 0), Color("d8d8e0"), 1.0)
			draw_line(Vector2(o + 2, 8), Vector2(o + 2 + pull, 0), Color("d8d8e0"), 1.0)
			if int(p.ammo["bow"]) > 0:
				_box(o + 2 + pull, 0, 14, 1, Color("b08a5a"))
				_box(o + 15 + pull, -1, 3, 3, Color("d8dce8"))
		"flame":
			_box(o - 4, -3, 9, 5, Color("a4402c"))
			_box(o + 5, -2, n - 7, 2, GUN_HI)
			_box(o + n - 2, -3, 3, 4, GUN)
			_box(o, 2, 7, 4, Color("6a7450"))
			_box(o + n + 1, -2, 2, 2, Color("ffb040"))
		"lmg":
			_box(o - 6, -2, 6, 4, GUN)
			_box(o, -3, 12, 5, GUN)
			_box(o + 12, -2, n - 12, 2, GUN_HI)
			_box(o + 3, 2, 7, 6, Color("5a6048"))
			_box(o + n - 4, 0, 1, 5, GUN_HI)
		"laser":
			var hot := Color("50d8ff").lerp(Color("ff5030"), p.heat)
			_box(o - 5, -3, 8, 6, Color("d0d4e0"))
			_box(o + 3, -2, n - 5, 4, Color("8a90a8"))
			_box(o + 4, -1, n - 8, 2, hot)
			_box(o + n - 2, -3, 3, 6, Color("d0d4e0"))
	_box(1, -1, o + 1, 3, skin.darkened(0.12))
	draw_set_transform(Vector2.ZERO)


func _zombie(z: Zombie) -> void:
	if z.down > 0.0:
		# 서 있는 그림을 눕혀서 그린다. 일어나기 직전엔 꿈틀거린다
		var a := (PI / 2.0 - (sin(z.down * 40.0) * 0.12 if z.down < 0.5 else 0.0)) * z.fall_dir
		var feet := Vector2(z.x, z.y + z.d)
		var pos := feet + Vector2(-z.fall_dir * float(z.info.h) * 0.5, -5)
		draw_set_transform(pos - feet.rotated(a), a)
		_body(z)
		draw_set_transform(Vector2.ZERO)
	else:
		_body(z)


func _body(z: Zombie) -> void:
	var white := z.flash > 0.0
	var skin: Color = Color.WHITE if white else SKIN[z.type].darkened(z.tint * 0.2)
	var cloth: Color = Color.WHITE if white else CLOTH[z.type].lightened(z.tint * 0.12)
	if z.burn > 0.0 and not white:
		skin = skin.lerp(Color("ff7a30"), 0.35)
	var windup := z.state == "windup" or z.state.begins_with("pre_") or z.state == "aim"
	if windup and fmod(z.timer, 0.16) > 0.08 and not white:
		skin = skin.lerp(Color("ff5040"), 0.6)
	var x := roundf(z.x)
	var f := z.face
	var base := roundf(z.y + z.d)
	var y := roundf(base - absf(sin(z.anim)))
	var lean := 2.0 * f
	var eye := Color("ffdc50") if not z.is_boss() else Color("ff4040")
	match z.type:
		"walker", "runner", "spitter", "armor":
			if z.type == "runner":
				lean = 4.0 * f
			var hd := y - float(z.info.h)
			_legs(x, base, z.anim, 8, 4, cloth.darkened(0.35), z.y < Data.GROUND)
			_box(x - 5 + lean * 0.5, hd + 8, 10, float(z.info.h) - 16, cloth)
			_box(x - 2 + lean * 0.5, hd + 11, 4, 3, skin.darkened(0.3))
			_box(x - 4 + lean, hd, 9, 8, skin)
			_box(x + lean + (2 if f > 0 else -3), hd + 3, 2, 2, eye)
			if z.type == "spitter":
				_box(x + lean + (3 if f > 0 else -6), hd + 5, 4, 4, Color("b8f060"))
			if z.type == "armor":
				var steel := Color.WHITE if white else Color("848ca0")
				_box(x - 6 + lean * 0.5, hd + 8, 12, z.info.h - 17, steel)
				_box(x - 6 + lean * 0.5, hd + 14, 12, 1, steel.darkened(0.4))
				_box(x - 5 + lean, hd - 1, 11, 9, steel.lightened(0.1))
				_box(x + lean + (0 if f > 0 else -4), hd + 3, 5, 2, Color("ff5040"))
			var arm := 0.0 if not windup else -4.0
			var reach := 9.0 if not windup else 6.0
			for i in 2:
				var ay := hd + 10 + i * 2 + arm + sin(z.anim + i) * 1.0
				_box(x + (2 if f > 0 else -2 - reach), ay, reach, 3, skin.darkened(0.1 * i))
		"bomber":
			var swell := 0.0
			if z.state == "windup":
				swell = roundf((0.65 - z.timer) * 7.0)
			_legs(x, base, z.anim, 7, 4, cloth.darkened(0.35), false)
			_box(x - 8 - swell, y - 21 - swell, 16 + swell * 2, 15 + swell, cloth.lerp(skin, 0.4))
			_box(x - 5, y - 17, 4, 4, Color("ffb040"))
			_box(x + 1, y - 13, 5, 4, Color("ff8030"))
			_box(x - 4 + lean, y - 27 - swell, 8, 7, skin)
			_box(x + lean + (1 if f > 0 else -3), y - 24 - swell, 2, 2, eye)
		"dog":
			var hd := y - 14.0
			for i in 4:
				var lx := x - 8 + i * 5 + sin(z.anim * 1.6 + i * 1.7) * 2.0
				_box(lx, hd + 8, 2, base - hd - 8, skin.darkened(0.3))
			_box(x - 9, hd + 4, 17, 6, skin)
			_box(x - 5, hd + 5, 7, 3, cloth)
			_box(x + (6 if f > 0 else -13), hd, 7, 7, skin)
			_box(x + (12 if f > 0 else -16), hd + 3, 4, 3, skin.darkened(0.15))
			_box(x + (7 if f > 0 else -9), hd - 2, 2, 3, skin.darkened(0.2))
			_box(x + (10 if f > 0 else -11), hd + 2, 2, 2, eye)
			_box(x + (-13 if f > 0 else 9), hd + 2, 4, 2, skin.darkened(0.2))
		"bird":
			var flap := sin(z.anim * 2.0) * 5.0 if z.state == "walk" else -5.0
			_box(x - 5, base - 8, 10, 5, skin)
			_box(x + (4 if f > 0 else -8), base - 10, 4, 5, skin.darkened(0.1))
			_box(x + (8 if f > 0 else -10), base - 8, 3, 2, Color("c0a050"))
			_box(x + (5 if f > 0 else -7), base - 9, 2, 1, eye)
			_box(x - 4, base - 7 - maxf(flap, 0), 7, absf(flap) + 2, cloth if not white else skin)
		"boss", "final":
			if z.type == "final" and z.stage == 1:
				_rescuer(z, x, base, y, white)
			elif z.type == "final":
				var k := 0.68 if z.stage == 2 else 1.2
				if z.state == "morph":
					k = lerpf(k, 0.55 if z.stage == 2 else 0.75, z.timer / 2.0) + sin(z.timer * 40.0) * 0.04
				draw_set_transform(Vector2(x, base) * (1.0 - k), 0.0, Vector2(k, k))
				_giant(z, x, base, y, f, lean, skin, cloth, eye, windup, white)
				if not white:
					_mutant(z, x, y, f, lean)
				draw_set_transform(Vector2.ZERO)
			else:
				_giant(z, x, base, y, f, lean, skin, cloth, eye, windup, white)
	if windup:
		Ui.outlined(self, Vector2(x, y - float(z.info.h) - 6), "!", Color("ff5040"), Ui.BOLD, 12)


func _giant(z: Zombie, x: float, base: float, y: float, f: int, lean: float, skin: Color, cloth: Color, eye: Color, windup: bool, white: bool) -> void:
	_legs(x, base, z.anim, 16, 10, cloth.darkened(0.3), z.y < Data.GROUND)
	_box(x - 19, y - 48, 38, 34, cloth)
	_box(x - 14, y - 40, 28, 18, skin.darkened(0.25))
	for i in 3:
		_box(x - 10, y - 38 + i * 5, 20, 2, Color("d8d0c0") if not white else skin)
	_box(x - 21, y - 50, 42, 8, skin)
	_box(x - 8 + lean * 3, y - 60, 16, 13, skin)
	_box(x + lean * 3 + (1 if f > 0 else -7), y - 55, 6, 3, eye)
	var raise := -22.0 if windup else sin(z.anim) * 3.0
	_box(x + (14 if f > 0 else -26), y - 44 + raise, 12, 28, skin)
	_box(x + (-24 if f > 0 else 14), y - 44 + (raise if z.state == "pre_stomp" else -raise * 0.2), 10, 27, skin.darkened(0.2))


## 최종 보스 1단계: 멀쩡해 보이는 구조대원
func _rescuer(z: Zombie, x: float, base: float, y: float, white: bool) -> void:
	var suit := Color.WHITE if white else Color("c0622c")
	var face_col := Color.WHITE if white else Color("d8b090")
	var f := z.face
	if z.state == "roll":
		draw_set_transform(Vector2(x, base - 8), (1.0 - z.timer / 0.3) * TAU * signf(z.roll_dir.x))
		_box(-8, -8, 16, 16, suit)
		_box(-3, -8, 7, 6, Color("b03a2a"))
		draw_set_transform(Vector2.ZERO)
		return
	_legs(x, base, z.anim, 8, 4, suit.darkened(0.35), false)
	_box(x - 5, y - 20, 10, 12, suit)
	_box(x - 5, y - 14, 10, 2, Color("e0dca0"))
	_box(x - 4, y - 28, 9, 8, face_col)
	_box(x - 5, y - 30, 11, 4, Color.WHITE if white else Color("b03a2a"))
	_box(x + (2 if f > 0 else -3), y - 25, 2, 2, Color("20202c"))
	if z.state == "aim":
		var to := Vector2(x, y - 15) + Vector2.from_angle(z.aim) * 420.0
		draw_line(Vector2(x, y - 15), to, Color(1.0, 0.2, 0.15, 0.55), 1.0)
	draw_set_transform(Vector2(x, y - 15), z.aim, Vector2(1, f))
	_box(-1, -2, 5, 4, GUN)
	_box(4, -3, 10, 4, GUN)
	_box(14, -2, 6, 2, GUN_HI)
	_box(9, 1, 3, 5, Color("5a5f74"))
	draw_set_transform(Vector2.ZERO)


## 2단계는 앞쪽 절반만 사람이고, 3단계엔 찢긴 옷 조각만 남는다
func _mutant(z: Zombie, x: float, y: float, f: int, lean: float) -> void:
	var hx := x + lean * 3
	if z.stage == 2:
		var side := 0 if f > 0 else -19
		_box(x + side, y - 48, 19, 34, Color("a4562a"))
		_box(x + side, y - 32, 19, 3, Color("d8d4a0"))
		_box(hx + (0 if f > 0 else -8), y - 60, 8, 13, Color("c8a080"))
		_box(hx + (0 if f > 0 else -9), y - 64, 9, 6, Color("b03a2a"))
		_box(hx + (3 if f > 0 else -6), y - 55, 3, 3, Color("20202c"))
		_box(hx + (-6 if f > 0 else 3), y - 55, 4, 4, Color("ff4040"))
		for i in 4:
			_box(x - side - 17 + i * 4, y - 46 + i * 7, 6, 5, Color("8a3a44"))
		# 사람 손에 든 마체테
		draw_line(Vector2(x + f * 22, y - 22), Vector2(x + f * 40, y - 42), Color("c0c6d4"), 3.0)
	else:
		for i in 7:
			var px := x - 18 + i * 5 + (i % 2) * 2
			_box(px, y - 46 + (i * 11) % 28, 6, 6, Color("8a2f3a") if i % 3 else Color("a4562a"))
		for i in 5:
			_box(x - 20 + i * 9, y - 56 - (i % 2) * 5, 3, 10, Color("d8d0bc"))
		for i in 3:
			_box(hx - 6 + i * 5, y - 57 + (i % 2) * 3, 3, 3, Color("ff3a30"))
		_box(hx - 7, y - 50, 15, 4, Color("2a0a10"))
		for i in 4:
			_box(hx - 6 + i * 4, y - 50, 2, 2, Color("e8e0d0"))


func _wire() -> void:
	for wx: float in Data.WIRE_X:
		for row in 4:
			var y := Data.GROUND + 4.0 + row * 22.0
			for i in 6:
				var x: float = wx - Data.WIRE_HALF + 4 + i * 9
				draw_line(Vector2(x - 4, y), Vector2(x + 4, y - 8), Color("6a6f7c"), 1.0)
				draw_line(Vector2(x + 4, y), Vector2(x - 4, y - 8), Color("8f94a2"), 1.0)
			_box(wx - Data.WIRE_HALF, y - 10, 2, 10, Color("6a4a30"))
			_box(wx + Data.WIRE_HALF - 2, y - 10, 2, 10, Color("6a4a30"))


func _turret() -> void:
	var x := Data.TURRET_X
	var y := Data.GROUND - 82.0
	_box(x - 2, y, 4, 12, Color("565b70"))
	draw_set_transform(Vector2(x, y), g.turret_aim)
	_box(0, -2, 14, 3, Color("9aa0b8"))
	if g.turret_flash > 0.0:
		_box(14, -3, 4, 5, Color("fff2b0"))
	draw_set_transform(Vector2.ZERO)
	_box(x - 6, y - 5, 11, 9, Color("4f86a8"))
	_box(x - 4, y - 3, 3, 2, Color("9fe8ff"))
