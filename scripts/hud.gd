class_name Hud
extends CanvasLayer
## 전투 화면 표시: 체력, 돈, 탄창, 남은 좀비, 조준점, 알림

var g: Game
var view := Control.new()
var hurt := 0.0
var hp_lag := 1.0
var ban_title := ""
var ban_sub := ""
var ban_t := 0.0
var ban_cash := ""
var radio_text := ""
var radio_t := 0.0
var toast_text := ""
var toast_t := 0.0
var sight := ColorRect.new()
var vignette := GradientTexture2D.new()


func _ready() -> void:
	layer = 5
	var grad := Gradient.new()
	grad.offsets = PackedFloat32Array([0.45, 1.0])
	grad.colors = PackedColorArray([Color(0.01, 0.01, 0.03, 0.0), Color(0.01, 0.01, 0.03, 0.6)])
	vignette.gradient = grad
	vignette.width = 215
	vignette.height = 125
	vignette.fill = GradientTexture2D.FILL_RADIAL
	vignette.fill_from = Vector2(0.5, 0.5)
	vignette.fill_to = Vector2(1.0, 0.5)
	view.size = Vector2(640, 360)
	view.mouse_filter = Control.MOUSE_FILTER_IGNORE
	view.draw.connect(_paint)
	sight.position = Ui.FULL.position
	sight.size = Ui.FULL.size
	sight.mouse_filter = Control.MOUSE_FILTER_IGNORE
	sight.material = ShaderMaterial.new()
	sight.material.shader = preload("res://scripts/sight.gdshader")
	add_child(sight)
	Ui.center(self)
	get_window().size_changed.connect(func(): Ui.center(self))
	add_child(view)


func banner(title: String, sub: String, cash := "") -> void:
	ban_cash = cash
	ban_title = title
	ban_sub = sub
	ban_t = 2.4


func radio(text: String) -> void:
	radio_text = text
	radio_t = 7.0
	Sfx.play("radio", 1.0, 0.0)


func toast(text: String) -> void:
	toast_text = text
	toast_t = 3.0


func _process(dt: float) -> void:
	hurt = maxf(0.0, hurt - dt * 2.0)
	ban_t = maxf(0.0, ban_t - dt)
	radio_t = maxf(0.0, radio_t - dt)
	toast_t = maxf(0.0, toast_t - dt)
	hp_lag = move_toward(hp_lag, g.player.hp / g.max_hp(), dt * 0.5)
	visible = g.phase != "shop"
	Input.mouse_mode = Input.MOUSE_MODE_HIDDEN if g.phase in ["fight", "clear", "dying"] and not get_tree().paused else Input.MOUSE_MODE_VISIBLE
	_update_sight()
	view.queue_redraw()


func _exit_tree() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _text(at: Vector2, s: String, col := Ui.TEXT, font: Font = Ui.FONT, size := 12, right := false) -> void:
	if right:
		at.x -= font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	view.draw_string(font, at + Vector2(1, 1), s, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color(0, 0, 0, 0.8))
	view.draw_string(font, at, s, HORIZONTAL_ALIGNMENT_LEFT, -1, size, col)


