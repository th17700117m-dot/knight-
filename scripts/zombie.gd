class_name Zombie
extends RefCounted
## 좀비 한 마리. x는 좌우, d는 바닥의 깊이, y는 높이(땅에 서면 GROUND).
## 화면에는 (x, y + d)에 그려지고, 총알은 화면에 보이는 대로 맞는다.

const PART_NAMES := ["head", "body", "legs"]

var type: String
var info: Dictionary
var x: float
var y: float = Data.GROUND
var d := 0.0
var lane := randf_range(-32.0, 32.0)
var vy := 0.0
var knock := 0.0
var hp: float
var max_hp: float
var speed: float
var dmg: float
var w: float
var h: float
var face := 1
var flash := 0.0
var flash_wait := 0.0  ## 다음에 번쩍일 수 있을 때까지
var opened := -1.0  ## 처음 다친 시각
var burn := 0.0
var burn_dps := 0.0
var burn_tick := 0.0
var chill_t := 0.0  ## 냉각탄: 남은 시간과 느려지는 비율
var chill := 0.0
var poison_t := 0.0
var bleed := 0.0  ## 아직 안 들어간 출혈 피해
var bleed_t := 0.0
var bleed_tick := 0.0
var stun_t := 0.0
var nails: Array = []  ## 몸에 박힌 못 [발밑에서 잰 자리, 각도, 대못인가]
var jolt_t := 0.0  ## 톱날에 걸려 움찔거리는 시간
var age := 0.0
var marks := {}  ## 몸에 남은 속성탄의 흔적: 종류 -> [맞은 자리(몸 안의 비율), 시작한 때] (status.gd)
var zap_t := 0.0  ## 감전되어 떠는 시간. 겉모습뿐이다
var ice_t := 0.0  ## 얼어붙은 시간과 그동안 더 받는 피해
var brittle := 0.0
var slipped := -9.0
var push_room := Data.KNOCK_ROOM  ## 앞으로 밀릴 수 있는 거리. 조금씩 다시 찬다
var flank := 0  ## 방패를 피해 위(-1)나 아래(1)로 돌아가는 중
var fling_v := 0.0  ## 배트에 맞아 날아가는 속도
var front := false  ## 침 뱉기: 하늘 대신 앞으로 뱉는다
var prowl := false  ## 개가 몸을 낮추고 노려보며 도는 중
var lured := false  ## 유인 장치에 끌려가는 중
var state := "walk"
var timer := 0.0
var state_len := 0.0  ## 지금 동작의 전체 길이. 그림을 고르게 나눠 보여 줄 때 쓴다
var gait := 0  ## 걸음새
var att := 0  ## 이번에 쓰는 공격 동작
const HURT_TIME := 0.15
const LEAP_SHOW := 130.0  ## 개가 뛰어오를 때의 세로 속도. 오름과 내림에 맞춰 몸이 돈다
var hurt_t := 0.0  ## 움찔하는 중
var hurt_head := false
var flinched := 9.0
var stuck_t := 0.0  ## 바리케이드에 막혀 있던 시간
var enraged_once := false
var rush_t := 0.0  ## 반쪽이 주사를 맞고 빨라진 시간
var bar_t := 0.0  ## 체력 막대가 보이는 시간 (scripts/bars.gd)
var bar_lost := 0.0  ## 방금 깎인 만큼 늦게 따라 줄어드는 값
var bar_row := -1.0
var bar_full := false
var bar_at := Vector2.ZERO
var drift := 0.0  ## 위아래로 걷는 빠르기
var still_t := 0.0  ## 제자리에 선 시간
var idle_t := randf() * 3.0
var way := 1  ## 덮치는 방향. 덮치는 동안엔 못 바꾼다
var fuse := 0.0  ## 터지기까지 남은 시간. 0이면 안 부풀었다
var alt := 0.0  ## 새가 지금 나는 높이
var dive_v := 150.0
var wave := randf() * TAU
var cooldown := 0.0
var anim := randf() * 10.0
var tint := randf()
var dead := false
var entered := false
var attack_no := 0
var pin := 0  ## 연습장에서 되풀이시키는 보스 기술. 0이면 원래 차례대로
var leg_dmg := 0.0
var down := 0.0  ## 0보다 크면 넘어져 있다
var fall_dir := 1
var fall_t := 9.0  ## 넘어지기 시작한 뒤 지난 시간
var cried := false  ## 변하는 동안 한 번만 울부짖는다
var crawl := false  ## 다리를 못 쓰게 되어 기어 다닌다
var arm := ""  ## 무장 좀비가 들고 나온 근접 무기
var arms := 2  ## 남은 팔. 가까운 팔(무기를 쥔 팔)부터 떨어진다
var arm_dmg := 0.0
var guard_t := 0.0  ## 팔로 얼굴을 가리는 시간
var guard_up := 0.0  ## 팔을 올린 뒤 지난 시간
var crawl_t := 0.0  ## 일어설 때까지 기는 시간
var rise_t := 0.0  ## 엎드렸다가 일어서는 중
var bomb := false  ## 수류탄을 쥔 새
var mutant := false
var told := -9.0  ## "면역"을 마지막으로 띄운 시각
var same_lane := false
var knee_t := -99.0  ## 폭발 좀비가 무릎을 꿇고 있을 시간. 0 아래로는 일어난 뒤 지난 시간
var entrance := false  ## 고릴라가 들어서며 울었는가
var stage := 1  ## 최종 보스의 단계: 1 인간, 2 반쪽, 3 괴물
var aim := 0.0
var shots_left := 0
const RIFLE := "rifle"  ## 의사의 총. 플레이어의 돌격소총과 같은 총이고 수치도 같은 표에서 읽는다
var mag: int = Data.WEAPONS[RIFLE].mag
var load_t := 0.0  ## 탄창을 갈아 끼우는 중
var load_tilt := 0.0
var ejected := false
var seated := false
var gun_cd := 0.0
var kick := 0.0
var bloom := 0.0
var burst := 0
var dodge_cd := 0.0
var pressed := 0.0  ## 의사가 총에 몰린 정도. 1이 되면 스스로 구른다
var pressed_at := -1.0
var press_cd := 0.0
var goal_d := 36.0
var roll_dir := Vector2.ZERO
var leap_from := Vector2.ZERO
var dug := 0.0  ## 땅 밑으로 지나온 거리. 금 간 자국을 띄엄띄엄 남긴다
var leap_to := Vector2.ZERO
var strike_len := 0.22
var strike := 0.0  ## 때리는 그림을 보여 줄 시간
var thrown := 0  ## 군체 좀비가 몸에서 뜯어 던진 사람 수
var shed := false  ## 막 던졌다. 팔을 거두고 나면 몸이 줄어든다
var bonus := 0.0  ## 갈라져 나온 좀비가 나눠 가진 군체의 달러
var slam_at := Vector2.ZERO  ## 거인이 내리찍을 바닥
var loot := 0  ## 원숭이가 훔친 달러
var flee := 0.0  ## 훔친 달러를 쥐고 물러나는 남은 시간
var hurl_from := Vector2.ZERO
var tall := 0.0  ## 서 있을 때의 키와 폭
var wide := 0.0
var kind := 0  ## 보스가 나온 날. 기술이 다르다


static func make(id: String, px: float, night: int) -> Zombie:
	var z := Zombie.new()
	z.type = id
	if Data.HOMES.has(id):
		z.tint = (Data.looks(id, night).pick_random() + randf_range(0.05, 0.95)) / Data.HOMES[id].size()
	z.info = Data.ZOMBIES[id]
	z.x = px
	z.d = randf_range(4.0, Data.DEPTH - 2.0)
	var growth: Array = Data.boss_mult(night) if z.is_boss() else [Data.hp_mult(night), Data.dmg_mult(night)]
	z.max_hp = z.info.hp * growth[0]
	z.hp = z.max_hp
	z.speed = z.info.speed * randf_range(0.85, 1.15)
	z.kind = night
	z.gait = randi() % int(Hitbox.SETS[z.sheet()].get("gaits", 1))
	z.dmg = z.info.dmg * growth[1]
	z._fit()
	if id == "bird" and night >= 11 and randf() < Data.BOMBER_BIRD:
		z.mutant = true
		z.bomb = true
	elif id == "armor" and randf() < Data.ARMED_ARMOR:
		z.arm = Data.ARMOR_ARMS[z.row()]
	if id == "bird":
		z.pick_alt()
		z.y = Data.GROUND - z.alt
	return z


## 종류마다 나는 높이가 다르다
func pick_alt() -> void:
	alt = Data.BIRDS[row()].up + randf_range(-6.0, 6.0)


## 어느 그림을 쓰는지. 맞는 자리도 같은 이름으로 찾는다
## 의사가 반쪽으로 찢어지기 직전까지
func turning() -> bool:
	return stage == 2 and state == "morph" and not cried


## 반반 좀비의 등이 터져 괴물이 기어 나오기 직전까지
func splitting() -> bool:
	return stage == 3 and state == "morph" and state_len - timer < MORPH_SPLIT


func sheet() -> String:
	if type == "boss":
		return "boss20" if kind == 20 else "boss10"
	if type == "final":
		return "final1" if turning() else "final2" if splitting() else "final%d" % stage
	return type + "_low" if crawl else type


## 그림 파일 이름. 팔을 잃었거나 가드를 올리면 같은 칸의 다른 그림을 쓴다
func skin() -> String:
	if guarding():
		return ("walker_h%d" if guard_up < Data.GUARD_MOVE or guard_t < Data.GUARD_MOVE else "walker_g%d") % arms
	return sheet() + ("_a%d" % arms if arms < 2 else "")


## 팔로 얼굴을 가리고 있는가. 휘두를 땐 풀린다
func guarding() -> bool:
	return guard_t > 0.0 and arms > 0 and state == "walk" and strike <= 0.0 and hurt_t <= 0.0 and not crawl and down <= 0.0 and stun_t <= 0.0


## 머리를 맞고도 살아 있으면 가드를 올린다
func raise_guard() -> void:
	if type == "walker" and arms > 0 and guard_t <= 0.0 and not crawl and down <= 0.0:
		guard_t = Data.GUARD_TIME + randf_range(-0.5, 0.5)
		guard_up = 0.0


## 얼굴 앞에 세운 팔이 막는 자리
func arm_rect() -> Rect2:
	var r := part_rect("head").grow_individual(0.0, 2.0, 0.0, 4.0)
	r.size.x *= 0.5
	if face > 0:
		r.position.x += r.size.x
	return r.grow_individual(3.0 if face < 0 else 0.0, 0.0, 3.0 if face > 0 else 0.0, 0.0)


## 옷차림. 같은 종류라도 그림이 몇 줄 있다
func row() -> int:
	if type == "bird":
		return (Data.BIRD_LOOKS + (0 if bomb else 1)) if mutant else int(tint * Data.BIRD_LOOKS)
	if type == "fused":
		return int(tint * 3.0) * 3 + thrown
	return int(tint * Art.rows(sheet())) if type != "final" else 0


## 지금 보여 줄 그림 칸. 동작마다 몇 번째 칸부터인지는 Hitbox.SETS 에 있다
func frame() -> int:
	var s: Dictionary = Hitbox.SETS[sheet()]
	var step := posmod(int(anim / TAU * s.walk), maxi(1, s.walk))
	if type == "dog":
		return _dog_frame(s, step)
	if type == "bird":
		return _bird_frame(s)
	if type == "monkey":
		return _monkey_frame(s, step)
	if sheet() == "boss10":
		return _gorilla_frame(s)
	if sheet() == "boss20":
		return _dark_frame(s)
	if sheet() == "final2":
		return _half_frame(s)
	if sheet() == "final3":
		return _monster_frame(s)
	if big() and state in ["slam", "tremble", "hurl"] or big() and strike > 0.0 and (att == 9 or type == "fused"):
		return _big_frame(s)
	if turning():
		return s.turn + along(s.turns, (state_len - timer) / (state_len - MORPH_RISE))
	if type == "final" and stage == 1:
		if state == "roll":
			return s.roll + along(s.rolls, 1.0 - timer / maxf(state_len, 0.01))
		return step if state == "walk" and still_t < 0.08 else s.idle + int(idle_t * 0.5 * s.idles) % int(s.idles)
	if crawl and down > 0.0:
		if down < Data.SETTLE_TIME:
			return s.settle + along(s.settles, 1.0 - down / Data.SETTLE_TIME)
		return s.fall + along(s.falls, fall_t / Data.FALL_TIME)
	if rise_t > 0.0:
		return s.rise + along(s.rises, 1.0 - rise_t / Data.RISE_TIME)
	if knee_t > 0.0 and fuse <= 0.0 and s.has("kneel"):
		return s.kneel + along(s.kneels, minf((Data.KNEE_TIME - knee_t) / 0.16, knee_t / 0.24))
	if fuse > 0.0 and s.has("swell"):
		return s.attack + mini(int((1.0 - fuse / Data.FUSE) * s.swell), s.swell - 1)
	if down > 0.0:
		return s.lie
	var move: int = 0 if s.has("swell") else s.attack + (s.wind + s.hit) * (att % int(s.kinds))
	if strike > 0.0 and front and s.has("idle"):  # 젖힌 고개를 앞으로 털며 뱉는다
		return s.idle
	if strike > 0.0:
		return move + s.wind + clampi(int((1.0 - strike / strike_len) * s.hit), 0, s.hit - 1)
	if state == "leap" or state == "air":
		return move + s.wind + 1
	if state == "windup" or state == "morph" or state.begins_with("pre_"):
		var k := 1.0 - timer / maxf(state_len, 0.01)
		return move + clampi(int(k * s.wind), 0, s.wind - 1)
	if crawl:
		return s.crawl + step
	if s.has("hurt") and hurt_t > 0.0:
		return s.hurt + (0 if hurt_head or type == "fused" else s.hurts) + clampi(int((1.0 - hurt_t / HURT_TIME) * s.hurts), 0, s.hurts - 1)
	if s.has("hurt") and stun_t > 0.0 and ice_t <= 0.0:  # 기절: 몸을 숙인 채 느리게 비틀거린다
		return s.hurt + (0 if type == "fused" else s.hurts) + clampi(int(s.hurts * (0.45 + 0.3 * sin(stun_t * 5.0))), 0, s.hurts - 1)
	if s.has("idle") and still_t > 0.12:
		return s.idle + int(idle_t * 7.0 / 8.0 * s.idles) % int(s.idles)
	return gait * s.walk + step


