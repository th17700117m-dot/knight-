class_name Swath
## 휘두른 자국을 도트로 찍는다. 날 쪽은 밝고 또렷하고, 뒤로 갈수록 결을 따라 찢어지며 가늘어진다

const W := 440  ## 몸을 가운데 둔 판의 크기
const H := 260
const MID := Vector2(220, 170)

static var kept := {}  ## 그리는 이마다 마지막으로 찍은 판 {step, runs}


## outer, inner: 무기 끝과 안쪽이 지나온 길(오래된 것부터). hidden: 몸 너머라 안 보이는 토막.
## ramp: 어두운 것부터 네 색, body: 결이 메워진 정도 0~1, gone: 사라진 정도 0~1. key 와 step 이 그대로면 전에 찍은 것을 다시 쓴다
static func draw(c: CanvasItem, key: String, step: int, outer: PackedVector2Array, inner: PackedVector2Array, hidden: Array, ramp: Array, body: float, gone: float) -> void:
	var old: Dictionary = kept.get(key, {})
	if old.get("step", -1) != step:
		old = {"step": step, "runs": _bake(outer, inner, hidden, body, gone, step)}
		kept[key] = old
	for r: Array in old.runs:
		c.draw_rect(r[0], ramp[r[1]])


static func _bake(outer: PackedVector2Array, inner: PackedVector2Array, hidden: Array, body: float, gone: float, seed_: int) -> Array:
	var cells := PackedByteArray()
	cells.resize(W * H)
	var top := H
	var low := 0
	var n := outer.size() - 1
	for i in n:
		if hidden[i]:
			continue
		var wide := maxi(1, int(outer[i + 1].distance_to(inner[i + 1])))
		var along := maxi(1, ceili(maxf(outer[i].distance_to(outer[i + 1]), inner[i].distance_to(inner[i + 1])) * 1.35))
		for a in along:
			var f := float(a) / along
			var q := (i + f) / n  # 0 꼬리 ~ 1 날
			var from := outer[i].lerp(outer[i + 1], f)
			var to := inner[i].lerp(inner[i + 1], f)
			var steps := ceili(wide * 1.35)
			for j in steps + 1:
				var v := float(j) / steps  # 0 바깥 ~ 1 안쪽
				var strand := int(v * wide * 0.8)
				var grain := _hash(strand * 7 + 3)
				var power := q * (1.15 - 0.5 * v) + body * 0.3 - gone * (0.75 + 0.5 * grain) - v * v * (1.0 - body) * 0.6
				if power < 0.28 + 0.5 * grain * (1.0 - body * 0.6):
					continue
				if q < 0.75 and grain > 0.45 and _hash(strand * 31 + int(q * 14.0) + seed_ / 3) > 0.45 + body * 0.4:  # 결이 끊긴다
					continue
				var tone := 1
				if v < 0.09 or v * wide < 1.3:
					tone = 4 if q > 0.45 else 3
				elif power > 0.98 and v < 0.45:
					tone = 3
				elif power > 0.66:
					tone = 2
				if grain > 0.72 and tone > 1:
					tone -= 1
				var p := from.lerp(to, v) + MID
				var x := int(p.x)
				var y := int(p.y)
				if x < 0 or y < 0 or x >= W or y >= H:
					continue
				var at := y * W + x
				if cells[at] < tone:
					cells[at] = tone
				top = mini(top, y)
				low = maxi(low, y)
	var runs := []
	for y in range(top, low + 1):
		var x := 0
		while x < W:
			var t := cells[y * W + x]
			if t == 0:
				x += 1
				continue
			var end := x + 1
			while end < W and cells[y * W + end] == t:
				end += 1
			runs.append([Rect2(x - MID.x, y - MID.y, end - x, 1), t - 1])
			x = end
	return runs


static func _hash(n: int) -> float:
	return fposmod(sin(n * 12.9898) * 43758.5453, 1.0)
