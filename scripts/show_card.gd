class_name ShowCard
extends ShopShow
## 카드를 산 순간: 도장 찍히듯 눌렸다가 등급 빛깔의 불티와 쇳조각을 튀기며 가진 것 목록으로 빨려 들어간다. 손을 막지 않는다

const HOLD := 0.13
const FLY := 0.3

var face: Control  ## 카드를 똑같이 그린 것
var from := Rect2()
var to := Vector2(478, 240)
var tone := GOLD
var tint := Color.WHITE
var gore := false
var landed := false


func _ready() -> void:
	super()
	mouse_filter = MOUSE_FILTER_IGNORE
	if face != null:
		face.pivot_offset = from.size / 2.0
		add_child(face)
		settle(face)
	var mid := from.get_center()
	if gore:
		for i in 46:
			bit(mid + Vector2(randf_range(-60, 60), randf_range(-28, 28)), Vector2.from_angle(randf() * TAU) * randf_range(30, 260), randf_range(0.35, 0.9), {"kind": "blood", "g": 620.0})
	for i in 26:  # 네 변에서 튄다
		var side := randi() % 4
		var u := randf()
		var at: Vector2 = from.position + from.size * [Vector2(u, 0), Vector2(1, u), Vector2(u, 1), Vector2(0, u)][side]
		var way := (at - mid).normalized()
		if i % 3 == 0:
			bit(at, way * randf_range(60, 190) + Vector2(0, -60), randf_range(0.4, 0.8), {"kind": "shard", "tone": tone})
		else:
			bit(at, way * randf_range(40, 170), randf_range(0.2, 0.55), {"tone": tone, "g": 90.0, "drag": 2.5})


func _step(_dt: float) -> void:
	if face != null and is_instance_valid(face):
		if t < HOLD:
			var k := t / HOLD
			face.position = from.position
			face.scale = Vector2.ONE * (1.0 + 0.09 * sin(k * PI) - 0.05 * (1.0 - k))
			face.modulate = Color.WHITE.lerp(Color(2.4, 2.4, 2.2), 1.0 - k)
		else:
			var k := clampf((t - HOLD) / FLY, 0.0, 1.0)
			var q := k * k
			var a := from.position
			var b := to - from.size / 2.0
			face.position = a.lerp(b, q) + Vector2(0, -26.0 * sin(k * PI))
			face.scale = Vector2.ONE * lerpf(1.0, 0.08, q)
			face.rotation = 0.25 * q * signf(b.x - a.x + 0.1)
			if k >= 1.0:
				face.queue_free()
				face = null
	if t >= HOLD + FLY and not landed and from.size.x > 0.0:
		landed = true
		sparks(to, 12, 90.0, tone)
		if not gore:
			Sfx.play("ready", 1.25, 0.0)
	if t > HOLD + FLY + 0.75:
		end()


func _draw() -> void:
	draw_bits()