func along(n: int, k: float) -> int:
	return clampi(int(k * n), 0, n - 1)


func _gorilla_frame(s: Dictionary) -> int:
	var k := 1.0 - timer / maxf(state_len, 0.01)
	if strike > 0.0:
		var t := 1.0 - strike / strike_len
		if att == 0:
			return s.toss + along(s.tosses, t)
		if att == 2:
			return s.swipe + 3 + along(s.swipes - 3, t)  # 닿는 순간부터 보인다
		return s.smash + 2 + along(s.smashes - 2, t)  # 주먹은 이미 땅에 박혔다
	match state:
		"pre_charge": return s.paw + along(s.paws, k)
		"pre_throw": return s.lift + along(s.lifts, k)
		"pre_stomp":  # 번쩍 들고, 잠깐 버티다가, 내리찍는다
			return s.raise + along(8, k / 0.5) if k < 0.5 else s.raise + 8 + along(4, (k - 0.5) / 0.34) if k < 0.86 else s.smash + along(2, (k - 0.86) / 0.14)
		"pre_call", "howl": return s.roar + along(s.roars, k)
		"charge": return _run_frame(s)
	if hurt_t > 0.0:
		return s.hurt + along(s.hurts, 1.0 - hurt_t / HURT_TIME)
	if still_t > 0.12 or stun_t > 0.0:
		return s.idle + int(idle_t * 0.42 * s.idles) % int(s.idles)
	return posmod(int(anim / TAU * s.step), s.step)


## 돌진: 땅을 박차고 달리다가, 끝에서는 앞발을 박고 미끄러진다
func _run_frame(s: Dictionary) -> int:
	var t := state_len - timer
	if t >= CHARGE_BRAKE:
		return s.skid + along(s.skids, (t - CHARGE_BRAKE) / (CHARGE_TIME - CHARGE_BRAKE))
	return s.run + posmod(int(anim / TAU * s.step), s.step)


## 어둠: 긴 팔을 드릴로 꼬아 내리꽂거나 땅을 판다
func _dark_frame(s: Dictionary) -> int:
	var k := 1.0 - timer / maxf(state_len, 0.01)
	if strike > 0.0:
		return s.slash + 5 + along(s.slashes - 5, 1.0 - strike / strike_len)
	match state:
		"pre_charge": return s.ready + along(s.readies, k)
		"charge": return _run_frame(s)
		"pre_leap": return s.leap + along(5, k)
		"pounce": return s.leap + 5 + along(s.leaps - 5, k / 0.8) if k < 0.8 else s.dive + posmod(int((state_len - timer) * 26.0), s.dives)
		"dive": return s.dive + posmod(int((state_len - timer) * 40.0), s.dives)
		"stuck": return s.stuck + (along(4, k / 0.12) if k < 0.12 else 4 + along(s.stucks - 4, (k - 0.12) / 0.88))
		"pre_bore": return s.bore + along(s.bores, k)
		"erupt": return s.erupt + (along(5, k / 0.1) if k < 0.1 else 5 + along(s.erupts - 5, (k - 0.1) / 0.9))
		"pre_dark", "pre_call": return s.roar + (along(12, k / 0.46) if k < 0.46 else 12 + posmod(int((state_len - timer) * 22.0), s.roars - 12))
		"windup": return s.slash + along(5, k)
	return posmod(int(anim / TAU * s.walk), s.walk)


## 30일째의 괴물
func _monster_frame(s: Dictionary) -> int:
	var k := 1.0 - timer / maxf(state_len, 0.01)
	if strike > 0.0:
		if att == 1:
			return s.smash + 2 + along(s.smashes - 2, 1.0 - strike / strike_len)
		return (s.claw if att == 3 else s.slash) + 5 + along(s.slashes - 5, 1.0 - strike / strike_len)
	match state:
		"morph": return s.rise + along(s.rises, (state_len - timer - MORPH_SPLIT) / (state_len - MORPH_SPLIT))
		"pre_charge": return s.ready + along(s.readies, k)
		"charge": return s.run + posmod(int(anim / TAU * s.step), s.step)
		"pre_stomp": return s.raise + along(s.raises, k / 0.86) if k < 0.86 else s.smash + along(2, (k - 0.86) / 0.14)
		"pre_call": return s.roar + along(s.roars, k)
		"windup": return (s.claw if att == 3 else s.slash) + along(5, k)
	return posmod(int(anim / TAU * s.walk), s.walk)


## 땅 밑에 있는가
func under() -> bool:
	return state == "dig" or state == "mark"


func _big_frame(s: Dictionary) -> int:
	var k := 1.0 - timer / maxf(state_len, 0.01)
	match state:
		"slam":  # 마지막 순간에 내리치기 시작해, 표시가 다 차는 때에 주먹이 바닥에 닿는다
			if timer < 0.12:
				return s.slam + s.raise + along(4, 1.0 - timer / 0.12)
			return s.slam + along(s.raise, k * 1.25)
		"tremble": return s.swell_at + along(s.swell, k)
		"hurl": return s.attack + along(s.wind, k)
	if type == "fused":
		return s.attack + s.wind + along(s.hit, 1.0 - strike / strike_len)
	return s.slam + s.raise + 4 + along(s.smash - 4, 1.0 - strike / strike_len)


func _monkey_frame(s: Dictionary, step: int) -> int:
	var k := 1.0 - timer / maxf(state_len, 0.01)
	if down > 0.0:
		if y < Data.GROUND or vy < 0.0:
			return s.hop + clampi(int(remap(vy, -185.0, 185.0, 0.0, s.hops)), 0, s.hops - 1)
		return s.brace + along(s.braces, 1.0 - down / 0.7)
	match state:
		"perch": return s.hang + posmod(int(idle_t * 10.0), s.hangs)
		"crouch": return s.crouch + along(s.crouches, k)
		"leap", "drop": return s.leap + clampi(int(remap(vy, -LEAP_SHOW, LEAP_SHOW, 0.0, s.leaps)), 0, s.leaps - 1)
		"skid": return s.land + along(s.lands, k)
		"grab": return s.grab + along(s.grabs, k)
		"windup": return s.bite + along(s.wind, k)
	if y < Data.GROUND - 2.0:
		return s.leap + clampi(int(remap(vy, -LEAP_SHOW, LEAP_SHOW, 0.0, s.leaps)), 0, s.leaps - 1)
	if strike > 0.0:
		return s.bite + s.wind + along(s.hit, 1.0 - strike / strike_len)
	if hurt_t > 0.0:
		return s.hurt + along(s.hurts, 1.0 - hurt_t / HURT_TIME)
	return s.run + step


func _dog_frame(s: Dictionary, step: int) -> int:
	if down > 0.0:
		if fall_t < 0.14:
			return s.cower + int(fall_t / 0.14 * 3.0)
		if fall_t < 0.8:
			return s.cower + 3 + int((fall_t - 0.14) / 0.075) % 6
		return s.cower + (9 + int(fall_t * 16.0) % 3 if down > 0.2 else 12 if down > 0.1 else 13)
	var k := 1.0 - timer / maxf(state_len, 0.01)
	match state:
		"crouch":
			return s.crouch + mini(int(k * 6.0), 5)
		"leap":
			return s.leap + clampi(int(remap(vy, -LEAP_SHOW, LEAP_SHOW, 0.0, s.leaps)), 0, s.leaps - 1)
		"skid":
			return s.skid + clampi(int(k * s.skids), 0, s.skids - 1)
		"hop":
			return s.leap + s.leaps - 1
		"windup":
			return s.bite + clampi(int(k * s.wind), 0, s.wind - 1)
	if strike > 0.0:
		return s.bite + s.wind + clampi(int((1.0 - strike / strike_len) * s.hit), 0, s.hit - 1)
	if hurt_t > 0.0:
		return s.hurt + clampi(int((1.0 - hurt_t / HURT_TIME) * s.hurts), 0, s.hurts - 1)
	if prowl:
		return s.prowl + step
	return s.crouch if still_t > 0.12 else s.run + step


func _bird_frame(s: Dictionary) -> int:
	if hurt_t > 0.0:
		return s.hurt + clampi(int((1.0 - hurt_t / HURT_TIME) * s.hurts), 0, s.hurts - 1)
	match state:
		"windup":
			return s.rear + clampi(int((1.0 - timer / maxf(state_len, 0.01)) * s.rears), 0, s.rears - 1)
		"dive":
			return s.dive + clampi(int((state_len - timer) / 0.16 * s.dives), 0, s.dives - 1)
	# 내려갈 땐 날개를 펴고 미끄러지고, 올라갈 땐 친다
	var look := row()
	if look == 1 and state != "circle" or bomb:  # 비둘기와 폭탄 새는 쉬지 않고 친다
		return s.flap + posmod(int(anim / TAU * s.walk), s.walk)
	if look == 2 and state in ["walk", "circle"] and sin(wave * 1.3) < 0.62:  # 독수리는 거의 치지 않고 미끄러진다
		return s.glide + clampi(int((0.5 - 0.5 * cos(wave * 1.7)) * s.glides), 0, s.glides - 1)
	if state == "walk" and sin(wave) < -0.15:
		return s.glide + clampi(int((0.5 - 0.5 * cos(wave)) * s.glides), 0, s.glides - 1)
	return s.flap + posmod(int(anim / TAU * s.walk), s.walk)


## 몸집을 그림에 맞춘다
func _fit() -> void:
	var p: Array = Hitbox.PARTS[sheet()][row()][0]
	tall = -p[0].position.y + (p[1].end.y if type == "bird" else 0.0)
	wide = p[1].size.x
	w = wide
	h = tall


func is_boss() -> bool:
	return type == "boss" or type == "final"


## 거인과 군체 좀비. 한 번에 한 마리씩만 나오고 길을 비켜 가지 않는다
func big() -> bool:
	return type == "brute" or type == "fused"


func enraged() -> bool:
	return type == "final" and stage == 3


## 방어구 등급이 중갑인가
func heavy() -> bool:
	return Data.GRADE.get(type, 0) == 2


## 방어구가 막아 주는 피해의 비율
func grade_cut() -> float:
	return Data.BOSS_CUT.get(sheet(), 0.0) if is_boss() else Data.GRADE_CUT[Data.GRADE[type]]


## 무장 좀비의 앞이 막혀 있는가. 넘어지거나 기면 등이 드러나 제대로 다친다
func armored() -> bool:
	return type == "armor" and down <= 0.0 and not crawl


func fireproof() -> bool:
	return type == "armor" and row() == Data.FIREMAN


## 다리를 맞으면 기게 되는 종류인가
func can_crawl() -> bool:
	return Art.SHEETS.has(type + "_low")


## 구르는 중이거나 변신하는 중엔 안 맞는다
func immune() -> bool:
	return state == "roll" or state == "morph" or under()


func rect() -> Rect2:
	return Rect2(x - w / 2.0, y + d - h, w, h)


## 무기를 쥔 손의 화면 자리와 무기 각도
func hand() -> Vector3:
	var h: Vector3 = Hitbox.HANDS["walker_g2" if guarding() and arms == 2 else type][row()][frame()]
	return Vector3(x + h.x * face, y + d + h.y, h.z)


func center() -> Vector2:
	return part_rect("body").get_center()


## 울부짖는 입의 자리
func mouth() -> Vector2:
	var list: Array = Hitbox.PARTS[sheet()][row()]
	var head: Rect2 = list[mini(frame(), list.size() - 1)][0]
	return Vector2(x + face * (head.position.x + head.size.x * 0.85), y + d + head.position.y + head.size.y * 0.62)


## 지금 보이는 그림의 머리, 몸통, 다리 네모 (화면 자리). 누워 있으면 몸통 하나뿐이다
func parts() -> Array[Rect2]:
	if down > 0.0 and not crawl:
		return [rect()]
	var out: Array[Rect2] = []
	var list: Array = Hitbox.PARTS[sheet()][row()]
	for r: Rect2 in list[mini(frame(), list.size() - 1)]:
		if r.size.y < 5.0 and not is_boss():  # 몸을 접은 칸에서도 몸통은 맞을 만큼 남긴다
			r = r.grow_individual(0.0, 3.0, 0.0, 3.0)
		var left := r.position.x if face > 0 else -r.end.x
		out.append(Rect2(Vector2(x + left, y + d + r.position.y), r.size))
	return out


func part_rect(name: String) -> Rect2:
	var list := parts()
	return list[0] if list.size() == 1 else list[PART_NAMES.find(name)]


