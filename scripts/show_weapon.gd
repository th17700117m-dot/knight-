class_name ShowWeapon
extends ShopShow
## 무기를 산 순간: 군용 상자가 떨어지고, 걸쇠가 풀리며 뚜껑이 젖혀지면 지푸라기 속에서 무기가 떠오른다.
## 진화 연출보다 작고 짧다

const LAND := 0.2
const UNLATCH := [0.4, 0.5]
const OPEN := 0.6
const RISE := 0.95
const SHOW := 1.12  ## 실루엣에서 빛이 스쳐 모습이 드러난다
const END := 2.3
const MID := Vector2(320, 236)  ## 상자 앞면의 한가운데
const Z := 2.0
const BIG := 3.0  ## 떠오른 무기의 배율
const HIGH := Vector2(320, 100)

var id := ""
var title := ""
var gold := false
var beat := 0
var beams: ColorRect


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
	beams = rays(HIGH, Color("3a2a12"), Color("b98a3c") if gold else Color("8a8f7a"), Color("fff0c0"))


func skip() -> void:
	if t < SHOW + 0.25:
		t = SHOW + 0.25
		beat = 9
	else:
		end()


func _step(_dt: float) -> void:
	if beat < 1 and t >= LAND:
		beat = 1
		Sfx.play("crate", 1.0, 0.0)
		for i in 26:
			var side := -1.0 if i % 2 else 1.0
			bit(MID + Vector2(side * randf_range(90, 154), 58), Vector2(side * randf_range(20, 150), randf_range(-90, -10)), randf_range(0.3, 0.7), {"kind": "shard", "tone": RED if i % 4 == 0 else GOLD})
	for i in 2:
		if beat == 1 + i and t >= UNLATCH[i]:
			beat = 2 + i
			Sfx.play("latch", 1.0 + 0.12 * i, 0.0)
			sparks(MID + Vector2([-64, 64][i], -52), 7, 90.0)
	if beat == 3 and t >= OPEN:
		beat = 4
		Sfx.play("crate_open", 1.0, 0.0)
		for i in 34:
			bit(MID + Vector2(randf_range(-120, 120), -56), Vector2(randf_range(-110, 110), randf_range(-230, -50)), randf_range(0.5, 1.1), {"kind": "straw", "g": 300.0, "drag": 1.6})
	if beat == 4 and t >= SHOW:
		beat = 5
		Sfx.play("ready", 0.85, 0.0)
		sparks(HIGH, 34, 260.0, GOLD, Vector2(60, 24))
	var fade := clampf((END - t) * 4.0, 0.0, 1.0)
	(get_node("veil") as ColorRect).color.a = 0.78 * minf(1.0, t * 7.0) * fade
	(beams.material as ShaderMaterial).set_shader_parameter("power", smoothstep(OPEN, SHOW + 0.1, t) * fade * 0.8)
	(beams.material as ShaderMaterial).set_shader_parameter("spin", t * 0.03)
	(beams.material as ShaderMaterial).set_shader_parameter("far", 250.0)
	if t >= END:
		end()


func _draw() -> void:
	var fade := clampf((END - t) * 4.0, 0.0, 1.0)
	var drop := 0.0 if t >= LAND else -300.0 * (1.0 - pow(t / LAND, 2.0))
	var hit := 0.0 if t < LAND else 7.0 * exp(-(t - LAND) * 16.0) * cos((t - LAND) * 70.0)
	var at := (MID + Vector2(0, drop + hit)).round()
	var top := at + Vector2(0, -60)
	var see := Color(1, 1, 1, fade)
	var open := smoothstep(0.0, 1.0, (t - OPEN) / 0.16)
	if open > 0.0:  # 뒤로 젖힌 뚜껑
		var tall := LID_BACK.size.y * Z * out_back((t - OPEN) / 0.22)
		draw_texture_rect_region(SHEET, Rect2(top + Vector2(-156, -tall + 6.0), Vector2(312, tall)), LID_BACK, see)
		draw_rect(Rect2(top + Vector2(-148, -4), Vector2(296, 12)), Color(0.03, 0.03, 0.03, fade))
	if t >= OPEN:  # 무기: 처음엔 그림자, 빛이 왼쪽에서 스치며 드러난다
		var up := out_back((t - OPEN - 0.05) / (RISE - OPEN))
		var spot := ((top + Vector2(0, 20)).lerp(HIGH, up) + Vector2(0, -2.0 * sin(maxf(0.0, t - RISE) * 2.4))).round()
		var zoom := lerpf(1.6, BIG, clampf(up, 0.0, 1.1))
		var edge := lerpf(-50.0, 60.0, (t - SHOW + 0.12) / 0.3)
		var pts := mask(id)
		if edge > -40.0:
			icon(id, spot, zoom, see)
		draw_set_transform(spot, 0.0, Vector2(zoom, zoom))
		for p in pts:
			var far := p.x + p.y * 0.5 - edge
			if far > 0.0:
				draw_rect(Rect2(p, Vector2.ONE), Color(0.05, 0.045, 0.05, fade))
			elif far > -4.0:
				draw_rect(Rect2(p, Vector2.ONE), Color(1.0, 0.98, 0.88, fade * (0.95 if far > -2.0 else 0.5)))
		draw_set_transform(Vector2.ZERO)
	if t >= OPEN:
		put(STRAW, top + Vector2(-152, -26), see, Z)
	put(CRATE, at + Vector2(-152, -60), see, Z)
	if open <= 0.0:
		put(LID, top + Vector2(-156, -20), see, Z)
	for i in 2:
		var up_: bool = t >= UNLATCH[i]
		put(LATCH[1 if up_ else 0], top + Vector2([-72, 56][i], 4 if up_ else -8), see, Z)
	draw_bits()
	if t >= SHOW:
		var k := clampf((t - SHOW) * 6.0, 0.0, 1.0)
		Ui.outlined(self, Vector2(320, 324 - 6.0 * (1.0 - k)), title, Color(Ui.GOLD if gold else Ui.TEXT, k * fade), Ui.FONT, 16)
