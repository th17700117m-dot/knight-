class_name DotView
extends Control
## 논리 1칸 = 1도트인 작은 판에 그린 뒤 화면에 늘려 보인다. 움직이는 그림도 도트가 어긋나지 않는다.
## 메뉴 배경과 시작 연출이 쓴다. 안에서는 논리 좌표 그대로 paint()에 그린다

const AREA := Rect2(-60, -40, 760, 440)

var port := SubViewport.new()
var pen := Node2D.new()
var shown := TextureRect.new()


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	port.size = Vector2i(AREA.size)
	port.disable_3d = true
	port.gui_disable_input = true
	port.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	add_child(port)
	pen.position = -AREA.position
	pen.draw.connect(paint)
	port.add_child(pen)
	Art.sharpen(shown)
	shown.position = AREA.position
	shown.size = AREA.size
	shown.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(shown)


func _ready() -> void:
	shown.texture = port.get_texture()


## 안 보일 때는 그리지도 않는다
func run(on: bool) -> void:
	visible = on
	set_process(on)
	port.render_target_update_mode = SubViewport.UPDATE_ALWAYS if on else SubViewport.UPDATE_DISABLED


func paint() -> void:
	pass