## 점이 올라가 있는 부위. 없으면 빈 글자
func part_under(at: Vector2) -> String:
	var list := parts()
	for grow: float in [0.0, 1.5]:
		for i in list.size():
			if list[i].grow(grow).has_point(at):
				return "body" if list.size() == 1 else PART_NAMES[i]
	return ""


## 선분 a-b가 몸에 닿으면 [닿은 지점(0~1), 부위], 안 닿으면 빈 배열
func hit(a: Vector2, b: Vector2, grow := 0.0) -> Array:
	var far := maxf(w, h) + 24.0
	if maxf(a.x, b.x) < x - far or minf(a.x, b.x) > x + far:
		return []
	var list := parts()
	var first := -1.0
	var part := 0
	for i in list.size():
		var k := Game.segment_hit(a, b, list[i].grow(grow))
		if k >= 0.0 and (first < 0.0 or k < first):
			first = k
			part = i
	if guarding() and (b.x - a.x) * face < 0.0:
		var k := Game.segment_hit(a, b, arm_rect().grow(grow))
		if k >= 0.0 and (first < 0.0 or k <= first):
			return [k, "arms"]
	if first < 0.0:
		return []
	if list.size() == 1:
		return [first, "body"]
	# 비스듬한 총알은 옆 부위의 모서리를 먼저 스칠 수 있다. 가장 길게 뚫고 지나는 부위로 친다
	var dir := (b - a).normalized() * 400.0
	var best := 0.0
	for i in list.size():
		var through := Game.chord(a - dir, a + dir, list[i])
		if through > best:
			best = through
			part = i
	return [first, PART_NAMES[part]]


## 다리를 못 쓰게 됐다. 가던 쪽으로 엎어지고, 그 뒤로는 기어 온다
func cripple() -> void:
	if type == "bomber":
		bend()
		return
	crawl = true
	crawl_t = Data.CRAWL_TIME + randf_range(-0.6, 0.8)
	arm = ""
	down = Data.CRAWL_STUN
	fall_t = 0.0
	leg_dmg = 0.0
	speed *= Data.CRAWL_SPEED
	state = "walk"
	strike = 0.0
	gait = 0
	w = Data.CRAWL_WIDE
	h = Data.CRAWL_TALL


func topple(dir: int) -> void:
	if is_boss() or big() or type == "bird":  # 넘어지는 그림이 없는 놈들. 무엇에 맞든 넘어지지 않는다
		return
	if type == "bomber":
		bend()
		return
	if crawl:  # 이미 엎어져 있다. 잠깐 멈추기만 한다
		down = Data.SETTLE_TIME
		rise_t = 0.0
		crawl_t = maxf(crawl_t, 1.5)
		state = "walk"
		return
	if shy():
		_recoil()
		return
	fall_t = 0.0
	down = Data.DOWN_TIME
	leg_dmg = 0.0
	fall_dir = dir
	state = "walk"
	w = tall
	h = maxf(wide, 13.0)


## 넘어지는 대신 물러나 움츠리는 놈들
func shy() -> bool:
	return Data.SHY_TIME.has(type)


## 개는 깨갱 하고 뒷걸음치고, 원숭이는 뒤로 폴짝 뛴다. 넘어진 것으로 친다
func _recoil() -> void:
	leg_dmg = 0.0
	if down > 0.0 or knee_t > -Data.SHY_REST:
		return
	fall_t = 0.0
	down = Data.SHY_TIME[type]
	knee_t = down
	state = "walk"
	strike = 0.0
	way = 0
	if type == "monkey" and fling_v == 0.0:
		vy = -185.0
	Sfx.cry_out(self)


## 물러나는 빠르기. 주인공 반대쪽으로 간다
func _shrink(side: int, g: Game) -> float:
	face = side
	if fling_v != 0.0 or not g.wall_ahead(self, -side, x - side * 34.0).is_empty():
		return 0.0
	if type == "dog":
		return -side * 74.0 * smoothstep(0.08, 0.2, fall_t) * (1.0 - smoothstep(0.6, 0.85, fall_t))
	return -side * 125.0 if y < Data.GROUND or vy < 0.0 else 0.0


## 폭발 좀비는 넘어지지 않는다. 한쪽 무릎을 꿇고 멈췄다가 일어나 다시 걸어온다
func bend() -> void:
	leg_dmg = 0.0
	if fuse > 0.0 or knee_t > -Data.KNEE_REST:
		return
	knee_t = Data.KNEE_TIME
	stun_t = maxf(stun_t, Data.KNEE_TIME)
	state = "walk"
	strike = 0.0


## 기던 놈이 때가 되면 손을 짚고 일어나 다시 걷는다. 일어서는 동안은 못 움직이고 못 때린다
func _get_up(dt: float) -> void:
	if rise_t > 0.0:
		rise_t -= dt
		if rise_t <= 0.0:
			rise_t = 0.0
			crawl = false
			speed /= Data.CRAWL_SPEED
			leg_dmg = 0.0
			anim = 0.0
			_stand()
		return
	crawl_t -= dt
	if crawl_t <= 0.0 and state == "walk" and strike <= 0.0:
		rise_t = Data.RISE_TIME


func _stand() -> void:
	down = 0.0
	cooldown = maxf(cooldown, 0.3)
	if crawl:
		return
	w = wide
	h = tall


## 불은 겹치지 않는다. 더 센 불과 더 긴 시간만 남는다
func ignite(sec: float, dps: float, white := false) -> void:
	if fireproof():
		if not white:
			return
		dps *= Data.HALF_BURN  # 백린은 방화복도 태운다
	burn_dps = maxf(burn_dps, dps) if burn > 0.0 else dps
	burn = maxf(burn, sec)


## 맞아서 밀린다. 밀리는 거리는 깎인 체력의 비율에 비례하고, 여러 발이 한꺼번에 맞으면 거리가 더해진다
func shove(hurt: float, force: float) -> void:
	if force == 0.0 or hurt <= 0.0:
		return
	var v := Data.KNOCK * sqrt(minf(1.0, hurt / max_hp)) * minf(4.0, absf(force) / 100.0) / float(info.mass)
	var far := minf(v * v / (2.0 * Data.KNOCK_STOP), push_room)
	push_room -= far
	var side := signf(force)
	var total := maxf(0.0, knock * side)
	knock = side * minf(Data.KNOCK_MAX, sqrt(total * total + 2.0 * Data.KNOCK_STOP * far))


## 배트에 맞아 날아간다
func fling(v: float) -> void:
	fling_v = v / sqrt(float(info.mass))
	if type != "bird":
		vy = -170.0
		if can_fall():
			topple(1 if v > 0.0 else -1)


func _flung(dt: float) -> void:
	x += fling_v * dt
	fling_v = move_toward(fling_v, 0.0, 780.0 * dt)
	if absf(fling_v) < 90.0:
		fling_v = 0.0
		return


## 넘어뜨릴 수 있는가
func can_fall() -> bool:
	return not is_boss() and not big() and type != "bird" and down <= 0.0 and (type != "bomber" or fuse <= 0.0 and knee_t <= -Data.KNEE_REST) and (not shy() or knee_t <= -Data.SHY_REST)


## 기절. 보스에게는 안 통한다
func stun(sec: float) -> void:
	if is_boss():
		return
	stun_t = maxf(stun_t, sec)
	set_state("walk", 0.0)


## 얼어붙는다. 보스는 멈추지 않고 느려지기만 한다
func freeze(sec: float, more: float) -> void:
	ice_t = maxf(ice_t, sec)
	brittle = more
	if is_boss():
		chill_t = maxf(chill_t, sec)
		chill = 0.3
	stun(sec)


func set_state(s: String, sec: float) -> void:
	state = s
	timer = sec
	state_len = sec
	if s == "windup" or s.begins_with("pre_"):
		att = {"pre_charge": 2, "pre_throw": 0, "pre_stomp": 1, "pre_dark": 1, "pre_call": 1}.get(s, 0 if arm != "" else 2 if arms == 0 else randi() % 3)


func hitting(sec: float) -> void:
	strike = sec
	strike_len = sec


## 세게 맞으면 움찔한다. 걸음은 안 멈춘다
func flinch(hurt: float, head: bool) -> void:
	if state == "inject" and head and timer > state_len * 0.3 and timer < state_len * 0.86:  # 머리를 맞아 주사기를 놓친다
		set_state("reel", 0.95)
		Sfx.play("clank", 0.5)
		return
	if flinched < (1.6 if is_boss() else 0.4) or hurt < max_hp * Data.FLINCH * (0.12 if is_boss() else 1.0) or is_boss() and sheet() != "boss10":
		return
	flinched = 0.0
	hurt_t = HURT_TIME
	hurt_head = head
	if type == "bird" and row() == 0 and state in ["walk", "circle"] and randf() < Data.CROW_SHY:  # 까마귀는 놀라 물러난다
		way = -face
		set_state("shy", 0.75)


## 폭발 좀비가 부풀기 시작한다. 한번 시작하면 무슨 일이 있어도 터진다
func light() -> void:
	if fuse > 0.0:
		return
	fuse = Data.FUSE
	set_state("walk", 0.0)
	Sfx.say("swell", x)


