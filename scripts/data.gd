class_name Data
extends RefCounted
## 게임의 모든 숫자가 모여 있는 곳. 밸런스는 이 파일만 고치면 된다.

const WORLD_W := 1000.0  ## 왼쪽 끝은 벽, 좀비는 오른쪽에서만 온다
const WALL_X := 34.0
const START_X := 170.0
const GROUND := 238.0  ## 바닥이 시작되는 화면 높이(가장 안쪽)
const DEPTH := 72.0  ## 바닥의 깊이. W는 안쪽(0), S는 앞쪽(72)
const DEPTH_SPEED := 0.62  ## 위아래 이동은 좌우보다 느리다
const RUN_MULT := 1.6  ## 달리는 동안엔 쏘지도 장전하지도 못한다
const KICK_REST := 0.13  ## 이만큼 쉬면 반동이 가라앉기 시작한다
const KICK_RECOVER := 20.0  ## 1초에 모이는 각도
const LANE := 11.0  ## 위아래로 이만큼 가까워야 손이 닿는다
const LAST_NIGHT := 30
const BOSS_NAMES := {10: "거구", 20: "어둠", 30: "구조대원"}

const PLAYER := {
	"hp": 100.0, "speed": 95.0, "jump": 235.0, "gravity": 640.0,
	"dash_speed": 330.0, "dash_time": 0.18, "dash_cd": 1.1, "hurt_iframe": 0.45,
}

## 상점 등급: 일반, 고급, 희귀, 영웅, 전설, 신화
const TIERS := ["일반", "고급", "희귀", "영웅", "전설", "신화"]
const TIER_COLORS := [Color("a9a7b5"), Color("6cc46a"), Color("5a9cf0"), Color("b070f0"), Color("f0504a"), Color("ffcf4a")]
## 1일째와 30일째의 등급 확률(%). 그 사이 날은 비율대로 섞는다.
const TIER_FIRST := [70.0, 25.0, 5.0, 0.0, 0.0, 0.0]
const TIER_LAST := [5.0, 15.0, 26.0, 28.0, 17.0, 9.0]
## 능력치 강화가 등급마다 몇 칸씩 오르는지, 그리고 특성 가격
const TIER_POWER := [1.0, 1.5, 2.2, 3.0, 4.0, 6.0]
const TIER_PRICE := [60, 90, 140, 220, 340, 520]
const OFFERS := 4

