class_name ShopShow
extends Control
## 상점에서 산 뒤의 연출들이 함께 쓰는 바탕: 불티, 쇳조각, 지푸라기, 쇠사슬이 날고 떨어진다.
## 그림은 art/shopfx.png (tools/gen_shopfx.py). 막는 연출은 누르거나 Tab을 치면 넘어간다

signal done

const SHEET := preload("res://art/shopfx.png")
const CRATE := Rect2(0, 0, 152, 60)
const LID := Rect2(0, 64, 156, 18)
const LID_BACK := Rect2(0, 84, 156, 40)
const STRAW := Rect2(0, 122, 152, 20)
const LATCH := [Rect2(164, 122, 8, 12), Rect2(176, 122, 8, 12)]
const LINK := [Rect2(164, 0, 14, 10), Rect2(180, 0, 12, 10), Rect2(194, 0, 14, 10)]
const LOCK := [Rect2(164, 16, 26, 36), Rect2(194, 16, 26, 40)]
enum { GOLD, BLUE, RED }

var t := 0.0
var bits: Array[Dictionary] = []


func _ready() -> void:
	size = Vector2(640, 360)
	texture_filter = TEXTURE_FILTER_LINEAR
	Art.sharpen(self)
	process_mode = PROCESS_MODE_ALWAYS


func end() -> void:
	if not is_queued_for_deletion():
		queue_free()
		done.emit()


## 화면에 붙기 전에 만든 글자 칸은 줄바꿈 때문에 커져 있다. 적어 둔 크기로 되돌린다
static func settle(n: Node) -> void:
	for l: Label in n.find_children("*", "Label", true, false):
		if l.has_meta("box"):
			l.size = l.get_meta("box").size
			l.position = l.get_meta("box").position


## 돈 표시에서 지폐 몇 장이 떨어진다
func pay() -> void:
	for i in 4:
		bit(Vector2(randf_range(560, 612), 16), Vector2(randf_range(-40, 40), randf_range(-30, 20)), randf_range(0.45, 0.8), {"kind": "cash", "g": 420.0})


## 한 번 누르면 마무리로 건너뛰고, 마무리에서 또 누르면 닫힌다
func skip() -> void:
	end()


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed:
		accept_event()
		skip()


func _input(e: InputEvent) -> void:
	if mouse_filter == MOUSE_FILTER_STOP and e is InputEventKey and e.pressed and not e.echo and e.keycode in [KEY_TAB, KEY_SPACE, KEY_ENTER]:
		get_viewport().set_input_as_handled()
		skip()


func _process(dt: float) -> void:
	dt = minf(dt, 0.05)
	t += dt
	for b in bits:
		b.t += dt
		b.v.y += b.g * dt
		b.v *= 1.0 - b.drag * dt
		b.p += b.v * dt
		b.a += b.w * dt
	bits = bits.filter(func(b): return b.t < b.life)
	_step(dt)
	queue_redraw()


func _step(_dt: float) -> void:
	pass


func bit(at: Vector2, v: Vector2, life: float, more := {}) -> void:
	bits.append({"p": at, "v": v, "t": 0.0, "life": life, "a": randf() * TAU, "w": randf_range(-9, 9), "g": 520.0, "drag": 0.6, "kind": "spark", "look": randi() % 4, "tone": GOLD}.merged(more, true))


func sparks(at: Vector2, n: int, fast: float, tone := GOLD, spread := Vector2.ZERO) -> void:
	for i in n:
		bit(at + Vector2(randf_range(-1, 1), randf_range(-1, 1)) * spread, Vector2.from_angle(randf() * TAU) * randf_range(0.25, 1.0) * fast, randf_range(0.25, 0.7), {"tone": tone, "g": 160.0, "drag": 2.2})


func shards(at: Vector2, n: int, fast: float, spread := Vector2.ZERO) -> void:
	for i in n:
		bit(at + Vector2(randf_range(-1, 1), randf_range(-1, 1)) * spread, Vector2.from_angle(randf_range(-PI, 0.0) if randf() < 0.75 else randf() * TAU) * randf_range(0.3, 1.0) * fast, randf_range(0.45, 0.95), {"kind": "shard"})


