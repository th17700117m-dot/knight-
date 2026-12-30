class_name ShowCombo
extends ShopShow
## 조합이 완성된 순간: 재료 카드 두 장이 양쪽에서 포물선으로 날아와 가운데서 뒤엉켜 녹고, 조합 카드가 빛을 뿜으며 나타난다

const FLY := 0.55
const MIX := 0.5
const BURST := FLY + MIX
const END := BURST + 1.75
const MID := Vector2(320, 164)
const CARD := Vector2(150, 71)
const BIG := Vector2(196, 88)

var cards: Array[Control] = []
var starts: Array[Vector2] = []
var whole: Control
var tones: Array[Color] = []  ## 어두운, 보통, 밝은
var tone := GOLD
var beams: ColorRect
var beat := 0


func _ready() -> void:
	super()
	mouse_filter = MOUSE_FILTER_STOP
	var veil := ColorRect.new()
	veil.position = Ui.FULL.position
	veil.size = Ui.FULL.size
	veil.color = Color(0.02, 0.02, 0.03, 0.0)
	veil.name = "veil"
	veil.mouse_filter = MOUSE_FILTER_IGNORE
	veil.show_behind_parent = true
	add_child(veil)
	beams = rays(MID, tones[0], tones[1], tones[2])
	for i in cards.size():
		cards[i].pivot_offset = CARD / 2.0
		cards[i].show_behind_parent = true
		add_child(cards[i])
		settle(cards[i])
	whole.pivot_offset = BIG / 2.0
	whole.position = MID - BIG / 2.0
	whole.visible = false
	add_child(whole)
	settle(whole)
	Sfx.play("combo", 1.0, 0.0)


func skip() -> void:
	if t < BURST + 0.2:
		t = BURST + 0.01
	else:
		end()


func _step(_dt: float) -> void:
	var fade := clampf((END - t) * 4.0, 0.0, 1.0)
	(get_node("veil") as ColorRect).color.a = 0.86 * minf(1.0, t * 5.0) * fade
	for i in cards.size():
		var side := -1.0 if i == 0 else 1.0
		var c := cards[i]
		if t < FLY:
			var k := t / FLY
			var q := k * k * (2.0 - k)
			c.position = starts[i].lerp(MID + Vector2(side * 34.0, 0), q) + Vector2(0, -96.0 * sin(k * PI)) - CARD / 2.0
			c.rotation = side * (0.5 * sin(k * PI) - 0.12 * k)
			c.scale = Vector2.ONE * (0.72 + 0.28 * k)
		elif t < BURST:  # 서로 감아 돌며 줄어들고 하얗게 달아오른다
			var k := (t - FLY) / MIX
			var a := (PI if i == 0 else 0.0) + k * k * TAU * 1.6
			c.position = MID + Vector2(cos(a) * 34.0, sin(a) * 20.0) * (1.0 - k * k) + Vector2(randf_range(-1.5, 1.5), randf_range(-1.5, 1.5)) * k - CARD / 2.0
			c.rotation = side * (-0.12 - k * k * 5.0)
			c.scale = Vector2.ONE * (1.0 - 0.72 * k * k)
			c.modulate = Color(1, 1, 1).lerp(Color(3.2, 3.0, 2.6), k)
		else:
			c.visible = false
	if t >= FLY and beat == 0:
		beat = 1
		Sfx.play("clank", 0.8, 0.0)
		shards(MID, 12, 190.0, Vector2(6, 24))
		sparks(MID, 22, 190.0, tone, Vector2(6, 26))
	if t >= FLY and t < BURST and randf() < 0.75:
		var a := randf() * TAU
		var from := MID + Vector2.from_angle(a) * randf_range(70, 130)
		bit(from, (MID - from) * 2.6, 0.36, {"tone": tone, "g": 0.0, "drag": 0.0})
	if t >= BURST and beat < 2:
		beat = 2
		whole.visible = true
		sparks(MID, 60, 420.0, tone, Vector2(40, 20))
		shards(MID, 16, 330.0, Vector2(60, 26))
	if t >= BURST:
		var u := t - BURST
		whole.scale = Vector2.ONE * (1.0 + 0.55 * exp(-u * 11.0) * cos(u * 16.0))
		whole.modulate = Color(1, 1, 1, fade).lerp(Color(3, 3, 3, fade), exp(-u * 9.0))
		if randf() < 0.3 and fade >= 1.0:
			var a := randf() * TAU
			bit(MID + Vector2(cos(a) * 104, sin(a) * 50), Vector2.from_angle(a) * randf_range(20, 70), randf_range(0.4, 0.8), {"tone": tone, "g": -20.0, "drag": 1.0})
	var m := beams.material as ShaderMaterial
	m.set_shader_parameter("power", (0.35 * smoothstep(FLY, BURST, t) if t < BURST else 1.0 + 0.5 * exp(-(t - BURST) * 5.0)) * fade)
	m.set_shader_parameter("far", lerpf(90.0, 130.0, smoothstep(FLY, BURST, t)) if t < BURST else 330.0 - 110.0 * exp(-(t - BURST) * 7.0))
	m.set_shader_parameter("spin", t * 0.045)
	if t >= END:
		end()


func _draw() -> void:
	draw_bits()
	if t >= BURST and t < BURST + 0.1:
		draw_rect(Ui.FULL, Color(1.0, 0.98, 0.92, 0.7 * (1.0 - (t - BURST) / 0.1)))