## kick: 한 발마다 벌어지는 각도(도), kick_max: 최대로 벌어지는 각도
## 무기의 tier는 처음 나올 수 있는 등급. 더 높은 등급으로 나오면 한 단계마다 피해 +20%
const WEAPON_ORDER := ["pistol", "smg", "bow", "shotgun", "rifle", "flame", "sniper", "rpg", "lmg", "laser"]
const WEAPONS := {
	"pistol": {"tier": 0, "kick": 2.4, "kick_max": 8.0, "name": "권총", "desc": "장전이 가장 빠르다", "price": 0, "gold": 0,
		"dmg": 13.0, "rate": 5.0, "mag": 12, "reload": 0.8, "spread": 1.5, "pellets": 1,
		"speed": 720.0, "knock": 70.0, "shake": 1.6, "recoil": 3.0, "pierce": 0, "len": 9, "life": 0.7},
	"smg": {"tier": 0, "kick": 1.6, "kick_max": 13.0, "name": "기관단총", "desc": "가볍게 갈긴다", "price": 250, "gold": 8,
		"dmg": 8.0, "rate": 14.0, "mag": 32, "reload": 1.2, "spread": 6.0, "pellets": 1,
		"speed": 700.0, "knock": 35.0, "shake": 1.0, "recoil": 2.0, "pierce": 0, "len": 11, "life": 0.6},
	"shotgun": {"tier": 1, "kick": 6.0, "kick_max": 9.0, "name": "샷건", "desc": "붙으면 날아간다", "price": 500, "gold": 15,
		"dmg": 11.0, "rate": 1.5, "mag": 6, "reload": 0.42, "shell": true, "spread": 11.0, "pellets": 8,
		"speed": 640.0, "knock": 120.0, "shake": 5.0, "recoil": 7.0, "pierce": 0, "len": 15, "life": 0.3},
	"rifle": {"tier": 2, "kick": 1.6, "kick_max": 12.0, "name": "돌격소총", "desc": "묵직한 연사", "price": 900, "gold": 25,
		"dmg": 18.0, "rate": 9.0, "mag": 30, "reload": 1.4, "spread": 2.5, "pellets": 1,
		"speed": 850.0, "knock": 65.0, "shake": 1.8, "recoil": 3.0, "pierce": 1, "len": 16, "life": 0.8},
	"sniper": {"tier": 3, "kick": 9.0, "kick_max": 12.0, "name": "저격총", "desc": "한 줄을 꿰뚫는다", "price": 1400, "gold": 35,
		"dmg": 130.0, "rate": 1.2, "mag": 5, "reload": 1.8, "spread": 0.0, "pellets": 1,
		"speed": 1500.0, "knock": 220.0, "shake": 6.0, "recoil": 9.0, "pierce": 6, "len": 21, "life": 0.8},
	"rpg": {"tier": 4, "kick": 0.0, "kick_max": 0.0, "name": "RPG", "desc": "한 방에 쓸어버린다", "price": 1800, "gold": 42,
		"dmg": 150.0, "rate": 1.2, "mag": 1, "reload": 2.1, "spread": 0.0, "pellets": 1,
		"speed": 420.0, "knock": 0.0, "shake": 6.0, "recoil": 9.0, "pierce": 0, "len": 20, "life": 1.6, "blast": 64.0},
	"bow": {"tier": 1, "kick": 0.0, "kick_max": 0.0, "name": "활", "desc": "한 발씩. 중갑을 꿰뚫는다", "price": 400, "gold": 12,
		"dmg": 62.0, "rate": 3.0, "mag": 1, "reload": 1.05, "spread": 0.3, "pellets": 1,
		"speed": 780.0, "knock": 110.0, "shake": 1.0, "recoil": 2.0, "pierce": 2, "len": 6, "life": 0.8, "arrow": true},
	"flame": {"tier": 2, "kick": 0.0, "kick_max": 0.0, "name": "화염방사기", "desc": "바닥에 불을 남긴다", "price": 1000, "gold": 28,
		"dmg": 5.0, "rate": 22.0, "mag": 90, "reload": 2.3, "spread": 9.0, "pellets": 1,
		"speed": 300.0, "knock": 12.0, "shake": 0.6, "recoil": 1.0, "pierce": 99, "len": 15, "life": 0.42, "flame": true},
	"lmg": {"tier": 4, "kick": 0.7, "kick_max": 9.0, "name": "경기관총", "desc": "탄은 많고 장전은 아주 길다", "price": 2000, "gold": 46,
		"dmg": 21.0, "rate": 13.0, "mag": 110, "reload": 4.6, "spread": 3.0, "pellets": 1,
		"speed": 850.0, "knock": 60.0, "shake": 2.2, "recoil": 3.0, "pierce": 1, "len": 19, "life": 0.8, "slow": 0.65},
	"laser": {"tier": 4, "kick": 0.0, "kick_max": 0.0, "name": "레이저", "desc": "장전 대신 과열된다", "price": 2300, "gold": 50,
		"dmg": 13.0, "rate": 14.0, "mag": 1, "reload": 2.4, "spread": 0.0, "pellets": 1,
		"speed": 900.0, "knock": 14.0, "shake": 0.8, "recoil": 1.0, "pierce": 0, "len": 17, "life": 0.6, "heat": 0.032},
}

const GEAR_ORDER := ["roll", "axe", "wire", "turret"]
const GEAR := {
	"axe": {"tier": 1, "name": "도끼", "desc": "근접 무기를 바꾼다", "price": 180, "gold": 6},
	"roll": {"tier": 1, "name": "구르기", "desc": "Ctrl. 구르는 동안 무적", "price": 120, "gold": 5},
	"wire": {"tier": 2, "name": "철조망", "desc": "밟으면 느려지고 다친다", "price": 400, "gold": 12},
	"turret": {"tier": 3, "name": "자동 포탑", "desc": "벽 위에서 알아서 쏜다", "price": 850, "gold": 22},
}
## 근접 무기는 총과 따로 든다. 장전 중에도 휘두를 수 있다.
const MELEE := {
	"pipe": {"name": "쇠파이프", "dmg": 26.0, "reach": 34.0, "knock": 230.0, "cd": 0.65},
	"axe": {"name": "도끼", "dmg": 65.0, "reach": 38.0, "knock": 250.0, "cd": 0.7},
}
## 액티브 스킬: Q, E 두 칸. 같은 걸 또 사면 단계가 올라 대기 시간이 줄고 세진다.
const ACTIVES := {
	"grenade": {"tier": 1, "name": "수류탄 투척", "desc": "앞쪽 넓은 범위에 3개를 던진다", "cd": 10.0, "max": 3},
	"flare": {"tier": 2, "name": "조명탄", "desc": "5초 동안 모든 좀비가 느려진다", "cd": 20.0, "max": 3},
	"quick": {"tier": 3, "name": "비상 장전", "desc": "총 두 자루를 바로 채운다", "cd": 18.0, "max": 3},
}
const FLARE_TIME := 5.0
const FLARE_SLOW := 0.4
const GRENADE_DMG := 110.0
const GRENADE_RADIUS := 62.0
const WIRE_DPS := 14.0
const WIRE_SLOW := 0.45
const WIRE_HALF := 26.0
const WIRE_X := [400.0, 560.0]
const TURRET_X := 18.0
const TURRET := {"dmg": 9.0, "rate": 4.0, "range": 380.0}

