class_name Hideout
extends Control
## 상점과 도감 뒤의 은신처. 등불이 천천히 흔들리고, 가진 무기가 위에 걸려 있고, 산 동료가 쉰다

const ROOMS := [preload("res://art/hideout_city.png"), preload("res://art/hideout_subway.png"), preload("res://art/hideout_hospital.png")]
const BITS := preload("res://art/hideout_bits.png")
## 그림 묶음 속의 자리 (tools/gen_hideout.py 가 찍어 준다)
const LAMP := Rect2(0, 0, 12, 17)
const REST := {"crow": Rect2(14, 0, 14, 16), "owl": Rect2(30, 0, 12, 17), "boar": Rect2(44, 0, 42, 16), "survivor": Rect2(88, 0, 38, 33)}
## 쉬는 자리: 발밑의 가운데
const SPOT := {"crow": Vector2(484, 23), "owl": Vector2(509, 23), "boar": Vector2(536, 316), "survivor": Vector2(600, 319)}
const HOOK := Vector2(320, 0)  ## 등불이 매달린 자리와 줄 길이
const LINE := 178.0
const RACK := Vector2(92, 468)  ## 무기를 거는 가로대의 왼쪽과 오른쪽

static var place := 0  ## 마지막으로 머문 곳. 도감도 같은 곳을 뒤에 깐다

var dim := 1.0
var gore := false
var arms: Array = []
var pets: Array = []
var bits := Control.new()
var guns := Control.new()
var t := 0.0


static func behind(parent: Node, shade := 0.5) -> Hideout:
	var h := Hideout.new()
	h.dim = shade
	parent.add_child(h)
	return h


func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	texture_filter = TEXTURE_FILTER_LINEAR
	var m := ShaderMaterial.new()
	m.shader = preload("res://scripts/hideout.gdshader")
	material = m
	for c: Control in [guns, bits]:
		c.mouse_filter = MOUSE_FILTER_IGNORE
		add_child(c)
	Art.sharpen(guns)
	Art.sharpen(bits)
	guns.draw.connect(_draw_guns)
	bits.draw.connect(_draw_bits)
	_process(0.0)


## 상점이 다시 그려질 때마다 가진 것을 맞춘다. 든 무기부터 걸고, 자리가 모자라면 나머지는 안 건다
func fit(g: Game) -> void:
	place = Data.stage(g.night)
	gore = g.offers.any(func(o): return o.get("kind", "") == "curse")
	arms = []
	for id: String in g.slots + ([g.melee_id] as Array[String]) + g.weapons + g.melees:
		if id != "" and not arms.has(id):
			arms.append(id)
	pets = g.pets.duplicate()
	queue_redraw()
	guns.queue_redraw()


func sway() -> Vector2:
	return Vector2(sin(t * 0.9) * 3.0 + sin(t * 0.37) * 1.5, 0)


func _process(_dt: float) -> void:
	if not is_visible_in_tree():
		return
	t = Time.get_ticks_msec() / 1000.0
	var m := material as ShaderMaterial
	m.set_shader_parameter("lamp", HOOK + Vector2(0, LINE + 10.0) + sway() * 5.0 - Ui.FULL.position)
	m.set_shader_parameter("power", 0.97 + 0.03 * sin(t * 7.3) * sin(t * 2.9))
	m.set_shader_parameter("gore", (0.78 + 0.22 * sin(t * 1.7)) if gore else 0.0)
	m.set_shader_parameter("dim", dim)
	bits.queue_redraw()


func _draw() -> void:
	draw_texture_rect(ROOMS[place], Ui.FULL, false)


## 그림 한 칸에서 빈 곳을 뺀 자리
static func _bounds(id: String) -> Rect2:
	var q: PackedInt32Array = Art.info("icons").cells
	var k := Hitbox.ICONS.find(id) * 6
	return Rect2(Vector2(q[k + 4], q[k + 5]) / Cells.K, Vector2(q[k + 2], q[k + 3]) / Cells.K)


