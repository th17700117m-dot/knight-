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
var wave_note := ["", ""]
var wave_t := 0.0
var chapter_note := ["", ""]
var chapter_t := 0.0
var radio_all := RADIO_TIME
var lamp_t := 0.0  ## 수술등이 막 켜져 화면이 번쩍이는 동안
var radio_text := ""
var radio_t := 0.0
var radio_next: Array[String] = []
const BANNER_TIME := 4.6
const WAVE_TIME := 2.4
const EMPTY := Color("55527a")
const CHAPTER_TIME := 3.4
const RADIO_TIME := 10.0
const HIT_TIME := 0.16
var hit_t := 0.0
var hit_head := false
var hit_kill := false
var pop := 0.0  ## 쏠 때 조준경이 벌어진 정도
var shot_rest := 0.0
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


func banner(title: String, sub: String, cash := "", longer := 0.0) -> void:
	ban_cash = cash
	ban_title = title
	ban_sub = sub
	ban_t = BANNER_TIME + longer


## 챕터가 시작될 때 검은 화면 위에 제목을 잠깐 띄운다. 다른 알림은 그 뒤에 나온다
func chapter(title: String, sub: String) -> void:
	chapter_note = [title, sub]
	chapter_t = CHAPTER_TIME


## 웨이브 알림. 날짜나 기믹 알림이 떠 있으면 끝난 뒤에 나온다
func wave_banner(title: String, sub: String) -> void:
	wave_note = [title, sub]
	wave_t = WAVE_TIME


## 앞의 무전이 아직 떠 있으면 끝난 뒤에 이어서 나온다
func radio(text: String, time := RADIO_TIME) -> void:
	if radio_t > 0.0:
		radio_next.append(text)
		return
	radio_text = text
	radio_t = time
	radio_all = time
	Sfx.play("radio", 1.0, 0.0)


## 떠 있는 알림을 모두 지운다
func quiet() -> void:
	radio_t = 0.0
	radio_text = ""
	radio_next.clear()
	ban_t = 0.0
	wave_t = 0.0
	toast_t = 0.0


## 내 공격이 맞았다. 조준경에 X가 잠깐 뜬다
func mark_hit(head: bool, kill: bool) -> void:
	if hit_t > 0.0 and hit_kill and not kill:
		return
	hit_t = HIT_TIME * (1.6 if kill else 1.0)
	hit_head = head
	hit_kill = kill


func toast(text: String) -> void:
	toast_text = text
	toast_t = 3.0