func draw_bits() -> void:
	for b in bits:
		var at: Vector2 = b.p.round()
		var k: float = b.t / b.life
		match b.kind:
			"spark":
				put(Rect2(210 + mini(4, int(k * 5.0)) * 9, 60 + int(b.tone) * 9, 9, 9), at - Vector2(4.5, 4.5))
			"shard":
				put(Rect2(164 + posmod(int(b.a / PI * 4.0), 4) * 10, 60 + int(b.look + (4 if b.tone == RED else 0)) % 6 * 10, 10, 10), at - Vector2(5, 5), Color(1, 1, 1, 1.0 if k < 0.75 else 0.5))
			"straw":
				var way: Vector2 = Vector2.from_angle(b.a) * (2.0 + b.look)
				for i in 5:
					draw_rect(Rect2((at + way * (i / 2.0 - 1.0)).round(), Vector2.ONE), [Color("5f4a28"), Color("9c7c44"), Color("c8a868"), Color("9c7c44"), Color("77602f")][i])
			"link":
				draw_set_transform(at, b.a)
				put(LINK[b.look % 3], -LINK[b.look % 3].size / 2.0)
				draw_set_transform(Vector2.ZERO)
			"lock":
				draw_set_transform(at, b.a)
				put(LOCK[1], -LOCK[1].size / 2.0)
				draw_set_transform(Vector2.ZERO)
			"cash":
				draw_texture_rect_region(Fx.THINGS, Rect2(at - Vector2(8, 5), Vector2(16, 10)), Rect2(160 + int(b.look) % 3 * 16, 848, 16, 10))
			"blood":
				var r := 3 - int(k * 3.0)
				for y in range(-r, r + 1):
					var half := int(sqrt(float(r * r - y * y) + 0.6))
					draw_rect(Rect2(at + Vector2(-half, y), Vector2(half * 2 + 1, 1)), [Color("3e050a"), Color("6e0b13"), Color("9c1620"), Color("c42a30")][clampi(1 - y + int(b.look) % 2, 0, 3)])


func put(part: Rect2, at: Vector2, tint := Color.WHITE, zoom := 1.0) -> void:
	draw_texture_rect_region(SHEET, Rect2(at, part.size * zoom), part, tint)


func icon(id: String, at: Vector2, zoom: float, tint := Color.WHITE) -> void:
	draw_set_transform(at - Art.ICON / 2.0 * zoom, 0.0, Vector2(zoom, zoom))
	Art.stamp(self, "icons", 0, Hitbox.ICONS.find(id), tint)
	draw_set_transform(Vector2.ZERO)


static var _masks := {}


## 그 그림에서 칠해진 점들 (한가운데에서 잰 자리)
static func mask(id: String) -> PackedVector2Array:
	if not _masks.has(id):
		var sheet := Art.info("icons")
		var im: Image = sheet.tex.get_image()
		im.convert(Image.FORMAT_RGBA8)
		var i := Hitbox.ICONS.find(id) * 6
		var q: PackedInt32Array = sheet.cells.slice(i, i + 6)
		var pts := PackedVector2Array()
		for y in range(0, q[3], Cells.K):
			for x in range(0, q[2], Cells.K):
				if im.get_pixel(q[0] + x, q[1] + y).a > 0.5:
					pts.append(Vector2(q[4] + x, q[5] + y) / Cells.K - Art.ICON / 2.0)
		_masks[id] = pts
	return _masks[id]


static func out_back(k: float) -> float:
	k = clampf(k, 0.0, 1.0) - 1.0
	return 1.0 + 2.4 * k * k * k + 1.4 * k * k


## 뒤에 깔 빛줄기
func rays(mid: Vector2, deep: Color, tone: Color, hot: Color) -> ColorRect:
	var r := ColorRect.new()
	r.position = Ui.FULL.position
	r.size = Ui.FULL.size
	r.mouse_filter = MOUSE_FILTER_IGNORE
	r.show_behind_parent = true
	var m := ShaderMaterial.new()
	m.shader = preload("res://scripts/rays.gdshader")
	for it in [["area", r.size], ["mid", mid - r.position], ["deep", Vector3(deep.r, deep.g, deep.b)], ["tone", Vector3(tone.r, tone.g, tone.b)], ["hot", Vector3(hot.r, hot.g, hot.b)]]:
		m.set_shader_parameter(it[0], it[1])
	r.material = m
	add_child(r)
	return r
