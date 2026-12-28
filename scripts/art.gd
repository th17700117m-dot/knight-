class_name Art
extends RefCounted
## 도트 그림 묶음. 그림 파일은 tools/gen_sprites.py, tools/gen_scenes.py 로 다시 만든다.

## size: 한 칸 크기, foot: 칸 안에서 발끝(기준점) 자리, cycle: 걷기 한 바퀴에 나아가는 거리(px)
const SHEETS := {
	"hero": {"tex": preload("res://art/hero.png"), "size": Vector2(72, 72), "foot": Vector2(36, 69), "cycle": 52.0},
	"walker": {"tex": preload("res://art/walker.png"), "size": Vector2(72, 72), "foot": Vector2(36, 69), "cycle": 38.0},
	"runner": {"tex": preload("res://art/runner.png"), "size": Vector2(72, 72), "foot": Vector2(36, 69), "cycle": 78.0},
	"bomber": {"tex": preload("res://art/bomber.png"), "size": Vector2(72, 72), "foot": Vector2(36, 69), "cycle": 32.0},
	"spitter": {"tex": preload("res://art/spitter.png"), "size": Vector2(76, 76), "foot": Vector2(38, 73), "cycle": 40.0},
	"armor": {"tex": preload("res://art/armor.png"), "size": Vector2(76, 76), "foot": Vector2(38, 73), "cycle": 34.0},
	"walker_low": {"tex": preload("res://art/walker_low.png"), "size": Vector2(136, 84), "foot": Vector2(68, 80), "cycle": 26.0},
	"runner_low": {"tex": preload("res://art/runner_low.png"), "size": Vector2(136, 84), "foot": Vector2(68, 80), "cycle": 26.0},
	"bomber_low": {"tex": preload("res://art/bomber_low.png"), "size": Vector2(136, 84), "foot": Vector2(68, 80), "cycle": 26.0},
	"spitter_low": {"tex": preload("res://art/spitter_low.png"), "size": Vector2(136, 84), "foot": Vector2(68, 80), "cycle": 26.0},
	"armor_low": {"tex": preload("res://art/armor_low.png"), "size": Vector2(136, 84), "foot": Vector2(68, 80), "cycle": 26.0},
	"dog": {"tex": preload("res://art/dog.png"), "size": Vector2(72, 44), "foot": Vector2(36, 41), "cycle": 62.0},
	"bird": {"tex": preload("res://art/bird.png"), "size": Vector2(64, 56), "foot": Vector2(32, 32), "cycle": 40.0},
	"boss10": {"tex": preload("res://art/boss10.png"), "size": Vector2(180, 160), "foot": Vector2(90, 156), "cycle": 64.0},
	"boss20": {"tex": preload("res://art/boss20.png"), "size": Vector2(180, 170), "foot": Vector2(90, 166), "cycle": 100.0},
	"final1": {"tex": preload("res://art/final1.png"), "size": Vector2(72, 72), "foot": Vector2(36, 69), "cycle": 58.0},
	"final2": {"tex": preload("res://art/final2.png"), "size": Vector2(112, 96), "foot": Vector2(56, 92), "cycle": 62.0},
	"final3": {"tex": preload("res://art/final3.png"), "size": Vector2(230, 190), "foot": Vector2(115, 186), "cycle": 88.0},
	"arms": {"tex": preload("res://art/arms.png"), "size": Vector2(104, 104), "foot": Vector2(52, 52)},
	"spear": {"tex": preload("res://art/spear.png"), "size": Vector2(176, 176), "foot": Vector2(88, 88)},
	"arms_cop": {"tex": preload("res://art/arms_cop.png"), "size": Vector2(104, 104), "foot": Vector2(52, 52)},
	"spear_cop": {"tex": preload("res://art/spear_cop.png"), "size": Vector2(176, 176), "foot": Vector2(88, 88)},
	"spear2": {"tex": preload("res://art/spear2.png"), "size": Vector2(176, 176), "foot": Vector2(88, 88)},
	"spear2_cop": {"tex": preload("res://art/spear2_cop.png"), "size": Vector2(176, 176), "foot": Vector2(88, 88)},
	"crow": {"tex": preload("res://art/crow.png"), "size": Vector2(56, 48), "foot": Vector2(28, 28)},
	"owl": {"tex": preload("res://art/owl.png"), "size": Vector2(56, 48), "foot": Vector2(28, 28)},
	"boar": {"tex": preload("res://art/boar.png"), "size": Vector2(72, 44), "foot": Vector2(36, 41)},
	"survivor": {"tex": preload("res://art/survivor.png"), "size": Vector2(72, 72), "foot": Vector2(36, 69)},
	"held": {"tex": preload("res://art/held.png"), "size": Vector2(60, 60), "foot": Vector2(30, 30)},
	"props": {"tex": preload("res://art/props.png"), "size": Vector2(40, 48), "foot": Vector2(20, 44)},
	"car": {"tex": preload("res://art/car.png"), "size": Vector2(134, 48), "foot": Vector2(67, 30)},
}

