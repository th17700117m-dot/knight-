class_name ShowItem
extends ShopShow
## 장비, 동료, 소모품을 산 순간. 그 칸에서 물건이 번쩍 튀어 오르고 불티가 튄다. 손을 막지 않는다

var id := ""
var at := Vector2.ZERO  ## 그림 한가운데
var tone := GOLD


func _ready() -> void:
	super()
	mouse_filter = MOUSE_FILTER_IGNORE
	sparks(at, 22, 170.0, tone, Vector2(20, 14))
	shards(at + Vector2(0, 14), 7, 150.0, Vector2(24, 4))


func _step(_dt: float) -> void:
	if t > 0.9:
		end()


func _draw() -> void:
	if t < 0.34 and id != "":
		var k := t / 0.34
		var hop := sin(k * PI)
		icon(id, at + Vector2(0, -7.0 * hop).round(), 1.0 + 0.16 * hop)
		draw_set_transform((at + Vector2(0, -7.0 * hop)).round(), 0.0, Vector2.ONE * (1.0 + 0.16 * hop))
		var glow := Color(1.0, 0.97, 0.86, maxf(0.0, 0.9 - k * 1.5))
		if glow.a > 0.0:
			for p in mask(id):
				draw_rect(Rect2(p, Vector2.ONE), glow)
		draw_set_transform(Vector2.ZERO)
	draw_bits()