func tick(dt: float, g: Game) -> void:
	Status.tick(self, g, dt)
	flash = maxf(0.0, flash - dt)
	flash_wait = maxf(0.0, flash_wait - dt)
	cooldown = maxf(0.0, cooldown - dt)
	timer = maxf(0.0, timer - dt)
	strike = maxf(0.0, strike - dt)
	hurt_t = maxf(0.0, hurt_t - dt)
	flinched += dt
	idle_t += dt
	fall_t += dt
	knee_t -= dt
	guard_t = maxf(0.0, guard_t - dt) if stun_t <= 0.0 and down <= 0.0 else 0.0
	if guarding():
		guard_up += dt
	if fuse > 0.0 and ice_t <= 0.0:
		fuse -= dt
		if fuse <= 0.0:
			g.kill_zombie(self, {"fuse": true})
			return
	if burn > 0.0:
		var fast := dt * (2.0 if g.synergy("sepsis") else 1.0)
		burn -= fast
		burn_tick -= fast
		if burn_tick <= 0.0:
			burn_tick += 0.25
			g.damage_zombie(self, burn_dps * 0.25, 0.0, center(), {"dot": true})
			if dead:
				return
	if bleed_t > 0.0:
		var step := dt * (2.0 if g.synergy("sepsis") else 1.0)
		bleed_tick += step
		if bleed_tick >= 0.25 or bleed_t <= step:
			var out := bleed * minf(1.0, bleed_tick / bleed_t)
			bleed -= out
			bleed_t = maxf(0.0, bleed_t - bleed_tick)
			bleed_tick = 0.0
			g.damage_zombie(self, out, 0.0, center(), {"dot": true})
			if dead:
				return
	knock = move_toward(knock, 0.0, Data.KNOCK_STOP * dt)
	push_room = minf(Data.KNOCK_ROOM, push_room + Data.KNOCK_FILL * dt)
	if fling_v != 0.0:
		_flung(dt)
	chill_t = maxf(0.0, chill_t - dt)
	poison_t = maxf(0.0, poison_t - dt)
	ice_t = maxf(0.0, ice_t - dt)
	stun_t = maxf(0.0, stun_t - dt)
	zap_t = maxf(0.0, zap_t - dt)
	jolt_t = maxf(0.0, jolt_t - dt)
	var slow := 1.0 - chill if chill_t > 0.0 else 1.0
	if guarding():
		slow *= Data.GUARD_SLOW
	if y >= Data.GROUND - 2.0 and state != "perch":
		for c in g.wires:
			if absf(x - c.x) < Data.CELL.x and absf(d - c.d) < Data.CELL.y:
				slow = Data.WIRE_SLOW
				g.damage_zombie(self, Data.WIRE_DPS * dt, 0.0, center(), {"dot": true, "quiet": true})
				if dead:
					return
				break
	if state == "hurled":
		_carried(dt, g)
		return
	if down > 0.0:
		down -= dt
		if down <= 0.0:
			_stand()
	elif crawl and stun_t <= 0.0 and ice_t <= 0.0:
		_get_up(dt * slow)
	var p := g.player
	var dx := p.x - x
	var dist := absf(dx)
	var was_d := d
	var pull := g.lure(self) if state == "walk" and down <= 0.0 else {}
	lured = pull.size() > 0
	if (state == "walk" or state == "leap" and type != "dog" or state == "windup" and type == "bird") and stun_t <= 0.0:
		face = 1 if dx >= 0.0 else -1
	var move := 0.0
	var reach := wide / 2.0 + 24.0 + (float(Data.FOE_ARMS[arm].far) if arm != "" else -12.0 if arms == 0 else 0.0)  # 팔이 없으면 바짝 붙어 문다
	var gap := 40.0 if crawl else wide / 2.0 + 12.0  # 바리케이드에 붙어 서는 거리
	var side := 1 if dx >= 0.0 else -1
	var wall := g.wall_ahead(self, side, p.x) if type != "bird" and type != "monkey" and g.bars.size() > 0 else {}
	var blocked := wall.size() > 0
	var close: bool = blocked and (wall.x - x) * side < gap + 6.0
	var way_round := g.wall_gap(wall, d) if blocked else -1.0
	stuck_t = stuck_t + dt if close else 0.0
	# 빈틈이 있으면 돌아가고, 다 막혔거나 한참 못 지나가면 부순다. 큰 놈들은 돌아가지 않는다
	var breaking := close and not is_boss() and (way_round < 0.0 or stuck_t > Data.WALL_PATIENCE or big()) and type != "brute" and type != "fused" and state in ["walk", "windup"]
	# 주인공보다 앞에 생존자가 있으면 생존자부터 친다
	var prey: Pet = null
	if lured:
		breaking = false
	if not breaking and not lured and stun_t <= 0.0 and g.pet != null and g.pet.up() and type in ["walker", "runner", "dog", "armor"] and state in ["walk", "windup"]:
		var ax := g.pet.x - x
		if absf(ax) < reach and absf(ax) < dist and absf(g.pet.d - d) < Data.LANE + 6.0:
			prey = g.pet
			face = 1 if ax >= 0.0 else -1
			breaking = true
	if breaking and prey == null:
		face = side
	var dd := p.d - d
	if g.flare_t > 0.0:
		slow *= 1.0 - g.flare_power
	if lured:
		_sidle(pull.d, maxf(speed, 26.0) * Data.DEPTH_STEP * slow, dt)
	elif type == "monkey" and state == "walk" and loot == 0 and dist > 40.0 and not _coin(g, Data.STEAL_RANGE).is_empty():
		pass  # 달러를 노릴 때는 제 줄로 돌아가려 하지 않는다. 둘이 맞서면 달러 옆에서 굳는다
	elif state == "walk" and down <= 0.0 and stun_t <= 0.0 and rise_t <= 0.0 and not (type == "final" and stage == 1):
		# 멀리서는 흩어져 오고, 가까워지면 같은 줄로 파고든다
		var want := clampf(p.d + (lane if dist > 100.0 else 0.0), 0.0, Data.DEPTH)
		wave += dt * (1.9 if type == "bird" else 2.6)
		if type == "dog" and dist > 90.0:  # 위아래로 방향을 틀며 달려온다
			want = clampf(want + sin(wave) * 30.0, 0.0, Data.DEPTH)
		if blocked and way_round >= 0.0 and not big():
			_sidle(way_round, maxf(speed, 46.0) * slow, dt)
		else:
			_sidle(want, maxf(speed, 26.0) * Data.DEPTH_STEP * slow, dt)
	else:
		drift = 0.0
	var goal := _flank_goal(dt, slow, g) if flank != 0 and state == "walk" and down <= 0.0 and stun_t <= 0.0 and rise_t <= 0.0 else INF
	d = clampf(d, 0.0, Data.DEPTH)
	if type != "bird" and type != "monkey" and not blocked:
		for b in g.bars:  # 빈틈을 지나는 동안 옆 조각 속으로 파고들지 않는다
			var ahead: float = (b.x - x) * side
			if (absf(ahead) < gap - 1.0 or ahead > 0.0 and ahead < 100.0 and (p.x - b.x) * side > 0.0) and absf(b.d - d) < Data.CELL.y + 4.0 and absf(b.d - was_d) >= Data.CELL.y + 4.0:
				d = was_d
	same_lane = absf(dd) < Data.LANE + (8.0 if is_boss() else 0.0)
	match "down" if down > 0.0 or stun_t > 0.0 or rise_t > 0.0 else "fuse" if fuse > 0.0 else "lured" if lured else "break" if breaking else type:
		"down", "fuse":
			if down > 0.0 and shy() and stun_t <= 0.0:
				move = _shrink(side, g)
		"lured":
			var gap_x: float = pull.x - x
			face = 1 if gap_x >= 0.0 else -1
			move = face * speed if absf(gap_x) > 16.0 + absf(lane) * 0.6 else 0.0
			if type == "bird":
				anim += dt * 16.0
		"break":
			_break(g, prey, wall)
		"spitter":
			move = _spitter(dist, g)
		"bomber":
			move = _bomber(dist, g)
		"bird":
			move = _bird(dist, dt, g)
		"dog":
			move = _dog(dist, reach, dt, g)
		"monkey":
			move = _monkey(dist, dt, g)
		"brute":
			move = _brute(dist, reach, wall if close else {}, g)
		"fused":
			move = _fused(dist, close, g)
		"final":
			dodge_cd = maxf(0.0, dodge_cd - dt)
			match "morph" if state == "morph" else str(stage):
				"morph": _morphing(dt, g)
				"1": move = _human(dist, dt, g)
				"2": move = _half(dist, dt, g)
				"3": move = _boss(dist, dt, g)
		"boss":
			move = _boss(dist, dt, g)
		_:
			move = _melee(dist, reach, g)
	if goal != INF and state == "walk":
		var ahead := goal - x
		move = 0.0
		if absf(ahead) > 5.0:
			face = 1 if ahead > 0.0 else -1
			move = face * maxf(speed, 34.0) * 1.15
	if type != "dog":
		prowl = false
	if gait == 1 and state == "walk":  # 다리를 끄는 놈은 울컥울컥 나아간다
		move *= 1.0 + 0.35 * sin(anim)
	# 위아래로 옮긴 만큼도 발을 딛는다. 안 그러면 바닥이 움직이는 것처럼 보인다
	var climb := absf(d - was_d) / maxf(dt, 0.0001) * Data.DEPTH_STRIDE if state == "walk" and y >= Data.GROUND and type != "bird" else 0.0
	still_t = 0.0 if absf(move) > 1.0 or climb > 3.0 else still_t + dt
	x += (move * slow + knock) * dt
	if blocked and (wall.x - x) * side < gap and absf(wall.d - d) < Data.CELL.y + 1.0:
		if is_boss():
			if (wall.x - x) * side < gap * 0.5:
				g.hurt_barricade(99999.0, wall)  # 보스는 그냥 부수고 지나간다
		else:
			x = wall.x - side * gap
			if state == "leap":
				set_state("walk", 0.0)
	if type != "bird" and not state in ["air", "perch", "pounce", "dive"] and (y < Data.GROUND or vy < 0.0):
		vy += 700.0 * dt
		y = minf(Data.GROUND, y + vy * dt)
		if y >= Data.GROUND:
			vy = 0.0
	if x < Data.WORLD_W - 20.0:
		entered = true
	if entered:
		x = clampf(x, Data.WALL_X + w / 2.0, Data.WORLD_W - w / 2.0)
	if type != "bird":
		var cycles: Array = Hitbox.SETS[sheet()].cycles
		var go := move * face * slow
		if climb > 0.0:
			go = (-1.0 if go < 0.0 else 1.0) * sqrt(go * go + climb * climb)
		anim += go * dt * TAU / float(cycles[int(prowl) if type == "dog" else 1 if state == "charge" and cycles.size() > 1 and is_boss() else gait])


## 위아래로 비스듬히 걸어 줄을 옮긴다. 천천히 방향을 틀고, 다 와서는 천천히 멎는다
func _sidle(goal: float, rate: float, dt: float) -> void:
	drift = move_toward(drift, clampf((goal - d) * 5.0, -rate, rate), rate * 4.0 * dt)
	d += drift * dt


## 앞을 막은 바리케이드부터 때린다
func _break(g: Game, prey: Pet, wall: Dictionary) -> void:
	if state == "walk":
		if cooldown <= 0.0:
			if type == "bomber":
				light()
				return
			set_state("windup", _wait())
	elif timer <= 0.0:
		if prey != null:
			prey.hurt(_power(), x, g)
		else:
			g.hurt_barricade(_power(), wall)
		cooldown = 0.55
		hitting(0.22)
		set_state("walk", 0.0)


## 휘두르기까지 걸리는 시간과 한 대의 피해. 든 무기에 따라 다르다
func _wait() -> float:
	return Data.FOE_ARMS[arm].wait if arm != "" else 0.32


func _power() -> float:
	return dmg * float(Data.FOE_ARMS[arm].dmg) if arm != "" else dmg


## 방패 뒤로 돌아가는 길. 옆으로 비켜 지나간 다음 등 뒤로 붙는다. 갈 곳의 x를 돌려준다
func _flank_goal(dt: float, slow: float, g: Game) -> float:
	var p := g.player
	if not p.warding(g):
		flank = 0
		return INF
	var at_wall := p.x - Data.WALL_X < 60.0 and p.face > 0 or Data.WORLD_W - p.x < 80.0 and p.face < 0
	var goal := p.x if at_wall else p.x - p.face * 26.0
	var passed := (goal - x) * p.face > -8.0
	var aside := p.d + flank * (11.0 if at_wall else 30.0)
	# 등을 벽에 붙이면 뒤로 못 가니 방패가 못 막는 옆구리를 친다
	var want := clampf(aside if at_wall or not passed else p.d, 0.0, Data.DEPTH)
	_sidle(want, maxf(speed, 34.0) * Data.DEPTH_SPEED * 1.6 * slow, dt)
	if passed and not at_wall and absf(p.d - d) < 6.0:
		flank = 0
	return goal


func _melee(dist: float, reach: float, g: Game) -> float:
	match state:
		"walk":
			if dist < reach and same_lane and cooldown <= 0.0:
				set_state("windup", _wait())
				return 0.0
			if type == "runner" and not crawl and same_lane and dist < 125.0 and dist > 65.0 and cooldown <= 0.0 and y >= Data.GROUND:
				vy = -200.0
				cooldown = 1.4
				set_state("leap", 0.5)
			return face * speed if dist > reach * 0.6 else 0.0
		"leap":
			if dist < reach and same_lane and absf(g.player.y - y) < 32.0:
				g.hurt_player(dmg, x, self)
				set_state("walk", 0.0)
			elif timer <= 0.0:
				set_state("walk", 0.0)
			return face * speed * 1.7
		"windup":
			if timer <= 0.0:
				var hit_reach := reach + 5.0
				# 기는 놈은 발목을 노린다. 살짝만 뛰어도 피한다
				if dist < hit_reach and same_lane and g.player.y > Data.GROUND - (8.0 if crawl else 24.0):
					g.hurt_player(_power(), x, self)
				cooldown = 0.55
				hitting(0.22)
				set_state("walk", 0.0)
	return 0.0


func _spitter(dist: float, g: Game) -> float:
	if state == "windup":
		if timer <= 0.0:
			cooldown = 0.6
			if front:
				g.spit_front(self)
				cooldown = randf_range(1.9, 2.6)
				hitting(0.12)
			elif g.acids.size() < Data.ACID_MAX:
				g.spit_acid(self)
				cooldown = randf_range(2.6, 3.6)
				hitting(0.45)
			set_state("walk", 0.0)
		return 0.0
	if strike > 0.0:
		return 0.0
	if dist < 280.0 and cooldown <= 0.0 and entered:
		front = dist < Data.SPIT_FAR and y >= Data.GROUND
		if front:
			set_state("windup", 0.4)
		elif crawl:  # 엎드려서는 하늘로 못 쏜다. 앞으로 뱉을 거리까지 기어간다
			return face * speed
		elif g.acids.size() >= Data.ACID_MAX:
			cooldown = 0.5
		else:
			set_state("windup", 0.55)
		if state == "windup":
			Sfx.cry(self)
		return 0.0
	if dist < 120.0:
		return -face * speed * 0.7
	return face * speed if dist > (minf(220.0, Data.SPIT_FAR - 12.0) if crawl else 220.0) else 0.0


func _bomber(dist: float, _g: Game) -> float:
	if dist < 46.0 and same_lane:
		light()
		return 0.0
	return face * speed


## 개: 달려와서 웅크렸다가 덮치고, 빗나가면 미끄러진다. 물고 나면 물러나 다시 노린다
func _dog(dist: float, reach: float, _dt: float, g: Game) -> float:
	prowl = false
	match state:
		"walk":
			if cooldown <= 0.0 and same_lane and dist < reach:
				set_state("windup", 0.2)
				return 0.0
			if cooldown <= 0.0 and same_lane and dist > 60.0 and dist < 125.0 and y >= Data.GROUND and g.dog_gap <= 0.0:
				g.dog_gap = 0.4  # 무리는 시간차로 덮친다
				way = face
				set_state("crouch", 0.22)
				Sfx.cry(self)
				return 0.0
			if dist < 130.0 and (cooldown > 0.15 or g.dog_gap > 0.0):
				prowl = true
				return face * speed * (0.3 if dist > 72.0 else -0.3)
			return face * speed if dist > reach * 0.6 else 0.0
		"crouch":
			if timer <= 0.0:
				vy = -205.0
				set_state("leap", 0.56)
				Sfx.play("dash", 0.4)
		"leap":
			if dist < reach and same_lane and absf(g.player.y - y) < 32.0:
				g.hurt_player(dmg, x, self)
				_back_off()
			elif timer <= 0.0 and y >= Data.GROUND:
				g.fx.dust(Vector2(x + way * 12, y + d), 5)
				set_state("skid", 0.3)
			return way * speed * 1.75
		"skid":
			if timer <= 0.0:
				cooldown = 0.4
				set_state("walk", 0.0)
			return way * speed * 1.3 * timer / 0.3
		"windup":
			if timer <= 0.0:
				if dist < reach + 6.0 and same_lane and g.player.y > Data.GROUND - 24.0:
					g.hurt_player(dmg, x, self)
				hitting(0.18)
				cooldown = 0.55
				set_state("walk", 0.0)
				if randf() < 0.5:
					_back_off()
		"hop":
			if timer <= 0.0:
				set_state("walk", 0.0)
			return -face * speed * 0.9
	return 0.0


## 가로등에 매달려 기다린다
func perch(at: float) -> void:
	x = at
	d = 0.0
	y = Data.PERCH_HAND + 60.0
	face = -1
	entered = true
	set_state("perch", randf_range(5.0, 9.0))


