class_name Hud
extends CanvasLayer
## 전투 화면 표시: 체력, 돈, 탄창, 남은 좀비, 조준점, 알림

const DIED := preload("res://art/died.png")

var g: Game
var view := Control.new()
var hurt := 0.0
var hp_lag := 1.0
var hp_seen := 1.0
var hp_wait := 0.0
var boss_lag := 1.0
var boss_seen := 1.0
var boss_wait := 0.0
var ban_title := ""
var ban_sub := ""
var ban_t := 0.0
var ban_cash := ""
var wave_note := ["", ""]
var wave_t := 0.0
var chapter_note := ["", ""]
var chapter_t := 0.0
var radio_all := RADIO_TIME
var lamp_t := 0.0  ## 실험실 등이 막 켜져 화면이 번쩍이는 동안
var radio_text := ""
var radio_t := 0.0
var radio_next: Array[String] = []
var ink := BloodInk.new("")
const BANNER_TIME := 4.6
const WAVE_TIME := 2.4
const CHAPTER_TIME := 3.4
const RADIO_TIME := 10.0
const HIT_TIME := 0.16
var hit_t := 0.0
var hit_head := false
var hit_kill := false
var pop := 0.0  ## 쏠수록 조준경 조각이 벌어진 정도 0~1. 다 벌어지면 약 1.4배다. 탄 퍼짐과는 상관없다
var shot_rest := 0.0
var toast_text := ""
var toast_t := 0.0
var sight := ColorRect.new()
var wounds: Wounds
var tall := 0.0  ## 16:9보다 더 보이는 높이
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
	wounds = Wounds.new(g)
	add_child(wounds)
	fit()
	get_window().size_changed.connect(fit)
	add_child(view)


## 16:9보다 높은 화면에서는 무기 칸을 화면 맨 아래에, 체력과 날짜를 맨 위에 붙인다. 남는 높이는 하늘과 천장으로 보인다
func fit() -> void:
	var more: Vector2 = get_viewport().get_visible_rect().size - Vector2(640, 360)
	tall = maxf(0.0, more.y)
	offset = Vector2(more.x / 2.0, more.y)


## 세상의 자리를 화면 글자와 같은 좌표로 바꾼다
func spot(at: Vector2) -> Vector2:
	return at - g.camera.position + Vector2(320, 180 - tall / 2.0)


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
	wounds.tick(dt)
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
		pop = minf(1.0, pop + clampf(1.7 / float(Data.WEAPONS[g.player.weapon].rate), 0.1, 0.9))
	shot_rest = g.player.rest
	if g.player.shot_t > 0.12:  # 연사하는 동안에는 쌓이고, 손을 떼면 돌아온다
		pop *= exp(-9.0 * dt)
	toast_t = maxf(0.0, toast_t - dt)
	var hp_now := g.player.hp / g.max_hp()
	if hp_now < hp_seen:
		hp_wait = 0.3
	hp_seen = hp_now
	for key in shine:
		shine[key] = maxf(0.0, shine[key] - dt)
	hp_wait = maxf(0.0, hp_wait - dt)
	if hp_wait <= 0.0 or hp_lag < hp_now:  # 깎인 만큼이 잠깐 밝게 남았다가 줄어든다
		hp_lag = move_toward(hp_lag, hp_now, dt * 0.6)
	var boss_now: float = g.boss.hp / g.boss.max_hp if g.boss else 1.0
	if boss_now < boss_seen:
		boss_wait = 0.25
	boss_seen = boss_now
	boss_wait = maxf(0.0, boss_wait - dt)
	if boss_wait <= 0.0 or boss_lag < boss_now:
		boss_lag = boss_now if boss_lag < boss_now else move_toward(boss_lag, boss_now, dt * 0.35)
	visible = g.phase != "shop"
	Input.mouse_mode = Input.MOUSE_MODE_HIDDEN if g.phase in ["fight", "clear", "dying", "final"] and not get_tree().paused else Input.MOUSE_MODE_VISIBLE
	_update_sight()
	view.queue_redraw()


