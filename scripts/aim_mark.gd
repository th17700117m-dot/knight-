class_name AimMark
extends Node2D
## 던지는 스킬을 겨눌 때 바닥에 깔리는 범위. 시체와 좀비보다 아래에 있고, 바닥 밖으로는 올라가지 않는다

## 스킬마다 [무늬, 밝은 색, 짙은 색]. 무늬 번호는 aim_mark.gdshader 의 kind
const LOOK := {
	"nitro": [0, Color("d6f3ff"), Color("6fb6dc")],
	"molotov": [1, Color("ffb648"), Color("d8481e")],
	"grenade": [2, Color("ff6a4c"), Color("c22a22")],
	"strike": [2, Color("ff6a4c"), Color("c22a22")],
	"flash": [3, Color("fffbe8"), Color("d8d2b8")],
	"decoy": [4, Color("ffa06a"), Color("d85a34")],
	"sentry": [5, Color("c4e08c"), Color("7a9a4c")],
}
const TOP := Data.GROUND  ## 바닥이 시작되는 높이

var g: Game


func _init(game: Game) -> void:
	g = game
	material = ShaderMaterial.new()
	material.shader = preload("res://scripts/aim_mark.gdshader")


static func tone(id: String) -> Color:
	return LOOK[id][1]


## 겨눈 범위에 걸치는 적인가. 바닥에 그린 선과 같은 거리로 잰다
static func covers(g_: Game, id: String, spots: Array[Vector2], z: Zombie) -> bool:
	return id != "sentry" and spots.any(func(at): return Game.floor_dist(at, z.x, z.d) < g_.aim_radius(id) + z.w * 0.3)


func _process(_dt: float) -> void:
	visible = g.aiming >= 0 and g.aiming < g.actives.size() and g.phase in ["fight", "clear"]
	if visible:
		queue_redraw()


func _draw() -> void:
	if g.aiming < 0 or g.aiming >= g.actives.size():
		return
	var id: String = g.actives[g.aiming].id
	var spots := g.aim_spots(id)
	var list := PackedVector2Array()
	var r := g.aim_radius(id)
	var box := Rect2(spots[0], Vector2.ZERO)
	for at in spots:
		box = box.expand(at)
		list.append(Vector2(at.x, Data.GROUND + at.y))
	list.resize(16)
	var m: ShaderMaterial = material
	m.set_shader_parameter("spots", list)
	m.set_shader_parameter("count", spots.size())
	m.set_shader_parameter("r", r)
	m.set_shader_parameter("kind", LOOK[id][0])
	m.set_shader_parameter("main_color", Vector3(LOOK[id][1].r, LOOK[id][1].g, LOOK[id][1].b))
	m.set_shader_parameter("deep_color", Vector3(LOOK[id][2].r, LOOK[id][2].g, LOOK[id][2].b))
	m.set_shader_parameter("t", g.time_played)
	var from := Vector2(box.position.x - r - 3.0, maxf(TOP, Data.GROUND + box.position.y - r / 1.5 - 3.0)).floor()
	var to := Vector2(box.end.x + r + 3.0, minf(Data.GROUND + Data.DEPTH + 14.0, Data.GROUND + box.end.y + r / 1.5 + 3.0)).ceil()
	draw_rect(Rect2(from, to - from), Color.WHITE)
