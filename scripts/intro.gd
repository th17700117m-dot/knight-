class_name Intro
extends DotView
## 켤 때마다 나오는 시작 연출. 붉은 무전기와 다가오는 그림자, 이어서 검은 화면의 붉은 글.
## 끝나거나 Tab을 누르면 done을 보낸다

signal done(skipped: bool)

const LINES := [
	"2027년, 한강.",
	"대기업이 몰래 흘려보낸 산업폐수.",
	"일본에서 건너온 방사능 오염수.",
	"중국에서 건너온 외래종과 돌연변이들.",
	"한 병원이 몰래 버린 실험 폐기물.",
	"강물에 몸을 던진 수많은 사람들.",
	"끝내 건져 올리지 못한 시신들.",
	"그해 여름, 강바닥에서 모든 것이 뒤섞였다.",
	"최초의 그것은 한강에서 걸어 나왔다.",
	"9일 뒤, 서울 함락.",
	"31일 뒤, 대한민국 함락.",
]
## 무전기. 불이 들어온 동안만 그림자가 보인다 (tools/gen_intro_sfx.py 와 같은 시각)
const RADIO := 3.8
const BLINKS := [Vector2(0.25, 0.80), Vector2(1.00, 1.45), Vector2(1.62, 2.02), Vector2(2.16, 2.50), Vector2(2.62, 2.92), Vector2(3.00, 3.40)]
const CLAW := 3.16
const GHOULS := [Rect2(0, 0, 78, 72), Rect2(78, 0, 113, 106), Rect2(191, 0, 159, 151), Rect2(350, 0, 216, 207), Rect2(566, 0, 283, 272), Rect2(849, 0, 313, 374)]
const FEET := [Vector2(330, 216), Vector2(312, 224), Vector2(330, 234), Vector2(312, 246), Vector2(326, 260), Vector2(320, 266)]
const LED := Vector2(370, 285)
## 글. 여기부터는 글이 시작된 뒤의 초
const STARTS := [0.4, 2.2, 4.4, 6.4, 8.2, 9.9, 11.45, 12.9, 17.1, 19.9, 21.6]  ## 줄마다 뜨는 때
const TANGLE := Vector2(15.1, 16.8)  ## 글자들이 엉켜 번지는 동안
const STEP := 18.9  ## 젖은 발소리
const CUT := 23.6  ## 소리가 뚝 끊긴다
const LENGTH := 24.7
const PILE := 8  ## 쌓이는 줄의 수

const RADIO_ART := preload("res://art/menu_radio.png")
const GHOUL_ART := preload("res://art/menu_ghoul.png")
const CLAW_ART := preload("res://art/menu_claw.png")

var time := 0.0
var over := false
var hint := Control.new()
var ink := ShaderMaterial.new()
var plain: Material
var noise_box := AudioStreamPlayer.new()
var water := AudioStreamPlayer.new()
var steps := AudioStreamPlayer.new()


func _ready() -> void:
	super()
	var black := ColorRect.new()
	black.color = Color.BLACK
	black.position = Ui.FULL.position
	black.size = Ui.FULL.size
	black.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(black)
	move_child(black, 0)
	plain = shown.material
	ink.shader = preload("res://scripts/intro_ink.gdshader")
	hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hint.draw.connect(_hint)
	add_child(hint)
	for p in Sfx.get_children():  # 바람 소리까지 멈춰야 마지막에 뚝 끊긴다
		if p is AudioStreamPlayer:
			p.stream_paused = true
	for p: AudioStreamPlayer in [noise_box, water, steps]:
		add_child(p)
	noise_box.stream = Sfx.streams.intro_radio
	steps.stream = Sfx.streams.intro_step
	var loop: AudioStreamWAV = Sfx.streams.intro_water
	loop.loop_mode = AudioStreamWAV.LOOP_FORWARD
	loop.loop_end = int(loop.get_length() * loop.mix_rate)
	water.stream = loop
	noise_box.play()


func _exit_tree() -> void:
	for p in Sfx.get_children():
		if p is AudioStreamPlayer:
			p.stream_paused = false


func _input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_TAB:
		get_viewport().set_input_as_handled()
		_finish(true)


func _finish(skipped: bool) -> void:
	if not over:
		over = true
		done.emit(skipped)


func _process(dt: float) -> void:
	advance(minf(dt, 0.1))  # 켜질 때 한 번 버벅여도 건너뛰지 않는다


func advance(dt: float) -> void:
	if over:
		return
	var was := time - RADIO
	time += dt
	var t := time - RADIO
	if was < 0.0 and t >= 0.0:
		water.play()
	if was < STEP and t >= STEP:
		steps.play()
	if was < CUT and t >= CUT:
		water.stop()
		steps.stop()
	water.volume_db = linear_to_db(clampf(t / 2.5, 0.0001, 1.0))
	var mess := t >= TANGLE.x and t < TANGLE.y
	shown.material = ink if mess else plain
	if mess:
		ink.set_shader_parameter("p", clampf((t - TANGLE.x) / (TANGLE.y - TANGLE.x), 0.0, 1.0))
	pen.queue_redraw()
	hint.queue_redraw()
	if t >= LENGTH:
		_finish(false)