func _exit_tree() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _text(at: Vector2, s: String, col := Ui.TEXT, font: Font = Ui.FONT, size := Ui.SIZE, right := false) -> void:
	if right:
		at.x -= font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	for o in [Vector2(1, 0), Vector2(-1, 0), Vector2(0, 1), Vector2(0, -1), Vector2(1, 1), Vector2(-1, 1)]:  # 밝은 간판 앞에서도 읽히게 두른다
		view.draw_string(font, at + o, s, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color(0.03, 0.03, 0.05, col.a))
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
	var low := p.hp / g.max_hp() <= Wounds.LINE
	if hurt > 0.0:
		for i in 5:
			view.draw_rect(Rect2(i * 5 + 2, i * 5 + 2, 636 - i * 10, 356 - i * 10), Color(0.8, 0.05, 0.1, hurt * 0.5 * (1.0 - i * 0.2)), false, 5.0)

	view.draw_set_transform(Vector2(0, -tall))
	_health(p.hp / g.max_hp(), low)
	_text(Vector2(10, 42), "%d$" % g.dollars, Ui.CASH, Ui.FONT)
	_text(Vector2(20 + Ui.FONT.get_string_size("%d$" % g.dollars, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE).x, 42), "%dG" % Save.gold, Ui.GOLD, Ui.FONT)

	# 밤, 남은 좀비
	_text(Vector2(630, 22), "%d일째 밤" % g.night, Ui.TEXT, Ui.FONT, Ui.SIZE, true)
	if g.wave > 0:
		_text(Vector2(630, 36), "%d / %d 웨이브" % [g.wave, g.wave_n], Ui.TEXT, Ui.FONT, Ui.SIZE, true)
		_text(Vector2(630, 50), "남은 좀비 %d" % (g.to_spawn + g.zombies.size()), Ui.DIM, Ui.FONT, Ui.SIZE, true)
	if g.resting() and g.boss == null:  # 보스 체력 막대와 같은 자리다
		Ui.outlined(view, Vector2(320, 48), "다음 웨이브까지 %d" % ceili(g.rest_t) if g.wave > 0 else "첫 웨이브까지 %d" % ceili(g.rest_t), Ui.TEXT, Ui.FONT, Ui.SIZE)
	if g.boss:
		_boss_bar(g.boss)
	if g.streak >= Data.STREAK_STEP:
		_text(Vector2(630, 63), "연속 처치 %d  달러 +%d%%" % [g.streak, roundi(g.streak_bonus() * 100)], Ui.CASH, Ui.FONT, Ui.SIZE, true)

	view.draw_set_transform(Vector2.ZERO)
	if g.resting():
		_key_hint("Tab", "바로 시작 (%d)" % ceili(g.rest_t))
	elif g.lab != null and g.phase == "fight":
		_key_hint("Tab", "연습장")
	_belt()
	if g.marked != null:
		_mark(g.marked)

	_threats()
	if ban_t > 0.0:
		var a := clampf(ban_t * 2.0, 0.0, 1.0)
		view.draw_rect(Rect2(-120, 92, 880, 56 if ban_cash == "" else 76), Color(0.03, 0.02, 0.06, 0.6 * a))
		Ui.outlined(view, Vector2(320, 122), ban_title, Color(Ui.TEXT, a), Ui.FONT, 16)
		Ui.outlined(view, Vector2(320, 140), ban_sub, Color(_dday_color(ban_sub), a), Ui.FONT, Ui.SIZE)
		if ban_cash != "":
			Ui.outlined(view, Vector2(320, 160), ban_cash, Color(Ui.CASH, a), Ui.FONT, Ui.SIZE)
	elif wave_t > 0.0:
		var a := clampf(minf(wave_t, WAVE_TIME - wave_t + 0.1) * 5.0, 0.0, 1.0)
		Ui.outlined(view, Vector2(320, 122), wave_note[0], Color(Ui.TEXT, a), Ui.FONT, 16)
		Ui.outlined(view, Vector2(320, 140), wave_note[1], Color(Ui.RED if g.boss != null else Ui.GOLD, a), Ui.FONT, Ui.SIZE)
	if radio_t > 0.0:
		_radio()
	if toast_t > 0.0:
		Ui.outlined(view, Vector2(320, 64), toast_text, Color(Ui.GOLD, minf(1.0, toast_t)), Ui.FONT, Ui.SIZE)
	if g.phase == "dying":
		var t := clampf((Data.DYING - g.phase_t - 1.9) / 0.9, 0.0, 1.0)
		view.draw_rect(Ui.FULL, Color(0.02, 0.0, 0.01, 0.75 * t))
		view.draw_texture(DIED, (Vector2(320, 176) - DIED.get_size() / 2.0).round(), Color(1, 1, 1, t))
	if lamp_t > 0.0:  # 탁 켜졌다가 한 번 깜빡인다
		var on := lamp_t > 0.4 or lamp_t < 0.3
		view.draw_rect(Ui.FULL, Color(0.9, 1.0, 0.98, 0.5 * lamp_t) if on else Color(0, 0, 0.01, 0.6))
	if chapter_t > 0.0:
		var a := clampf(chapter_t / 0.9, 0.0, 1.0)
		var in_ := clampf((CHAPTER_TIME - chapter_t - 0.25) * 2.2, 0.0, 1.0)
		view.draw_rect(Ui.FULL, Color(0.01, 0.01, 0.02, a))
		Ui.outlined(view, Vector2(320, 172), chapter_note[0], Color(Ui.TEXT, minf(a, in_)), Ui.FONT, 24)
		Ui.outlined(view, Vector2(320, 200), chapter_note[1], Color(Color("c8404a"), minf(a, clampf(in_ * 2.0 - 1.0, 0.0, 1.0))), Ui.FONT, Ui.SIZE)
		_key_hint("Tab", "건너뛰기", a)
		return
	_crosshair(p)


## 오른쪽 아래의 작은 키 그림과 하는 일
func _key_hint(key: String, text: String, a := 1.0) -> void:
	var w := Ui.FONT.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE).x
	var k := Ui.FONT.get_string_size(key, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE).x + 8.0
	var x := 628.0 - w
	view.draw_rect(Rect2(x - k - 6, 300, k, 15), Color(0.08, 0.075, 0.12, 0.85 * a))
	view.draw_rect(Rect2(x - k - 5.5, 300.5, k - 1, 13), Color(0.72, 0.7, 0.82, a), false, 1.0)
	view.draw_rect(Rect2(x - k - 5, 313, k - 2, 1.5), Color(0.45, 0.43, 0.55, a))
	view.draw_string(Ui.FONT, Vector2(x - k - 2, 311), key, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE, Color(Ui.TEXT, a))
	_text(Vector2(628, 311), text, Color(Ui.TEXT, a), Ui.FONT, Ui.SIZE, true)


## 마지막 밤: 암전에서 밝아지며 제목이 뜨고, 어둑한 실험실에 무전이 흐른다
func _final() -> void:
	var t := g.final_t
	var dark := 1.0 if t < Data.FINAL_DARK else lerpf(1.0, 0.62, smoothstep(Data.FINAL_DARK, Data.FINAL_DARK + 1.8, t))
	view.draw_rect(Ui.FULL, Color(0.0, 0.0, 0.01, dark))
	var a := smoothstep(Data.FINAL_DARK + 0.5, Data.FINAL_DARK + 1.2, t) * (1.0 - smoothstep(Data.FINAL_TITLE - 0.6, Data.FINAL_TITLE, t))
	if a > 0.0:
		Ui.outlined(view, Vector2(320, 170), "%dday" % g.night, Color(Ui.TEXT, a), Ui.FONT, 32)
		Ui.outlined(view, Vector2(320, 194), "D-DAY", Color(Color("d01828"), a), Ui.FONT, Ui.SIZE)
	if radio_t > 0.0:
		_radio()
	if Save.seen_final:
		_key_hint("Tab", "건너뛰기")