func _paint() -> void:
	view.draw_texture_rect(vignette, Rect2(-110, -70, 860, 500), false)
	if g.boss and (g.dark_t > 0.0):
		_eyes()
	if g.event == "blood" and g.phase == "fight":
		view.draw_rect(Ui.FULL, Color(0.6, 0.02, 0.04, 0.13))
	var p := g.player
	var low := p.hp / g.max_hp() < 0.3
	var red := maxf(hurt * 0.5, (0.18 + 0.1 * sin(Time.get_ticks_msec() * 0.006)) if low else 0.0)
	for i in 5:
		view.draw_rect(Rect2(i * 5 + 2, i * 5 + 2, 636 - i * 10, 356 - i * 10), Color(0.8, 0.05, 0.1, red * (1.0 - i * 0.2)), false, 5.0)

	# 체력
	view.draw_rect(Rect2(10, 10, 134, 14), Color("0d0c16"))
	view.draw_rect(Rect2(12, 12, 130.0 * hp_lag, 10), Color("f0e0c0"))
	view.draw_rect(Rect2(12, 12, 130.0 * p.hp / g.max_hp(), 10), Color("d8384a"))
	view.draw_rect(Rect2(12, 12, 130.0 * p.hp / g.max_hp(), 3), Color("f06a70"))
	_text(Vector2(150, 22), "%d" % ceili(p.hp), Ui.RED if low else Ui.TEXT, Ui.BOLD)
	for i in g.guard:  # 보호막이 남은 수
		view.draw_rect(Rect2(12 + i * 9, 25, 7, 3), Color("7fc8ff"))
	_text(Vector2(10, 40), "%d$" % g.dollars, Ui.CASH, Ui.BOLD)
	_text(Vector2(20 + Ui.BOLD.get_string_size("%d$" % g.dollars, HORIZONTAL_ALIGNMENT_LEFT, -1, 12).x, 40), "%dG" % Save.gold, Ui.GOLD, Ui.BOLD)

	# 밤, 남은 좀비
	_text(Vector2(630, 22), "%d일째 밤 / %d" % [g.night, Data.LAST_NIGHT], Ui.TEXT, Ui.BOLD, 12, true)
	_text(Vector2(630, 38), "남은 좀비 %d" % (g.to_spawn + g.zombies.size()), Ui.DIM, Ui.FONT, 12, true)
	if g.boss:
		view.draw_rect(Rect2(200, 28, 240, 8), Color("0d0c16"))
		view.draw_rect(Rect2(201, 29, 238.0 * maxf(0, g.boss.hp) / g.boss.max_hp, 6), Color("b050d0"))
		Ui.outlined(view, Vector2(320, 24), Data.FINAL_NAMES[g.boss.stage - 1] if g.boss.type == "final" else Data.BOSS_NAMES.get(g.night, ""), Color("e0b0f0"), Ui.BOLD, 12)

	if g.boss and g.boss.type == "final":
		for i in [1, 2]:
			view.draw_rect(Rect2(200 + i * 80, 28, 1, 8), Color("e0b0f0"))
	if g.streak >= Data.STREAK_STEP:
		_text(Vector2(630, 54), "연속 %d  달러 +%d%%" % [g.streak, roundi(g.streak_bonus() * 100)], Ui.CASH, Ui.FONT, 12, true)
	if g.level > 0:
		_text(Vector2(150, 40), "난이도 %d" % (g.level + 1), Ui.DIM)

	# 무기
	var held_name: String = g.melee().name if p.melee_out else Data.WEAPONS[p.weapon].name
	_text(Vector2(12, 334), held_name, Ui.TEXT, Ui.BOLD)
	var ammo := "장전 중" if p.reload_t > 0.0 else "%d / %d" % [p.ammo[p.weapon], g.mag_size(p.weapon)]
	if p.weapon == "laser":
		ammo = "과열!" if p.overheated else "열기 %d%%" % roundi(p.heat * 100)
	if p.melee_out:
		ammo = ""
	_text(Vector2(84, 334), ammo, Ui.GOLD if p.reload_t > 0.0 else (Ui.RED if p.overheated and p.weapon == "laser" else Ui.TEXT))
	for i in 2:
		var id: String = g.slots[i]
		var r := Rect2(12 + i * 87, 340, 84, 14)
		var on := id == p.weapon and not p.melee_out
		view.draw_rect(r, Color("3d3a60") if on else Color("1b1a2b"))
		view.draw_rect(r.grow(-0.5), Ui.GOLD if on else Ui.LINE, false, 1.0)
		var text := "%d 비었음" % (i + 1)
		if id != "":
			text = "%d %s %d" % [i + 1, Data.WEAPONS[id].name, p.ammo[id]]
			if id == "laser":
				text = "%d 레이저 %d%%" % [i + 1, roundi(p.heat * 100)]
		view.draw_string(Ui.SMALL, r.position + Vector2(5, 11), text, HORIZONTAL_ALIGNMENT_LEFT, 78, 10, (Ui.RED if int(p.ammo[id]) == 0 or (id == "laser" and p.overheated) else Ui.TEXT) if id != "" else Color("55527a"))
	var none := g.melee_id == ""
	_slot(Rect2(186, 340, 62, 14), "3 비었음" if none else "3 " + g.melee().name, p.melee_out, Color("55527a") if none else Ui.TEXT)
	for i in 2:
		var r := Rect2(252 + i * 86, 340, 83, 14)
		var key := "Q" if i == 0 else "E"
		if i < g.actives.size():
			var a := g.actives[i]
			var name: String = Data.ACTIVES[a.id].name
			if a.id == "aid":
				name += " %d" % g.aid_left(a)
			var spent: bool = a.id == "aid" and g.aid_left(a) <= 0
			_slot(r, "%s %s" % [key, name], g.active_on(a.id), Ui.TEXT if a.cd <= 0.0 and not spent else Ui.DIM, 0.0 if spent else 1.0 - a.cd / g.active_cd(a.id))
		else:
			_slot(r, key + " 비었음", false, Color("55527a"))
	if g.gear.has("roll"):
		_slot(Rect2(424, 340, 70, 14), "Ctrl 구르기", false, Ui.TEXT if p.dash_cd <= 0.0 else Ui.DIM, 1.0 - p.dash_cd / Data.PLAYER.dash_cd)
	if g.pet != null:
		var it: Dictionary = Data.PETS[g.pet.id]
		var text: String = it.name
		var fill := 1.0
		if g.pet.id == "survivor":
			text = "생존자 쓰러짐" if not g.pet.up() else "생존자 %d%%" % ceili(g.pet.hp / Data.ALLY_HP * 100.0)
			fill = g.pet.hp / Data.ALLY_HP
		elif g.pet.id == "boar":
			fill = 1.0 - g.pet.cd / Data.BOAR_CD
		_slot(Rect2(497 if g.gear.has("roll") else 424, 340, 80, 14), text, false, Ui.TEXT if fill > 0.0 else Ui.RED, fill)
	if g.marked != null:
		_mark(g.marked)

	_threats()
	if ban_t > 0.0:
		var a := clampf(ban_t * 2.0, 0.0, 1.0)
		view.draw_rect(Rect2(-120, 92, 880, 56 if ban_cash == "" else 76), Color(0.03, 0.02, 0.06, 0.6 * a))
		Ui.outlined(view, Vector2(320, 122), ban_title, Color(Ui.TEXT, a), Ui.BIG, 24)
		Ui.outlined(view, Vector2(320, 140), ban_sub, Color(Ui.GOLD, a), Ui.FONT, 12)
		if ban_cash != "":
			Ui.outlined(view, Vector2(320, 160), ban_cash, Color(Ui.CASH, a), Ui.BOLD, 12)
	if radio_t > 0.0:
		Ui.outlined(view, Vector2(320, 168), radio_text.left(int((7.0 - radio_t) * 18.0)), Color(0.62, 0.8, 0.68, minf(1.0, radio_t)), Ui.FONT, 12)
	if toast_t > 0.0:
		Ui.outlined(view, Vector2(320, 74), toast_text, Color(Ui.GOLD, minf(1.0, toast_t)), Ui.BOLD, 12)
	if g.phase == "dying":
		var t := clampf((2.6 - g.phase_t - 0.4) / 0.8, 0.0, 1.0)
		view.draw_rect(Ui.FULL, Color(0.02, 0.0, 0.01, 0.75 * t))
		Ui.outlined(view, Vector2(320, 192), "YOU DIED", Color(0.72, 0.1, 0.12, t), Ui.BIG, 48)
	_crosshair(p)