## 훔친 원숭이가 물러설 자리. 늘 총이 닿는 화면 안이고, 맵 오른쪽 끝에 몰리면 반대쪽으로 넘어간다
func _hideaway(g: Game) -> float:
	var out := g.player.x + Data.FLEE_FAR
	if out > Data.WORLD_W - 60.0:
		out = g.player.x - Data.FLEE_FAR
	return out


## 원숭이: 장애물을 뛰어넘고, 덮치기 직전에 잠깐 멈춘다. 바닥의 달러를 보면 주워서 물러났다가, 약을 올리고 다시 덤빈다
func _monkey(dist: float, dt: float, g: Game) -> float:
	match state:
		"perch":
			d = 0.0
			if dist < 135.0 or timer <= 0.0 or hurt_t > 0.0:
				way = face
				vy = -40.0
				set_state("drop", 1.2)
			return 0.0
		"drop":
			d = move_toward(d, g.player.d, 70.0 * dt)
			if _pounce(dist, g) or y >= Data.GROUND and vy >= 0.0:
				set_state("skid", 0.25)
				cooldown = 0.8
			return way * minf(190.0, 40.0 + dist * 1.3)
		"crouch":
			if timer <= 0.0:
				vy = -215.0
				way = face
				set_state("leap", 0.6)
			return 0.0
		"leap":
			if _pounce(dist, g) or timer <= 0.0 and y >= Data.GROUND:
				cooldown = 1.1
				set_state("skid", 0.25)
			return way * speed * 1.7
		"skid":
			if timer <= 0.0:
				set_state("walk", 0.0)
				if loot > 0:
					flee = Data.FLEE_TIME
			return way * speed * 0.6 * timer / 0.25
		"taunt":  # 제자리에서 폴짝거린다
			face = 1 if g.player.x >= x else -1
			if y >= Data.GROUND:
				if timer <= 0.0:
					set_state("walk", 0.0)
					cooldown = 0.3
				else:
					vy = -118.0
			return 0.0
		"grab":
			if timer <= 0.0:
				var c := _coin(g, 26.0)
				if not c.is_empty():
					loot += int(c.cash)
					flee = Data.FLEE_TIME
					c.cash = 0
					Sfx.play("coin", 0.5)
				set_state("walk", 0.0)
			return 0.0
		"windup":
			if timer <= 0.0:
				if dist < wide / 2.0 + 24.0 and same_lane and g.player.y > Data.GROUND - 24.0:
					g.hurt_player(dmg, x, self)
				hitting(0.2)
				cooldown = 0.7
				set_state("walk", 0.0)
			return 0.0
	# 앞을 막은 것은 뛰어넘는다
	var away := _hideaway(g) if flee > 0.0 else x
	var go := (1 if away > x else -1) if flee > 0.0 else face
	if y >= Data.GROUND:
		for o in g.bars + g.wires:
			var ahead: float = (o.x - x) * go
			if ahead > 0.0 and ahead < 46.0 and absf(o.d - d) < Data.CELL.y + 6.0:
				vy = -265.0
				Sfx.play("dash", 0.25)
				break
	if flee > 0.0:
		flee -= dt
		face = go
		if (absf(away - x) < 12.0 or flee <= 0.0) and y >= Data.GROUND:
			flee = 0.0
			set_state("taunt", 1.0)
			Sfx.cry(self)
			return 0.0
		return go * speed * 1.1
	var c := _coin(g, Data.STEAL_RANGE)
	if not c.is_empty() and dist > 40.0:
		face = 1 if c.p.x >= x else -1
		d = move_toward(d, c.d, 80.0 * dt)
		if absf(c.p.x - x) < 14.0 and absf(c.d - d) < 8.0 and y >= Data.GROUND:
			set_state("grab", 0.4)
			return 0.0
		return face * speed * 0.9 if absf(c.p.x - x) > 8.0 else 0.0
	if cooldown <= 0.0 and same_lane and y >= Data.GROUND:
		if dist < wide / 2.0 + 18.0:
			set_state("windup", 0.25)
			return 0.0
		if dist > 55.0 and dist < 120.0:
			set_state("crouch", 0.38)
			Sfx.cry(self)
			return 0.0
	return face * speed * (0.4 if dist < 90.0 and cooldown > 0.0 else 1.0) if dist > 26.0 else 0.0


func _pounce(dist: float, g: Game) -> bool:
	if dist < 24.0 and same_lane and y > g.player.y - 52.0 and y < g.player.y + 24.0:
		g.hurt_player(dmg, x, self)
		return true
	return false


## 바닥에 놓인 가장 가까운 달러
func _coin(g: Game, far: float) -> Dictionary:
	var best := {}
	for c in g.pickups:
		if c.cash > 0 and not c.pull and c.age > 0.6 and c.age < Data.CASH_LIFE and c.p.x < g.cam_x + 330.0:
			var gap := absf(c.p.x - x) + absf(c.d - d)
			if gap < far:
				far = gap
				best = c
	return best


## 거인: 느리게 걸어와 표시한 바닥을 내리찍는다
func _brute(dist: float, reach: float, wall: Dictionary, g: Game) -> float:
	match state:
		"slam":
			if timer <= 0.0:
				g.slam(self)
				att = 9
				cooldown = 2.4
				hitting(0.5)
				set_state("walk", 0.0)
			return 0.0
		"windup":
			return _melee(dist, reach, g)
	if strike > 0.0:
		return 0.0
	if cooldown <= 0.0 and entered:
		if not wall.is_empty():
			slam_at = Vector2(wall.x, wall.d)
			set_state("slam", Data.SLAM_WAIT)
			Sfx.cry(self)
			return 0.0
		if dist < 105.0 and absf(g.player.d - d) < 42.0:
			if dist < reach and same_lane and randf() < 0.35:
				return _melee(dist, reach, g)
			slam_at = Vector2(x + face * clampf(dist, 30.0, 66.0), clampf(g.player.d, d - 22.0, d + 22.0))
			set_state("slam", Data.SLAM_WAIT)
			Sfx.cry(self)
			return 0.0
	return face * speed if dist > reach * 0.6 else 0.0


## 군체: 멀리서는 제 몸에 엉킨 사람을 뜯어 던지고, 가까이 붙으면 터져서 산 좀비들로 갈라진다. 직접 때리지는 않는다
func _fused(dist: float, close: bool, g: Game) -> float:
	match state:
		"hurl":
			if timer <= 0.0:
				_let_go(g)
			return 0.0
		"tremble":
			if timer <= 0.0:
				g.split_fused(self)
			return 0.0
	var pace := speed * (Data.CHAIN_FAST if int(tint * 3.0) == 1 else 1.0)  # 지네는 여럿의 팔다리로 기어 빠르다
	if strike > 0.0:
		return 0.0
	if shed:
		shed = false
		thrown += 1
		_fit()
	if not entered:
		return face * pace
	if dist < Data.FUSE_NEAR or close:
		set_state("tremble", Data.TREMBLE)
		Sfx.cry_out(self)
		Sfx.say("swell", x)
		return 0.0
	if cooldown <= 0.0 and dist < 440.0 and dist > 150.0 and thrown < Data.FUSE_THROWS:
		set_state("hurl", Data.HURL_WAIT)
		Sfx.cry(self)
		return 0.0
	return face * pace


## 몸에 남은 사람들의 생김새
func members() -> Array:
	var all: Array = Data.MEMBERS[int(tint * 3.0)]
	return all.slice(0, all.size() - thrown - (1 if shed else 0))


## 머리 뒤로 젖혔던 사람을 놓는다. 주인공이 있던 자리 가까이로 날아간다
func _let_go(g: Game) -> void:
	var look: int = members()[-1]
	var from: Vector3 = Hitbox.HANDS.fused[row()][frame()]
	var one := g.add_zombie("walker", x + from.x * face)
	one.wear(look)
	one.d = d
	one.y = minf(Data.GROUND, Data.GROUND + from.y + 30.0)
	one.hurl(g)
	g.to_spawn = maxi(0, g.to_spawn - 1)
	g.fx.blood(Vector2(one.x, one.y + d - 26.0), Vector2(face, -0.4), 9, d)
	g.fx.meat(Vector2(one.x, one.y + d - 26.0), Vector2(face * 120.0, -60.0), d, 3)
	shed = true
	att = 9
	cooldown = randf_range(3.6, 4.8)
	set_state("walk", 0.0)
	hitting(0.5)
	Sfx.play("dash", 0.8)


## 정해진 생김새로 나온다
func wear(look: int) -> void:
	tint = (look + 0.5) / Data.LOOKS
	_fit()


func hurl(g: Game) -> void:
	hurl_from = Vector2(x, y)
	slam_at = Vector2(clampf(g.player.x + randf_range(-26.0, 26.0), Data.WALL_X + 20.0, Data.WORLD_W - 60.0), clampf(g.player.d + randf_range(-10.0, 10.0), 0.0, Data.DEPTH))
	face = 1 if slam_at.x > x else -1
	way = roundi(d)
	entered = true
	set_state("hurled", Data.HURL_TIME)


## 공중에서 버둥거리며 한 바퀴 넘게 돌아 엎어지고, 바닥을 미끄러진다
func _carried(dt: float, g: Game) -> void:
	anim += dt * 17.0
	var k := 1.0 - timer / Data.HURL_TIME
	x = lerpf(hurl_from.x, slam_at.x, k)
	d = lerpf(float(way), slam_at.y, k)
	y = lerpf(hurl_from.y, Data.GROUND, k * k * 0.55 + k * 0.45) - sin(k * PI) * 46.0
	if timer > 0.0:
		return
	y = Data.GROUND
	vy = 0.0
	g.shake(3.0)
	Sfx.play("stomp", 0.5)
	g.fx.dust(Vector2(x, Data.GROUND + d), 8)
	if Game.floor_dist(slam_at, g.player.x, g.player.d) < Data.HURL_RADIUS and g.player.y > Data.GROUND - 24.0:
		g.hurt_player(dmg, x, self)
	topple(face)
	fall_t = 0.36  # 이미 엎어진 채로 떨어졌다
	down = 1.0
	fling_v = face * 190.0


## 날아가는 동안의 기울기. 마지막에 엎드린 그림과 이어진다
func whirl() -> float:
	var k := 1.0 - timer / Data.HURL_TIME
	return face * lerpf(-1.1, TAU + PI / 2.0, k)


func _back_off() -> void:
	vy = -105.0
	cooldown = 0.6
	set_state("hop", 0.3)


## 폭탄 새: 무겁게 날아와 머리 위를 맴돌다 쥐고 있던 수류탄을 떨구고 달아난다
func _bombing(dist: float, dt: float, g: Game) -> float:
	_fly(dt, alt)
	match state:
		"hover":  # 머리 위에 자리를 잡는다. 날개를 더 세게 친다
			anim += dt * 9.0
			d = move_toward(d, g.player.d, 55.0 * dt)
			if timer <= 0.0:
				set_state("windup", Data.BIRDS[3].wait)
			return clampf((g.player.x - x) * 4.0, -70.0, 70.0)
		"windup":
			anim += dt * 9.0
			if timer <= 0.0:
				bomb = false
				g.drop_grenade(self, Vector2(g.player.x, g.player.d))
				y -= 4.0  # 가벼워져 솟구친다
				cooldown = 2.5
				way = 1 if x > g.player.x or x < 160.0 else -1
				pick_alt()
				set_state("flee", Data.BIRD_FLEE)
			return 0.0
	if dist < 34.0 and entered and cooldown <= 0.0:
		set_state("hover", Data.BIRD_HOVER)
		return 0.0
	return face * speed * Data.BIRDS[3].fast


## 종류마다 다른 높이와 박자로 난다. 화면 위로는 안 넘어간다
func _fly(dt: float, up: float, fast := 90.0) -> void:
	var who: Dictionary = Data.BIRDS[row()]
	var bob := sin(wave)
	match row():
		0: bob = clampf(sin(wave * 0.8) * 2.2, -1.0, 1.0)  # 한 높이에 머물다 훌쩍 옮겨 간다
		1: bob = sin(wave * 2.6) * 0.6 + sin(wave * 4.7 + 1.0) * 0.45
		3: bob = sin(wave * 1.9) - 0.5 * absf(sin(anim))
	var want := maxf(Data.GROUND - up - bob * who.sway - sin(wave * 2.3) * 2.0, Data.BIRD_TOP - d)
	y = move_toward(y, want, fast * dt)
	anim += dt * who.beat


