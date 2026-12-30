class_name ShowUnlock
extends ShopShow
## 진화가 풀린 순간: 무기 칸들에 감긴 쇠사슬이 위에서부터 차례로 끊어져 떨어지고 진화 단추에 불이 들어온다

const FIRST := 0.42
const GAP := 0.24
const ROW := Vector2(304, 66)

var rows: Array[Vector2] = []  ## 칸들의 왼쪽 위
var broke := 0


func _ready() -> void:
	super()
	mouse_filter = MOUSE_FILTER_STOP
	Sfx.play("chain", 1.0, 0.0)


func skip() -> void:
	if broke < rows.size():
		t = maxf(t, FIRST + GAP * rows.size())
	else:
		end()


## 한 칸을 가로지르는 사슬 두 줄의 고리 자리
func _links(at: Vector2) -> Array:
	var out := []
	for k in 2:
		var a := at + Vector2(4, 6 if k == 0 else 60)
		var b := at + Vector2(300, 60 if k == 0 else 6)
		var n := 32
		for i in n + 1:
			var u := i / float(n)
			out.append([a.lerp(b, u) + Vector2(0, 5.0 * sin(u * PI)), (b - a).angle() + 0.05 * cos(u * PI), i % 2])
	return out


func _step(_dt: float) -> void:
	while broke < rows.size() and t >= FIRST + GAP * broke:
		var at := rows[broke]
		broke += 1
		Sfx.play("chain_snap", 0.94 + 0.05 * broke, 0.0)
		var mid := at + ROW / 2.0
		for it in _links(at):
			var from: Vector2 = it[0]
			var way := (from - mid).normalized()
			bit(from, way * randf_range(10, 120) + Vector2(randf_range(-30, 30), randf_range(-150, -10)), randf_range(0.7, 1.1), {"kind": "link", "look": 2 if from.distance_to(mid) < 26.0 else it[2], "a": it[1], "g": 760.0, "w": randf_range(-12, 12)})
		bit(mid, Vector2(randf_range(-30, 30), -110), 1.2, {"kind": "lock", "a": 0.0, "g": 760.0, "w": randf_range(-4, 4)})
		sparks(mid, 26, 260.0, GOLD, Vector2(16, 12))
		shards(mid, 8, 200.0, Vector2(14, 10))
	if t > FIRST + GAP * rows.size() + 0.75:
		end()


func _draw() -> void:
	for i in rows.size():
		var at := rows[i]
		var gone := t - (FIRST + GAP * i)
		if gone < 0.0:
			var come := clampf((t - 0.03 * i) / 0.14, 0.0, 1.0)  # 처음에 사슬이 팽팽하게 걸린다
			var shake := Vector2(randf_range(-1.6, 1.6), randf_range(-1.2, 1.2)) * clampf(1.0 + gone / 0.2, 0.0, 1.0)
			draw_rect(Rect2(at, ROW), Color(0.02, 0.02, 0.03, 0.42 * come))
			var links := _links(at)
			for pass_ in 2:
				for q in links.size():
					if q % 33 / 33.0 > come or links[q][2] != pass_:
						continue
					draw_set_transform((links[q][0] + shake).round(), links[q][1])
					put(LINK[links[q][2]], -LINK[links[q][2]].size / 2.0)
			draw_set_transform(Vector2.ZERO)
			if come >= 1.0:
				put(LOCK[0], (at + ROW / 2.0 - Vector2(13, 14) + shake * 1.4).round())
		elif gone < 0.55:  # 진화 단추에 불이 들어온다
			var r := Rect2(at + Vector2(106, 46), Vector2(52, 17))
			var k := gone / 0.55
			for n in 4:
				draw_rect(r.grow(n * 2.0 - 1.0 + 3.0 * k), Color(1.0, 0.82, 0.4, (1.0 - k) * (0.42 - 0.1 * n)), n == 0)
	draw_bits()
