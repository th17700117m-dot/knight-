class_name Art
extends RefCounted
## 도트 그림 묶음. 그림 파일은 tools/gen_sprites.py, tools/gen_scenes.py 로 다시 만든다.

## size: 한 칸 크기, foot: 칸 안에서 발끝(기준점) 자리. 빈 곳을 잘라 낸 실제 자리는 cells.gd 에 있다
const SHEETS := {
	"hero": {"tex": preload("res://art/hero.png"), "size": Vector2(72, 72), "foot": Vector2(36, 69)},
	"walker": {"tex": preload("res://art/walker.png"), "size": Vector2(104, 88), "foot": Vector2(46, 84)},
	"runner": {"tex": preload("res://art/runner.png"), "size": Vector2(104, 88), "foot": Vector2(46, 84)},
	"bomber": {"tex": preload("res://art/bomber.png"), "size": Vector2(104, 100), "foot": Vector2(46, 96)},
	"spitter": {"tex": preload("res://art/spitter.png"), "size": Vector2(104, 84), "foot": Vector2(44, 80)},
	"armor": {"tex": preload("res://art/armor.png"), "size": Vector2(76, 76), "foot": Vector2(38, 73)},
	"walker_low": {"tex": preload("res://art/walker_low.png"), "size": Vector2(136, 84), "foot": Vector2(68, 80)},
	"runner_low": {"tex": preload("res://art/runner_low.png"), "size": Vector2(136, 84), "foot": Vector2(68, 80)},
	"bomber_low": {"tex": preload("res://art/bomber_low.png"), "size": Vector2(136, 84), "foot": Vector2(68, 80)},
	"spitter_low": {"tex": preload("res://art/spitter_low.png"), "size": Vector2(136, 84), "foot": Vector2(68, 80)},
	"armor_low": {"tex": preload("res://art/armor_low.png"), "size": Vector2(136, 84), "foot": Vector2(68, 80)},
	"armor_die": {"tex": preload("res://art/armor_die.png"), "size": Vector2(136, 84), "foot": Vector2(68, 80)},
	"spitter_die": {"tex": preload("res://art/spitter_die.png"), "size": Vector2(136, 84), "foot": Vector2(68, 80)},
	"runner_die": {"tex": preload("res://art/runner_die.png"), "size": Vector2(136, 84), "foot": Vector2(68, 80)},
	"walker_die": {"tex": preload("res://art/walker_die.png"), "size": Vector2(136, 84), "foot": Vector2(68, 80)},
	"arms": {"tex": preload("res://art/arms.png"), "size": Vector2(40, 40), "foot": Vector2(20, 20)},
	"dog": {"tex": preload("res://art/dog.png"), "size": Vector2(80, 52), "foot": Vector2(40, 49)},
	"bird": {"tex": preload("res://art/bird.png"), "size": Vector2(72, 72), "foot": Vector2(36, 38)},
	"boss10": {"tex": preload("res://art/boss10.png"), "size": Vector2(230, 180), "foot": Vector2(105, 174)},
	"monkey": {"tex": preload("res://art/monkey.png"), "size": Vector2(88, 96), "foot": Vector2(44, 72)},
	"boss20": {"tex": preload("res://art/boss20.png"), "size": Vector2(384, 282), "foot": Vector2(184, 276)},
	"final1": {"tex": preload("res://art/final1.png"), "size": Vector2(72, 72), "foot": Vector2(36, 69)},
	"final2": {"tex": preload("res://art/final2.png"), "size": Vector2(460, 272), "foot": Vector2(210, 266)},
	"final3": {"tex": preload("res://art/final3.png"), "size": Vector2(320, 214), "foot": Vector2(142, 208)},
	"crow": {"tex": preload("res://art/crow.png"), "size": Vector2(72, 64), "foot": Vector2(36, 38)},
	"owl": {"tex": preload("res://art/owl.png"), "size": Vector2(80, 72), "foot": Vector2(40, 40)},
	"boar": {"tex": preload("res://art/boar.png"), "size": Vector2(72, 44), "foot": Vector2(36, 41)},
	"fight_hero": {"tex": preload("res://art/fight_hero.png"), "size": Vector2(72, 72), "foot": Vector2(36, 69)},
	"fight_cop": {"tex": preload("res://art/fight_cop.png"), "size": Vector2(72, 72), "foot": Vector2(36, 69)},
	"survivor": {"tex": preload("res://art/survivor.png"), "size": Vector2(72, 72), "foot": Vector2(36, 69)},
	"items": {"tex": preload("res://art/items.png"), "size": Vector2(80, 80), "foot": Vector2(40, 40)},
	"brute": {"tex": preload("res://art/brute.png"), "size": Vector2(190, 170), "foot": Vector2(90, 166)},
	"fused": {"tex": preload("res://art/fused.png"), "size": Vector2(230, 176), "foot": Vector2(112, 170)},
	"icons": {"tex": preload("res://art/icons.png"), "size": ICON, "foot": Vector2.ZERO},
	"drops": {"tex": preload("res://art/drops.png"), "size": Vector2(40, 40), "foot": Vector2(20, 20)},
	"limbs": {"tex": preload("res://art/limbs.png"), "size": Vector2(32, 32), "foot": Vector2(16, 16)},
	"held": {"tex": preload("res://art/held.png"), "size": Vector2(60, 60), "foot": Vector2(30, 30)},
	"pieces": {"tex": preload("res://art/pieces.png"), "size": Vector2(72, 84), "foot": Vector2(34, 58)},
	"props": {"tex": preload("res://art/props.png"), "size": Vector2(40, 48), "foot": Vector2(20, 44)},
}

