class_name Spray
## 자잘한 효과 그림. 자리표는 tools/gen_spray.py 와 같다

const SHEET := preload("res://art/spray.png")
enum { SLUG, PELLET, NAIL, SPIKE, ARROW, WARHEAD, THRUST, THRUST_ICE, SCALPEL, JET, JET_BLUE }
const PROPS := ["cross", "tape", "shell", "box", "mag", "cash", "holster"]
const STAR_TIME := 0.2


## 부스러기 하나. 두 도트부터는 네모가 아니라 모난 조각이나 해진 연기 덩이다
static func bit(c: CanvasItem, at: Vector2, size: float, look: int, col: Color, soft: bool) -> void:
	var s := int(roundf(size))
	if s < 2:
		c.draw_rect(Rect2(at.round(), Vector2.ONE), col)
	elif soft and s > 2:
		c.draw_texture_rect_region(SHEET, Rect2(at.round() - Vector2(6, 6), Vector2(12, 12)), Rect2(((mini(s, 8) - 3) * 8 + look) * 12, 8, 12, 12), col)
	else:
		c.draw_texture_rect_region(SHEET, Rect2(at.round() - Vector2(4, 4), Vector2(8, 8)), Rect2(((mini(s, 6) - 2) * 8 + look) * 8, 0, 8, 8), col)


## 날아가는 것 뒤의 꼬리. back: 앞 끝에서 떨어진 거리, long: 지나온 만큼만 보인다
static func tail(c: CanvasItem, kind: int, at: Vector2, angle: float, back: float, long: float, now: float, tint := Color.WHITE) -> void:
	long = floorf(minf(64.0, long))
	if long < 1.0:
		return
	c.draw_set_transform(at, angle)
	c.draw_texture_rect_region(SHEET, Rect2(-back - long, -6, long, 12), Rect2(posmod(int(now * 24.0), 4) * 64 + 64.0 - long, 20 + kind * 12, long, 12), tint)
	c.draw_set_transform(Vector2.ZERO)


## 총구에서 뻗는 불줄기
static func jet(c: CanvasItem, at: Vector2, angle: float, blue: bool, now: float) -> void:
	c.draw_set_transform(at, angle, Vector2(1, -1 if cos(angle) < 0.0 else 1))
	c.draw_texture_rect_region(SHEET, Rect2(-1, -6, 52, 12), Rect2(posmod(int(now * 26.0), 4) * 64, 20 + (JET_BLUE if blue else JET) * 12, 52, 12))
	c.draw_set_transform(Vector2.ZERO)


## 쇠끼리 부딪힌 불꽃. k: 0~1
static func star(c: CanvasItem, at: Vector2, k: float, look: int, face := 1) -> void:
	c.draw_set_transform(at.round(), 0.0, Vector2(face, 1))
	c.draw_texture_rect_region(SHEET, Rect2(-24, -24, 48, 48), Rect2((look % 2 * 6 + clampi(int(k * 6.0), 0, 5)) * 48, 152, 48, 48))
	c.draw_set_transform(Vector2.ZERO)


## 납덩이가 찌그러지며 박힌 자국. k: 0~1
static func crush(c: CanvasItem, at: Vector2, k: float, look: int, angle: float) -> void:
	c.draw_set_transform(at.round(), angle, Vector2(1, -1 if cos(angle) < 0.0 else 1))
	c.draw_texture_rect_region(SHEET, Rect2(-24, -24, 48, 48), Rect2((look % 2 * 6 + clampi(int(k * 6.0), 0, 5)) * 48, 824, 48, 48))
	c.draw_set_transform(Vector2.ZERO)


## 섬광탄. k: 0~1
static func flare(c: CanvasItem, at: Vector2, k: float) -> void:
	c.draw_texture_rect_region(SHEET, Rect2(at.round() - Vector2(64, 64), Vector2(128, 128)), Rect2(clampi(int(k * 5.0), 0, 4) * 128, 664, 128, 128))


static func whirl(c: CanvasItem, at: Vector2, now: float) -> void:
	c.draw_texture_rect_region(SHEET, Rect2(at.round() - Vector2(20, 20), Vector2(40, 40)), Rect2(posmod(int(now * 30.0), 8) * 40, 200, 40, 40))


