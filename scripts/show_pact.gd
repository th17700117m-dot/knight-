class_name ShowPact
extends ShopShow
## 계약하는 순간: 카드가 핏덩이로 터지고, 화면 가장자리에서 살과 핏줄이 기어들며, 그 계약의 표식이 살아나 몸에 새겨진다. 누르면 넘어간다

const Z := 3.0
const TEAR := 0.16
const BIRTH := 0.42
const BITE := 1.0  ## 표식이 다물리고 깨지고 번쩍이는 순간
const LEAVE := 2.35
const END := LEAVE + 0.5
const MID := Vector2(320, 146)

var id := ""
var face: Control
var from := Rect2()
var to := Vector2(372, 231)  ## 가진 것 목록의 계약 줄
var skin := ColorRect.new()
var beat := 0
var jolt := 0.0


func _ready() -> void:
	super()
	mouse_filter = MOUSE_FILTER_STOP
	skin.position = Ui.FULL.position
	skin.size = Ui.FULL.size
	skin.mouse_filter = MOUSE_FILTER_IGNORE
	skin.show_behind_parent = true
	var m := ShaderMaterial.new()
	m.shader = preload("res://scripts/pact.gdshader")
	m.set_shader_parameter("area", skin.size)
	m.set_shader_parameter("corner", -skin.position)  # 넓은 화면에서도 게임 화면의 가장자리에 맞춘다
	skin.material = m
	add_child(skin)
	if face != null:
		face.position = from.position
		face.pivot_offset = from.size / 2.0
		add_child(face)
		settle(face)
	Sfx.play("roar", 0.55)


func skip() -> void:
	if t < BITE:
		t = BITE
	elif t < LEAVE:
		t = LEAVE
	else:
		end()


func gush(at: Vector2, n: int, fast: float, spread := Vector2.ZERO) -> void:
	for i in n:
		bit(at + Vector2(randf_range(-1, 1), randf_range(-1, 1)) * spread, Vector2.from_angle(randf() * TAU) * randf_range(0.15, 1.0) * fast + Vector2(0, -fast * 0.2), randf_range(0.4, 1.1), {"kind": "blood", "g": 620.0})


func _step(dt: float) -> void:
	jolt = maxf(0.0, jolt - dt * 4.0)
	if beat == 0 and t >= TEAR:
		beat = 1
		if face != null:
			face.queue_free()
			face = null
		gush(from.get_center(), 70, 330.0, Vector2(66, 28))
		Sfx.play("hit", 0.6)
	if beat == 1 and t < BIRTH + 0.2 and randf() < 0.9:  # 터진 피가 한가운데로 모여든다
		var a := from.get_center() + Vector2(randf_range(-60, 60), randf_range(-26, 26))
		bit(a, (MID - a) * 3.4 + Vector2(0, -40), 0.3, {"kind": "blood", "g": 90.0, "drag": 0.0})
	if beat == 1 and t >= BITE:
		beat = 2
		jolt = 1.0
		gush(MID, 64, 400.0, Vector2(30, 24))
		sparks(MID, 26, 300.0, RED, Vector2(24, 20))
		if id in ["bone", "jam"]:
			shards(MID, 14, 260.0, Vector2(26, 20))
		Sfx.play("clank" if id == "bone" else "roar", 0.7 if id == "bone" else 0.8, 0.0)
	if beat == 2 and t >= LEAVE + 0.34:
		beat = 3
		gush(to, 22, 150.0, Vector2(30, 5))
		sparks(to, 14, 120.0, RED, Vector2(40, 4))
	var out := 1.0 - smoothstep(LEAVE, LEAVE + 0.4, t)
	var m := skin.material as ShaderMaterial
	m.set_shader_parameter("grow", ShopShow.out_back(t / 0.75) * out)
	m.set_shader_parameter("beat", maxf(jolt, _throb()))
	m.set_shader_parameter("age", t)
	if t >= END + 0.3:
		end()


func _throb() -> float:
	return 0.7 * exp(-pow((fmod(t + 0.3, 0.75) - 0.3) / 0.09, 2.0))


func _draw() -> void:
	if face != null:
		var k := t / TEAR
		face.scale = Vector2(1.0 + 0.16 * k, 1.0 - 0.1 * k)
		face.position = from.position + Vector2(randf_range(-2, 2), randf_range(-2, 2)) * k
		face.modulate = Color.WHITE.lerp(Color(2.6, 0.7, 0.6), k)
	if t > BIRTH and t < LEAVE + 0.36:
		var step := 0 if t < BITE - 0.22 else clampi(int((t - BITE + 0.22) / 0.055), 0, 5)
		var zoom := Z * ShopShow.out_back((t - BIRTH) / 0.28) * (1.0 + 0.22 * jolt + 0.05 * _throb())
		var at := MID + Vector2(randf_range(-4, 4), randf_range(-4, 4)) * jolt
		if t > LEAVE:
			var k := clampf((t - LEAVE) / 0.36, 0.0, 1.0)
			at = MID.lerp(to, k * k) + Vector2(0, -24.0 * sin(k * PI))
			zoom *= lerpf(1.0, 0.12, k * k)
		var hot := Color.WHITE.lerp(Color(2.4, 1.5, 1.4), jolt)
		draw_texture_rect_region(Pact.ART, Rect2((at - Vector2(32, 32) * zoom).round(), Vector2(64, 64) * zoom), Pact.sign(id, step), hot)
	draw_bits()
	if t > BITE and t < LEAVE + 0.2:
		var it: Dictionary = Data.CURSES[id]
		var k := clampf((t - BITE) * 7.0, 0.0, 1.0) * (1.0 - clampf((t - LEAVE) * 6.0, 0.0, 1.0))
		Ui.outlined(self, Vector2(320, 272 + 8.0 * (1.0 - k)), it.name, Color(Color("ff5a50"), k), Ui.FONT, 16)
		Ui.outlined(self, Vector2(320, 291), it.good, Color(Ui.TEXT, k), Ui.FONT, Ui.SIZE)
		Ui.outlined(self, Vector2(320, 305), "대신 " + it.bad, Color(Color("e08a80"), k), Ui.FONT, Ui.SIZE)