## 정전(보스 기술, 특수한 밤)과 안개
func _update_sight() -> void:
	var fog := g.event == "fog" and g.phase == "fight"
	var night_dark := g.event == "dark" and g.phase == "fight"
	var scream := g.boss.scream_t() if g.boss != null else -1.0
	sight.visible = fog or night_dark or g.dark_t > 0.0 or scream >= 0.0
	if not sight.visible:
		return
	var m: ShaderMaterial = sight.material
	m.set_shader_parameter("center", spot(g.player.pivot()) - Ui.FULL.position)
	m.set_shader_parameter("dir", Vector2.from_angle(g.player.aim))
	var boss_dark := g.dark_t > 0.0
	m.set_shader_parameter("amount", clampf(g.dark_t * 3.0, 0.0, 1.0) if boss_dark else 1.0)
	var at := PackedFloat32Array()
	var power := PackedFloat32Array()
	for i in Backdrop.LAMPS.size():
		at.append(spot(Vector2(Backdrop.LAMPS[i], 0)).x - Ui.FULL.position.x)
		power.append(lamp_power(i) if scream >= 0.0 else 0.0)
	m.set_shader_parameter("lamp_x", at)
	m.set_shader_parameter("lamp_on", power)
	m.set_shader_parameter("radius", 270.0 if fog else 130.0)
	m.set_shader_parameter("cone", 0.9 if night_dark else 0.0)
	m.set_shader_parameter("flash", 0.0 if fog else clampf(g.player.recoil / 4.0, 0.0, 0.8))
	m.set_shader_parameter("tint", Color(0.2, 0.22, 0.26, 0.95) if fog else Color(0.0, 0.0, 0.01, 0.96))


## 어둠이 비명을 지르는 동안 등 하나의 밝기 (0~1). 고르지 않게 깜빡이다가 바깥쪽부터 하나씩 나간다
func lamp_power(i: int) -> float:
	var t := g.boss.scream_t() if g.boss != null else -1.0
	if t < 0.0:
		return 1.0
	if t < Zombie.DARK_OUT:
		var on := true
		for q: float in Zombie.DARK_FLICKS:
			if t + (0.012 if i % 3 == 1 else 0.0) >= q:
				on = not on
		return 1.0 if on else 0.16
	var all: Array = Backdrop.LAMPS
	var rank := 0  # 비명을 지르는 놈에게서 먼 등부터
	for x: int in all:
		if absf(x - g.camera.position.x) < 460.0 and absf(x - g.boss.x) > absf(all[i] - g.boss.x):
			rank += 1
	if absf(all[i] - g.camera.position.x) >= 460.0:
		rank = 0
	return 1.0 if t < Zombie.DARK_OUT + 0.12 * (rank + 1) else 0.0


## 남은 날은 열흘 전부터 조금씩 붉어지고 마지막 날은 핏빛이다
func _dday_color(text: String) -> Color:
	if not text.begins_with("D-"):
		return Ui.GOLD
	var left := 0 if text == "D-DAY" else int(text.trim_prefix("D-"))
	return Ui.TEXT.lerp(Color("d01828"), clampf((11.0 - left) / 11.0, 0.0, 1.0))


## 무전 글자. 날이 갈수록 붉어지고, 30일에는 피로 쓴 글자가 되어 흘러내린다
func _radio() -> void:
	var gone := radio_all - radio_t
	var shown := radio_text.left(int(gone * 18.0))
	var a := minf(1.0, radio_t)
	if g.night >= Data.LAST_NIGHT:
		if ink.text != radio_text:
			ink = BloodInk.new(radio_text)
		ink.draw(view, Vector2(320, 84), shown.length(), gone - radio_text.length() / 18.0 - 0.3, a, g.boss.stage if g.boss != null else 1)
		return
	var turn := clampf((g.night - 6) / 19.0, 0.0, 1.0)
	var col := Color("dcdce4").lerp(Color("ff8a80"), minf(1.0, turn * 2.0)).lerp(Color("e83438"), maxf(0.0, turn * 2.0 - 1.0))
	Ui.outlined(view, Vector2(320, 84), shown, Color(col, a), Ui.FONT, Ui.SIZE)


## 어둠 속에선 놈의 눈만 빛난다
func _eyes() -> void:
	var z := g.boss
	if z.sheet() != "boss20":
		return
	var warn := []
	if z.drilling():
		warn = [z.slam_at, Data.DIVE_RADIUS]
	if warn.size():  # 어둠 속에서도 떨어지거나 솟을 자리는 보인다
		var at := spot(Vector2(warn[0].x, Data.GROUND + warn[0].y)).round()
		var beat := 0.55 + 0.35 * sin(z.timer * 26.0)
		view.draw_set_transform(at, 0.0, Vector2(1.0, 1.0 / 1.5))
		view.draw_circle(Vector2.ZERO, warn[1], Color(0.55, 0.04, 0.05, 0.32))
		view.draw_arc(Vector2.ZERO, warn[1], 0.0, TAU, 40, Color(0.95, 0.16, 0.12, beat), 1.5)
		view.draw_set_transform(Vector2(0, -tall))
	if z.under():
		return
	var all: Array = Hitbox.EYES.boss20
	var two: Array = all[mini(z.frame(), all.size() - 1)]
	for i in 2:
		var e: Vector2 = two[i]
		if z.y - Data.GROUND + e.y > -4.0:
			continue
		var at := spot(Vector2(z.x + e.x * z.face, z.y + z.d + e.y)).round()
		if i == 0:
			view.draw_rect(Rect2(at + Vector2(-2, -1), Vector2(5, 3)), Color("8c120e"))
			view.draw_rect(Rect2(at + Vector2(-1, -2), Vector2(3, 5)), Color("8c120e"))
			view.draw_rect(Rect2(at + Vector2(-1, -1), Vector2(3, 3)), Color("ff3a20"))
			view.draw_rect(Rect2(at, Vector2(1, 1)), Color("ffd8a0"))
		else:
			view.draw_rect(Rect2(at + Vector2(-1, -1), Vector2(2, 2)), Color("e02818"))