func _bird(dist: float, dt: float, g: Game) -> float:
	if hurt_t > 0.0:  # 맞으면 휘청인다
		y += 45.0 * dt
	if bomb:
		return _bombing(dist, dt, g)
	var who: Dictionary = Data.BIRDS[row()]
	match state:
		"walk", "hover":
			_fly(dt, alt)
			if dist < (150.0 if row() == 2 else 105.0) and same_lane and cooldown <= 0.0:
				way = face
				if randf() < 0.6:
					set_state("circle", 0.8)
				else:
					_hover()
			return face * speed * who.fast if dist > 30.0 else 0.0
		"circle":  # 머리 위를 지나 돌아선다
			_fly(dt, alt + 8.0, 130.0)
			d = move_toward(d, g.player.d, 40.0 * dt)
			if timer <= 0.0:
				_hover()
			return way * speed * who.fast * 1.5 * cos((1.0 - timer / 0.8) * PI * 0.6)
		"shy", "flee":  # 뒤로 물러나며 올라간다
			_fly(dt, alt + 22.0, 130.0)
			anim += dt * 9.0
			if state == "flee":
				face = way
			if timer <= 0.0:
				set_state("walk", 0.0)
			return way * speed * (1.7 if state == "flee" else 1.3)
		"windup":  # 잠깐 멈칫하고
			anim += dt * 22.0
			y -= 16.0 * dt
			if timer <= 0.0:
				dive_v = maxf(150.0, (g.player.y - 38.0 - y) / who.fall)
				way = face
				set_state("dive", 0.8)
		"dive":
			var low := g.player.y - 38.0
			y = move_toward(y, low, dive_v * dt)
			if dist < 16.0 and same_lane and absf(y - low) < 22.0:
				g.hurt_player(dmg, x, self)
				timer = 0.0
			if timer <= 0.0:
				cooldown = 0.95
				pick_alt()
				set_state("climb", 0.65)
			return (face if dist > 8.0 else way) * (265.0 if row() == 2 else 185.0)
		"climb":  # 스쳐 지나가며 다시 올라간다
			_fly(dt, alt, 150.0 if row() != 2 else 210.0)
			anim += dt * 9.0
			if timer <= 0.0:
				set_state("walk", 0.0)
			return way * 120.0
	return 0.0


func _hover() -> void:
	set_state("windup", Data.BIRDS[row()].wait)
	Sfx.cry(self)


const MORPH_CRY := 0.5  ## 변신이 끝나기 이만큼 전에 울부짖는다
const MORPH_RISE := 1.3  ## 의사의 껍질을 찢고 반반 좀비가 일어서는 시간
const MORPH_SPLIT := 1.2  ## 반반 좀비의 등이 부풀다 터지기까지


## 체력이 1/3 줄 때마다 다음 단계로 변한다
func morph(g: Game) -> void:
	stage += 1
	burn = 0.0
	y = Data.GROUND
	vy = 0.0
	strike = 0.0
	rush_t = 0.0
	set_state("morph", 2.8 if stage == 2 else 3.0)
	cried = false
	_fit()
	g.hud.radio(Data.FINAL_LINES[stage - 2])
	g.shake(10.0)
	g.shots.clear()
	Sfx.play("roar")


func _morphing(dt: float, g: Game) -> void:
	var t := state_len - timer
	g.shake(2.0)
	if randf() < 0.4:
		g.fx.blood(center(), Vector2.UP.rotated(randf_range(-1.2, 1.2)), 3, d)
	if stage == 2 and not cried and timer <= MORPH_RISE:  # 의사의 껍질이 터져 나간다
		cried = true
		_fit()
		g.explode(Vector2(x, d), 80.0, 40.0, 0.0, {"gore": true})
		Sfx.play("burst")
	elif stage == 3 and not cried and t >= MORPH_SPLIT:  # 반쪽의 몸이 터져 안에서 기어 나온다
		cried = true
		_fit()
		g.fx.burst(Vector2(x, d), 70.0)
		g.explode(Vector2(x, d), 80.0, 40.0, 0.0, {"gore": true})
		Sfx.play("burst")
	if timer <= MORPH_CRY and timer + dt > MORPH_CRY:
		Sfx.play("roar")
		g.howl.burst(self, 1.1)
	if timer <= 0.0:
		_fit()
		cooldown = 0.6
		set_state("walk", 0.0)


## 맞을 때마다 몰린 정도가 찬다. 여러 대를 맞아도, 센 것을 맞아도 찬다. 한꺼번에 박힌 산탄은 한 대로 센다
func press(dmg: float, now: float) -> void:
	if state == "roll" or press_cd > 0.0:
		return
	pressed += dmg / (max_hp / 3.0 * Data.PRESS_SHARE)
	if now - pressed_at > 0.03:
		pressed += 1.0 / Data.PRESS_HITS
	pressed_at = now


## 수류탄이나 로켓이 가까우면 구르고, 총을 몰아 맞으면 하던 사격을 마치는 대로 구른다
func _dodge(dt: float, g: Game, wait: float) -> bool:
	press_cd = maxf(0.0, press_cd - dt)
	if state == "walk" and g.time_played - pressed_at > 0.25:
		pressed = maxf(0.0, pressed - dt * Data.PRESS_FADE)
	if dodge_cd > 0.0:
		return false
	var danger := g.nades.any(func(n): return n.t < 0.55 and Game.floor_dist(Vector2(n.p.x, n.d), x, d) < 95.0)
	danger = danger or g.bullets.any(func(b): return b.blast > 0.0 and b.p.distance_to(center()) < 120.0)
	if not danger and (pressed < 1.0 or state != "walk"):
		return false
	pressed = 0.0
	press_cd = Data.PRESS_WAIT
	dodge_cd = wait
	var side := 1.0 if d < Data.DEPTH * 0.5 else -1.0
	roll_dir = Vector2(randf_range(0.4, 1.0) * (-1.0 if x > Data.WORLD_W - 180.0 else [-1.0, 1.0].pick_random()), side)
	set_state("roll", 0.3)
	Sfx.play("dash", 0.7)
	return true


func _rolling(dt: float, g: Game) -> float:
	if absf(roll_dir.x) > 0.1:
		face = 1 if roll_dir.x > 0.0 else -1  # 구르는 쪽을 보고 구른다
	d = clampf(d + roll_dir.y * 130.0 * dt, 0.0, Data.DEPTH)
	if randf() < dt * 26.0:
		g.fx.dust(Vector2(x - face * 8.0, Data.GROUND + d), 1)
	if timer <= 0.0:
		set_state("walk", 0.0)
	return roll_dir.x * 300.0


## 1단계: 거리를 벌리고 소총을 끊어 쏜다
func _human(dist: float, dt: float, g: Game) -> float:
	var p := g.player
	_hold_rifle(dt, g)
	if state != "roll" and _dodge(dt, g, 1.1):
		return 0.0
	match state:
		"roll":
			return _rolling(dt, g)
		"walk":
			aim = (p.pivot() - gun_at()).angle()
			if absf(goal_d - d) < 2.0 or randf() < dt * 0.6:
				goal_d = randf_range(3.0, Data.DEPTH - 3.0)
			d = move_toward(d, goal_d, 48.0 * dt)
			if cooldown <= 0.0 and entered and dist < 380.0 and mag > 0:
				set_state("aim", 0.5)
				return 0.0
			if dist < (230.0 if load_t > 0.0 else 170.0):
				# 구석에 몰리면 플레이어 뒤로 굴러 빠져나간다
				if x > Data.WORLD_W - 70.0 and dodge_cd <= 0.0:
					dodge_cd = 1.5
					roll_dir = Vector2(-1.0, 1.0 if d < Data.DEPTH * 0.5 else -1.0)
					set_state("roll", 0.55)
				return -face * 105.0
			return face * 80.0 if dist > 270.0 else 0.0
		"aim":
			if timer > 0.15:
				aim = (p.pivot() - gun_at()).angle()
			if timer <= 0.0:
				shots_left = 6
				gun_cd = 0.0
				set_state("burst", 0.0)
		"burst":
			gun_cd -= dt
			while gun_cd <= 0.0 and shots_left > 0 and mag > 0:
				gun_cd += 1.0 / float(Data.WEAPONS[RIFLE].rate)
				shots_left -= 1
				_rifle(g)
			if shots_left <= 0 or mag <= 0:
				cooldown = randf_range(0.9, 1.5)
				set_state("walk", 0.0)
	return 0.0


## 돌격소총 한 발. 탄 퍼짐, 반동, 화염, 탄피, 소리까지 플레이어가 쏠 때와 같다
func _rifle(g: Game) -> void:
	var w: Dictionary = Data.WEAPONS[RIFLE]
	mag -= 1
	var m := muzzle()
	var a := aim + deg_to_rad(randf_range(-1.0, 1.0) * (float(w.spread) + bloom))
	g.shots.append({"p": m, "o": m, "v": Vector2.from_angle(a) * float(w.speed), "life": float(w.life), "dmg": float(w.dmg)})
	burst += 1
	if burst > int(w.steady):
		bloom = minf(bloom + float(w.kick), w.kick_max)
	kick = w.recoil
	g.fx.muzzle(m, aim, w.recoil)
	g.fx.casing(gun_at() + Vector2.from_angle(aim) * 13.0, face, RIFLE, Data.GROUND + d)
	Sfx.shot(RIFLE, RIFLE, true)


## 총을 든 동안 늘 흐르는 것: 반동이 가라앉고, 탄창이 비면 플레이어와 같은 시간에 걸쳐 갈아 끼운다
func _hold_rifle(dt: float, g: Game) -> void:
	kick = move_toward(kick, 0.0, 45.0 * dt)
	if state != "burst":
		bloom = move_toward(bloom, 0.0, Data.KICK_RECOVER * dt)
		burst = 0
	load_tilt = move_toward(load_tilt, 1.0 if load_t > 0.0 else 0.0, dt / 0.13)
	if state == "roll":
		return
	var full: float = Data.WEAPONS[RIFLE].reload
	if mag <= 0 and load_t <= 0.0:
		load_t = full
		ejected = false
		seated = false
	if load_t <= 0.0:
		return
	load_t -= dt
	if not ejected and load_t < full * 0.88:
		ejected = true
		var at := (Holds.hip(RIFLE, Holds.local(aim, face)) + Holds.port(RIFLE).rotated(Holds.local(aim, face))) * Vector2(face, 1)
		g.fx.litter(Data.DROPS[RIFLE][0], gun_at() + at, d, Vector2(face * randf_range(-28.0, 34.0), randf_range(-20.0, 25.0)), face)
	if not seated and load_t < full * 0.24:
		seated = true
		Sfx.play("reload")
	if load_t <= 0.0:
		mag = Data.WEAPONS[RIFLE].mag
		Sfx.play("ready")


func rifle_pose() -> Array:
	var q := 1.0 - load_t / float(Data.WEAPONS[RIFLE].reload) if load_t > 0.0 else 0.0
	return Holds.gun_pose(RIFLE, Holds.local(aim, face), load_tilt, q, 0.0, true, true, kick * Player.KICK)


func muzzle() -> Vector2:
	var m := Holds.muzzle(RIFLE, Holds.local(aim, face))
	return gun_at() + Vector2(m.x * face, m.y)


func gun_at() -> Vector2:
	return Vector2(x, y + d - 43.0)


## 2단계: 메스 부채, 바닥을 훑는 팔, 약병, 제 목에 놓는 주사. 몸을 날리는 기술은 둘뿐이고 잇달아 쓰지 않는다
const HALF_PLAN := ["fan", "whip", "vial", "pre_leap", "fan", "inject", "whip", "pre_charge"]
const HALF_TIME := {"fan": 1.0, "whip": 1.2, "vial": 1.0, "pre_leap": 0.42, "inject": 1.6, "pre_charge": 0.75}
const HALF_THROW := 0.667  ## 손을 놓는 순간
const HALF_LAND := 0.55  ## 덮친 자리에서 몸을 일으키는 시간
const HALF_SKID := 0.45  ## 돌진 끝에 미끄러지는 시간


