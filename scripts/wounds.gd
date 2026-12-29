class_name Wounds
extends Control
## 체력이 30% 아래로 떨어지면 방독면 렌즈 위아래에 번지는 피와 금. 20%, 10%에서 더 심해지고 심장 박자로 꿈틀댄다.
## 글자와 무기 칸은 이 위에 그려서 언제나 읽힌다.

const LINE := 0.3
const CRACK := 0.2
var g: Game
var level := 0.0  ## 지금 번진 정도. 0에서 1
var beat := 0.0
var clock := 0.0
var gasp_t := 0.0
var blood := ColorRect.new()


func _init(game: Game) -> void:
	g = game
	mouse_filter = MOUSE_FILTER_IGNORE
	blood.mouse_filter = MOUSE_FILTER_IGNORE
	blood.show_behind_parent = true
	blood.material = ShaderMaterial.new()
	blood.material.shader = preload("res://scripts/wounds.gdshader")
	add_child(blood)
	visible = false


## 체력 비율에 따라 번져야 할 정도. 30%, 20%, 10%에서 한 단계씩 눈에 띄게 뛴다
static func depth(k: float) -> float:
	if k > LINE or k <= 0.0:
		return 0.0
	return 1.0 if k <= 0.1 else 0.68 if k <= CRACK else 0.4


func tick(dt: float) -> void:
	var k := g.player.hp / g.max_hp()
	var live := g.phase in ["fight", "clear"]
	if not live and g.phase != "dying":
		level = 0.0
	var to := depth(k) if live else level
	level = lerpf(level, to, 1.0 - exp(-dt * (4.0 if to > level else 2.2)))
	if level < 0.01 and to == 0.0:
		level = 0.0
	visible = level > 0.0
	if not visible:
		clock = 0.0
		beat = 0.0
		return
	var gap := Sfx.HEART_GAP if k <= 0.1 else 1.1 if k <= CRACK else 1.35
	clock = fmod(clock + dt / gap, 1.0)
	var at := 1.0 - Sfx.heart_t / Sfx.HEART_GAP if k <= Sfx.HEART_BELOW and Sfx.heart_t > 0.0 else clock
	beat = maxf(exp(-at * 9.0), 0.7 * exp(-absf(at - 0.24) * 16.0))  # 두근, 하고 두 번
	var more: Vector2 = get_viewport().get_visible_rect().size - Vector2(640, 360)
	blood.position = Vector2(-more.x / 2.0, -more.y)
	blood.size = Vector2(640, 360) + more
	var m: ShaderMaterial = blood.material
	m.set_shader_parameter("level", level)
	m.set_shader_parameter("beat", beat)
	m.set_shader_parameter("size", blood.size)
	gasp_t = maxf(0.0, gasp_t - dt)
	if g.phase == "fight" and k > 0.0 and k <= CRACK and gasp_t <= 0.0:
		gasp_t = 3.6 if k > 0.1 else 2.8
		Sfx.play("gasp", 0.55, 0.04)
	queue_redraw()


## 렌즈에 간 금. 두 귀퉁이에만 두어 가운데를 가리지 않는다
func _draw() -> void:
	var a := smoothstep(0.5, 0.68, level)
	if a <= 0.0:
		return
	var lo := blood.position
	var hi := blood.position + blood.size
	_crack(Vector2(lo.x, hi.y - 92.0), 1.0, -1.0, a, 5)
	if level > 0.85:
		_crack(Vector2(hi.x, lo.y + 104.0), -1.0, 1.0, smoothstep(0.85, 1.0, level), 11)


func _crack(at: Vector2, sx: float, sy: float, a: float, seed: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed
	for i in 5:
		var p := at
		var way := lerpf(-0.75, 1.05, i / 4.0) + rng.randf_range(-0.12, 0.12)
		for j in rng.randi_range(3, 5):
			var to := p + Vector2(cos(way) * sx, sin(way) * sy) * rng.randf_range(8.0, 19.0)
			_dots(p, to, Color(0.0, 0.0, 0.02, 0.45 * a), Vector2(0, 1))
			_dots(p, to, Color(0.80, 0.90, 0.94, (0.5 - j * 0.07) * a), Vector2.ZERO)
			if j == 1:
				var off := way + (0.8 if i % 2 else -0.8)
				_dots(to, to + Vector2(cos(off) * sx, sin(off) * sy) * rng.randf_range(6.0, 12.0), Color(0.80, 0.90, 0.94, 0.3 * a), Vector2.ZERO)
			p = to
			way += rng.randf_range(-0.45, 0.45)


## 도트에 맞춘 선
func _dots(from: Vector2, to: Vector2, col: Color, push: Vector2) -> void:
	var n := ceili(maxf(absf(to.x - from.x), absf(to.y - from.y)))
	for i in n:
		draw_rect(Rect2((from.lerp(to, float(i) / n) + push).floor(), Vector2.ONE), col)