## 비스듬히 잘린 막대의 0~1 구간
func _lean(r: Rect2, from: float, to: float) -> PackedVector2Array:
	var s := r.size.y * 0.5
	var x0 := r.position.x + (r.size.x - s) * from
	var x1 := r.position.x + (r.size.x - s) * to
	return PackedVector2Array([Vector2(x0 + s, r.position.y), Vector2(x1 + s, r.position.y), Vector2(x1, r.end.y), Vector2(x0, r.end.y)])


const FRAME := preload("res://art/hp_frame.png")
const BLOOD := preload("res://art/hp_blood.png")
const DOT := 8.0  ## 두 그림은 논리 한 칸이 8점이다
const FULL_WINDOW := 152.0  ## 쇠틀 그림에서 피가 차는 창의 폭
const FLOW := 64.0  ## 피 무늬가 되풀이되는 폭


## 체력: 양끝이 비스듬한 낡은 쇠틀 안에 피가 차 있다. 잃은 만큼은 밝게 남았다가 줄어든다. 최대 체력이 늘면 틀도 조금 길어진다
func _health(k: float, low: bool) -> void:
	var wide := roundf(126.0 * clampf(g.max_hp() / float(Data.PLAYER.hp), 0.85, 1.2))
	var at := Vector2(8, 6)
	# 창은 아랫변이 틀의 아랫변에서 4칸 위라, 그만큼 오른쪽으로 기울어 시작한다
	var r := Rect2(at + Vector2(5, 4), Vector2(wide + 5.5, 11))
	view.draw_colored_polygon(_lean(r.grow(0.5), 0, 1), Color("0d0709"))
	if hp_lag > k:
		var lost := maxf(0.0, k)
		view.draw_colored_polygon(_lean(r, lost, hp_lag), Color("e8a860"))
		var half := _lean(Rect2(r.position + Vector2(2.5, 0), Vector2(r.size.x - 2.5, 6)), lost, hp_lag)
		view.draw_colored_polygon(half, Color("ffe6b4"))
	if k > 0.004:
		var pts := _lean(r, 0, k)
		var shift := roundf(fmod(Time.get_ticks_msec() * 0.004, FLOW) * 2.0) / 2.0
		var uv := PackedVector2Array()
		for p in pts:
			uv.append(Vector2((p.x - r.position.x + FLOW - shift) * DOT / BLOOD.get_width(), (p.y - r.position.y) / 11.0))
		var beat := wounds.beat * 0.55 if low else 0.0
		view.draw_colored_polygon(pts, Color(1.0 + beat, 1.0 + beat * 0.6, 1.0 + beat * 0.6), uv, BLOOD)
		if k < 0.995:  # 피가 찬 끝
			view.draw_line(pts[1], pts[2], Color("ff9a86"), 1.0)
	for i in range(1, 10):
		var tick := _lean(r, 0.0, i / 10.0)
		view.draw_line(tick[1].lerp(tick[2], 0.6 if i != 5 else 0.0), tick[2], Color(0.05, 0.01, 0.02, 0.6), 1.0)
	# 쇠틀 그림은 가장 긴 폭으로 그려 두고 가운데를 잘라 맞춘다
	var cut := FULL_WINDOW - wide
	var left := 60.0
	view.draw_texture_rect_region(FRAME, Rect2(at, Vector2(left, 19)), Rect2(0, 0, left * DOT, 19 * DOT))
	var rest := FRAME.get_width() / DOT - left - cut
	view.draw_texture_rect_region(FRAME, Rect2(at + Vector2(left, 0), Vector2(rest, 19)), Rect2((left + cut) * DOT, 0, rest * DOT, 19 * DOT))
	var text := g.hp_text()
	var mid := at.x + 3.0 + wide + 4.0 + 19.0 + 5.0
	_text(Vector2(roundf(mid - Ui.FONT.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE).x / 2.0), at.y + 15), text, Ui.RED if low else Ui.TEXT, Ui.FONT)
	for i in g.guard:  # 보호막이 남은 수
		view.draw_colored_polygon(_lean(Rect2(9.5 + i * 11, 26, 10, 3), 0, 1), Data.GUARD_COLORS[mini(g.guard, 4) - 1])


const BOSS_WIDE := 264.0
const BOSS_FRAME := [preload("res://art/boss_frame.png"), preload("res://art/boss_frame3.png")]
const BOSS_BROKEN := [preload("res://art/boss_broken1.png"), preload("res://art/boss_broken2.png")]