func _half(dist: float, dt: float, g: Game) -> float:
	var p := g.player
	var k := 1.0 - timer / maxf(state_len, 0.01)
	var before := k - dt / maxf(state_len, 0.01)
	var rest := 0.62 if rush_t > 0.0 else 1.0
	rush_t = maxf(0.0, rush_t - dt)
	if rush_t > 0.0 and randf() < dt * 16.0:  # 약 기운에 몸에서 피가 배어 김처럼 오른다
		g.fx.part(center() + Vector2(randf_range(-9, 9), randf_range(-16, 14)), Vector2(randf_range(-6, 6), randf_range(-34, -16)), [Color("b01c34"), Color("7c1424"), Color("d8505c")].pick_random(), 1.0, 0.5, {"grav": -20.0})
	match state:
		"walk":
			_tread(g)
			if dist < 64.0 and same_lane and cooldown <= 0.8 * rest:
				var turn := 2 if att != 2 else 0  # 톱과 큰 손을 번갈아 쓴다
				set_state("pre_slash", 0.34)
				att = turn
				return 0.0
			if cooldown <= 0.0:
				attack_no = pin if pin > 0 else attack_no + 1
				var pick: String = HALF_PLAN[(attack_no - 1) % HALF_PLAN.size()]
				set_state(pick, HALF_TIME[pick])
				Sfx.play("roar", 0.5)
				return 0.0
			var pace := 82.0 if rush_t <= 0.0 else 132.0
			return face * pace if dist > 46.0 else 0.0
		"fan":
			if k >= HALF_THROW and before < HALF_THROW:
				var from := Vector2(x + face * 74.0, y + d - 74.0)
				var to := Vector2(p.x, p.y + p.d - 28.0)
				for i in [-1, 0, 1]:
					var v := (to - from).normalized().rotated(i * 0.17) * 430.0
					g.shots.append({"p": from, "o": from, "v": v, "life": 1.1, "dmg": dmg * 0.55, "blade": true})
				Sfx.play("dash", 0.8)
			if timer <= 0.0:
				_rest(1.1 * rest)
		"vial":
			if k > 0.22 and k < HALF_THROW and randf() < dt * 14.0:  # 병 주둥이로 약이 샌다
				g.fx.part(Vector2(x + face * (52.0 if k < 0.5 else 6.0), y + d - (88.0 if k < 0.5 else 34.0)), Vector2(randf_range(-10, 10), 20), [Color("e8b878"), Color("b87838"), Color("7a4a26")].pick_random(), randf_range(1, 2), 0.6, {"grav": 340.0, "floor": Data.GROUND + d})
			if k >= HALF_THROW and before < HALF_THROW:
				g.vials.append({"from": Vector2(x + face * 46.0, y - 128.0), "d0": d, "to": Vector2(p.x + p.face * (14.0 if p.moving else 0.0), p.d), "t": 0.0, "dmg": dmg})
				Sfx.play("swing", 0.8)
			if timer <= 0.0:
				_rest(1.0 * rest)
		"whip":  # 팔이 늘어나 바닥을 훑는다. 뛰면 피한다
			if k >= 0.14 and before < 0.14:  # 어깨와 팔꿈치가 빠진다
				Sfx.play("burst", 0.35)
				g.fx.claws(Vector2(x - face * 84.0, d), -face, 16.0)
			if k >= 0.54 and before < 0.54:
				Sfx.play("swing")
				Sfx.play("dash", 0.8)
			if k >= 0.6 and before < 0.6:
				g.shake(5.0)
				Sfx.play("stomp", 0.7)
				g.fx.claws(Vector2(x + face * 190.0, d), face, 96.0)
				g.fx.chop(Vector2(x + face * 170.0, d), face)
				for i in 4:
					g.fx.clods(Vector2(x + face * (74.0 + i * 30.0), d), face, 3, 0.7)
			if k > 0.68 and k < 0.9 and randf() < dt * 40.0:  # 손톱이 바닥을 긁으며 돌아온다
				g.fx.clods(Vector2(x + face * lerpf(176.0, 60.0, (k - 0.68) / 0.22), d), -face, 1, 0.5)
			if k >= 0.59 and k < 0.72 and (p.x - x) * face > -6.0 and dist < Data.WHIP_REACH and absf(p.d - d) < Data.WHIP_LANE and p.y > Data.GROUND - 18.0:
				g.hurt_player(dmg * 0.8, x, self)
			if timer <= 0.0:
				_rest(1.1 * rest)
		"inject":  # 다 밀어 넣기 전에 머리를 맞으면 끊긴다 (flinch)
			if k >= 0.38 and before < 0.38:
				Sfx.play("reload", 0.6)
				g.fx.blood(mouth() + Vector2(-face * 8.0, 10), Vector2(face, -0.6), 5, d)
			if k > 0.4 and k < 0.72:  # 약이 돌며 온몸이 떨리고 핏방울이 배어 나온다
				g.shake(1.4)
				if randf() < dt * 22.0:
					g.fx.blood(center() + Vector2(randf_range(-14, 14), randf_range(-20, 10)), Vector2(randf_range(-0.6, 0.6), -0.7), 1, d)
			if k >= 0.72 and before < 0.72:
				rush_t = Data.RUSH_TIME
				Sfx.play("roar", 0.9)
				g.howl.burst(self, 0.8)
				g.fx.meat(center(), Vector2(0, -90), d, 3)
			if timer <= 0.0:
				_rest(0.4)
		"reel":
			if k <= dt / state_len * 1.5:  # 놓친 주사기가 바닥에 깨진다
				g.fx.glass(Vector2(x + face * 30.0, d))
			if timer <= 0.0:
				_rest(1.2)
		"pre_slash":
			if timer <= 0.0:
				Sfx.play("swing")
				hitting(0.36)
				if dist < (78.0 if att == 2 else 70.0) and same_lane and p.y > Data.GROUND - 26.0:
					g.hurt_player(dmg * 0.8, x, self)
				if att == 2:
					g.fx.claws(Vector2(x + face * 34.0, d), face, 52.0)
				cooldown = 1.3 * rest
				set_state("walk", 0.0)
		"pre_charge":
			for q: float in [0.27, 0.7]:  # 큰 손으로 바닥을 두 번 긁는다
				if k >= q and before < q:
					g.shake(3.0)
					Sfx.play("stomp", 0.4)
					g.fx.claws(Vector2(x + face * 48.0, d), face, 34.0)
					g.fx.clods(Vector2(x + face * 40.0, d), -face, 6, 0.9)
			if timer <= 0.0:
				set_state("charge", 0.75)
				stride = 0.0
				Sfx.play("roar", 0.5)
				g.fx.gust(Vector2(x, d), -face, 0.8)
		"charge":
			var now := fposmod(anim / TAU, 1.0)
			for h: Array in HALF_HOOVES:
				if fposmod(h[0] - stride, 1.0) < fposmod(now - stride, 1.0):
					g.fx.clods(Vector2(x + face * h[1], d), -face, 6, 0.9)
					g.shake(3.4 if h[1] > 40.0 else 2.2)
					Sfx.play("stomp", 0.5 if h[1] > 40.0 else 0.3)
					if h[1] > 40.0:
						g.fx.claws(Vector2(x + face * h[1], d), face, 30.0)
			stride = now
			if dist < 40.0 and same_lane and p.y > Data.GROUND - 24.0:
				g.hurt_player(dmg, x, self)
			if timer <= 0.0:
				set_state("skid", HALF_SKID)
				Sfx.play("clank", 0.5)
			return face * 340.0
		"skid":  # 두 발과 손톱을 박고 미끄러진다
			if k < 0.6 and randf() < dt * 60.0:
				g.fx.clods(Vector2(x + face * 52.0, d), face, 2, 0.9 - k)
			if k < 0.55 and randf() < dt * 26.0:
				g.fx.claws(Vector2(x + face * 60.0, d), face, 16.0)
			if dist < 40.0 and same_lane and k < 0.3 and p.y > Data.GROUND - 24.0:
				g.hurt_player(dmg, x, self)
			if timer <= 0.0:
				_rest(1.2 * rest)
			return face * 300.0 * pow(maxf(0.0, 1.0 - k / 0.6), 1.5)
		"pre_leap":
			if timer <= 0.0:
				leap_from = Vector2(x, d)
				leap_to = Vector2(p.x, p.d)
				set_state("air", LEAP_AIR)
				Sfx.play("jump")
				g.fx.clods(Vector2(x, d), -face, 8, 1.0)
				g.fx.dust_ring(Vector2(x, Data.GROUND + d), 40.0, 9)
		"air":
			# 절반까지는 플레이어를 따라가고, 그 뒤엔 떨어질 자리가 정해진다
			if k < 0.5:
				leap_to = Vector2(p.x, p.d)
			x = lerpf(leap_from.x, leap_to.x, k)
			d = lerpf(leap_from.y, leap_to.y, k)
			y = Data.GROUND - sin(k * PI) * 130.0
			if timer <= 0.0:
				y = Data.GROUND
				g.shake(9.0)
				g.fx.quake(Vector2(x, d))
				for q: float in [-1.0, 1.0]:  # 두 팔이 함께 찍은 자리
					g.fx.claws(Vector2(x + q * 52.0, d), int(q), 40.0)
				g.fx.dust_ring(Vector2(x, Data.GROUND + d), 70.0, 14)
				Sfx.play("stomp")
				if Game.floor_dist(Vector2(x, d), p.x, p.d) < LEAP_HIT and p.on_ground():
					g.hurt_player(dmg, x, self)
				set_state("land", HALF_LAND)
		"land":
			if timer <= 0.0:
				_rest(1.1 * rest)
	return 0.0


const LEAP_AIR := 0.85
const LEAP_HIT := 52.0
## 달리는 한 바퀴에서 땅을 찍는 때와 자리 (tools/half.py 의 gallop)
const HALF_HOOVES := [[0.0, 66.0], [0.6, 12.0], [0.69, 4.0]]


## 괴물 발이 땅을 디딜 때마다 먼지가 인다
func _tread(g: Game) -> void:
	var now := fposmod(anim / TAU, 1.0)
	if still_t < 0.05 and fposmod(0.38 - stride, 1.0) < fposmod(now - stride, 1.0):
		g.fx.dust(Vector2(x + face * 14.0, Data.GROUND + d), 4)
		g.shake(1.6)
		Sfx.play("stomp", 0.22)
	stride = now


func _rest(sec: float) -> void:
	cooldown = sec
	set_state("walk", 0.0)


## 지금 자세: [묶음, 그 안의 몇째 칸 (소수), 1초에 지나는 칸]. 휘두른 자국이 이것을 따른다
func half_beat() -> Array:
	if strike > 0.0:
		return ["swipe" if att == 2 else "attack", 7.0 + (1.0 - strike / strike_len) * 7.0, 7.0 / strike_len]
	if state == "whip":
		return ["whip", (1.0 - timer / maxf(state_len, 0.01)) * 26.0, 26.0 / state_len]
	if state == "pre_slash":
		return ["swipe" if att == 2 else "attack", (1.0 - timer / maxf(state_len, 0.01)) * 7.0, 7.0 / state_len]
	return ["", 0.0, 1.0]


func _half_frame(s: Dictionary) -> int:
	var k := 1.0 - timer / maxf(state_len, 0.01)
	var swing: int = s.swipe if att == 2 else s.attack
	if strike > 0.0:
		return swing + 7 + along(7, 1.0 - strike / strike_len)
	match state:
		"fan", "vial", "whip", "inject", "reel", "skid", "air", "land": return s[state] + along(s[state + "s"], k)
		"morph":
			if stage == 3:  # 등이 터지기 직전까지 부푼다
				return s.split + along(s.splits, (state_len - timer) / MORPH_SPLIT)
			return s.rise + along(s.rises, 1.0 - timer / MORPH_RISE)
		"pre_slash": return swing + along(7, k)
		"pre_charge": return s.ready + along(s.readies, k)
		"charge": return s.run + posmod(int(anim / TAU * s.step), s.step)
		"pre_leap": return s.sink + along(s.sinks, k)
	if still_t > 0.12:
		return s.idle + int(idle_t * 0.5 * s.idles) % int(s.idles)
	return posmod(int(anim / TAU * s.walk), s.walk)


## 어둠이 바닥에 뜰 자국을 남기는 기술을 쓰는 중인가. 불이 꺼져도 화면에 보여 준다
func drilling() -> bool:
	return state == "mark" or state == "dive" or state == "pounce" and timer < state_len * 0.45


## 기술에 들어간다. 한 바퀴에 모두 한 번씩 쓴다
func _dark_pick() -> void:
	match attack_no % 5:
		1: set_state("pre_charge", 0.75)
		2: set_state("pre_leap", 0.42)
		3: set_state("pre_dark", 2.4)
		4: set_state("pre_bore", 1.15)
		0: set_state("pre_call", 1.5)


## 어둠의 드릴 두 가지와 비명. 여기서 다룬 상태면 참
func _dark(dt: float, g: Game) -> bool:
	var p := g.player
	var k := 1.0 - timer / maxf(state_len, 0.01)
	match state:
		"pre_leap":
			if timer <= 0.0:
				leap_from = Vector2(x, d)
				slam_at = Vector2(p.x, p.d)
				g.fx.stomps.append({"at": Vector2(x, Data.GROUND + d).round(), "t": 0.0, "look": -1, "off": 0.0})
				Sfx.play("jump")
				Sfx.play("dash", 0.7)
				set_state("pounce", Data.DIVE_UP)
		"pounce":  # 절반 넘게 따라오다가 떨어질 자리가 정해진다
			if k < 0.55:
				slam_at = Vector2(p.x, p.d)
			var go := smoothstep(0.0, 0.8, k)
			x = clampf(lerpf(leap_from.x, slam_at.x, go), Data.WALL_X + 30.0, Data.WORLD_W - 30.0)
			d = lerpf(leap_from.y, slam_at.y, go)
			y = Data.GROUND - 84.0 * sin(minf(k / 0.7, 1.0) * PI / 2.0) - (sin(k * 60.0) if k > 0.8 else 0.0)
			if timer <= 0.0:
				leap_from.y = y
				Sfx.play("swing")
				set_state("dive", Data.DIVE_FALL)
		"dive":
			y = lerpf(leap_from.y, Data.GROUND, k * k)
			if timer <= 0.0:
				y = Data.GROUND
				vy = 0.0
				_drill_hit(g, 12.0)
				set_state("stuck", Data.DIVE_STUCK)
		"stuck":
			if k > 0.12 and k < 0.7 and randf() < dt * 9.0:
				g.fx.scatter(Vector2(x + randf_range(-10, 10), Data.GROUND + d), 1, 8.0, 0.5)
			if timer <= 0.0:
				x -= face * 20.0  # 마지막 칸에서 뒤로 물러선 만큼
				cooldown = 1.0
				set_state("walk", 0.0)
		"pre_bore":
			if k > 0.42:
				if k - dt / state_len <= 0.42:
					Sfx.play("saw", 0.7)
					g.fx.burrow(Vector2(x + face * 52.0, d), 1.3)
				g.shake(3.0)
				if randf() < dt * 40.0:
					g.fx.scatter(Vector2(x + face * lerpf(52.0, 20.0, k), Data.GROUND + d), 2, 14.0, 0.9)
			if timer <= 0.0:
				x += face * 18.0
				dug = 0.0
				set_state("dig", Data.DIG_TIME)
		"dig":  # 금 가는 바닥이 플레이어를 뒤쫓는다
			var was := Vector2(x, d)
			x = move_toward(x, p.x, Data.DIG_SPEED * dt)
			d = move_toward(d, p.d, 70.0 * dt)
			dug += was.distance_to(Vector2(x, d))
			if dug > 20.0:
				dug = 0.0
				g.fx.burrow(Vector2(x, d))
			g.shake(1.6)
			if timer <= 0.0:
				slam_at = Vector2(x, d)
				set_state("mark", Data.DIG_WAIT)
		"mark":
			if randf() < dt * 26.0:
				g.fx.scatter(Vector2(x, Data.GROUND + d), 1, 26.0, 0.55 + 0.4 * k)
			g.shake(1.0 + 2.0 * k)
			if timer <= 0.0:
				_drill_hit(g, 11.0)
				set_state("erupt", 1.5)
		"erupt":
			if timer <= 0.0:
				cooldown = 1.2
				set_state("walk", 0.0)
		"pre_dark":
			if k >= 0.46:
				if k - dt / state_len < 0.46:
					Sfx.play("roar", 1.0)
					g.howl.burst(self, 1.15)
				g.shake(5.0 * (1.0 - k) / 0.54 + 2.5)
				if randf() < dt * 46.0:
					g.fx.ceiling_dust()
			if timer <= 0.0:
				g.dark_t = Data.DARK_TIME
				cooldown = 0.8
				set_state("walk", 0.0)
		"windup":
			if timer <= 0.0:
				hitting(0.5)
				Sfx.play("swing")
				cooldown = maxf(cooldown, 0.7)
				set_state("walk", 0.0)
				if absf(p.x - x) < w / 2.0 + 56.0 and (p.x - x) * face > -20.0 and same_lane and p.y > Data.GROUND - 40.0:
					g.hurt_player(dmg * 0.6, x, self)
		_:
			return false
	return true