static var whites := {}


## 맞았을 때 번쩍이는 새하얀 그림
static func _white(id: String) -> Texture2D:
	if not whites.has(id):
		var tex: Texture2D = SHEETS[id].tex
		var im := tex.get_image()
		if im == null:
			return tex
		im.convert(Image.FORMAT_RGBA8)
		var px := im.get_data()
		for i in range(0, px.size(), 4):
			px[i] = 255
			px[i + 1] = 255
			px[i + 2] = 255
		whites[id] = ImageTexture.create_from_image(Image.create_from_data(im.get_width(), im.get_height(), false, Image.FORMAT_RGBA8, px))
	return whites[id]


static func rows(id: String) -> int:
	return int(SHEETS[id].tex.get_height() / SHEETS[id].size.y)


## face가 -1이면 좌우를 뒤집는다. frame은 줄을 넘겨 세어도 된다(8칸짜리 줄의 9번은 다음 줄 두 번째 칸)
static func draw(c: CanvasItem, id: String, row: int, frame: int, at: Vector2, face := 1, rot := 0.0, tint := Color.WHITE, white := false, scale := 1.0) -> void:
	var s: Dictionary = SHEETS[id]
	var size: Vector2 = s.size
	var cols := int(s.tex.get_width() / size.x)
	c.draw_set_transform(at.round(), rot, Vector2(face, 1) * scale)
	c.draw_texture_rect_region(_white(id) if white else s.tex, Rect2(-s.foot, size),
		Rect2(Vector2(frame % cols, row + frame / cols) * size, size), tint)
	c.draw_set_transform(Vector2.ZERO)


## 총이나 근접 무기를 든 두 팔. who: 비우면 주인공, "_cop"이면 동료 경찰의 소매. at은 어깨. 5도마다 그려 둔 그림에서 가장 가까운 걸 고른다
static func draw_arms(c: CanvasItem, id: String, at: Vector2, angle: float, face: int, white := false, who := "") -> void:
	var a := angle if face > 0 else wrapf(PI - angle, -PI, PI)
	draw(c, "arms" + who, Hitbox.ARMS.find(id), clampi(roundi((rad_to_deg(a) + 90.0) / 5.0), 0, 36), at, face, 0.0, Color.WHITE, white)


## 허리 옆에서 낮게 잡은 창. push: 0 겨누기, 1 내미는 중, 2 끝까지 찌름
static func draw_spear(c: CanvasItem, at: Vector2, angle: float, face: int, push: int, white := false, who := "", id := "spear") -> void:
	var a := angle if face > 0 else wrapf(PI - angle, -PI, PI)
	draw(c, id + who, push, clampi(roundi((rad_to_deg(a) + 90.0) / 5.0), 0, 36), at, face, 0.0, Color.WHITE, white)


## 좀비가 든 무기. at은 쥔 손. angle은 오른쪽을 볼 때의 각도
static func draw_held(c: CanvasItem, id: String, at: Vector2, angle: float, face: int, tint := Color.WHITE, white := false) -> void:
	draw(c, "held", Data.FOE_ARMS.keys().find(id), posmod(roundi((rad_to_deg(angle) + 180.0) / 15.0), 24), at, face, 0.0, tint, white)
