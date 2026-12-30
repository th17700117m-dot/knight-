extends Node
# WHAT= 한 장면. 순간마다 화면을 잘라 이어 붙인다. AT=틱,틱.. CROP=w,h (논리)  COLS
var p; var g; var out: Image; var n := 0; var cols := 4; var cw := 200; var ch := 130
func cut(mid: Vector2):
	g.hud._process(0.0)
	for k in 2: await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var im := get_viewport().get_texture().get_image(); im.convert(Image.FORMAT_RGB8)
	if OS.has_environment("GIFN"):
		var sm := im.duplicate(); sm.resize(640, 360, Image.INTERPOLATE_NEAREST); sm.save_png("/tmp/gif/%s_%03d.png" % [OS.get_environment("GIFN"), n])
		if n % 4: n += 1; return
	var q := Vector2i((mid - Vector2(cw, ch) / 2.0) * 3.0)
	q.x = clampi(q.x, 0, 1920 - cw*3); q.y = clampi(q.y, 0, 1080 - ch*3)
	out.blit_rect(im, Rect2i(q, Vector2i(cw * 3, ch * 3)), Vector2i(n % cols * cw * 3, n / cols * ch * 3)); n += 1
func run(k: int, act: Callable = func(_i): pass):
	for i in k: act.call(i); g.tick(1.0/60)
func scr(x, y): return Vector2(x - g.cam_x + 320.0, y)
func _ready():
	get_window().size = Vector2i(1920,1080); seed(4)
	Save.path = "user://ev_mw_bat2.json"; Save.settings_path="user://none.cfg"; Save.run = {}
	g = Game.new(); g.bot = func(_x): pass
	add_child(g); g.set_process(false)
	var what := OS.get_environment("WHAT")
	var stage := int(OS.get_environment("STAGE")) if OS.has_environment("STAGE") else 0
	g.night = 4 + stage * 10; g.phase = "fight"; g.plan.clear(); g.to_spawn = 5; g.spawn_t = 9999.0; g.wave = 1; g.wave_n = 1; g.rest_t = 9999.0
	g.backdrop.set_stage(stage)
	var hud := OS.has_environment("HUD")
	g.hud.visible = hud
	p = g.player; p.x = 480.0; g.cam_x = 480.0; p.d = 40.0
	if OS.has_environment("VEST"): g.gear.append("vest")
	var ats := Array(OS.get_environment("AT").split(",")).map(func(s): return int(s))
	if OS.has_environment("CROP"): var c := OS.get_environment("CROP").split(","); cw = int(c[0]); ch = int(c[1])
	if OS.has_environment("COLS"): cols = int(OS.get_environment("COLS"))
	out = Image.create(cols * cw * 3, ceili(float(ats.size()) / cols) * ch * 3, false, Image.FORMAT_RGB8)
	g.input.aim = p.pivot() + Vector2(150, 0)
	var mid := Vector2(480, 205)
	var each := func(_i): pass
	p.x=300.0; g.melee_id="bat2"; p.melee_out=true
	foe("walker",350.0,40.0,0.2,9e6)
	g._gain('melee','bat'); g._evolve('melee','bat')
	each = func(t):
		g.input.aim=p.pivot()+Vector2(0); g.input.fire=(t==20); p.hp=100.0
	var t := 0
	for a in ats:
		while t < a: each.call(t); g.tick(1.0/60); t += 1
		var m: Vector2 = Vector2(float(OS.get_environment("MID").split(",")[0]), float(OS.get_environment("MID").split(",")[1])) if OS.has_environment("MID") else scr(p.x + 60, 190)
		if what in ["spin", "roll", "quake", "drone", "place"]: m = scr(p.x + (30 if what == "place" else 0), 195)
		elif what == "giant" or what == "stun": m = scr(550, 200)
		elif what == "acid": m = scr(540, 200)
		elif what == "pet": m = scr(OS.get_environment("MX").to_float() if OS.has_environment("MX") else p.x, 180)
		if hud and OS.has_environment("HX"): m = Vector2(float(OS.get_environment("HX")), 335)
		if what == "pet" and OS.has_environment("LOG"): print("> ", t, " ", g.pet.state, " ", g.pet.act, " ", Vector2(g.pet.x, g.pet.y).round(), " ", g.marked != null)
		if OS.has_environment("DBG"): print("> ", t, " ", g.backdrop.time, " ", g.backdrop.inner_on(), " ", g.dark_t, " ", g.phase)
		await cut(m)
	out.save_png("/tmp/lk_mw_bat2.png"); print("> ok"); get_tree().quit()

func foe(type, x, d := 40.0, tint := -1.0, hp := 9e4):
	var z = g.add_zombie(type, x); z.d = d; z.hp = hp; z.max_hp = hp; z.entered = true; z.face = -1
	if tint >= 0.0: z.tint = tint
	return z
