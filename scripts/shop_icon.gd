class_name ShopIcon
extends Control
## 상점 물건 그림. 마우스가 줄 위에 오면 살짝 떠오르고 빛이 한 번 스친다. 못 여는 물건은 실루엣이다

const RISE := 3.0
const SWEEP := 0.45  ## 빛이 스치는 시간

var id := ""
var locked := false
var area := Rect2()  ## 마우스를 살피는 넓이 (부모의 자리로)
var lift := 0.0
var shine := 9.0
var over := false


func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	size = Art.ICON
	var m := ShaderMaterial.new()
	m.shader = preload("res://scripts/shine.gdshader")
	m.set_shader_parameter("shadow", 1.0 if locked else 0.0)
	material = m
	texture_filter = TEXTURE_FILTER_LINEAR


func _process(dt: float) -> void:
	var now := area.has_point((get_parent() as Control).get_local_mouse_position())
	if now and not over:
		shine = 0.0
	over = now
	var want := RISE if over else 0.0
	if lift == want and shine > SWEEP:
		return
	lift = move_toward(lift, want, dt * 26.0)
	shine += dt
	(material as ShaderMaterial).set_shader_parameter("sweep", lerpf(-10.0, Art.ICON.x + Art.ICON.y * 0.5 + 10.0, shine / SWEEP) if shine <= SWEEP else -99.0)
	queue_redraw()


func _draw() -> void:
	draw_set_transform(Vector2(0, -roundf(lift)))
	Art.stamp(self, "icons", 0, Hitbox.ICONS.find(id))