func _process(dt: float) -> void:
	hurt = maxf(0.0, hurt - dt * 2.0)
	lamp_t = maxf(0.0, lamp_t - dt)
	if chapter_t > 0.0:
		chapter_t = maxf(0.0, chapter_t - dt)
		view.queue_redraw()
		return
	if ban_t <= 0.0:
		wave_t = maxf(0.0, wave_t - dt)
	ban_t = maxf(0.0, ban_t - dt)
	if radio_t > 0.0:
		radio_t = maxf(0.0, radio_t - dt)
		if radio_t <= 0.0 and radio_next.size():
			radio(radio_next.pop_front())
	hit_t = maxf(0.0, hit_t - dt)
	if g.player.rest < shot_rest:  # 방금 쐈다
		pop = minf(1.0, pop + 0.7)
	shot_rest = g.player.rest
	pop *= exp(-11.0 * dt)
	toast_t = maxf(0.0, toast_t - dt)
	hp_lag = move_toward(hp_lag, g.player.hp / g.max_hp(), dt * 0.5)
	visible = g.phase != "shop"
	Input.mouse_mode = Input.MOUSE_MODE_HIDDEN if g.phase in ["fight", "clear", "dying", "final"] and not get_tree().paused else Input.MOUSE_MODE_VISIBLE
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
	if g.phase == "final":
		_final()
		return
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
	_text(Vector2(150, 22), g.hp_text(), Ui.RED if low else Ui.TEXT, Ui.BOLD)
	for i in g.guard:  # 보호막이 남은 수
		view.draw_rect(Rect2(12 + i * 9, 25, 7, 3), Data.GUARD_COLORS[mini(g.guard, 4) - 1])
	_text(Vector2(10, 40), "%d$" % g.dollars, Ui.CASH, Ui.BOLD)
	_text(Vector2(20 + Ui.BOLD.get_string_size("%d$" % g.dollars, HORIZONTAL_ALIGNMENT_LEFT, -1, 12).x, 40), "%dG" % Save.gold, Ui.GOLD, Ui.BOLD)

	# 밤, 남은 좀비
	_text(Vector2(630, 22), "%d일째 밤" % g.night, Ui.TEXT, Ui.BOLD, 12, true)
	if g.wave > 0:
		_text(Vector2(630, 38), "%d / %d 웨이브" % [g.wave, g.wave_n], Ui.TEXT, Ui.FONT, 12, true)
		_text(Vector2(630, 54), "남은 좀비 %d" % (g.to_spawn + g.zombies.size()), Ui.DIM, Ui.FONT, 12, true)
	if g.resting():
		_key_hint("Tab", "바로 시작 (%d)" % ceili(g.rest_t))
		Ui.outlined(view, Vector2(320, 48), "다음 웨이브까지 %d" % ceili(g.rest_t) if g.wave > 0 else "첫 웨이브까지 %d" % ceili(g.rest_t), Ui.TEXT, Ui.BOLD, 12)
	if g.boss:
		view.draw_rect(Rect2(200, 28, 240, 8), Color("0d0c16"))
		view.draw_rect(Rect2(201, 29, 238.0 * maxf(0, g.boss.hp) / g.boss.max_hp, 6), Color("b050d0"))
		Ui.outlined(view, Vector2(320, 24), Data.FINAL_NAMES[g.boss.stage - 1] if g.boss.type == "final" else Data.BOSS_NAMES.get(g.night, ""), Color("e0b0f0"), Ui.BOLD, 12)

	if g.boss and g.boss.type == "final":
		for i in [1, 2]:
			view.draw_rect(Rect2(200 + i * 80, 28, 1, 8), Color("e0b0f0"))
	if g.streak >= Data.STREAK_STEP:
		_text(Vector2(630, 70), "연속 처치 %d  달러 +%d%%" % [g.streak, roundi(g.streak_bonus() * 100)], Ui.CASH, Ui.FONT, 12, true)

	# 무기
	var held_name: String = g.melee().name if p.melee_out else Data.WEAPONS[p.weapon].name
	_text(Vector2(12, 334), held_name, Ui.TEXT, Ui.BOLD)
	var ammo := "장전 중" if p.reload_t > 0.0 else "%d / %d" % [p.ammo[p.weapon], g.mag_size(p.weapon)]
	if Data.WEAPONS[p.weapon].has("heat"):
		ammo = "과열!" if p.overheated else "열기 %d%%" % roundi(p.heat * 100)
	if p.melee_out:
		ammo = ""
	_text(Vector2(84, 334), ammo, Ui.GOLD if p.reload_t > 0.0 else (Ui.RED if p.overheated and Data.WEAPONS[p.weapon].has("heat") else Ui.TEXT))
	for i in 2:
		var id: String = g.slots[i]
		var r := Rect2(12 + i * 87, 340, 84, 14)
		var on := id == p.weapon and not p.melee_out
		if id == "":
			_slot(r, str(i + 1), "비었음", false, EMPTY)
			continue
		var hot: bool = Data.WEAPONS[id].has("heat")
		_slot(r, str(i + 1), Data.WEAPONS[id].name, on, Ui.TEXT, 0.0, "%d%%" % roundi(p.heat * 100) if hot else str(p.ammo[id]), Ui.RED if int(p.ammo[id]) == 0 or hot and p.overheated else Ui.TEXT)
	var none := g.melee_id == ""
	_slot(Rect2(186, 340, 62, 14), "3", "비었음" if none else g.melee().name, p.melee_out, EMPTY if none else Ui.TEXT)
	for i in 2:
		var r := Rect2(252 + i * 86, 340, 83, 14)
		var key := "Q" if i == 0 else "E"
		if i < g.actives.size():
			var a := g.actives[i]
			var name: String = Data.ACTIVES[a.id].name
			var spent: bool = a.id == "aid" and g.aid_left(a) <= 0
			_slot(r, key, name, g.active_on(a.id) or g.aiming == i, Ui.TEXT if a.cd <= 0.0 and not spent else Ui.DIM, 0.0 if spent else 1.0 - a.cd / g.active_cd(a.id), str(g.aid_left(a)) if a.id == "aid" else "")
		else:
			_slot(r, key, "비었음", false, EMPTY)
	if g.gear.has("roll"):
		_slot(Rect2(424, 340, 70, 14), "Ctrl", "구르기", false, Ui.TEXT if p.dash_cd <= 0.0 else Ui.DIM, 1.0 - p.dash_cd / Data.PLAYER.dash_cd)
	if g.pet != null:
		var it: Dictionary = Data.PETS[g.pet.id]
		var text: String = it.name
		var fill := 1.0
		if g.pet.id == "survivor":
			text = "생존자 쓰러짐" if not g.pet.up() else "생존자 %d%%" % ceili(g.pet.hp / Data.ALLY_HP * 100.0)
			fill = g.pet.hp / Data.ALLY_HP
		elif g.pet.id == "boar":
			fill = 1.0 - g.pet.cd / Data.BOAR_CD
		_slot(Rect2(497 if g.gear.has("roll") else 424, 340, 80, 14), "", text, false, Ui.TEXT if fill > 0.0 else Ui.RED, fill)
	var right := 630.0
	for i in range(Data.PLACE_ORDER.size() - 1, -1, -1):  # 아직 안 놓은 설치물
		var id: String = Data.PLACE_ORDER[i]
		var n := int(g.kit.get(id, 0))
		if n > 0:
			var width := Ui.SMALL.get_string_size(Data.GEAR[id].name, HORIZONTAL_ALIGNMENT_LEFT, -1, 10).x + 36.0
			right -= width
			_slot(Rect2(right, 322, width - 3.0, 14), str(i + 4), Data.GEAR[id].name, g.placing == id, Ui.TEXT, 0.0, str(n))
	if g.marked != null:
		_mark(g.marked)

	_threats()
	if ban_t > 0.0:
		var a := clampf(ban_t * 2.0, 0.0, 1.0)
		view.draw_rect(Rect2(-120, 92, 880, 56 if ban_cash == "" else 76), Color(0.03, 0.02, 0.06, 0.6 * a))
		Ui.outlined(view, Vector2(320, 122), ban_title, Color(Ui.TEXT, a), Ui.BIG, 24)
		Ui.outlined(view, Vector2(320, 140), ban_sub, Color(_dday_color(ban_sub), a), Ui.BOLD if ban_sub.begins_with("D-") else Ui.FONT, 12)
		if ban_cash != "":
			Ui.outlined(view, Vector2(320, 160), ban_cash, Color(Ui.CASH, a), Ui.BOLD, 12)
	elif wave_t > 0.0:
		var a := clampf(minf(wave_t, WAVE_TIME - wave_t + 0.1) * 5.0, 0.0, 1.0)
		Ui.outlined(view, Vector2(320, 122), wave_note[0], Color(Ui.TEXT, a), Ui.BIG, 24)
		Ui.outlined(view, Vector2(320, 140), wave_note[1], Color(Ui.RED if g.boss != null else Ui.GOLD, a), Ui.BOLD, 12)
	if radio_t > 0.0:
		_radio()
	if toast_t > 0.0:
		Ui.outlined(view, Vector2(320, 64), toast_text, Color(Ui.GOLD, minf(1.0, toast_t)), Ui.BOLD, 12)
	if g.phase == "dying":
		var t := clampf((2.6 - g.phase_t - 0.4) / 0.8, 0.0, 1.0)
		view.draw_rect(Ui.FULL, Color(0.02, 0.0, 0.01, 0.75 * t))
		Ui.outlined(view, Vector2(320, 192), "YOU DIED", Color(0.72, 0.1, 0.12, t), Ui.BIG, 48)
	if lamp_t > 0.0:  # 탁 켜졌다가 한 번 깜빡인다
		var on := lamp_t > 0.4 or lamp_t < 0.3
		view.draw_rect(Ui.FULL, Color(0.9, 1.0, 0.98, 0.5 * lamp_t) if on else Color(0, 0, 0.01, 0.6))
	if chapter_t > 0.0:
		var a := clampf(chapter_t / 0.9, 0.0, 1.0)
		var in_ := clampf((CHAPTER_TIME - chapter_t - 0.25) * 2.2, 0.0, 1.0)
		view.draw_rect(Ui.FULL, Color(0.01, 0.01, 0.02, a))
		Ui.outlined(view, Vector2(320, 172), chapter_note[0], Color(Ui.TEXT, minf(a, in_)), Ui.BIG, 36)
		Ui.outlined(view, Vector2(320, 200), chapter_note[1], Color(Color("c8404a"), minf(a, clampf(in_ * 2.0 - 1.0, 0.0, 1.0))), Ui.BOLD, 12)
		_key_hint("Tab", "건너뛰기", a)
		return
	_crosshair(p)