## 정전(보스 기술, 특수한 밤)과 안개
func _update_sight() -> void:
	var fog := g.event == "fog" and g.phase == "fight"
	var night_dark := g.event == "dark" and g.phase == "fight"
	sight.visible = fog or night_dark or g.dark_t > 0.0
	if not sight.visible:
		return
	var m: ShaderMaterial = sight.material
	m.set_shader_parameter("center", g.player.pivot() - g.camera.position + Vector2(320, 180) - Ui.FULL.position)
	m.set_shader_parameter("dir", Vector2.from_angle(g.player.aim))
	var boss_dark := g.dark_t > 0.0
	m.set_shader_parameter("amount", clampf(minf(g.dark_t, 6.0 - g.dark_t) * 3.0, 0.0, 1.0) if boss_dark else 1.0)
	m.set_shader_parameter("radius", 270.0 if fog else 130.0)
	m.set_shader_parameter("cone", 0.9 if night_dark else 0.0)
	m.set_shader_parameter("flash", 0.0 if fog else clampf(g.player.recoil / 4.0, 0.0, 0.8))
	m.set_shader_parameter("tint", Color(0.2, 0.22, 0.26, 0.95) if fog else Color(0.0, 0.0, 0.01, 0.96))


## 어둠 속에선 놈의 눈만 빛난다
func _eyes() -> void:
	var e := g.boss.part_rect("head").get_center() - g.camera.position + Vector2(320, 180)
	for i in 2:
		view.draw_rect(Rect2(roundf(e.x) - 6 + i * 8, roundf(e.y), 4, 3), Color("ff4040"))