## 드릴이 바닥을 뚫는 순간
func _drill_hit(g: Game, hard: float) -> void:
	g.shake(hard)
	g.fx.stomp(Vector2(x, d))
	Sfx.play("stomp")
	Sfx.play("clank", 0.6)
	if Game.floor_dist(Vector2(x, d), g.player.x, g.player.d) < Data.DIVE_RADIUS and g.player.y > Data.GROUND - 46.0:
		g.hurt_player(dmg, x, self)


const DARK_FLICKS := [0.0, 0.07, 0.15, 0.19, 0.3, 0.42, 0.47, 0.51, 0.62, 0.66]  ## 비명이 시작된 뒤 꺼지고 켜지는 때. 고르지 않다
const DARK_OUT := 0.72  ## 이때부터 등이 하나씩 나간다


## 비명을 지른 지 몇 초인가. 아니면 음수
func scream_t() -> float:
	return state_len - timer - state_len * 0.46 if state == "pre_dark" else -1.0


const CHARGE_TIME := 1.4  ## 돌진: 박차고 나가 빨라지고(CHARGE_UP까지), 달리다가, CHARGE_BRAKE부터 미끄러져 CHARGE_STOP에 멎는다
const CHARGE_UP := 0.3
const CHARGE_BRAKE := 0.92
const CHARGE_STOP := 1.22
const CHARGE_FAR := 310.0  ## 달리는 거리
const RAGE_TIME := 1.0  ## 30일의 괴물은 처음부터 끝까지 한 빠르기로 달린다
const RAGE_SPEED := 370.0
## 발이 땅을 찍는 때(한 바퀴에서의 자리)와 몸에서 앞으로 떨어진 거리. 손 둘, 발 둘
const HOOVES := {"boss10": [[0.02, 64.0], [0.12, 70.0], [0.5, 4.0], [0.6, 10.0]], "boss20": [[0.0, 98.0], [0.12, 106.0], [0.47, 14.0], [0.58, 20.0]]}
var stride := 0.0  ## 지난번에 본 발걸음의 자리


## 돌진을 시작하고 t초 동안 나아간 거리
static func charged(t: float) -> float:
	var top := CHARGE_FAR / (CHARGE_UP * 0.625 + CHARGE_BRAKE - CHARGE_UP + (CHARGE_STOP - CHARGE_BRAKE) / 3.0)
	var a := clampf(t, 0.0, CHARGE_UP)
	var u := clampf((t - CHARGE_BRAKE) / (CHARGE_STOP - CHARGE_BRAKE), 0.0, 1.0)
	return top * (0.25 * a + 0.375 * a * a / CHARGE_UP + clampf(t, CHARGE_UP, CHARGE_BRAKE) - CHARGE_UP + (CHARGE_STOP - CHARGE_BRAKE) / 3.0 * (1.0 - pow(1.0 - u, 3.0)))


## 돌진이 지나갈 바닥 [왼쪽 끝, 오른쪽 끝, 깊이, 위아래 폭]. 맞는 자리와 같다
func charge_path() -> Array:
	var reach := w / 2.0 + 14.0
	var gone := state_len - timer if state == "charge" else 0.0
	var left := RAGE_SPEED * (RAGE_TIME - gone) if enraged() else CHARGE_FAR - charged(gone)
	var to := clampf(x + face * left, Data.WALL_X + w / 2.0, Data.WORLD_W - w / 2.0)
	return [minf(x, to) - (reach if face < 0 else 0.0), maxf(x, to) + (reach if face > 0 else 0.0), d, Data.LANE + 8.0]


## 돌진 준비: 고릴라는 한 주먹으로 흙을 두 번 긁어 뒤로 뿌리고, 어둠은 손톱을 바닥에 박고 몸을 당긴다
func _paw(dt: float, g: Game) -> void:
	var k := 1.0 - timer / state_len
	var was := k - dt / state_len
	if sheet() == "boss10":
		for at: float in [0.2, 0.58]:
			if k >= at and was < at:
				g.shake(3.0)
				Sfx.play("stomp", 0.45)
				g.fx.clods(Vector2(x + face * 58.0, d), -face, 5, 0.7)
			if k >= at and k < at + 0.17 and randf() < dt * 60.0:  # 긁는 주먹을 따라 흙이 튄다
				g.fx.clods(Vector2(x + face * lerpf(52.0, -14.0, (k - at) / 0.17), d), -face, 2, 1.0)
	elif sheet() == "boss20":
		if k >= 0.38 and was < 0.38:
			g.shake(3.0)
			Sfx.play("clank", 0.6)
			g.fx.claws(Vector2(x + face * 98.0, d), face, 26.0)


## 달리는 발이 땅을 찍을 때마다 흙이 튀고 땅이 울린다
func _gallop(g: Game) -> void:
	var t := state_len - timer
	var now := fposmod(anim / TAU, 1.0)
	for h: Array in HOOVES.get(sheet(), []):
		if t < CHARGE_BRAKE and fposmod(h[0] - stride, 1.0) < fposmod(now - stride, 1.0):
			var hand: bool = h[1] > 40.0
			var at := Vector2(x + face * h[1], d)
			g.fx.clods(at, -face, 7 if hand else 5, 1.0 if hand else 0.8)
			if sheet() == "boss10":
				g.shake(5.0 if hand else 3.0)
				Sfx.play("stomp", 0.55 if hand else 0.35)
			else:
				g.shake(2.6)
				Sfx.play("stomp", 0.3)
				if hand:
					g.fx.claws(at, face, 34.0)
	stride = now
	if t >= CHARGE_BRAKE and t < CHARGE_STOP:  # 앞발을 박고 미끄러진다
		var hard := 1.0 - (t - CHARGE_BRAKE) / (CHARGE_STOP - CHARGE_BRAKE)
		if randf() < 0.75:
			g.fx.clods(Vector2(x + face * (56.0 if sheet() == "boss10" else 92.0), d), face, 2, 0.5 + 0.5 * hard)
		if sheet() == "boss20" and randf() < 0.4:
			g.fx.claws(Vector2(x + face * 92.0, d), face, 18.0)


## 차를 끌어내 드는 동안: 바닥을 긁는 불꽃, 떨어지는 유리
func _heave(g: Game, dt: float) -> void:
	var k := 1.0 - timer / state_len
	if k - dt / state_len <= 0.0:
		Sfx.play("clank", 0.9)
	if k < 0.3 and randf() < dt * 60.0:
		g.fx.part(Vector2(x + face * randf_range(20.0, 100.0), Data.GROUND + d - 2.0), Vector2(randf_range(-60, 60), randf_range(-110, -30)), [Color("ffe08a"), Color("ff9a30")].pick_random(), 1.0, 0.35, {"floor": Data.GROUND + d})
	elif k > 0.4 and randf() < dt * 26.0:
		g.fx.part(Vector2(x + randf_range(-50, 50), y + d - 150.0), Vector2(randf_range(-20, 20), 0), Color("9fc4d4"), randf_range(1, 2), 1.0, {"bounce": true, "floor": Data.GROUND + d})
	if k > 0.55:
		g.shake(1.5)


## 상태가 이만큼 흘렀을 때 한 번 내지른다
func _howl_at(at: float, dt: float, g: Game, power := 1.0) -> void:
	var k := 1.0 - timer / state_len
	if k >= at and k - dt / state_len < at:
		if sheet() == "boss10":
			Sfx.cry(self)
		else:
			Sfx.play("roar", 0.9)
		g.howl.burst(self, power)


func _boss(dist: float, dt: float, g: Game) -> float:
	var ape := sheet() == "boss10"
	var gloom := sheet() == "boss20"
	if gloom and _dark(dt, g):
		return 0.0
	var mad := ape and hp < max_hp * 0.5
	var rest := 0.55 if enraged() else 0.6 if mad else 1.0
	match state:
		"walk":
			if ape and entered and not entrance:  # 거리에 들어서며 한 번 운다
				entrance = true
				set_state("howl", 1.5)
				return 0.0
			if mad and not enraged_once:  # 체력이 절반 아래로 떨어지면 다시 한 번 운다
				enraged_once = true
				set_state("howl", 1.2)
				return 0.0
			if cooldown <= 0.0 and entered:
				attack_no = pin if pin > 0 else attack_no + 1
				if not ape:
					Sfx.play("roar", 0.8)
				if ape:
					entrance = true
					match attack_no % 4:
						1: set_state("pre_charge", 0.95 if not mad else 0.75)
						2: set_state("pre_throw", 1.0 if not mad else 0.8)
						3: set_state("pre_stomp", 0.75 if not mad else 0.6)
						0: set_state("pre_call", 0.9)
					Sfx.cry(self)
					return 0.0
				if gloom:
					_dark_pick()
					return 0.0
				match attack_no % 3:
					1: set_state("pre_charge", 0.75)
					2: set_state({10: "pre_throw", 20: "pre_dark"}.get(kind, "pre_stomp"), 0.8)
					0: set_state("pre_call", 0.8)
				return 0.0
			if not ape and strike > 0.0:
				return 0.0
			if gloom and dist < w / 2.0 + 44.0 and same_lane:  # 긴 팔을 휘두른다
				set_state("windup", 0.4)
				return 0.0
			if dist < w / 2.0 + 20.0 and same_lane and g.player.y > Data.GROUND - 40.0:
				if (ape or enraged()) and g.player.iframe <= 0.0:
					att = 3 if att == 2 and not ape else 2
					hitting(0.42)
				g.hurt_player(dmg * 0.6, x, self)
			if ape and strike > 0.0:
				return 0.0
			return face * speed * (1.7 if g.dark_t > 0.0 else 1.35 if mad else 1.0)
		"howl":
			_howl_at(0.4, dt, g)
			if timer <= 0.0:
				cooldown = maxf(cooldown, 0.5)
				set_state("walk", 0.0)
		"pre_charge":
			_paw(dt, g)
			if timer <= 0.0:
				set_state("charge", RAGE_TIME if enraged() else CHARGE_TIME)
				anim = TAU * 0.66  # 뒷발로 박차며 나간다
				stride = 0.66
				if ape:
					Sfx.cry(self)
		"charge":
			var gone := state_len - timer
			var pace := RAGE_SPEED if enraged() else (charged(gone) - charged(gone - dt)) / dt
			if enraged():
				g.shake(1.2)
				if randf() < dt * 30.0:
					g.fx.dust(Vector2(x, Data.GROUND + d), 2)
			else:
				_gallop(g)
			if pace > 60.0 and dist < w / 2.0 + 14.0 and same_lane and g.player.y > Data.GROUND - 40.0:
				g.hurt_player(dmg, x, self)
			if timer <= 0.0:
				cooldown = (2.2 if enraged() else 1.9) * rest
				set_state("walk", 0.0)
			return face * pace
		"pre_stomp":
			if timer <= 0.0:
				g.shake(12.0 if ape else 9.0)
				Sfx.play("stomp")
				if ape or enraged():
					g.fx.quake(Vector2(x + face * 46.0, d))
				g.fx.dust(Vector2(x, Data.GROUND + d), 16)
				for d in [-1, 1]:
					g.waves.append({"x": x + d * 16.0, "d": d, "life": 1.3, "dmg": dmg * 0.8, "hit": false})
				cooldown = 2.0 * rest
				att = 1
				hitting(0.7 if ape else 0.55)
				set_state("walk", 0.0)
		"pre_throw":
			if ape:
				_heave(g, dt)
			if timer <= 0.0:
				g.cars.append({"spin": face, "from": Vector2(x, y - (158.0 if ape else h)), "to": Vector2(g.player.x, g.player.d), "d0": d, "t": 0.0, "dmg": dmg})
				Sfx.play("dash")
				cooldown = 2.0 * rest
				att = 0
				hitting(0.5 if ape else 0.35)
				set_state("walk", 0.0)
		"pre_call":
			_howl_at(0.38, dt, g)
			if timer <= 0.0:
				for i in 4:
					var side := Data.WORLD_W + 40.0
					g.add_zombie("armor" if enraged() and i == 0 else "monkey" if ape and i < 3 else "runner", side + randf_range(-20, 20))
				cooldown = 2.4 * rest
				set_state("walk", 0.0)
	return 0.0
