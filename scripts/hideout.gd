class_name Hideout
extends Control
## 상점과 도감 뒤의 은신처. 등불이 천천히 흔들리고 산 동료가 쉰다

const ROOMS := [preload("res://art/hideout_city.png"), preload("res://art/hideout_subway.png"), preload("res://art/hideout_hospital.png")]
const BITS := preload("res://art/hideout_bits.png")
## 그림 묶음 속의 자리 (tools/gen_hideout.py 가 찍어 준다)
const LAMP := Rect2(0, 0, 12, 17)
const REST := {"crow": Rect2(14, 0, 14, 16), "owl": Rect2(30, 0, 12, 17), "boar": Rect2(44, 0, 42, 16), "survivor": Rect2(88, 0, 38, 33)}
## 쉬는 자리: 발밑의 가운데
const SPOT := {"crow": Vector2(484, 23), "owl": Vector2(482, 319), "boar": Vector2(536, 316), "survivor": Vector2(600, 319)}
const HOOK := Vector2(320, 0)  ## 등불이 매달린 자리와 줄 길이
const LINE := 178.0

static var place := 0  ## 마지막으로 머문 곳. 도감도 같은 곳을 뒤에 깐다

var dim := 1.0
var gore := false
var pets: Array = []
var bits := Control.new()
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
	bits.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(bits)
	Art.sharpen(bits)
	bits.draw.connect(_draw_bits)
	_process(0.0)


## 상점이 다시 그려질 때마다 가진 것을 맞춘다
func fit(g: Game) -> void:
	place = Data.stage(g.night)
	gore = g.offers.any(func(o): return o.get("kind", "") == "curse")
	pets = g.pets.duplicate()
	queue_redraw()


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
			var set_: Dictionary = Hitbox.SETS[id]
			var cell: int = set_.stand + int(t * 2.0) % 4 if id == "crow" else set_.perch + (3 if fmod(t, 4.3) < 0.16 else int(t) % 2)
			Art.draw(bits, id, 0, cell, SPOT[id], -1, 0.0, Color(1.0, 0.94, 0.84) * tone)
			continue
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
