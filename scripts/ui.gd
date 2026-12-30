class_name Ui
extends RefCounted
## 글꼴, 색, 버튼 모양을 한곳에서 정한다

## 게임 안의 모든 글자가 이 글꼴 하나다. 보통 글은 8, 제목은 16이나 그 이상. 12칸짜리 도트 글꼴이라 8의 배수라야 1920x1080(도트 하나가 2칸)과 UHD(4칸)에서 모두 또렷하다
const FONT := preload("res://fonts/Galmuri11.ttf")
const SIZE := 8
const TEXT := Color("e8e4f0")
const DIM := Color("979ca5")
const CASH := Color("7fdc8c")
const GOLD := Color("ffcf4a")
const RED := Color("ff6a5a")
const PANEL := Color("1c1f24")
const LINE := Color("4a5058")
const HOT := Color("ff9a3c")  ## 고른 것
const BLOOD := Color("c8323a")  ## 위험한 것


static func box(bg: Color, border: Color, pad := 4) -> Plate:
	return Plate.make(bg, border, pad)


static func flat(bg: Color) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	return s


static func label(parent: Node, r: Rect2, text: String, col := TEXT, font: Font = FONT, size := SIZE,
		align := HORIZONTAL_ALIGNMENT_LEFT, wrap := false) -> Label:
	var l := Label.new()
	if wrap:
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.add_theme_font_override("font", font)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	l.add_theme_constant_override("line_spacing", 3)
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
	l.set_meta("box", r)
	return l


static func panel(parent: Node, r: Rect2, bg := PANEL, border := LINE) -> Panel:
	var p := Panel.new()
	var skin: StyleBox = flat(bg) if r.size.x > 640.0 or r.size.y < 3.0 else box(bg, border)
	if skin is Plate:
		skin.grain = posmod(int(r.position.x * 7.0 + r.position.y * 13.0), 97)
	p.add_theme_stylebox_override("panel", skin)
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(p)
	p.position = r.position
	p.size = r.size
	return p


static func button(parent: Node, r: Rect2, text: String, on_press: Callable, col := TEXT, enabled := true, small := false) -> Button:
	var b := Button.new()
	b.add_theme_font_override("font", FONT)
	b.add_theme_font_size_override("font_size", SIZE)
	var pad := 0 if small else 2
	b.focus_mode = Control.FOCUS_NONE
	for s in ["font_color", "font_hover_color", "font_pressed_color"]:
		b.add_theme_color_override(s, col)
	b.add_theme_color_override("font_disabled_color", Color("5e636b"))
	var red := col == RED or col == BLOOD
	var over := box(Color("4a2226") if red else Color("454b54"), col, pad) as Plate
	over.smear = r.size.x >= 60.0
	if text != "":
		over.room = (r.size.x - FONT.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, SIZE).x) / 2.0 - 1.0
	b.add_theme_stylebox_override("normal", box(Color("34181b") if red else Color("2f343a"), Color("7a2c30") if red else Color("5c636d"), pad))
	b.add_theme_stylebox_override("hover", over)
	b.add_theme_stylebox_override("pressed", box(Color("16181b"), col, pad))
	b.add_theme_stylebox_override("disabled", box(Color("1b1d21"), Color("30343a"), pad))
	var down := b.get_theme_stylebox("pressed") as Plate
	down.down = true
	down.content_margin_top += 2.0
	for s in ["normal", "hover", "pressed", "disabled"]:
		(b.get_theme_stylebox(s) as Plate).grain = posmod(int(r.position.x * 7.0 + r.position.y * 13.0), 97)
	b.text = text
	b.disabled = not enabled
	b.pressed.connect(on_press)
	b.gui_input.connect(func(e: InputEvent):
		if b.disabled and e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
			Pointer.nope())
	parent.add_child(b)
	b.position = r.position
	b.size = r.size
	return b


## 버튼의 보통 때 판을 바꾼다. 흠집은 제자리에 그대로 있다
static func skin(b: Button, plate: Plate) -> void:
	plate.grain = (b.get_theme_stylebox("normal") as Plate).grain
	b.add_theme_stylebox_override("normal", plate)