## 오른쪽 아래의 작은 키 그림과 하는 일
func _key_hint(key: String, text: String, a := 1.0) -> void:
	var w := Ui.SMALL.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 10).x
	var k := Ui.SMALL.get_string_size(key, HORIZONTAL_ALIGNMENT_LEFT, -1, 10).x + 8.0
	var x := 628.0 - w
	view.draw_rect(Rect2(x - k - 6, 300, k, 15), Color(0.08, 0.075, 0.12, 0.85 * a))
	view.draw_rect(Rect2(x - k - 5.5, 300.5, k - 1, 13), Color(0.72, 0.7, 0.82, a), false, 1.0)
	view.draw_rect(Rect2(x - k - 5, 313, k - 2, 1.5), Color(0.45, 0.43, 0.55, a))
	view.draw_string(Ui.SMALL, Vector2(x - k - 2, 310.5), key, HORIZONTAL_ALIGNMENT_LEFT, -1, 10, Color(Ui.TEXT, a))
	_text(Vector2(628, 311), text, Color(Ui.TEXT, a), Ui.SMALL, 10, true)


## 마지막 밤: 암전에서 밝아지며 제목이 뜨고, 어둑한 실험실에 무전이 흐른다
func _final() -> void:
	var t := g.final_t
	var dark := 1.0 if t < Data.FINAL_DARK else lerpf(1.0, 0.62, smoothstep(Data.FINAL_DARK, Data.FINAL_DARK + 1.8, t))
	view.draw_rect(Ui.FULL, Color(0.0, 0.0, 0.01, dark))
	var a := smoothstep(Data.FINAL_DARK + 0.5, Data.FINAL_DARK + 1.2, t) * (1.0 - smoothstep(Data.FINAL_TITLE - 0.6, Data.FINAL_TITLE, t))
	if a > 0.0:
		Ui.outlined(view, Vector2(320, 170), "%dday" % g.night, Color(Ui.TEXT, a), Ui.BIG, 48)
		Ui.outlined(view, Vector2(320, 194), "D-DAY", Color(Color("d01828"), a), Ui.BOLD, 12)
	if radio_t > 0.0:
		_radio()
	if Save.seen_final:
		_key_hint("Tab", "건너뛰기")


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


