class_name Hud
extends CanvasLayer
## 전투 화면 표시: 체력, 돈, 탄창, 남은 좀비, 조준점, 알림

var g: Game
var view := Control.new()
var hurt := 0.0
var hp_lag := 1.0
var hp_seen := 1.0
var hp_wait := 0.0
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
		pop = minf(1.0, pop + 0.7)
	shot_rest = g.player.rest
	pop *= exp(-11.0 * dt)
	toast_t = maxf(0.0, toast_t - dt)
	var hp_now := g.player.hp / g.max_hp()
	if hp_now < hp_seen:
		hp_wait = 0.3
	hp_seen = hp_now
	hp_wait = maxf(0.0, hp_wait - dt)
	if hp_wait <= 0.0 or hp_lag < hp_now:  # 깎인 만큼이 잠깐 밝게 남았다가 줄어든다
		hp_lag = move_toward(hp_lag, hp_now, dt * 0.6)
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
	var low := p.hp / g.max_hp() <= Wounds.LINE
	if hurt > 0.0:
		for i in 5:
			view.draw_rect(Rect2(i * 5 + 2, i * 5 + 2, 636 - i * 10, 356 - i * 10), Color(0.8, 0.05, 0.1, hurt * 0.5 * (1.0 - i * 0.2)), false, 5.0)

	view.draw_set_transform(Vector2(0, -tall))
	_health(p.hp / g.max_hp(), low)
	_text(Vector2(10, 40), "%d$" % g.dollars, Ui.CASH, Ui.BOLD)
	_text(Vector2(20 + Ui.BOLD.get_string_size("%d$" % g.dollars, HORIZONTAL_ALIGNMENT_LEFT, -1, 12).x, 40), "%dG" % Save.gold, Ui.GOLD, Ui.BOLD)

	# 밤, 남은 좀비
	_text(Vector2(630, 22), "%d일째 밤" % g.night, Ui.TEXT, Ui.BOLD, 12, true)
	if g.wave > 0:
		_text(Vector2(630, 38), "%d / %d 웨이브" % [g.wave, g.wave_n], Ui.TEXT, Ui.FONT, 12, true)
		_text(Vector2(630, 54), "남은 좀비 %d" % (g.to_spawn + g.zombies.size()), Ui.DIM, Ui.FONT, 12, true)
	if g.resting():
		Ui.outlined(view, Vector2(320, 48), "다음 웨이브까지 %d" % ceili(g.rest_t) if g.wave > 0 else "첫 웨이브까지 %d" % ceili(g.rest_t), Ui.TEXT, Ui.BOLD, 12)
	if g.boss:
		var bar := Rect2(200, 29, 240, 7)
		var edge := _lean(bar.grow_individual(2.6, 1.5, 2.6, 1.5), 0, 1)
		view.draw_colored_polygon(edge, Color("17191d"))
		Plate.outline(view.get_canvas_item(), edge, Color("666d77"), 0.8)
		if g.boss.hp > 0.0:
			Plate.fill(view.get_canvas_item(), _lean(bar, 0, g.boss.hp / g.boss.max_hp), bar, Color("c0303c"), Color("5e0c1a"))
		Ui.outlined(view, Vector2(320, 24), Data.FINAL_NAMES[g.boss.stage - 1] if g.boss.type == "final" else Data.BOSS_NAMES.get(g.night, ""), Color("f0c8c4"), Ui.BOLD, 12)

	if g.boss and g.boss.type == "final":
		for i in [1, 2]:
			view.draw_rect(Rect2(200 + i * 80, 28.5, 1, 8), Color("f0c8c4"))
	if g.streak >= Data.STREAK_STEP:
		_text(Vector2(630, 70), "연속 처치 %d  달러 +%d%%" % [g.streak, roundi(g.streak_bonus() * 100)], Ui.CASH, Ui.FONT, 12, true)

	view.draw_set_transform(Vector2.ZERO)
	if g.resting():
		_key_hint("Tab", "바로 시작 (%d)" % ceili(g.rest_t))
	_belt()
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
	m.set_shader_parameter("center", spot(g.player.pivot()) - Ui.FULL.position)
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
	var e := spot(g.boss.part_rect("head").get_center())
	for i in 2:
		view.draw_rect(Rect2(roundf(e.x) - 6 + i * 8, roundf(e.y), 4, 3), Color("ff4040"))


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
	_text(Vector2(roundf(mid - Ui.BOLD.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 12).x / 2.0), at.y + 15), text, Ui.RED if low else Ui.TEXT, Ui.BOLD)
	for i in g.guard:  # 보호막이 남은 수
		view.draw_colored_polygon(_lean(Rect2(9.5 + i * 11, 26, 10, 3), 0, 1), Data.GUARD_COLORS[mini(g.guard, 4) - 1])