## 보스 체력. 주인공 것과 같은 쇠틀이고, 의사는 세 구간으로 나뉘어 단계가 끝난 구간이 깨진다
func _boss_bar(z: Zombie) -> void:
	var at := Vector2(320.0 - roundf((BOSS_WIDE + 15.0) / 2.0), 27)
	var k := maxf(0.0, z.hp / z.max_hp)
	var r := Rect2(at + Vector2(5, 4), Vector2(BOSS_WIDE + 5.5, 11))
	view.draw_colored_polygon(_lean(r.grow(0.5), 0, 1), Color("0d0709"))
	if boss_lag > k:
		view.draw_colored_polygon(_lean(r, k, boss_lag), Color("e8a860"))
		view.draw_colored_polygon(_lean(Rect2(r.position + Vector2(2.5, 0), Vector2(r.size.x - 2.5, 6)), k, boss_lag), Color("ffe6b4"))
	if k > 0.002:
		var pts := _lean(r, 0, k)
		var shift := roundf(fmod(Time.get_ticks_msec() * 0.004, FLOW) * 2.0) / 2.0
		var uv := PackedVector2Array()
		for p in pts:
			uv.append(Vector2((p.x - r.position.x + FLOW - shift) * DOT / BLOOD.get_width(), (p.y - r.position.y) / 11.0))
		view.draw_colored_polygon(pts, Color(0.86, 0.8, 0.84), uv, BLOOD)
		if k < 0.997:
			view.draw_line(pts[1], pts[2], Color("ff9a86"), 1.0)
	var phases := z.type == "final"
	var frame: Texture2D = BOSS_FRAME[int(phases)]
	var size := frame.get_size() / DOT
	view.draw_texture_rect(frame, Rect2(at, size), false)
	if phases:
		for i in z.stage - 1:
			view.draw_texture_rect(BOSS_BROKEN[i], Rect2(at, size), false)
	Ui.outlined(view, Vector2(320, 23), Data.FINAL_NAMES[z.stage - 1] if phases else Data.BOSS_NAMES.get(g.night, ""), Color("f0c8c4"), Ui.FONT, Ui.SIZE)


const BELT := 328.0  ## 아래 칸들의 윗변
const TALL := 29.0


## 아래쪽 줄: 총 둘, 근접, 액티브 둘, 구르기, 동료, 오른쪽 끝에 설치물 셋
func _belt() -> void:
	var p := g.player
	for i in 2:
		var id: String = g.slots[i]
		var r := Rect2(12 + i * 92, BELT, 90, TALL)
		if id == "":
			_hole(r, str(i + 1))
			continue
		var on := id == p.weapon and not p.melee_out
		var hot: bool = Data.WEAPONS[id].has("heat")
		var n := int(p.ammo[id])
		var full := g.mag_size(id)
		var col := Ui.TEXT if hot else Ui.RED if n == 0 else Ui.HOT if n <= full * 0.25 and full > 4 else Ui.TEXT
		var load := on and p.reload_t > 0.0
		var fill := 0.0
		var tone := Color("c8741e")
		var cells := 0
		if load:
			fill = 1.0 - p.reload_t / p.reload_total
			if Data.WEAPONS[id].has("shell"):  # 한 발 넣을 때마다 한 칸씩 찬다
				fill = (n + fill) / full
				cells = full if full <= 14 else 0
		elif hot:  # 달아오를수록 어두운 붉은색에서 주황으로
			fill = p.heat if on or p.heat > 0.02 else 0.0
			tone = Color("7a1a1c").lerp(Color("ff7a2a"), p.heat * p.heat)
		_slot(r, str(i + 1), Data.WEAPONS[id].name, on, Ui.TEXT, minf(fill, 0.999), "%d%%" % roundi(p.heat * 100) if hot else str(n), col, id, tone, 0.55 if load else 0.0, cells)
		if hot and p.overheated:
			var blink := 0.5 + 0.5 * sin(g.time_played * 16.0)
			Plate.outline(view.get_canvas_item(), Plate.shape(r, Plate.cut(r)), Color(1.0, 0.16, 0.12, blink), 1.6)
	if g.melee_id == "":
		_hole(Rect2(196, BELT, 90, TALL), "3")
	else:
		_slot(Rect2(196, BELT, 90, TALL), "3", g.melee().name, p.melee_out, Ui.TEXT, 0.0, "", Ui.TEXT, g.melee_id)
	for i in 2:
		var r := Rect2(290 + i * 73, BELT, 71, TALL)
		var key := "Q" if i == 0 else "E"
		if i >= g.actives.size():
			_hole(r, key)
			continue
		var a := g.actives[i]
		var spent: bool = a.id == "aid" and g.aid_left(a) <= 0
		var count := str(g.aid_left(a)) if a.id == "aid" else str(ceili(a.cd)) if a.cd > 0.0 else ""
		_slot(r, key, Data.ACTIVES[a.id].name, g.active_on(a.id) or g.aiming == i, Ui.TEXT if a.cd <= 0.0 and not spent else Ui.DIM, 0.0 if spent else 1.0 - a.cd / g.active_cd(a.id), count)
	if g.turning >= 0 and g.turn_t > 0.12:  # 갈아 끼우는 동안 다음에 들어올 것들이 칸 위에 뜬다
		var n := g.actives.size() - 2
		for i in n:
			var r := Rect2(290 + g.turning * 73, BELT - 3 - (i + 1) * 17, 71, 16)
			Plate.paint(view.get_canvas_item(), r, Color(0.13, 0.14, 0.17, 0.92 if i == 0 else 0.7), Ui.HOT if i == 0 else Color("5c636d"))
			var name: String = Data.ACTIVES[g.actives[2 + i].id].name
			_text(Vector2(roundf(r.get_center().x - Ui.FONT.get_string_size(name, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE).x / 2.0), r.position.y + 11.0), name, Ui.TEXT if i == 0 else Ui.DIM, Ui.FONT, Ui.SIZE)
	var x := 437.0
	if g.gear.has("roll"):
		_slot(Rect2(x, BELT, 32, TALL), "Ctrl", "", false, Ui.TEXT, 1.0 - p.dash_cd / Data.PLAYER.dash_cd, "", Ui.TEXT, "roll")
		x += 34.0
	if g.pet != null:
		var fill := 1.0
		var count := ""
		if g.pet.id == "survivor":
			fill = g.pet.hp / Data.ALLY_HP
			count = "%d%%" % ceili(fill * 100.0)
		elif g.pet.id == "boar":
			fill = 1.0 - g.pet.cd / Data.BOAR_CD
		_slot(Rect2(x, BELT, 46, TALL), "", "", false, Ui.TEXT if fill > 0.0 else Ui.RED, fill, count, Ui.TEXT if fill > 0.3 else Ui.RED, "" if g.pet.id == "survivor" else g.pet.id)
		if g.pet.id == "survivor":
			_portrait(Rect2(x, BELT, 46, TALL), fill)
	for i in Data.PLACE_ORDER.size():
		var id: String = Data.PLACE_ORDER[i]
		var r := Rect2(520 + i * 37, BELT, 35, TALL)
		var n := int(g.kit.get(id, 0))
		if n > 0:
			_supply(r, str(i + 4), id, n)
		else:
			_hole(r, str(i + 4))