## 능력치 강화: 등급이 높을수록 한 번에 많이 오른다. 이번 판에만 유효하다.
## 스킬: tier 등급으로만 나오고, 살 때마다 1단계씩 오른다.
const PERKS := {
	"dmg": {"name": "강화탄", "desc": "공격력 +%d%%", "unit": 0.10, "show": 10.0},
	"rate": {"name": "속사", "desc": "연사 속도 +%d%%", "unit": 0.07, "show": 7.0, "max": 10.0},
	"mag": {"name": "대용량 탄창", "desc": "탄창 +%d%%", "unit": 0.18, "show": 18.0, "max": 10.0},
	"reload": {"name": "빠른 손", "desc": "장전 속도 +%d%%", "unit": 0.10, "show": 10.0, "max": 15.0},
	"crit": {"name": "급소 노리기", "desc": "치명타 확률 +%d%%", "unit": 0.05, "show": 5.0, "max": 14.0},
	"hp": {"name": "튼튼한 몸", "desc": "최대 체력 +%d", "unit": 12.0, "show": 12.0},
	"speed": {"name": "생존 본능", "desc": "이동 속도 +%d%%", "unit": 0.05, "show": 5.0, "max": 8.0},
	"greed": {"name": "현상금", "desc": "달러 +%d%%", "unit": 0.08, "show": 8.0, "max": 12.0},
	"legs": {"name": "무릎 부수기", "desc": "다리 피해 +50%", "tier": 1, "max": 3.0},
	"last": {"name": "마지막 발", "desc": "탄창의 끝 발은 피해 3배", "tier": 1, "max": 3.0},
	"wall": {"name": "배수진", "desc": "왼쪽 벽 가까이서 피해 +40%", "tier": 1, "max": 3.0},
	"stomp": {"name": "짓밟기", "desc": "넘어진 놈에게 근접 피해 3배", "tier": 1, "max": 2.0},
	"exec": {"name": "처형인", "desc": "머리로 죽이면 3초간 장전이 빨라진다", "tier": 2, "max": 2.0},
	"demo": {"name": "데몰리셔", "desc": "공격당하면 앞으로 수류탄이 나간다", "tier": 3, "max": 3.0},
	"fire": {"name": "소이탄", "desc": "맞은 좀비가 불탄다", "tier": 2, "max": 3.0},
	"bounce": {"name": "도탄", "desc": "25% 확률로 옆에 튄다", "tier": 2, "max": 3.0},
	"leech": {"name": "흡혈", "desc": "처치할 때 체력 +1", "tier": 2, "max": 3.0},
	"pierce": {"name": "관통탄", "desc": "한 명 더 뚫는다", "tier": 3, "max": 3.0},
	"boom": {"name": "시체 폭발", "desc": "18% 확률로 시체가 터진다", "tier": 3, "max": 3.0},
	"rage": {"name": "궁지", "desc": "체력이 절반 아래면 피해 +60%", "tier": 4, "max": 2.0},
	"holster": {"name": "등 뒤 장전", "desc": "넣어 둔 총이 천천히 장전된다", "tier": 4, "max": 1.0},
	"revive": {"name": "두 번째 숨", "desc": "쓰러져도 한 번 일어난다", "tier": 5, "max": 1.0},
}
const HOLSTER_TIME := 4.0
## 두 특성을 함께 가지면 켜지는 조합 효과
const SYNERGIES := {
	"inferno": {"need": ["fire", "boom"], "name": "화염 폭발", "desc": "불타는 좀비는 무조건 터짐"},
	"pinball": {"need": ["bounce", "crit"], "name": "파편", "desc": "튄 총알은 무조건 치명타"},
	"vampire": {"need": ["leech", "crit"], "name": "피의 갈증", "desc": "치명타 처치는 체력 +4"},
	"train": {"need": ["pierce", "dmg"], "name": "관통 가속", "desc": "뚫을 때마다 피해 +30%"},
	"carpet": {"need": ["grenade", "demo"], "name": "융단폭격", "desc": "수류탄이 두 배로 나간다"},
	"reaper": {"need": ["last", "reload"], "name": "사신의 손", "desc": "마지막 발로 죽이면 바로 장전"},
}

