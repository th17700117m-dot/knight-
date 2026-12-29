class_name Howl
extends Node2D
## 보스의 울부짖음: 입에서 두꺼운 공기 파동 둘이 퍼지고, 발밑의 먼지가 밀려나고, 가까이 있는 달러와 조각이 살짝 들린다. 피해는 없다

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
	if age >= LIFE or boss == null or boss.dead:
		visible = false
		return
	_follow()


func _follow() -> void:
	position = boss.mouth().round()
	var m := material as ShaderMaterial
	m.set_shader_parameter("age", age)
	m.set_shader_parameter("face", float(boss.face))
	m.set_shader_parameter("power", power)
	queue_redraw()


func _draw() -> void:
	draw_rect(Rect2(-BOX / 2.0, BOX), Color.WHITE)