func _slot(r: Rect2, text: String, on: bool, col: Color, fill := 0.0) -> void:
	view.draw_rect(r, Color("3d3a60") if on else Color("1b1a2b"))
	if fill > 0.0:
		view.draw_rect(Rect2(r.position, Vector2(r.size.x * fill, r.size.y)), Color("3a5a7a") if fill >= 1.0 else Color("28324a"))
	view.draw_rect(r.grow(-0.5), Ui.GOLD if on else Ui.LINE, false, 1.0)
	view.draw_string(Ui.SMALL, r.position + Vector2(5, 11), text, HORIZONTAL_ALIGNMENT_LEFT, r.size.x - 6, 10, col)


## 부엉이의 표시. 안개와 정전 위에 그리고, 화면 밖이면 가장자리에 붙는다
func _mark(z: Zombie) -> void:
	var at := z.center() - g.camera.position + Vector2(320, 180)
	at.x = clampf(at.x, 16.0, 624.0)
	var r := Vector2(minf(z.w, 60.0) / 2.0 + 7.0, 20.0)
	var c := Color("ffb040")
	for sx in [-1, 1]:
		for sy in [-1, 1]:
			var p := (at + Vector2(r.x * sx, r.y * sy)).round()
			view.draw_line(p, p - Vector2(6 * sx, 0), c, 1.5)
			view.draw_line(p, p - Vector2(0, 6 * sy), c, 1.5)


func _threats() -> void:
	# 화면 밖에서 오는 좀비를 가장자리 화살표로 알려 준다
	var left := 0
	var right := 0
	for z in g.zombies:
		var sx := z.x - g.cam_x + 320.0
		if sx < -5.0:
			left += 1
		elif sx > 645.0:
			right += 1
	for side in [[left, 8.0, 1.0], [right, 632.0, -1.0]]:
		if side[0] > 0:
			var x: float = side[1]
			var d: float = side[2]
			view.draw_colored_polygon(PackedVector2Array([Vector2(x, 272), Vector2(x + 8 * d, 265), Vector2(x + 8 * d, 279)]), Ui.RED)
			Ui.outlined(view, Vector2(x + 17 * d, 276), str(side[0]), Ui.RED, Ui.BOLD, 12)


func _crosshair(p: Player) -> void:
	if g.phase == "over" or g.phase == "dying":
		return
	var m := (g.input.aim - g.camera.position + Vector2(320, 180)) as Vector2
	var c: Color = {"head": Ui.GOLD, "legs": Color("73ccff"), "body": Color.WHITE}.get(g.hover_part, Color(1, 1, 1, 0.75))
	if p.running:
		c = Color(1, 1, 1, 0.25)
	# 조준경: 반동만큼 벌어지지만, 화면을 가리지 않게 실제 퍼지는 폭보다 작게 그린다
	var r := 4.0
	if not p.melee_out:
		var wide := tan(deg_to_rad(p.spread_now())) * p.pivot().distance_to(g.input.aim)
		r = clampf(3.0 + wide * 0.22, 4.0, 11.0)
	var mid := m + Vector2(0.5, 0.5)
	view.draw_arc(mid, r, 0, TAU, 32, Color(0, 0, 0, 0.45), 2.4, true)
	view.draw_arc(mid, r, 0, TAU, 32, c, 1.0, true)
	for o: Vector2 in [Vector2.LEFT, Vector2.RIGHT, Vector2.UP, Vector2.DOWN]:
		view.draw_line(mid + o * (r - 1.0), mid + o * (r + 2.5), c, 1.0)
	if p.melee_out or p.running:
		view.draw_rect(Rect2(m, Vector2.ONE), c)
	if p.weapon == "laser" and p.heat > 0.0 and not p.melee_out:
		view.draw_arc(mid, r + 4.0, -PI / 2, -PI / 2 + TAU * p.heat, 32, Ui.RED if p.overheated else Color("50d8ff"), 1.6, true)
	if p.reload_t > 0.0:
		view.draw_arc(mid, r + 4.0, -PI / 2, -PI / 2 + TAU * (1.0 - p.reload_t / p.reload_total), 32, Ui.GOLD, 1.6, true)