## 설치물 칸: 그림은 한가운데, 단축키는 왼쪽 위, 남은 수는 오른쪽 아래에 작게
func _supply(r: Rect2, key: String, id: String, n: int) -> void:
	var on := g.placing == id
	_slot(r, "", "", on, Ui.TEXT)
	_art(id, Rect2(r.position + Vector2(5, 6), r.size - Vector2(10, 11)), 1.0 if on else 0.85)
	var width := Ui.FONT.get_string_size(str(n), HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE).x
	for w: Array in [[key, Vector2(r.position.x + 5.0, r.position.y + 11.0), Color("ffd9a8") if on else Color("8f959f")], [str(n), Vector2(r.end.x - width - 5.0, r.end.y - 3.0), Ui.TEXT]]:
		view.draw_string_outline(Ui.FONT, w[1], w[0], HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE, 3, Color("14101c"))
		view.draw_string(Ui.FONT, w[1], w[0], HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE, w[2])


## 생존자의 얼굴과 어깨. 체력이 줄수록 피가 늘고, 쓰러지면 잿빛이다
func _portrait(r: Rect2, hp: float) -> void:
	var s := Art.info("survivor")
	var q: PackedInt32Array = s.cells
	var k: int = (Hitbox.SETS.survivor.bare + Hitbox.SETS.survivor.idle) * 6
	var from := Vector2(q[k], q[k + 1])
	var size := Vector2(q[k + 2], 22)
	var at := (r.position + Vector2(12.0 - size.x / 2.0, r.size.y - 1.0 - size.y)).round()
	view.draw_texture_rect_region(s.tex, Rect2(at, size), Rect2(from, size), Color(0.42, 0.44, 0.48) if hp <= 0.0 else Color.WHITE)
	if hp > 0.0:
		var spots := [[7, 8, 1, 3], [8, 11, 2, 1], [5, 15, 3, 2], [10, 7, 1, 2], [4, 17, 1, 3], [9, 16, 2, 3]]
		for i in int((1.0 - hp) * 7.9):
			if i < spots.size():
				var b: Array = spots[i]
				view.draw_rect(Rect2(at + Vector2(b[0], b[1]), Vector2(b[2], b[3])), Color("8a1820") if i % 2 else Color("b02028"))


## 빈 칸은 흐린 윤곽과 단축키만 보인다
func _hole(r: Rect2, key: String) -> void:
	var to := view.get_canvas_item()
	var pts := Plate.shape(r, Plate.cut(r))
	Plate.fill(to, pts, r, Color(0.09, 0.1, 0.115, 0.55), Color(0.05, 0.055, 0.065, 0.55))
	Plate.outline(to, pts, Color(0.42, 0.45, 0.5, 0.4), 0.8)
	view.draw_string(Ui.FONT, Vector2(r.position.x + 6.0, r.end.y - 4.0), key, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE, Color(0.6, 0.63, 0.68, 0.55))


## 아래쪽 칸 하나. 윗줄은 이름, 아랫줄은 단축키, 그림, 남은 수. 이름은 길이와 상관없이 같은 글씨다
var filled := {}  ## 칸마다 바로 전에 차 있던 정도
var shine := {}  ## 막 다 찬 칸의 반짝임이 남은 시간


## 칸 모양 그대로 왼쪽에서 오른쪽으로 찬다. 끝은 도트로 울퉁불퉁하고, 아직 안 찬 쪽은 shade 만큼 어둡다
## cells: 한 발씩 넣는 총은 그만큼 칸이 나뉜다
func _pour(r: Rect2, fill: float, col: Color, shade := 0.55, cells := 0) -> void:
	var in_ := r.grow(-1.0)
	var pts := Plate.shape(in_, Plate.cut(r))
	var x := in_.position.x + in_.size.x * fill
	var edge := PackedVector2Array()  # 채워진 쪽의 끝선 (위에서 아래로)
	var rows := ceili(in_.size.y / 2.0)
	for i in rows:
		var bump: float = x + [0.0, 1.5, 0.5, 2.0, 1.0, 0.0, 1.5][(i * 3 + int(g.time_played * 7.0)) % 7] - 1.0
		edge.append(Vector2(bump, in_.position.y + i * 2.0))
		edge.append(Vector2(bump, minf(in_.end.y, in_.position.y + (i + 1) * 2.0)))
	var back := edge.duplicate()
	back.reverse()
	var full := PackedVector2Array([in_.position - Vector2(2, 0)]) + edge + PackedVector2Array([Vector2(in_.position.x - 2.0, in_.end.y)])
	var rest := PackedVector2Array([Vector2(in_.end.x + 3.0, in_.position.y), Vector2(in_.end.x + 3.0, in_.end.y)]) + back
	for cut in Geometry2D.intersect_polygons(pts, full):
		view.draw_colored_polygon(cut, Color(col, 0.55))
	if shade > 0.0:
		for cut in Geometry2D.intersect_polygons(pts, rest):
			view.draw_colored_polygon(cut, Color(0.02, 0.02, 0.03, shade))
	for i in rows:  # 밝은 끝선
		var at := edge[i * 2]
		if Geometry2D.is_point_in_polygon(at + Vector2(-1.0, 1.0), pts):
			view.draw_rect(Rect2(at.x - 1.0, at.y, 1.0, edge[i * 2 + 1].y - at.y), Color(col.lightened(0.45), 0.9))
	for i in range(1, cells):
		var cx := in_.position.x + in_.size.x * i / cells
		view.draw_rect(Rect2(cx, in_.position.y + 2.0, 0.6, in_.size.y - 4.0), Color(0.02, 0.02, 0.03, 0.55))