## 네모 없이 화살표만 있는 버튼. 누르는 넓이는 그대로다
static func arrow(parent: Node, r: Rect2, dir: int, on_press: Callable) -> Button:
	var b := Button.new()
	b.flat = true
	b.focus_mode = Control.FOCUS_NONE
	for s in ["normal", "hover", "pressed", "disabled"]:
		b.add_theme_stylebox_override(s, StyleBoxEmpty.new())
	b.pressed.connect(on_press)
	parent.add_child(b)
	b.position = r.position
	b.size = r.size
	b.draw.connect(func():
		var mid := b.size / 2.0 + Vector2(dir * (1.0 if b.is_hovered() and not b.disabled else 0.0), 0)
		var col := Color("4a4f57") if b.disabled else HOT if b.is_hovered() else Color("b8bcc4")
		var pts := PackedVector2Array([mid + Vector2(-3.0 * dir, -5.0), mid + Vector2(3.4 * dir, 0), mid + Vector2(-3.0 * dir, 5.0), mid + Vector2(-1.2 * dir, 0)])
		b.draw_colored_polygon(Transform2D(0.0, Vector2(0, 1.2)) * pts, Color(0, 0, 0, 0.6))
		b.draw_colored_polygon(pts, col))
	b.mouse_entered.connect(b.queue_redraw)
	b.mouse_exited.connect(b.queue_redraw)
	return b


static func outlined(c: CanvasItem, at: Vector2, text: String, col: Color, font: Font, size: int) -> void:
	var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	var p := (at - Vector2(w / 2.0, 0)).round()
	for o in [Vector2(1, 0), Vector2(-1, 0), Vector2(0, 1), Vector2(0, -1), Vector2(1, 1), Vector2(-1, 1), Vector2(1, -1), Vector2(-1, -1)]:
		c.draw_string(font, p + o, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color(0.04, 0.03, 0.06, col.a))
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


## 소리, 음악, FPS, 화면, 해상도. 메뉴와 일시정지에서 같이 쓴다. 넓이를 두 칸씩 세 줄로 나누고 마지막 줄은 한 칸이 다 쓴다
static func settings(parent: Node, area: Rect2, gap := 4.0) -> void:
	var all: Array[Callable] = []  # 하나를 바꾸면 다른 칸도 다시 읽는다
	var one := Vector2(floorf((area.size.x - gap) / 2.0), floorf((area.size.y - gap * 2.0) / 3.0))
	var cell := func(x: int, y: int) -> Rect2: return Rect2(area.position + Vector2(x, y) * (one + Vector2(gap, gap)), one)
	_setting(parent, cell.call(0, 0), all, "소리", func(): return "%d%%" % roundi(Save.volume * 100.0), func(d: int):
		Save.volume = clampf(snappedf(Save.volume + d * 0.1, 0.1), 0.0, 1.0)
		Sfx.apply_volume(), Callable(), func(): return Save.volume)
	_setting(parent, cell.call(1, 0), all, "음악", func(): return "%d%%" % roundi(Save.music * 100.0), func(d: int):
		Save.music = clampf(snappedf(Save.music + d * 0.1, 0.1), 0.0, 1.0)
		Sfx.apply_volume(), Callable(), func(): return Save.music)
	_setting(parent, cell.call(0, 1), all, "FPS", func(): return str(Save.fps), func(d: int):
		Save.fps = Save.FPS[clampi(Save.FPS.find(Save.fps) + d, 0, Save.FPS.size() - 1)]
		Save.apply_fps())
	_setting(parent, cell.call(1, 1), all, "화면", func(): return Save.MODES[Save.mode], Save.step_mode)
	var last: Rect2 = cell.call(0, 2)
	last.size.x = one.x * 2.0 + gap
	_setting(parent, last, all, "해상도", Save.screen_text, Save.step_screen, func(): return Save.mode == Save.WINDOW)
	var refresh := func():
		for f in all:
			f.call()
	refresh.call()
	var win := parent.get_window()
	win.size_changed.connect(refresh)  # F11로 바꿔도 따라간다
	parent.get_child(-1).tree_exiting.connect(func(): win.size_changed.disconnect(refresh))


