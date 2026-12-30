class_name Howl
extends Node2D
## 보스의 울부짖음: 입에서 찢긴 공기가 앞으로 터져 나가고, 침이 튀고, 발밑의 먼지가 밀려나고, 가까이 있는 달러와 조각이 살짝 들린다. 피해는 없다

const BOX := Vector2(420, 300)
const LIFE := 0.95
const REACH := 190.0  ## 물건이 들썩이는 거리

var g: Game
var boss: Zombie
var age := 9.0
var power := 1.0


func _init(game: Game) -> void:
	g = game
	material = ShaderMaterial.new()
	(material as ShaderMaterial).shader = preload("res://scripts/howl.gdshader")
	visible = false


func burst(z: Zombie, strength := 1.0) -> void:
	boss = z
	age = 0.0
	power = strength
	visible = true
	_follow()
	g.shake(7.0 * strength)
	var feet := Vector2(z.x, z.d)
	g.fx.gust(feet, z.face, strength)
	for c in g.pickups:
		var k := _near(c.p.x - z.x)
		if k > 0.0 and c.p.y > Data.GROUND - 6.0 and not c.pull:
			c.v = Vector2(signf(c.p.x - z.x) * 26.0 * k, -(46.0 + 52.0 * k))
	for c in g.fx.pieces:
		var k := _near(c.x - z.x)
		if k > 0.0:
			c.v = Vector2(signf(c.x - z.x) * 34.0 * k, -(40.0 + 60.0 * k))
			c.spin = signf(c.x - z.x) * randf_range(2.0, 5.0)


func _near(dx: float) -> float:
	return clampf(1.0 - absf(dx) / REACH, 0.0, 1.0)


func tick(dt: float) -> void:
	if not visible:
		return
	age += dt
	if age < 0.4 and boss != null:
		_spit(dt)
	if age >= LIFE or boss == null or boss.dead:
		visible = false
		return
	_follow()


const SPIT := [Color("e8dcc8"), Color("c4ac98"), Color("a86a5c"), Color("7c2a2a")]
const WIRE := [Color("fff8d8"), Color("ffd870"), Color("ff9c38"), Color("b8703a")]


## 침이 덩어리째 앞으로 튄다. 어둠은 등에 박힌 전선에서 불꽃이 인다
func _spit(dt: float) -> void:
	var from := boss.mouth()
	var floor_y := Data.GROUND + boss.d
	for i in 4:
		if randf() < dt * 46.0 * power:
			var a := randf_range(-0.55, 0.32)
			g.fx.part(from + Vector2(boss.face * randf_range(0.0, 6.0), randf_range(-3, 4)), Vector2(boss.face * cos(a), sin(a)) * randf_range(120, 330), SPIT[i], 2.0 if i % 2 else 1.0, randf_range(0.35, 0.75), {"grav": 300.0, "floor": floor_y + randf_range(-6, 8)})
	if boss.sheet() == "boss20" and randf() < dt * 22.0:
		var at := Vector2(boss.x - boss.face * randf_range(6.0, 34.0), floor_y - randf_range(70.0, 150.0))
		for i in 6:
			g.fx.part(at, Vector2(randf_range(-90, 90), randf_range(-110, 20)), WIRE[i % 4], 2.0 if i < 2 else 1.0, randf_range(0.18, 0.5), {"grav": 380.0, "bounce": true, "floor": floor_y + randf_range(-4, 6)})
		g.fx.light(at, 26.0, Color(1.0, 0.75, 0.4, 0.5), 0.07)


func _follow() -> void:
	position = boss.mouth().round()
	var m := material as ShaderMaterial
	m.set_shader_parameter("age", age)
	m.set_shader_parameter("face", float(boss.face))
	m.set_shader_parameter("power", power)
	m.set_shader_parameter("gloom", 1.0 if boss.sheet() == "boss20" else 0.32)
	m.set_shader_parameter("tilt", {"boss10": 0.08, "boss20": -0.3}.get(boss.sheet(), 0.0))
	queue_redraw()


func _draw() -> void:
	draw_rect(Rect2(-BOX / 2.0, BOX), Color.WHITE)