## 몸을 감싸는 보호막
static func dome(c: CanvasItem, mid: Vector2, col: Color, now: float) -> void:
	c.draw_texture_rect_region(SHEET, Rect2(mid.round() - Vector2(28, 42), Vector2(56, 84)), Rect2(posmod(int(now * 7.0), 8) * 56, 240, 56, 84), col)


## 한 겹이 깨져 흩어진다. k: 0~1
static func shatter(c: CanvasItem, mid: Vector2, col: Color, k: float) -> void:
	c.draw_texture_rect_region(SHEET, Rect2(mid.round() - Vector2(40, 52), Vector2(80, 104)), Rect2(clampi(int(k * 6.0), 0, 5) * 80, 324, 80, 104), col)


## 방어 태세의 판
static func stance(c: CanvasItem, mid: Vector2, face: int, col: Color, now: float) -> void:
	c.draw_set_transform(mid.round(), 0.0, Vector2(face, 1))
	c.draw_texture_rect_region(SHEET, Rect2(-36, -44, 72, 88), Rect2(posmod(int(now * 8.0), 6) * 72, 428, 72, 88), col)
	c.draw_set_transform(Vector2.ZERO)


## 차에서 떨어져 나온 조각: 0 문짝, 1 바퀴, 2 보닛
static func junk(c: CanvasItem, kind: int, at: Vector2, angle: float, col: Color) -> void:
	c.draw_texture_rect_region(SHEET, Rect2(at.round() - Vector2(16, 16), Vector2(32, 32)), Rect2(posmod(roundi(angle / TAU * 16.0), 16) * 32, 516 + kind * 32, 32, 32), col)


## 광선에 녹은 자국. k: 0 끓는다 ~ 1 식었다
static func brand(c: CanvasItem, at: Vector2, big: bool, k: float, a: float) -> void:
	c.draw_texture_rect_region(SHEET, Rect2(at.round() - Vector2(24, 8), Vector2(48, 16)), Rect2(clampi(int(k * 5.0), 0, 4) * 48, 612 + (16 if big else 0), 48, 16), Color(1, 1, 1, a))


## 공중에서 타는 조명탄
static func burning(c: CanvasItem, at: Vector2, now: float) -> void:
	c.draw_texture_rect_region(SHEET, Rect2(at.round() - Vector2(16, 16), Vector2(32, 32)), Rect2(posmod(int(now * 16.0), 6) * 32, 792, 32, 32))


static func prop(c: CanvasItem, id: String, at: Vector2, tint := Color.WHITE) -> void:
	c.draw_texture_rect_region(SHEET, Rect2(at, Vector2(16, 16)), Rect2(PROPS.find(id) * 16, 644, 16, 16), tint)


## 퍼지는 고리: 앞은 밝고 안쪽은 어두운 도트 고리. 군데군데 끊기고, 퍼질수록 얇아진다. k: 0~1
static func ring(c: CanvasItem, mid: Vector2, r: float, squash: float, k: float, col: Color, seed_: int) -> void:
	var n := int(TAU * r * 0.94)
	var a := (1.0 - k) * (0.6 + 0.4 * (1.0 - k)) * col.a
	var deep := col.darkened(0.35)
	var thick := 3 if k < 0.35 else 2 if k < 0.7 else 1
	mid = mid.round()
	for i in n:
		var t := float(i) / n
		var gap := sin(t * 43.0 + seed_) + sin(t * 101.0 - seed_ * 1.7) * 0.7
		if gap > 1.45 - 1.9 * k:
			continue
		var way := Vector2(cos(t * TAU), sin(t * TAU) * squash)
		var wob := r + sin(t * 31.0 + seed_) * 1.2
		c.draw_rect(Rect2((mid + way * wob).round(), Vector2.ONE), Color(col, a))
		if thick > 1 and gap < 1.0 - 1.2 * k:
			c.draw_rect(Rect2((mid + way * (wob - 1.0)).round(), Vector2.ONE), Color(deep, a * 0.85))
		if thick > 2 and gap < 0.3 and i % 2 == 0:
			c.draw_rect(Rect2((mid + way * (wob - 2.4)).round(), Vector2.ONE), Color(deep, a * 0.6))
