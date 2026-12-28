class_name Ui
extends RefCounted
## 글꼴, 색, 버튼 모양을 한곳에서 정한다

const FONT := preload("res://fonts/Galmuri11.ttf")
const BOLD := preload("res://fonts/Galmuri11-Bold.ttf")
const SMALL := preload("res://fonts/Galmuri9.ttf")
const TEXT := Color("e8e4f0")
const DIM := Color("8f8ba8")
const CASH := Color("7fdc8c")
const GOLD := Color("ffcf4a")
const RED := Color("ff6a5a")
const PANEL := Color("1b1a2b")
const LINE := Color("3b3956")


static func box(bg: Color, border: Color, pad := 4) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = border
	s.set_border_width_all(1)
	s.set_content_margin_all(pad)
	s.anti_aliasing = false
	return s


static func label(parent: Node, r: Rect2, text: String, col := TEXT, font: Font = FONT, size := 12,
		align := HORIZONTAL_ALIGNMENT_LEFT, wrap := false) -> Label:
	var l := Label.new()
	if wrap:
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.add_theme_font_override("font", font)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	l.add_theme_constant_override("line_spacing", 2)
	l.horizontal_alignment = align
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(l)
	l.position = r.position
	l.size = r.size  # 줄바꿈 폭이 정해진 뒤에 글을 넣어야 높이가 맞는다
	l.text = text
	l.size = r.size
	return l


static func panel(parent: Node, r: Rect2, bg := PANEL, border := LINE) -> Panel:
	var p := Panel.new()
	p.add_theme_stylebox_override("panel", box(bg, border))
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(p)
	p.position = r.position
	p.size = r.size
	return p


static func button(parent: Node, r: Rect2, text: String, on_press: Callable, col := TEXT, enabled := true, small := false) -> Button:
	var b := Button.new()
	b.add_theme_font_override("font", SMALL if small else BOLD)
	b.add_theme_font_size_override("font_size", 10 if small else 12)
	var pad := 0 if small else 2
	b.focus_mode = Control.FOCUS_NONE
	for s in ["font_color", "font_hover_color", "font_pressed_color"]:
		b.add_theme_color_override(s, col)
	b.add_theme_color_override("font_disabled_color", Color("5d5a74"))
	b.add_theme_stylebox_override("normal", box(Color("2b2944"), Color("55527a"), pad))
	b.add_theme_stylebox_override("hover", box(Color("3d3a60"), col, pad))
	b.add_theme_stylebox_override("pressed", box(Color("1a1930"), col, pad))
	b.add_theme_stylebox_override("disabled", box(Color("201f30"), Color("302e46"), pad))
	b.text = text
	b.disabled = not enabled
	b.pressed.connect(on_press)
	parent.add_child(b)
	b.position = r.position
	b.size = r.size
	return b


static func outlined(c: CanvasItem, at: Vector2, text: String, col: Color, font: Font, size: int) -> void:
	var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	var p := (at - Vector2(w / 2.0, 0)).round()
	for o in [Vector2(1, 0), Vector2(-1, 0), Vector2(0, 1), Vector2(0, -1)]:
		c.draw_string(font, p + o, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color(0.05, 0.03, 0.08))
	c.draw_string(font, p, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, col)


static func clear(n: Node) -> void:
	for c in n.get_children():
		n.remove_child(c)
		c.queue_free()


static func volume_row(parent: Node, at: Vector2) -> void:
	var l := label(parent, Rect2(at.x, at.y, 74, 20), "", TEXT, FONT, 12, HORIZONTAL_ALIGNMENT_CENTER)
	var show := func(): l.text = "소리 %d%%" % int(round(Save.volume * 100))
	var step := func(d: float):
		Save.volume = clampf(snappedf(Save.volume + d, 0.1), 0.0, 1.0)
		Save.save_game()
		Sfx.apply_volume()
		Sfx.play("click")
		show.call()
	button(parent, Rect2(at.x - 22, at.y, 20, 20), "-", step.bind(-0.1))
	button(parent, Rect2(at.x + 76, at.y, 20, 20), "+", step.bind(0.1))
	show.call()