## 맞은 부위. 키에 대한 비율이다.
const HEAD_FROM := 0.70
const LEGS_TO := 0.30
const HEAD_MULT := 1.6
const LEGS_MULT := 0.6
const LEG_SHARE := 0.35  ## 다리에 최대 체력의 이만큼 맞으면 넘어진다
const DOWN_TIME := 2.2
const DOWN_MULT := 1.5
const ARMOR_MULT := 0.08  ## 중갑의 머리와 몸통이 받는 비율
const ARMOR_BLAST := 0.5

const HEAL_PRICE := 60
const HEAL_AMOUNT := 40.0
const REROLL_PRICE := 30

const STAGES := ["폐허 도시", "지하철", "격리 병원"]
const RADIO := {
	1: "\"…생존자는 들어라. 30일 뒤 구조대가 간다. 버텨라.\"",
	5: "\"잘하고 있다. 식량을 아끼고, 불빛을 조심해라.\"",
	10: "\"큰 놈이 그쪽으로 간다. 살아남으면 다시 연락하겠다.\"",
	11: "\"지상은 끝났다. 지하철로 내려가라.\"",
	15: "\"…몇 명 남았지? 아니, 냄새는 하나뿐이군.\"",
	20: "\"불을 끄지 마라. 아니, 꺼라. 꺼. 꺼.\"",
	21: "\"병원으로 와라. 여긴 따뜻하다.\"",
	25: "\"배고프지 않나? 나는… 아주 배가 고프다.\"",
	29: "\"문 앞이다.\"",
	30: "\"구조대다. 움직이지 마라.\"",
}
const FINAL_NAMES := ["구조대원", "반쪽", "30일째의 괴물"]
const FINAL_LINES := ["\"총은 이제 필요 없겠군.\"", "\"전부. 내 것이다.\""]

## 특수한 밤. 보스 밤에는 안 나온다
const EVENTS := {
	"fog": {"name": "안개", "desc": "멀리 보이지 않는다"},
	"dark": {"name": "정전", "desc": "손전등과 총구 불빛뿐이다"},
	"blood": {"name": "피의 달", "desc": "좀비 두 배, 달러 두 배"},
}
const EVENT_FROM := 4
const EVENT_CHANCE := 0.3

## 위험한 거래: 공짜지만 대가가 있다. 되돌릴 수 없다
const CURSES := {
	"blood": {"name": "피의 계약", "good": "공격력 +50%", "bad": "최대 체력 절반"},
	"flesh": {"name": "살점 탐식", "good": "처치할 때 체력 +2", "bad": "치료를 못 산다"},
	"bone": {"name": "뼈의 맹세", "good": "치명타 확률 +25%", "bad": "이동 속도 -20%"},
	"eye": {"name": "도려낸 눈", "good": "달러 +60%", "bad": "받는 피해 +40%"},
}
const CURSE_FROM := 3
const CURSE_CHANCE := 0.22

## 연속 처치: 안 맞고 5마리 잡을 때마다 달러 +3%, 최대 +60%
const STREAK_STEP := 5
const STREAK_GAIN := 0.03
const STREAK_MAX := 0.6

## 난이도 단계: 30일을 깨면 다음 단계가 열린다
const MAX_LEVEL := 10
const LEVEL_HP := 0.25
const LEVEL_DMG := 0.15
const LEVEL_COUNT := 0.08
const LEVEL_GOLD := 0.3

## 골드로 올리는 영구 스탯. 밸런싱은 나중에 (임시 숫자)
const STAT_ORDER := ["hp", "atk", "reload", "speed", "crit", "income"]
const STATS := {
	"atk": {"name": "공격력", "per": 0.05, "text": "+5%", "max": 10},
	"hp": {"name": "체력", "per": 10.0, "text": "+10", "max": 10},
	"speed": {"name": "이동 속도", "per": 0.03, "text": "+3%", "max": 10},
	"reload": {"name": "장전 속도", "per": 0.03, "text": "-3%", "max": 10},
	"crit": {"name": "치명타", "per": 0.02, "text": "+2%", "max": 10},
	"income": {"name": "수입", "per": 0.05, "text": "+5%", "max": 10},
}