func _draw_guns() -> void:
	if arms.is_empty():
		return
	guns.draw_set_transform(Vector2.ZERO)
	var x := RACK.x
	var spots := []
	for id: String in arms:
		var b := _bounds(id)
		var turn := 0.0
		if b.size.y > 28.0:  # 세로로 긴 것은 눕혀서 건다
			turn = PI / 4.0 if b.size.x > b.size.y * 0.65 and b.size.x < b.size.y * 1.4 else PI / 2.0 if b.size.x < b.size.y else 0.0
		if b.size.x > b.size.y * 1.4:  # 비스듬히 그린 총은 수평으로 돌린다
			turn = 0.24
		var long := b.size.rotated(turn).abs().x if turn == PI / 2.0 else b.size.length() * 0.92 if turn > 0.5 else b.size.x
		if x + long > RACK.y:
			break
		spots.append([id, b, turn, x, long])
		x += long + 9.0
	guns.draw_rect(Rect2(RACK.x - 8, 0, x - RACK.x + 8, 3), Color("0c0d11"))
	guns.draw_rect(Rect2(RACK.x - 7, 0, x - RACK.x + 6, 2), Color("5c5248"))
	for s in spots:
		var mid := Vector2(s[3] + s[4] / 2.0, 13.0)
		for k: float in [-0.28, 0.28]:
			guns.draw_rect(Rect2(roundf(mid.x + k * s[4]), 2, 1, 11), Color("8a8272"))
		var near := clampf(1.0 - absf(mid.x - HOOK.x) / 420.0, 0.0, 1.0)
		guns.draw_set_transform(mid, s[2])
		guns.draw_set_transform_matrix(Transform2D(s[2], mid) * Transform2D(0.0, -(s[1] as Rect2).get_center()))
		Art.stamp(guns, "icons", 0, Hitbox.ICONS.find(s[0]), Color(0.62, 0.62, 0.68).lerp(Color(1.0, 0.92, 0.8), near) * Color(dim, dim, dim))
		guns.draw_set_transform_matrix(Transform2D())


func _draw_bits() -> void:
	var tone := Color(dim, dim, dim)
	for id: String in REST:
		if not pets.has(id):
			continue
		var from: Rect2 = REST[id]
		var at: Vector2 = SPOT[id] - Vector2(floorf(from.size.x / 2.0), from.size.y)
		if id in ["crow", "owl"]:
			bits.draw_rect(Rect2(SPOT[id] + Vector2(-13, -1), Vector2(26, 3)), Color("0c0d11"))
			bits.draw_rect(Rect2(SPOT[id] + Vector2(-12, -1), Vector2(24, 2)), Color("5c5248") * tone)
		else:
			bits.draw_rect(Rect2(at + Vector2(1, from.size.y - 2), Vector2(from.size.x - 2, 3)), Color(0, 0, 0, 0.4))
		# 숨을 쉬면 위쪽이 한 칸 부푼다
		var up := 1.0 if fmod(t + from.position.x * 0.07, 3.0) < 1.3 else 0.0
		var cut := floorf(from.size.y * 0.55)
		var lit := Color(1.0, 0.94, 0.84) * tone
		bits.draw_texture_rect_region(BITS, Rect2(at - Vector2(0, up), Vector2(from.size.x, cut)), Rect2(from.position, Vector2(from.size.x, cut)), lit)
		if up > 0.0:
			bits.draw_texture_rect_region(BITS, Rect2(at + Vector2(0, cut - 1.0), Vector2(from.size.x, 1)), Rect2(from.position + Vector2(0, cut - 1.0), Vector2(from.size.x, 1)), lit)
		bits.draw_texture_rect_region(BITS, Rect2(at + Vector2(0, cut), Vector2(from.size.x, from.size.y - cut)), Rect2(from.position + Vector2(0, cut), Vector2(from.size.x, from.size.y - cut)), lit)
	# 등불과 줄. 줄은 한 칸씩 꺾여 내려온다
	var off := sway()
	var n := 9
	for i in n:
		var k := (i + 1.0) / n
		bits.draw_rect(Rect2(HOOK.x + roundf(off.x * k * k), -80.0 + (LINE + 80.0) * i / n, 1, (LINE + 80.0) / n + 1.0), Color("15161a"))
	bits.draw_texture_rect_region(BITS, Rect2(Vector2(HOOK.x - 5.0 + roundf(off.x), LINE), LAMP.size), LAMP, tone.lerp(Color.WHITE, 0.4))