## 글이 시작되고 t초에 보이는 줄들
static func lines_at(t: float) -> Array:
	if t >= STARTS[PILE + 1]:
		return range(PILE + 1, LINES.size()).filter(func(i): return t >= STARTS[i])
	if t >= STARTS[PILE]:
		return [PILE]
	return range(PILE).filter(func(i): return t >= STARTS[i] and t < TANGLE.y)


## 그 줄만 읽을 수 있는 시간: 다음 줄이 뜨거나 사라질 때까지
static func hold(i: int) -> float:
	return (TANGLE.x if i == PILE - 1 else LENGTH if i == LINES.size() - 1 else STARTS[i + 1]) - STARTS[i]


func paint() -> void:
	pen.draw_rect(AREA, Color.BLACK)
	if time < RADIO:
		_radio(time)
	else:
		_text(time - RADIO)


func _radio(t: float) -> void:
	var at := -1
	for i in BLINKS.size():
		if t >= BLINKS[i].x and t < BLINKS[i].y:
			at = i
	var tick := int(t * 30.0)
	var k := 0.05
	if at >= 0:  # 지직거리며 켜진다
		k = [1.0, 1.0, 0.72, 1.0, 0.86, 0.3][(tick * 7 + at * 3) % 6]
		if t - BLINKS[at].x < 0.05 or BLINKS[at].y - t < 0.04:
			k = 0.45
	elif tick % 11 == 0:
		k = 0.14
	pen.draw_texture(RADIO_ART, AREA.position, Color(k, k, k))
	if at >= 0:
		var r: Rect2 = GHOULS[at]
		var foot: Vector2 = FEET[at]
		var shake := Vector2((tick * 5 + at) % 3 - 1, 0) if at >= 4 else Vector2.ZERO
		var tone := lerpf(0.5, 1.0, k)
		pen.draw_texture_rect_region(GHOUL_ART, Rect2(foot - Vector2(r.size.x / 2.0, r.size.y - 4.0).round() + shake, r.size), r, Color(tone, tone, tone))
		# 무전기는 늘 앞에 있다
		var front := Rect2(AREA.position.x, 262, AREA.size.x, 138)
		pen.draw_texture_rect_region(RADIO_ART, front, Rect2(front.position - AREA.position, front.size), Color(k, k, k))
	else:
		pen.draw_rect(Rect2(LED - Vector2(1, 1), Vector2(3, 3)), Color(0.5, 0.08, 0.05) if tick % 5 else Color(0.2, 0.02, 0.02))
	if t >= CLAW:  # 손이 위에서 덮친다
		var p := clampf((t - CLAW) / 0.24, 0.0, 1.0)
		var to := Vector2(340, -430).lerp(Vector2(20, 40), p * p).round()
		pen.draw_rect(Rect2(to + Vector2(300, -400), Vector2(500, 420)), Color("050304"))
		pen.draw_texture(CLAW_ART, to)
		if p > 0.55:
			pen.draw_rect(AREA, Color(0, 0, 0, [0.35, 0.7, 1.0, 1.0][int((p - 0.55) / 0.15)]))


func _text(t: float) -> void:
	for i in lines_at(t):
		var age: float = t - STARTS[i]
		if i < PILE:
			_line(LINES[i], Vector2(176, 62 + i * 28 + (14 if i == PILE - 1 else 0)), age, Ui.FONT, 15)
		else:
			var y := 188 if i == PILE else 168 if i == PILE + 1 else 208
			var w := Ui.BIG.get_string_size(LINES[i], HORIZONTAL_ALIGNMENT_LEFT, -1, 24).x
			_line(LINES[i], Vector2(roundf(320.0 - w / 2.0), y), age, Ui.BIG, 24)


## 한 글자씩 스며 나온다
func _line(text: String, at: Vector2, age: float, font: Font, size: int) -> void:
	for i in text.length():
		var a := age - i * 0.018
		if a > 0.0:
			var col := Color("4a0c0e") if a < 0.05 else Color("8c1a1a") if a < 0.11 else Color("e03a30")
			pen.draw_string(font, at, text[i], HORIZONTAL_ALIGNMENT_LEFT, -1, size, col)
		at.x += font.get_string_size(text[i], HORIZONTAL_ALIGNMENT_LEFT, -1, size).x


## hud.gd의 _key_hint와 같은 모양. 아래에 무기 칸이 없으니 더 내려 그린다
func _hint() -> void:
	var w := Ui.SMALL.get_string_size("건너뛰기", HORIZONTAL_ALIGNMENT_LEFT, -1, 10).x
	var k := Ui.SMALL.get_string_size("Tab", HORIZONTAL_ALIGNMENT_LEFT, -1, 10).x + 8.0
	var x := 628.0 - w
	hint.draw_rect(Rect2(x - k - 6, 332, k, 15), Color(0.08, 0.08, 0.09, 0.85))
	hint.draw_rect(Rect2(x - k - 5.5, 332.5, k - 1, 13), Color("979ca5"), false, 1.0)
	hint.draw_rect(Rect2(x - k - 5, 345, k - 2, 1.5), Color("5c636d"))
	hint.draw_string(Ui.SMALL, Vector2(x - k - 2, 342.5), "Tab", HORIZONTAL_ALIGNMENT_LEFT, -1, 10, Ui.TEXT)
	hint.draw_string(Ui.SMALL, Vector2(x, 343), "건너뛰기", HORIZONTAL_ALIGNMENT_LEFT, -1, 10, Ui.TEXT)