## 무전 글자. 날이 갈수록 붉어지고, 25일부터는 가장자리가 번지고, 30일에는 피가 흘러 떨어진다
## 남은 날은 열흘 전부터 조금씩 붉어지고 마지막 날은 핏빛이다
func _dday_color(text: String) -> Color:
	if not text.begins_with("D-"):
		return Ui.GOLD
	var left := 0 if text == "D-DAY" else int(text.trim_prefix("D-"))
	return Ui.TEXT.lerp(Color("d01828"), clampf((11.0 - left) / 11.0, 0.0, 1.0))


func _radio() -> void:
	var shown := radio_text.left(int((radio_all - radio_t) * 18.0))
	var a := minf(1.0, radio_t)
	var turn := clampf((g.night - 6) / 19.0, 0.0, 1.0)
	var col := Color("dcdce4").lerp(Color("ff8a80"), minf(1.0, turn * 2.0)).lerp(Color("e83438"), maxf(0.0, turn * 2.0 - 1.0))
	var at := Vector2(320, 84)
	var wide := Ui.FONT.get_string_size(shown, HORIZONTAL_ALIGNMENT_LEFT, -1, 12).x
	var last := g.night >= Data.LAST_NIGHT
	if g.night >= 25:
		for o in [Vector2(2, 1), Vector2(-2, 1), Vector2(0, 2), Vector2(1, -2), Vector2(-1, 3)]:
			view.draw_string(Ui.FONT, at - Vector2(wide / 2.0, 0) + o, shown, HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color(0.5, 0.0, 0.03, 0.4 * a))
	if last:
		at += Vector2(randf_range(-0.5, 0.5), randf_range(-0.5, 0.5))
	Ui.outlined(view, at, shown, Color(col, a), Ui.FONT, 12)
	if not last:
		return
	# 글자마다 피가 맺혀 길게 흐르다가 방울져 떨어진다
	var more: int = g.boss.stage if g.boss != null else 1
	var gone := radio_all - radio_t
	var step := 11.0 - more * 2.5
	for i in int(wide / step):
		var seed_x := fposmod(sin(i * 91.7) * 437.5, 1.0)
		var seed_t := fposmod(sin(i * 37.3) * 951.1, 1.0)
		var x := roundf(320.0 - wide / 2.0 + (i + seed_x) * step)
		var t := gone - 0.4 - (i * step) / 180.0 - seed_t * 1.2
		if t <= 0.0:
			continue
		var long := minf(t * (5.0 + 6.0 * seed_x), 5.0 + 15.0 * seed_t * (0.7 + 0.3 * more))
		var blood := Color(0.62, 0.02, 0.05, a)
		view.draw_rect(Rect2(x, 85, 1, long), blood)
		view.draw_rect(Rect2(x - 0.5, 84.0 + long, 2, 2.5), blood)
		view.draw_rect(Rect2(x, 84.0 + long, 0.7, 1), Color(1.0, 0.45, 0.45, 0.8 * a))
		var beat := fmod(t + seed_x * 2.0, 1.4 + seed_t)
		if t > 1.4 and beat < 0.75:
			var y := 87.0 + long + 190.0 * beat * beat
			view.draw_rect(Rect2(x - 0.5, y, 2, 3), Color(blood, a * (1.0 - beat / 0.75)))