const ZOMBIES := {
	"walker": {"hp": 32.0, "speed": 30.0, "dmg": 9.0, "cash": 8, "w": 12.0, "h": 27.0, "mass": 1.0, "from": 1, "weight": 10.0},
	"runner": {"hp": 22.0, "speed": 78.0, "dmg": 7.0, "cash": 10, "w": 11.0, "h": 24.0, "mass": 0.8, "from": 3, "weight": 5.0},
	"bomber": {"hp": 40.0, "speed": 46.0, "dmg": 26.0, "cash": 13, "w": 16.0, "h": 26.0, "mass": 1.2, "from": 6, "weight": 2.5},
	"spitter": {"hp": 38.0, "speed": 34.0, "dmg": 10.0, "cash": 14, "w": 12.0, "h": 29.0, "mass": 1.0, "from": 9, "weight": 3.0},
	"armor": {"hp": 85.0, "speed": 25.0, "dmg": 15.0, "cash": 24, "w": 14.0, "h": 30.0, "mass": 2.5, "from": 7, "weight": 2.0},
	"dog": {"hp": 20.0, "speed": 88.0, "dmg": 8.0, "cash": 12, "w": 23.0, "h": 14.0, "mass": 0.7, "from": 5, "weight": 3.0},
	"bird": {"hp": 13.0, "speed": 62.0, "dmg": 8.0, "cash": 13, "w": 15.0, "h": 10.0, "mass": 0.4, "from": 11, "weight": 2.5},
	"boss": {"hp": 1100.0, "speed": 36.0, "dmg": 26.0, "cash": 260, "w": 38.0, "h": 58.0, "mass": 30.0, "from": 99, "weight": 0.0},
	"final": {"hp": 2600.0, "speed": 42.0, "dmg": 28.0, "cash": 0, "w": 44.0, "h": 70.0, "mass": 60.0, "from": 99, "weight": 0.0},
}
const MAX_ALIVE := 60


static func stage(n: int) -> int:
	return clampi((n - 1) / 10, 0, 2)


static func night_count(n: int) -> int:
	return 10 + int(n * 1.9)


static func spawn_gap(n: int) -> float:
	return maxf(0.28, 0.95 - n * 0.025)


static func hp_mult(n: int) -> float:
	return 1.0 + 0.16 * (n - 1) + 0.008 * (n - 1) * (n - 1)


static func dmg_mult(n: int) -> float:
	return 1.0 + 0.07 * (n - 1)


static func is_boss_night(n: int) -> bool:
	return BOSS_NAMES.has(n)


static func night_cash(n: int) -> int:
	return 40 + 8 * n


static func night_gold(n: int) -> int:
	return 1 + n / 6


## 정산표. 줄마다 [이름, 수, 골드]
static func settle(days: int, kills: int, bosses: int, won: bool, level := 0) -> Array:
	var stay := 0
	for n in range(1, days + 1):
		stay += night_gold(n)
	var hunt := 0
	for i in bosses:
		hunt += boss_gold((i + 1) * 10)
	var rows := [["버틴 날", "%d일" % days, stay], ["잡은 좀비", "%d마리" % kills, kills / 20], ["잡은 보스", "%d" % bosses, hunt]]
	if won:
		rows.append(["30일 생존", "", 30])
	if level > 0:
		rows.append(["난이도 보너스", "%d단계" % (level + 1), int(settle_total(rows) * LEVEL_GOLD * level)])
	return rows


static func settle_total(rows: Array) -> int:
	return rows.reduce(func(sum, r): return sum + int(r[2]), 0)


static func boss_gold(n: int) -> int:
	return n if n < LAST_NIGHT else 40


static func tier_chances(n: int) -> Array:
	var k := clampf((n - 1) / float(LAST_NIGHT - 1), 0.0, 1.0)
	return range(TIERS.size()).map(func(i): return lerpf(TIER_FIRST[i], TIER_LAST[i], k))


static func roll_tier(n: int) -> int:
	var r := randf() * 100.0
	var c := tier_chances(n)
	for i in c.size():
		r -= c[i]
		if r < 0.0:
			return i
	return 0


static func stat_cost(level: int) -> int:
	return 4 + level * 3