## 움푹 들어간 철판 한 칸: 이름은 왼쪽, 값은 오른쪽. bar가 있으면 0~1 값을 막대로도 보인다
static func _setting(parent: Node, r: Rect2, all: Array[Callable], title: String, text: Callable, step: Callable, usable := Callable(), bar := Callable()) -> void:
	var bed := panel(parent, r, Color("14161a"), Color("3d434b"))
	var plate := bed.get_theme_stylebox("panel") as Plate
	plate.down = true
	plate.grain = Plate.CALM
	bed.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var name_ := label(parent, Rect2(r.position.x + 22, r.position.y, 50, r.size.y), title, Color("a9aeb6"))
	var value := label(parent, Rect2(r.end.x - 122, r.position.y, 100, r.size.y), "", TEXT, FONT, SIZE, HORIZONTAL_ALIGNMENT_RIGHT)
	var line: Control = null
	if not bar.is_null():
		line = Control.new()
		line.size = Vector2(10.0 * floorf((r.size.x - 112.0) / 10.0), 9)
		line.position = Vector2(r.position.x + 50, r.position.y + roundf((r.size.y - 9.0) / 2.0))
		line.mouse_filter = Control.MOUSE_FILTER_IGNORE
		parent.add_child(line)
		line.draw.connect(func():
			var v: float = bar.call()
			var wide := line.size.x / 10.0
			for i in 10:
				var on: bool = i < roundi(v * 10.0)
				var tall := 4.5 + i * 0.5
				var at := Vector2(i * wide, 9.0 - tall)
				line.draw_rect(Rect2(at, Vector2(wide - 1.5, tall)), HOT.darkened(0.25 - i * 0.025) if on else Color("2c3036"))
				line.draw_rect(Rect2(at, Vector2(wide - 1.5, 1)), HOT.lightened(0.3) if on else Color("3c4149"))
				line.draw_rect(Rect2(at + Vector2(0, tall - 1.0), Vector2(wide - 1.5, 1)), HOT.darkened(0.55) if on else Color("1f2227")))
	var press := func(d: int):
		step.call(d)
		Save.save_settings()
		Sfx.play("click")
		for f in all:
			f.call()
	var less := arrow(parent, Rect2(r.position.x + 1, r.position.y, 20, r.size.y), -1, press.bind(-1))
	var more := arrow(parent, Rect2(r.end.x - 21, r.position.y, 20, r.size.y), 1, press.bind(1))
	all.append(func():
		var ok: bool = usable.is_null() or usable.call()
		value.text = text.call()
		if line != null:
			line.queue_redraw()
		for l: Label in [name_, value]:
			l.modulate.a = 1.0 if ok else 0.45
		less.disabled = not ok
		more.disabled = not ok
		less.queue_redraw()
		more.queue_redraw())


const CODEX_PAGE := 6


## 도감의 바탕: 은신처 앞에 세운 큰 금속판
static func book(parent: Node) -> void:
	Hideout.behind(parent, 0.45)
	(panel(parent, Rect2(16, 12, 608, 340), Color(PANEL, 0.93)).get_theme_stylebox("panel") as Plate).gore = true


## 조합 도감. 만들어 본 조합만 보이고 나머지는 물음표다. 메뉴와 상점에서 같이 쓴다
static func codex(parent: Node, back: Callable, page := 0) -> void:
	var pages := ceili(Data.SYNERGIES.size() / float(CODEX_PAGE))
	book(parent)
	label(parent, Rect2(40, 24, 300, 24), "조합 도감  %d / %d" % [Save.codex.size(), Data.SYNERGIES.size()], TEXT, FONT)
	var y := 58
	for id in Data.SYNERGIES.keys().slice(page * CODEX_PAGE, (page + 1) * CODEX_PAGE):
		var it: Dictionary = Data.SYNERGIES[id]
		var known: bool = Save.codex.has(id)
		Slab.lay(parent, Rect2(40, y, 560, 36), 0.42 if known else 0.3, GOLD if known else Color(0, 0, 0, 0))
		var parts: Array = it.need.map(func(p): return (Data.PERKS[p] if Data.PERKS.has(p) else Data.ACTIVES[p]).name)
		label(parent, Rect2(52, y, 90, 36), it.name if known else "???", GOLD if known else DIM, FONT)
		label(parent, Rect2(142, y, 190, 36), " + ".join(parts) if known else "??? + ???", TEXT if known else DIM)
		label(parent, Rect2(330, y, 260, 36), it.desc if known else "", DIM, FONT, SIZE, HORIZONTAL_ALIGNMENT_RIGHT)
		y += 42
	var turn := func(step: int):
		Sfx.play("click")
		clear(parent)
		codex(parent, back, posmod(page + step, pages))
	arrow(parent, Rect2(488, 24, 24, 22), -1, turn.bind(-1))
	label(parent, Rect2(512, 24, 64, 22), "%d / %d" % [page + 1, pages], TEXT, FONT, SIZE, HORIZONTAL_ALIGNMENT_CENTER)
	arrow(parent, Rect2(576, 24, 24, 22), 1, turn.bind(1))
	button(parent, Rect2(240, 320, 160, 26), "돌아가기", back)


## 한글은 아무 글자에서나 줄이 바뀐다. 글자 사이에 안 보이는 이음표를 넣어 띄어쓰기에서만 바뀌게 한다
static func keep_words(text: String) -> String:
	var out := PackedStringArray()
	for word in text.split(" "):
		out.append("\u2060".join(word.split("")))
	return " ".join(out)