const WHITE := 2.9  ## 맞았을 때 곱하는 밝기. 하얗게 뜨되 그림의 결은 남는다
const ICON := Vector2(64, 56)  ## 상점 그림 한 칸

static var _info := {}
static var _dots: ShaderMaterial


## 도트를 또렷하게 늘리는 재질. 그림을 그리는 마디에 붙인다
static func sharpen(on: CanvasItem) -> void:
	if _dots == null:
		_dots = ShaderMaterial.new()
		_dots.shader = preload("res://scripts/dots.gdshader")
	on.material = _dots
	on.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR


## 그림 묶음의 자리표. 팔을 잃은 모습(_a1)이나 가드(_g2)는 원래 그림과 같은 장에 들어 있다
static func info(id: String) -> Dictionary:
	if not _info.has(id):
		var data: Array = Cells.DATA[id]
		var cells := unpack(data[3])
		var home := id if SHEETS.has(id) else id.left(id.length() - 3)
		_info[id] = {"tex": SHEETS[home].tex, "foot": SHEETS[home].foot, "cols": data[0], "rows": data[1], "under": data[2], "cells": cells}
	return _info[id]


## 두 바이트씩 묶어 둔 자리표를 숫자로 푼다
static func unpack(text: String) -> PackedInt32Array:
	var bytes := Marshalls.base64_to_raw(text)
	var out := PackedInt32Array()
	out.resize(bytes.size() / 2)
	for i in out.size():
		out[i] = bytes.decode_s16(i * 2)
	return out


static func rows(id: String) -> int:
	return info(id).rows


## face가 -1이면 좌우를 뒤집는다
static func draw(c: CanvasItem, id: String, row: int, frame: int, at: Vector2, face := 1, rot := 0.0, tint := Color.WHITE, white := false, scale := 1.0) -> void:
	c.draw_set_transform(at, rot, Vector2(face, 1) * scale)
	stamp(c, id, row, frame, Color(WHITE, WHITE, WHITE, tint.a) if white else tint)
	c.draw_set_transform(Vector2.ZERO)


## 지금 놓인 자리에 그대로 찍는다. 둘레의 빈 점 하나까지 함께 그려야 가장자리가 매끈하다
static func stamp(c: CanvasItem, id: String, row: int, frame: int, tint := Color.WHITE) -> void:
	var s := info(id)
	if s.under != "":
		stamp(c, s.under, row, frame, tint)
	var k: int = (row * int(s.cols) + frame) * 6
	var q: PackedInt32Array = s.cells
	if q[k + 2] == 0:
		return
	var size := Vector2(q[k + 2] + 2, q[k + 3] + 2)
	c.draw_texture_rect_region(s.tex, Rect2(Vector2(q[k + 4] - 1, q[k + 5] - 1) / Cells.K - s.foot, size / Cells.K), Rect2(Vector2(q[k] - 1, q[k + 1] - 1), size), tint)


## 상점 그림 한 칸을 떼어 낸 것
static func icon(id: String) -> AtlasTexture:
	return cut("icons", Hitbox.ICONS.find(id), ICON)


static func cut(id: String, frame: int, size: Vector2) -> AtlasTexture:
	var q: PackedInt32Array = info(id).cells
	var k := frame * 6
	var out := AtlasTexture.new()
	out.atlas = info(id).tex
	out.region = Rect2(q[k], q[k + 1], q[k + 2], q[k + 3])
	out.margin = Rect2(Vector2(q[k + 4], q[k + 5]), size * Cells.K - Vector2(q[k + 2], q[k + 3]))
	return out


## 좀비가 든 무기. at은 쥔 손. angle은 오른쪽을 볼 때의 각도
static func draw_held(c: CanvasItem, id: String, at: Vector2, angle: float, face: int, tint := Color.WHITE, white := false) -> void:
	draw(c, "held", Data.FOE_ARMS.keys().find(id), posmod(roundi((rad_to_deg(angle) + 180.0) / 15.0), 24), at, face, 0.0, tint, white)