func _slot(r: Rect2, key: String, text: String, on: bool, col: Color, fill := 0.0, count := "", count_col := Ui.TEXT, art := "", fill_col := Color("5c6672"), shade := 0.55, cells := 0) -> void:
	var to := view.get_canvas_item()
	var line := r.end.y - 4.0
	Plate.paint(to, r, Color("4a4238") if on else Color("282c32"), Ui.HOT if on else Color("5a616b"), false, false, 99.0, int(r.position.x))
	if fill > 0.0 and fill < 1.0:
		_pour(r, fill, fill_col, shade, cells)
	if key != "":  # 쿨타임이나 장전이 막 끝나면 테두리가 한 번 반짝인다
		var was := float(filled.get(key, 1.0))
		if fill >= 1.0 and was > 0.0 and was < 1.0 or fill == 0.0 and was > 0.9 and was < 1.0:
			shine[key] = 0.4
		filled[key] = fill
		var glint: float = shine.get(key, 0.0)
		if glint > 0.0:
			var pts := Plate.shape(r, Plate.cut(r))
			view.draw_colored_polygon(pts, Color(1.0, 0.93, 0.75, 0.35 * glint / 0.4))
			Plate.outline(to, pts, Color(1.0, 0.95, 0.8, glint / 0.4), 1.6)
	var x := r.position.x + 6.0
	var bright := 1.0 if on else 0.85
	if art != "":
		if text != "":
			_art(art, Rect2(x + 9.0, r.position.y + 15.0, 34.0 if count != "" else 48.0, 11.0), bright)
		else:
			if key == "" and count == "":  # 동료는 칸 한가운데
				_art(art, r.grow(-3.0), bright)
				return
			var left := 14.0 if key == "" else r.size.x - 11.0 if count == "" else 15.0
			_art(art, Rect2(x, r.position.y + (2.5 if key != "" else 3.0), left, 11.5 if key != "" else 21.0), bright)
	if key != "":
		view.draw_string(Ui.FONT, Vector2(x, line), key, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE, Color("ffd9a8") if on else Color("8f959f"))
	var width := 0.0
	if count != "":
		# 자릿수가 바뀌어도 글자 크기와 밑선은 그대로다
		width = Ui.FONT.get_string_size(count, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE).x + 2.0
		view.draw_string(Ui.FONT, Vector2(r.end.x - width - 4.0, r.position.y + 19.0 if key == "" else line), count, HORIZONTAL_ALIGNMENT_LEFT, -1, Ui.SIZE, count_col)
	if text != "":
		view.draw_string(Ui.FONT, Vector2(r.position.x + 7.0, r.position.y + 14.0), text, HORIZONTAL_ALIGNMENT_LEFT, r.size.x - 10.0, Ui.SIZE, col)


## 물건 그림을 칸 안에 꽉 차게 그린다. 무기는 손에 든 것과 같은 누운 그림을 쓴다
func _art(id: String, r: Rect2, bright: float) -> void:
	var sheet := "items"
	var k: int = Hitbox.ITEMS.find(id) * 6
	if k < 0 or id.begins_with("shield"):  # 방패는 손에 들면 옆면만 보인다
		sheet = "icons"
		k = Hitbox.ICONS.find(id) * 6
	if k < 0:
		return
	var s := Art.info(sheet)
	var q: PackedInt32Array = s.cells
	var size := Vector2(q[k + 2], q[k + 3])
	var zoom := minf(minf(r.size.x / size.x, r.size.y / size.y), 1.0)
	var at := r.position + (r.size - size * zoom) / 2.0
	view.draw_texture_rect_region(s.tex, Rect2(at, size * zoom), Rect2(q[k], q[k + 1], size.x, size.y), Color(bright, bright, bright))


## 부엉이의 표시: 머리 위에 뜬 발톱 자국 세 줄. 찍힐 때 크게 튀어 오르고, 그 뒤로 1초마다 한 번 번뜩인다
const CLAW: Array[String] = [".........3.......", ".........3....3..", "....3...231...231", "....231.231..231.", "...231..231..231.", "...231..231..231.", "..231..231..31...", "..31...31...31...", "..31...31..31....", ".21....31..2.....", ".2....21...2.....", "2.....2...2......", "......2..........", ".....2..........."]
const CLAW_TONES := [Color("b83414"), Color("ff8a24"), Color("ffe08a")]


