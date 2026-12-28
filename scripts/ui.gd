class_name Ui
extends RefCounted
## 글꼴, 색, 버튼 모양을 한곳에서 정한다

## 한 글자를 15칸으로 그린 도트 글꼴. 획이 많은 글자도 안 뭉친다
const FONT := preload("res://fonts/Galmuri14.ttf")
const SMALL := FONT
const TINY := preload("res://fonts/Galmuri7.ttf")  ## 단축키처럼 작게 덧붙이는 글자. 8로 쓴다
const BIG := preload("res://fonts/Galmuri11-Bold.ttf")  ## 24보다 큰 제목
static var BOLD := _bold()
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
	if wrap:
		text = keep_words(text)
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


## 창 모양이 16:9가 아니면 화면이 조금 넓어진다. 가운데 640x360 바깥까지 덮는 넉넉한 네모
const FULL := Rect2(-120, -80, 880, 520)


## 640x360으로 짠 화면을 창 한가운데에 놓는다
static func center(layer: CanvasLayer) -> void:
	layer.offset = (layer.get_viewport().get_visible_rect().size - Vector2(640, 360)) / 2.0


## 소리, FPS, 해상도, 전체화면. 메뉴와 일시정지에서 같이 쓴다
static func settings(parent: Node, at: Vector2) -> void:
	var all: Array[Callable] = []  # 하나를 바꾸면 다른 칸도 다시 읽는다
	_setting(parent, at, all, func(): return "소리 %d%%" % int(round(Save.volume * 100)), func(d: int):
		Save.volume = clampf(snappedf(Save.volume + d * 0.1, 0.1), 0.0, 1.0)
		Sfx.apply_volume())
	_setting(parent, at + Vector2(154, 0), all, func(): return "FPS %d" % Save.fps, func(d: int):
		Save.fps = Save.FPS[clampi(Save.FPS.find(Save.fps) + d, 0, Save.FPS.size() - 1)]
		Save.apply_fps())
	_setting(parent, at + Vector2(0, 24), all, func(): return Save.MODES[Save.mode], Save.step_mode)
	_setting(parent, at + Vector2(154, 24), all, Save.screen_text, Save.step_screen, func(): return Save.mode == Save.WINDOW)
	var refresh := func():
		for f in all:
			f.call()
	refresh.call()
	var win := parent.get_window()
	win.size_changed.connect(refresh)  # F11로 바꿔도 따라간다
	parent.get_child(-1).tree_exiting.connect(func(): win.size_changed.disconnect(refresh))


static func _setting(parent: Node, at: Vector2, all: Array[Callable], text: Callable, step: Callable, usable := Callable()) -> void:
	var l := label(parent, Rect2(at.x + 22, at.y, 104, 20), "", TEXT, FONT, 12, HORIZONTAL_ALIGNMENT_CENTER)
	var press := func(d: int):
		step.call(d)
		Save.save_settings()
		Sfx.play("click")
		for f in all:
			f.call()
	var less := button(parent, Rect2(at.x, at.y, 20, 20), "<", press.bind(-1))
	var more := button(parent, Rect2(at.x + 128, at.y, 20, 20), ">", press.bind(1))
	all.append(func():
		var ok: bool = usable.is_null() or usable.call()
		l.text = text.call()
		l.modulate.a = 1.0 if ok else 0.45
		less.disabled = not ok
		more.disabled = not ok)


const CODEX_PAGE := 6


## 조합 도감. 만들어 본 조합만 보이고 나머지는 물음표다. 메뉴와 상점에서 같이 쓴다
static func codex(parent: Node, back: Callable, page := 0) -> void:
	var pages := ceili(Data.SYNERGIES.size() / float(CODEX_PAGE))
	panel(parent, FULL, Color("12111e"), Color("12111e"))
	label(parent, Rect2(40, 24, 300, 24), "조합 도감  %d / %d" % [Save.codex.size(), Data.SYNERGIES.size()], TEXT, BOLD)
	var y := 58
	for id in Data.SYNERGIES.keys().slice(page * CODEX_PAGE, (page + 1) * CODEX_PAGE):
		var it: Dictionary = Data.SYNERGIES[id]
		var known: bool = Save.codex.has(id)
		panel(parent, Rect2(40, y, 560, 36), PANEL, GOLD if known else LINE)
		var parts: Array = it.need.map(func(p): return (Data.PERKS[p] if Data.PERKS.has(p) else Data.ACTIVES[p]).name)
		label(parent, Rect2(52, y, 90, 36), it.name if known else "???", GOLD if known else DIM, BOLD)
		label(parent, Rect2(142, y, 190, 36), " + ".join(parts) if known else "??? + ???", TEXT if known else DIM)
		label(parent, Rect2(330, y, 260, 36), it.desc if known else "", DIM, FONT, 12, HORIZONTAL_ALIGNMENT_RIGHT)
		y += 42
	var turn := func(step: int):
		Sfx.play("click")
		clear(parent)
		codex(parent, back, posmod(page + step, pages))
	button(parent, Rect2(488, 24, 24, 22), "<", turn.bind(-1))
	label(parent, Rect2(512, 24, 64, 22), "%d / %d" % [page + 1, pages], TEXT, BOLD, 12, HORIZONTAL_ALIGNMENT_CENTER)
	button(parent, Rect2(576, 24, 24, 22), ">", turn.bind(1))
	button(parent, Rect2(240, 320, 160, 26), "돌아가기", back)


## 한글은 아무 글자에서나 줄이 바뀐다. 글자 사이에 안 보이는 이음표를 넣어 띄어쓰기에서만 바뀌게 한다
static func keep_words(text: String) -> String:
	var out := PackedStringArray()
	for word in text.split(" "):
		out.append("\u2060".join(word.split("")))
	return " ".join(out)


static func _bold() -> FontVariation:
	var f := FontVariation.new()
	f.base_font = FONT
	f.variation_embolden = 0.45
	f.spacing_top = 1
	return f
