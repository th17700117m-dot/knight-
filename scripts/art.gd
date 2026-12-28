class_name Art
extends RefCounted
## 도트 그림 묶음. 그림 파일은 tools/gen_sprites.py, tools/gen_scenes.py 로 다시 만든다.

## size: 한 칸 크기, foot: 칸 안에서 발끝(기준점) 자리
const SHEETS := {
	"hero": {"tex": preload("res://art/hero.png"), "size": Vector2(72, 72), "foot": Vector2(36, 69)},
	"walker": {"tex": preload("res://art/walker.png"), "size": Vector2(72, 72), "foot": Vector2(36, 69)},
	"runner": {"tex": preload("res://art/runner.png"), "size": Vector2(72, 72), "foot": Vector2(36, 69)},
	"bomber": {"tex": preload("res://art/bomber.png"), "size": Vector2(104, 100), "foot": Vector2(46, 96)},
	"spitter": {"tex": preload("res://art/spitter.png"), "size": Vector2(76, 76), "foot": Vector2(38, 73)},
	"armor": {"tex": preload("res://art/armor.png"), "size": Vector2(76, 76), "foot": Vector2(38, 73)},
	"walker_low": {"tex": preload("res://art/walker_low.png"), "size": Vector2(136, 84), "foot": Vector2(68, 80)},
	"runner_low": {"tex": preload("res://art/runner_low.png"), "size": Vector2(136, 84), "foot": Vector2(68, 80)},
	"bomber_low": {"tex": preload("res://art/bomber_low.png"), "size": Vector2(136, 84), "foot": Vector2(68, 80)},
	"spitter_low": {"tex": preload("res://art/spitter_low.png"), "size": Vector2(136, 84), "foot": Vector2(68, 80)},
	"armor_low": {"tex": preload("res://art/armor_low.png"), "size": Vector2(136, 84), "foot": Vector2(68, 80)},
	"walker_g2": {"tex": preload("res://art/walker_g2.png"), "size": Vector2(72, 72), "foot": Vector2(36, 69)},
	"walker_g1": {"tex": preload("res://art/walker_g1.png"), "size": Vector2(72, 72), "foot": Vector2(36, 69)},
	"walker_a1": {"tex": preload("res://art/walker_a1.png"), "size": Vector2(72, 72), "foot": Vector2(36, 69)},
	"walker_a0": {"tex": preload("res://art/walker_a0.png"), "size": Vector2(72, 72), "foot": Vector2(36, 69)},
	"walker_low_a1": {"tex": preload("res://art/walker_low_a1.png"), "size": Vector2(136, 84), "foot": Vector2(68, 80)},
	"walker_low_a0": {"tex": preload("res://art/walker_low_a0.png"), "size": Vector2(136, 84), "foot": Vector2(68, 80)},
	"arms": {"tex": preload("res://art/arms.png"), "size": Vector2(40, 40), "foot": Vector2(20, 20)},
	"dog": {"tex": preload("res://art/dog.png"), "size": Vector2(80, 52), "foot": Vector2(40, 49)},
	"bird": {"tex": preload("res://art/bird.png"), "size": Vector2(72, 72), "foot": Vector2(36, 38)},
	"boss10": {"tex": preload("res://art/boss10.png"), "size": Vector2(180, 160), "foot": Vector2(90, 156)},
	"boss20": {"tex": preload("res://art/boss20.png"), "size": Vector2(180, 170), "foot": Vector2(90, 166)},
	"final1": {"tex": preload("res://art/final1.png"), "size": Vector2(72, 72), "foot": Vector2(36, 69)},
	"final2": {"tex": preload("res://art/final2.png"), "size": Vector2(112, 96), "foot": Vector2(56, 92)},
	"final3": {"tex": preload("res://art/final3.png"), "size": Vector2(230, 190), "foot": Vector2(115, 186)},
	"crow": {"tex": preload("res://art/crow.png"), "size": Vector2(56, 48), "foot": Vector2(28, 28)},
	"owl": {"tex": preload("res://art/owl.png"), "size": Vector2(56, 48), "foot": Vector2(28, 28)},
	"boar": {"tex": preload("res://art/boar.png"), "size": Vector2(72, 44), "foot": Vector2(36, 41)},
	"survivor": {"tex": preload("res://art/survivor.png"), "size": Vector2(72, 72), "foot": Vector2(36, 69)},
	"items": {"tex": preload("res://art/items.png"), "size": Vector2(80, 80), "foot": Vector2(40, 40)},
	"barricade": {"tex": preload("res://art/barricade.png"), "size": Vector2(96, 160), "foot": Vector2(48, 46)},
	"limbs": {"tex": preload("res://art/limbs.png"), "size": Vector2(32, 32), "foot": Vector2(16, 16)},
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
		var all := Rect2i(Vector2i.ZERO, im.get_size())
		var fill := Image.create_empty(all.size.x, all.size.y, false, Image.FORMAT_RGBA8)
		fill.fill(Color.WHITE)
		var out := Image.create_empty(all.size.x, all.size.y, false, Image.FORMAT_RGBA8)
		out.blit_rect_mask(fill, im, all, Vector2i.ZERO)
		whites[id] = ImageTexture.create_from_image(out)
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


## 좀비가 든 무기. at은 쥔 손. angle은 오른쪽을 볼 때의 각도
static func draw_held(c: CanvasItem, id: String, at: Vector2, angle: float, face: int, tint := Color.WHITE, white := false) -> void:
	draw(c, "held", Data.FOE_ARMS.keys().find(id), posmod(roundi((rad_to_deg(angle) + 180.0) / 15.0), 24), at, face, 0.0, tint, white)