## 어둠 속에선 놈의 눈만 빛난다
func _eyes() -> void:
	var e := g.boss.part_rect("head").get_center() - g.camera.position + Vector2(320, 180)
	for i in 2:
		view.draw_rect(Rect2(roundf(e.x) - 6 + i * 8, roundf(e.y), 4, 3), Color("ff4040"))


## 아래쪽 칸 하나. 단축키는 왼쪽에 작고 흐리게, 이름은 그 옆에, 남은 수는 오른쪽 끝에 적는다
func _slot(r: Rect2, key: String, text: String, on: bool, col: Color, fill := 0.0, count := "", count_col := Ui.TEXT) -> void:
	view.draw_rect(r, Color("3d3a60") if on else Color("1b1a2b"))
	if fill > 0.0:
		view.draw_rect(Rect2(r.position, Vector2(r.size.x * fill, r.size.y)), Color("3a5a7a") if fill >= 1.0 else Color("28324a"))
	view.draw_rect(r.grow(-0.5), Ui.GOLD if on else Ui.LINE, false, 1.0)
	var x := 5.0
	if key != "":
		view.draw_string(Ui.TINY, r.position + Vector2(3, 7), key, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color("a8a4c4") if on else Color("716d8c"))
		x = Ui.TINY.get_string_size(key, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x + 6.0
	var room := r.size.x - x - 4.0
	if count != "":
		var w := Ui.SMALL.get_string_size(count, HORIZONTAL_ALIGNMENT_LEFT, -1, 10).x
		view.draw_string(Ui.SMALL, r.position + Vector2(r.size.x - w - 4.0, 11), count, HORIZONTAL_ALIGNMENT_LEFT, -1, 10, count_col)
		room -= w + 2.0
	view.draw_string(Ui.SMALL, r.position + Vector2(x, 11), text, HORIZONTAL_ALIGNMENT_LEFT, room, 10, col)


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


## 총마다 다른 조준경. 쏘면 조금 벌어졌다가 돌아온다
const SIGHTS := {"pistol": "cross", "smg": "corners", "bow": "arrow", "shotgun": "ring", "rifle": "chevron", "flame": "cone",
	"sniper": "scope", "tesla": "fork", "breaker": "heavy", "rpg": "blast", "lmg": "corners", "laser": "diamond"}


func _crosshair(p: Player) -> void:
	if g.phase == "over" or g.phase == "dying":
		return
	var mid := (g.input.aim - g.camera.position + Vector2(320, 180)) as Vector2
	var c: Color = {"head": Ui.GOLD, "legs": Color("73ccff"), "body": Color.WHITE}.get(g.hover_part, Color("e6f2ea"))
	if p.running:
		c.a = 0.35
	var w: Dictionary = Data.WEAPONS[p.weapon]
	var kind: String = "melee" if p.melee_out or p.running else SIGHTS[w.base]
	if kind == "blast" and g.hover == null and g.input.aim.y > Data.GROUND:  # 바닥을 겨누면 터질 넓이가 보인다
		view.draw_set_transform(mid, 0.0, Vector2(1.0, 0.55))
		view.draw_arc(Vector2.ZERO, w.blast, 0, TAU, 64, Color(1.0, 0.6, 0.3, 0.4), 1.2, true)
		view.draw_set_transform(Vector2.ZERO)
	view.draw_set_transform(mid, 0.0, Vector2.ONE * (1.0 + 0.3 * pop))
	# 어두운 테두리를 먼저 깔아야 불길이나 하얀 벽 위에서도 보인다
	for pass_no in 2:
		_sight_shape(kind, Color(0.02, 0.02, 0.04, 0.75 * c.a) if pass_no == 0 else c, 1.5 if pass_no == 0 else 0.0)
	view.draw_set_transform(mid)
	if hit_t > 0.0:
		var life := hit_t / (HIT_TIME * (1.6 if hit_kill else 1.0))
		var near := 3.6 if not hit_kill else 4.6
		var far := near + (4.0 if not hit_kill else 6.5)
		var col := Color("ff4a3a") if hit_head else Color.WHITE
		for pass_no in 2:
			for a in 4:
				var dir := Vector2.from_angle(PI / 4.0 + a * PI / 2.0)
				view.draw_line(dir * near, dir * far, Color(0, 0, 0, 0.7 * life) if pass_no == 0 else Color(col, life), 2.6 if pass_no == 0 else 1.3 + 0.5 * float(hit_kill), true)
	if g.aiming >= 0 or g.placing != "":
		view.draw_set_transform(Vector2.ZERO)
		return
	if g.hover != null and not p.melee_out:  # 근거리, 원거리 사격이 먹히는 거리
		var dist := absf(g.hover.x - p.x)
		var bonus := "near" if dist < Data.NEAR_DIST else "far" if dist > Data.FAR_DIST else ""
		if bonus != "" and g.perk(bonus) > 0.0:
			var tip := Color("ffa040") if bonus == "near" else Color("70d0ff")
			for side in [-1, 1]:
				var at := Vector2(side * 15.0, 0)
				var out := Vector2(side * (3.0 if bonus == "far" else -3.0), 0)
				view.draw_polyline(PackedVector2Array([at + Vector2(-out.x * 0.5, -3.0), at + out * 0.5, at + Vector2(-out.x * 0.5, 3.0)]), tip, 1.4, true)
	var ring := [0.0, Ui.GOLD]
	if not p.melee_out and p.reload_t > 0.0:
		ring = [1.0 - p.reload_t / p.reload_total, Ui.GOLD]
	elif not p.melee_out and w.has("heat"):
		ring = [p.heat, Ui.RED if p.overheated else Color("50d8ff")]
	if ring[0] > 0.0:
		view.draw_arc(Vector2.ZERO, 12.5, 0, TAU, 48, Color(0, 0, 0, 0.45), 2.6, true)
		view.draw_arc(Vector2.ZERO, 12.5, -PI / 2, -PI / 2 + TAU * ring[0], 48, ring[1], 1.5, true)
	view.draw_set_transform(Vector2.ZERO)


## 한 획. fat은 테두리로 깔 때 더하는 굵기
func _stroke(a: Vector2, b: Vector2, col: Color, width: float, fat: float) -> void:
	var over := (b - a).normalized() * fat * 0.4
	view.draw_line(a - over, b + over, col, width + fat, true)


func _sight_shape(kind: String, c: Color, fat: float) -> void:
	var soft := Color(c, c.a * 0.7)
	var dot := 0.7 + fat * 0.5
	match kind:
		"cross":
			for i in 4:
				var o := Vector2.from_angle(i * PI / 2.0)
				_stroke(o * 3.4, o * 7.4, c, 1.1, fat)
			view.draw_circle(Vector2.ZERO, dot, c, true, -1.0, true)
		"corners":  # 연사 총: 네 모서리와 짧은 십자
			for i in 4:
				var o := Vector2.from_angle(i * PI / 2.0)
				var s := Vector2.from_angle(PI / 4.0 + i * PI / 2.0).sign() * 6.4
				_stroke(s, s - Vector2(signf(s.x) * 3.0, 0), c, 1.0, fat)
				_stroke(s, s - Vector2(0, signf(s.y) * 3.0), c, 1.0, fat)
				_stroke(o * 2.6, o * 4.4, soft, 0.9, fat)
			view.draw_circle(Vector2.ZERO, dot, c, true, -1.0, true)
		"chevron":  # 소총: 가운데 꺾쇠, 옆 눈금
			_stroke(Vector2(-3.4, 3.8), Vector2.ZERO, c, 1.2, fat)
			_stroke(Vector2(3.4, 3.8), Vector2.ZERO, c, 1.2, fat)
			for side in [-1, 1]:
				_stroke(Vector2(side * 5.0, 0), Vector2(side * 8.8, 0), c, 1.0, fat)
			_stroke(Vector2(0, -5.0), Vector2(0, -8.6), c, 1.0, fat)
			_stroke(Vector2(-1.6, 6.6), Vector2(1.6, 6.6), soft, 0.9, fat)
		"ring":  # 산탄이 퍼지는 넓이
			for i in 4:
				view.draw_arc(Vector2.ZERO, 7.6, i * PI / 2.0 + 0.26, (i + 1) * PI / 2.0 - 0.26, 14, c, 1.2 + fat, true)
				var o := Vector2.from_angle(i * PI / 2.0)
				_stroke(o * 6.4, o * 8.8, soft, 0.9, fat)
			view.draw_circle(Vector2.ZERO, dot + 0.2, c, true, -1.0, true)
		"scope":  # 저격: 가는 십자와 눈금
			for i in 4:
				var o := Vector2.from_angle(i * PI / 2.0)
				_stroke(o * 1.8, o * 11.0, c, 0.7, fat * 0.8)
				_stroke(o * 8.4, o * 11.0, c, 1.5, fat)
				for n in [4.0, 6.2]:
					var t := Vector2(o.y, o.x) * (1.3 if n < 5.0 else 0.9)
					_stroke(o * n - t, o * n + t, soft, 0.6, fat * 0.6)
			view.draw_arc(Vector2.ZERO, 8.6, 0, TAU, 40, soft, 0.6 + fat * 0.7, true)
			view.draw_circle(Vector2.ZERO, 0.5 + fat * 0.4, Color("ff5a48") if fat == 0.0 else c, true, -1.0, true)
		"blast":
			var spin := Time.get_ticks_msec() * 0.0006
			for i in 6:
				view.draw_arc(Vector2.ZERO, 8.2, spin + i * PI / 3.0 + 0.16, spin + (i + 1) * PI / 3.0 - 0.16, 8, c, 1.2 + fat, true)
			for i in 3:
				var o := Vector2.from_angle(PI / 2.0 + i * TAU / 3.0)
				_stroke(o * 3.0, o * 5.6, c, 1.2, fat)
			view.draw_circle(Vector2.ZERO, dot, c, true, -1.0, true)
		"arrow":  # 활: 화살촉과 거리 눈금
			_stroke(Vector2(-2.8, -3.0), Vector2.ZERO, c, 1.1, fat)
			_stroke(Vector2(2.8, -3.0), Vector2.ZERO, c, 1.1, fat)
			_stroke(Vector2(0, 1.6), Vector2(0, 8.4), soft, 0.8, fat)
			for n in 3:
				var half := 3.2 - n * 0.9
				_stroke(Vector2(-half, 3.4 + n * 2.3), Vector2(half, 3.4 + n * 2.3), c, 0.8, fat * 0.8)
		"cone":  # 화염방사기: 넓게 벌어진 괄호
			for side in [0.0, PI]:
				view.draw_arc(Vector2.ZERO, 7.2, side - 0.85, side + 0.85, 14, c, 1.3 + fat, true)
				view.draw_arc(Vector2.ZERO, 4.4, side - 0.5, side + 0.5, 10, soft, 0.9 + fat, true)
			view.draw_circle(Vector2.ZERO, dot, c, true, -1.0, true)
		"fork":  # 테슬라: 세 갈래 전극
			for i in 3:
				var o := Vector2.from_angle(-PI / 2.0 + i * TAU / 3.0)
				var s := Vector2(-o.y, o.x)
				_stroke(o * 3.0, o * 5.2 + s * 1.3, c, 1.0, fat)
				_stroke(o * 5.2 + s * 1.3, o * 6.0 - s * 1.0, c, 1.0, fat)
				_stroke(o * 6.0 - s * 1.0, o * 8.4, c, 1.0, fat)
			view.draw_circle(Vector2.ZERO, dot, c, true, -1.0, true)
		"heavy":  # 브레이커: 굵은 꺾쇠 두 개
			for side in [-1, 1]:
				_stroke(Vector2(side * 7.4, -4.6), Vector2(side * 7.4, 4.6), c, 1.7, fat)
				_stroke(Vector2(side * 7.4, -4.6), Vector2(side * 4.6, -4.6), c, 1.3, fat)
				_stroke(Vector2(side * 7.4, 4.6), Vector2(side * 4.6, 4.6), c, 1.3, fat)
			view.draw_circle(Vector2.ZERO, dot + 0.6, c, true, -1.0, true)
		"diamond":
			for i in 4:
				var a := Vector2.from_angle(i * PI / 2.0) * 7.2
				var b := Vector2.from_angle((i + 1) * PI / 2.0) * 7.2
				_stroke(a.lerp(b, 0.2), a.lerp(b, 0.8), c, 1.0, fat)
				_stroke(a * 1.2, a * 0.8, soft, 0.8, fat)
			view.draw_circle(Vector2.ZERO, dot, c, true, -1.0, true)
		"melee":
			view.draw_circle(Vector2.ZERO, dot + 0.5, c, true, -1.0, true)
			for side in [0.0, PI]:
				view.draw_arc(Vector2.ZERO, 4.2, side - 0.6, side + 0.6, 10, soft, 0.8 + fat * 0.8, true)