const BELT := 329.0  ## 아래 칸들의 윗변
const TALL := 27.0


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
		var col := Ui.RED if (hot and p.overheated or n == 0) else Ui.HOT if n <= full * 0.25 and full > 4 else Ui.TEXT
		var load := on and p.reload_t > 0.0
		_slot(r, str(i + 1), Data.WEAPONS[id].name, on, Ui.TEXT, 1.0 - p.reload_t / p.reload_total if load else p.heat if hot and on else 0.0,
			"%d%%" % roundi(p.heat * 100) if hot else str(n), col, id, Color("7a4a1c") if load else Color("7a2620"))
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
		_slot(Rect2(x, BELT, 46, TALL), "", "", false, Ui.TEXT if fill > 0.0 else Ui.RED, fill, count, Ui.TEXT if fill > 0.3 else Ui.RED, g.pet.id)
	for i in Data.PLACE_ORDER.size():
		var id: String = Data.PLACE_ORDER[i]
		var r := Rect2(520 + i * 37, BELT, 35, TALL)
		var n := int(g.kit.get(id, 0))
		if n > 0:
			_slot(r, str(i + 4), "", g.placing == id, Ui.TEXT, 0.0, str(n), Ui.TEXT, id)
		else:
			_hole(r, str(i + 4))


## 빈 칸은 흐린 윤곽과 단축키만 보인다
func _hole(r: Rect2, key: String) -> void:
	var to := view.get_canvas_item()
	var pts := Plate.shape(r, Plate.cut(r))
	Plate.fill(to, pts, r, Color(0.09, 0.1, 0.115, 0.55), Color(0.05, 0.055, 0.065, 0.55))
	Plate.outline(to, pts, Color(0.42, 0.45, 0.5, 0.4), 0.8)
	view.draw_string(Ui.TINY, Vector2(r.position.x + 5.5, r.end.y - 4.0), key, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(0.6, 0.63, 0.68, 0.55))


## 칸에 다 들어가는 가장 큰 글씨로 이름을 쓴다
func _name(at: Vector2, text: String, room: float, col: Color) -> void:
	var small := Ui.SMALL.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 10).x > room
	view.draw_string(Ui.TINY if small else Ui.SMALL, at, text, HORIZONTAL_ALIGNMENT_LEFT, room, 8 if small else 10, col)


## 아래쪽 칸 하나. 왼쪽에 그림과 단축키, 그 오른쪽 위에 이름, 오른쪽 아래에 남은 수. 그림이 없으면 단축키 옆에 이름을 쓴다
func _slot(r: Rect2, key: String, text: String, on: bool, col: Color, fill := 0.0, count := "", count_col := Ui.TEXT, art := "", fill_col := Color("2f4a5e")) -> void:
	var to := view.get_canvas_item()
	if on:
		r.position.y -= 2.0
	var line := r.end.y - 4.0
	Plate.paint(to, r, Color("4a4238") if on else Color("282c32"), Ui.HOT if on else Color("5a616b"))
	if fill > 0.0 and fill < 1.0:
		var in_ := r.grow(-2.5)
		view.draw_rect(Rect2(in_.position.x + 3.0, in_.position.y, (in_.size.x - 6.0) * fill, in_.size.y), Color(fill_col, 0.75))
	var x := r.position.x + 5.5
	var bright := 1.0 if on else 0.85
	var left := 0.0  # 그림이 차지한 폭
	if art != "":
		left = 25.0 if r.size.x > 70.0 else 14.0 if key == "" else r.size.x - 11.0 if count == "" else 15.0
		_art(art, Rect2(x, r.position.y + (2.5 if key != "" else 3.0), left, 11.5 if key != "" else 21.0), bright)
	if key != "":
		view.draw_string(Ui.TINY, Vector2(x, line), key, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color("ffd9a8") if on else Color("8f959f"))
	var width := 0.0
	if count != "":
		var big := count.length() < 3
		var font: Font = Ui.BOLD if big else Ui.SMALL if r.size.x > 60.0 else Ui.TINY
		var size := 12 if big else 10 if r.size.x > 60.0 else 8
		width = font.get_string_size(count, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x + 2.0
		view.draw_string(font, Vector2(r.end.x - width - 4.0, line), count, HORIZONTAL_ALIGNMENT_LEFT, -1, size, count_col)
	if art != "" and text != "":
		_name(Vector2(x + left + 3.0, r.position.y + (11.0 if count != "" else 17.0)), text, r.end.x - 3.0 - x - left - 3.0, col)
	elif text != "":
		_name(Vector2(x + 2.0, r.position.y + 11.0), text, r.end.x - 4.0 - x, col)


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


## 부엉이의 표시. 안개와 정전 위에 그리고, 화면 밖이면 가장자리에 붙는다
func _mark(z: Zombie) -> void:
	var at := spot(z.center())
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
	var mid := spot(g.input.aim)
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