func _mark(z: Zombie) -> void:
	var head := z.part_rect("head")
	var at := spot(Vector2(head.get_center().x, head.position.y))
	var pop := clampf(g.mark_t / 0.22, 0.0, 1.0)
	if Bars.seen(z, g) and not z.bar_full:  # 체력 막대가 떠 있으면 그 위로 비켜 선다
		at.y -= 3.0 + maxf(0.0, z.bar_row) * Bars.STEP
	at = (at + Vector2(-8.0, -21.0 + sin(g.time_played * 3.0) - 9.0 * sin(pop * PI))).round()
	var gleam := fmod(g.mark_t, 1.0) * 60.0 - 6.0  # 위에서 아래로 훑는 빛
	for pass_ in 2:
		for y in CLAW.size():
			for x in CLAW[y].length():
				var tone: int = CLAW[y].unicode_at(x) - 49
				if tone < 0:
					continue
				if pass_ == 0:
					view.draw_rect(Rect2(at + Vector2(x - 1, y - 1), Vector2(3, 3)), Color("14101c"))
				else:
					var hot := pop < 1.0 or absf(y - gleam) < 2.0
					view.draw_rect(Rect2(at + Vector2(x, y), Vector2.ONE), Color("fff6d8") if hot and tone > 0 else CLAW_TONES[mini(2, tone + int(hot))])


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
			Ui.outlined(view, Vector2(x + 17 * d, 276), str(side[0]), Ui.RED, Ui.FONT, Ui.SIZE)


## 총마다 다른 조준경. 쏘면 조금 벌어졌다가 돌아온다
const SIGHTS := {"pistol": "cross", "smg": "corners", "bow": "arrow", "shotgun": "ring", "rifle": "chevron", "flame": "cone",
	"sniper": "scope", "tesla": "fork", "breaker": "heavy", "rpg": "blast", "lmg": "corners", "laser": "diamond"}
const SIGHT := preload("res://art/sight.png")  ## tools/gen_sight.py. 가로는 벌어진 정도, 세로는 모양
const SIGHT_ROWS := ["cross", "corners", "arrow", "ring", "chevron", "cone", "scope", "fork", "heavy", "blast", "diamond", "melee"]
const SIGHT_CELL := 53.0
const SIGHT_STEPS := 7


func _crosshair(p: Player) -> void:
	if g.phase == "over" or g.phase == "dying":
		return
	var mid := spot(g.input.aim)
	var c: Color = {"head": Ui.GOLD, "legs": Color("73ccff"), "body": Color.WHITE}.get(g.hover_part, Color("e6f2ea"))
	if p.running:
		c.a = 0.35
	var w: Dictionary = Data.WEAPONS[p.weapon]
	var kind: String = "melee" if p.melee_out or p.running else SIGHTS[w.base]
	view.draw_set_transform(mid)
	var row := SIGHT_ROWS.find(kind)
	var step := clampi(roundi(pop * (SIGHT_STEPS - 1)), 0, SIGHT_STEPS - 1)
	var part: bool = g.hover_part in ["head", "legs"]
	view.draw_texture_rect_region(SIGHT, Rect2(-Vector2.ONE * SIGHT_CELL / 4.0, Vector2.ONE * SIGHT_CELL / 2.0),
		Rect2(Vector2(step, row) * SIGHT_CELL * 4.0, Vector2.ONE * SIGHT_CELL * 4.0), Color(Color.WHITE.lerp(c, 0.7) if part else Color.WHITE, c.a))
	if not kind in ["arrow", "chevron"]:
		view.draw_rect(Rect2(-1.25, -1.25, 2.5, 2.5), Color(0.05, 0.05, 0.07, 0.9 * c.a))
		view.draw_rect(Rect2(-0.75, -0.75, 1.5, 1.5), c if part else Color(Color("ff5a40"), c.a))
	if hit_t > 0.0:
		var life := hit_t / (HIT_TIME * (1.6 if hit_kill else 1.0))
		var near := 5 if not hit_kill else 6
		var far := near + (4 if not hit_kill else 7)
		var col := Color("ff4a3a") if hit_head else Color("f4efe0")
		for pass_no in 2:
			for n in range(near, far):  # 비스듬한 X도 반 칸짜리 점으로 찍는다
				for sx in [-1, 1]:
					for sy in [-1, 1]:
						_half(Vector2(sx * n, sy * n) * 0.5, Color(0, 0, 0, 0.7 * life) if pass_no == 0 else Color(col, life), (3.0 if pass_no == 0 else 1.0) + float(hit_kill))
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
				for pass_no in 2:
					for n in range(-5, 6):
						_half(at + Vector2(signf(out.x) * (1.5 - absf(n) * 0.5), n * 0.5), Color(0.05, 0.05, 0.07, 0.8) if pass_no == 0 else tip, 4.0 if pass_no == 0 else 2.0)
	var ring := [0.0, Ui.GOLD]
	if not p.melee_out and p.reload_t > 0.0:
		ring = [1.0 - p.reload_t / p.reload_total, Ui.GOLD]
	elif not p.melee_out and w.has("heat"):
		ring = [p.heat, Ui.RED if p.overheated else Color("50d8ff")]
	if ring[0] > 0.0:
		view.draw_arc(Vector2.ZERO, 12.5, 0.0, TAU, 64, Color(0, 0, 0, 0.45), 2.6, true)
		view.draw_arc(Vector2.ZERO, 12.5, -PI / 2.0, -PI / 2.0 + TAU * minf(ring[0], 1.0), 64, ring[1], 1.5, true)
	view.draw_set_transform(Vector2.ZERO)


## 반 칸 자리에 맞춰 찍는 점. n은 반 칸 몇 개 넓이인가
func _half(at: Vector2, c: Color, n: float) -> void:
	var a := ((at - Vector2.ONE * n * 0.25) * 2.0).round() * 0.5
	view.draw_rect(Rect2(a, Vector2.ONE * n * 0.5), c)
