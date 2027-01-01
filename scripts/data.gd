class_name Data
extends RefCounted
## 게임의 모든 숫자가 모여 있는 곳. 밸런스는 이 파일만 고치면 된다.

const WORLD_W := 2000.0  ## 왼쪽 끝은 벽, 좀비는 오른쪽에서만 온다
const WALL_X := 34.0
const START_X := 170.0
const GROUND := 210.0  ## 바닥이 시작되는 화면 높이(가장 안쪽)
const DEPTH := 100.0  ## 바닥의 깊이. W는 안쪽(0), S는 앞쪽(100)
const DEPTH_STEP := 0.5  ## 좀비가 줄을 옮기는 빠르기. 걷는 속도의 절반이라 비스듬히 걷는다
const DEPTH_STRIDE := 1.4  ## 깊이는 눌려 보이니 옮긴 거리보다 발을 더 딛는다
const DEPTH_SPEED := 0.72  ## 위아래 이동은 좌우보다 느리다
const RUN_MULT := 1.6  ## 달리는 동안엔 쏘지도 장전하지도 못한다
const KICK_REST := 0.13  ## 이만큼 쉬면 반동이 가라앉기 시작한다
const THUNDER := 10.0  ## 썬더 캐논을 다 모았을 때의 공격력 배수. 같은 시간 짧게 쏜 것과 한 명에게는 비슷하다
const KICK_RECOVER := 20.0  ## 1초에 모이는 각도
const SPAWN_FAR := 560.0  ## 첫 무리가 나오는 자리. 화면 가운데에서 잰다 (화면 끝은 320)
const SPAWN_NEAR := 380.0  ## 다음 무리부터는 화면 바로 밖
const LANE := 12.0  ## 위아래로 이만큼 가까워야 손이 닿는다
const LAST_NIGHT := 30
const BOSS_NAMES := {10: "변이 고릴라", 20: "어둠", 30: "의사"}

const PLAYER := {
	"hp": 100.0, "speed": 115.0, "jump": 270.0, "gravity": 640.0,
	"dash_speed": 370.0, "dash_time": 0.28, "dash_cd": 1.1, "hurt_iframe": 0.45,
}

## 상점 등급: 일반, 고급, 희귀, 영웅, 전설, 신화
const TIERS := ["일반", "고급", "희귀", "영웅", "전설", "신화"]
const TIER_COLORS := [Color("a9a7b5"), Color("6cc46a"), Color("5a9cf0"), Color("b070f0"), Color("f0504a"), Color("ffcf4a")]
## 1일째와 30일째의 등급 확률(%). 그 사이 날은 비율대로 섞는다.
const TIER_FIRST := [70.0, 25.0, 5.0, 0.0, 0.0, 0.0]
const TIER_LAST := [5.0, 15.0, 26.0, 28.0, 17.0, 9.0]
## 능력치 강화가 등급마다 몇 칸씩 오르는지, 그리고 특성 가격
const TIER_POWER := [1.0, 1.5, 2.2, 3.0, 4.0, 6.0]
const METER := 60.0 / 1.75  ## 화면에 적는 1m. 주인공 키 60칸을 1.75m로 본다
const NO_LIMIT := 99  ## 근접 무기가 한 번에 맞히는 수가 이 이상이면 끝이 없다고 적는다
const TIER_PRICE := [60, 90, 140, 220, 340, 520]
const OFFERS := 4

## len: 어깨에서 총구까지의 거리(그림과 같다)
## kick: 한 발마다 벌어지는 각도(도), kick_max: 최대로 벌어지는 각도, steady: 벌어지지 않는 처음 몇 발
## 목록 순서가 곧 달러로 여는 순서다. 앞의 것을 다 사야 다음 것을 달러로 살 수 있다
const WEAPON_ORDER := ["pistol", "smg", "bow", "shotgun", "rifle", "flame", "sniper", "tesla", "breaker", "rpg", "lmg", "laser"]
const GUNS := {
	"pistol": {"kick": 2.4, "kick_max": 8.0, "name": "권총", "desc": "장전 속도가 가장 빠르다", "price": 0, "gold": 0,
		"dmg": 13.0, "rate": 5.0, "mag": 12, "reload": 0.8, "spread": 1.5, "pellets": 1,
		"speed": 720.0, "knock": 70.0, "shake": 1.6, "recoil": 3.0, "pierce": 0, "len": 25, "life": 0.555, "fall": [220.0, 480.0, 0.7]},
	"smg": {"kick": 1.6, "kick_max": 13.0, "name": "기관단총", "desc": "공격 속도가 빠르지만 탄 퍼짐이 심하다", "price": 250, "gold": 8,
		"dmg": 8.0, "rate": 14.0, "mag": 32, "reload": 1.2, "spread": 6.0, "pellets": 1,
		"speed": 700.0, "knock": 35.0, "shake": 1.0, "recoil": 2.0, "pierce": 0, "len": 28, "life": 0.63, "fall": [160.0, 400.0, 0.6]},
	"shotgun": {"kick": 6.0, "kick_max": 9.0, "name": "샷건", "desc": "가까울수록 공격력이 높다. 한 발씩 장전한다", "price": 420, "gold": 15,
		"dmg": 11.0, "rate": 1.5, "mag": 6, "reload": 0.42, "shell": true, "spread": 11.0, "pellets": 8,
		"speed": 720.0, "knock": 120.0, "shake": 5.0, "recoil": 7.0, "pierce": 0, "len": 38, "life": 0.3, "fall": [70.0, 210.0, 0.5]},
	"rifle": {"kick": 0.7, "kick_max": 8.0, "steady": 3, "name": "돌격소총", "desc": "거리에 따른 피해 감소가 없다", "price": 620, "gold": 25,
		"dmg": 18.0, "rate": 9.0, "mag": 30, "reload": 1.4, "spread": 1.2, "pellets": 1,
		"speed": 850.0, "knock": 65.0, "shake": 2.3, "recoil": 4.0, "pierce": 1, "len": 36, "life": 0.73},
	"sniper": {"kick": 9.0, "kick_max": 12.0, "name": "저격총", "desc": "공격력이 높고 여러 적을 관통한다", "price": 850, "gold": 35,
		"dmg": 130.0, "rate": 1.2, "mag": 5, "reload": 1.8, "spread": 0.0, "pellets": 1,
		"speed": 1500.0, "knock": 220.0, "shake": 6.0, "recoil": 9.0, "pierce": 6, "armor_stop": 0, "len": 46, "life": 0.8},
	"rpg": {"kick": 0.0, "kick_max": 0.0, "name": "RPG", "desc": "넓은 범위에 폭발 피해를 준다. 장전 속도가 느리다", "price": 1150, "gold": 42,
		"dmg": 150.0, "rate": 1.2, "mag": 1, "reload": 2.1, "spread": 0.0, "pellets": 1,
		"speed": 420.0, "knock": 0.0, "shake": 6.0, "recoil": 9.0, "pierce": 0, "len": 36, "life": 1.6, "blast": 82.0},
	"bow": {"kick": 0.0, "kick_max": 0.0, "name": "활", "desc": "중갑을 관통한다. 한 발씩 장전한다", "price": 350, "gold": 12,
		"range": 500.0, "dmg": 62.0, "rate": 3.0, "mag": 1, "reload": 1.05, "spread": 0.3, "pellets": 1,
		"speed": 780.0, "knock": 110.0, "shake": 1.0, "recoil": 2.0, "pierce": 2, "len": 26, "life": 1.4, "arrow": true, "sink": 420.0},
	"flame": {"kick": 0.0, "kick_max": 0.0, "name": "화염방사기", "desc": "적을 불태워 지속 피해를 준다", "price": 720, "gold": 28,
		"dmg": 5.0, "rate": 22.0, "mag": 90, "reload": 2.3, "spread": 9.0, "pellets": 1,
		"speed": 360.0, "knock": 12.0, "shake": 0.6, "recoil": 1.0, "pierce": 99, "len": 37, "life": 0.5, "flame": true},
	"lmg": {"kick": 0.7, "kick_max": 9.0, "name": "경기관총", "desc": "탄창 용량이 크지만 장전 속도가 매우 느리다", "price": 1250, "gold": 46,
		"dmg": 21.0, "rate": 13.0, "mag": 110, "reload": 4.6, "spread": 3.0, "pellets": 1,
		"speed": 850.0, "knock": 60.0, "shake": 2.2, "recoil": 3.0, "pierce": 1, "len": 43, "life": 0.635, "slow": 0.65, "fall": [260.0, 540.0, 0.75]},
	"tesla": {"kick": 0.8, "kick_max": 5.0, "name": "테슬라 건", "desc": "맞은 적 주변으로 전기가 옮겨붙는다", "price": 950, "gold": 38,
		"dmg": 26.0, "rate": 5.5, "mag": 24, "reload": 1.7, "spread": 1.0, "pellets": 1,
		"speed": 1300.0, "knock": 40.0, "shake": 1.4, "recoil": 2.0, "pierce": 0, "len": 39, "life": 0.346, "arc": 3, "bolt": 1.5},
	"breaker": {"kick": 9.0, "kick_max": 10.0, "name": "브레이커", "desc": "단일 공격력이 가장 높다. 관통하지 않는다", "price": 1050, "gold": 40,
		"dmg": 380.0, "rate": 1.0, "mag": 2, "reload": 2.4, "spread": 0.4, "pellets": 1,
		"speed": 1200.0, "knock": 380.0, "shake": 9.0, "recoil": 12.0, "pierce": 0, "len": 41, "life": 0.467, "nail": 1},
	"laser": {"kick": 0.0, "kick_max": 0.0, "name": "레이저", "desc": "일직선의 적을 모두 공격한다. 과열되면 못 쏜다", "price": 1400, "gold": 50,
		"range": 640.0, "dmg": 13.0, "rate": 14.0, "mag": 1, "reload": 2.4, "spread": 0.0, "pellets": 1,
		"speed": 900.0, "knock": 14.0, "shake": 0.8, "recoil": 1.0, "pierce": 0, "len": 38, "life": 0.6, "heat": 0.032},
}

## 진화한 무기. 원래 무기의 숫자에 덮어쓴다. id는 원래 id 뒤에 2를 붙인다
## evo: 진화 값(달러). 골드로는 원래 값의 두 배
## charge: 왼쪽 단추를 꾹 누르면 모으고 놓으면 나간다. time은 다 차는 데 걸리는 초, sweet면 초록이 잠깐만 켜지고 주황으로 돌아간다
const GUNS_2 := {
	"pistol": {"name": "쌍권총", "desc": "장전 속도가 가장 빠르다", "gain": "양손으로 번갈아 쏜다", "evo": 300,
		"life": 0.583, "dmg": 34.0, "rate": 9.0, "mag": 24, "reload": 0.9, "spread": 2.0, "kick": 1.2, "knock": 80.0, "pierce": 1, "len": 27, "fall": [300.0, 560.0, 0.8], "dual": true},
	"smg": {"name": "고속 기관단총", "desc": "공격 속도가 빠르다", "gain": "계속 쏠수록 공격 속도가 더 빨라지고 탄 퍼짐이 줄어든다", "evo": 380,
		"life": 0.671, "dmg": 17.0, "rate": 14.0, "mag": 70, "reload": 1.3, "spread": 4.5, "kick": 0.8, "kick_max": 9.5, "len": 28, "pierce": 1, "ramp": 1.0, "ramp_time": 1.6, "fall": [220.0, 460.0, 0.7]},
	"bow": {"name": "람보 활", "desc": "중갑을 관통한다", "gain": "맞은 곳에서 폭발하고 바닥에 불을 남긴다", "evo": 450,
		"dmg": 170.0, "reload": 0.6, "len": 28, "burst": 60.0},
	"shotgun": {"name": "슬러그 샷건", "desc": "가까울수록 공격력이 높다", "gain": "가운데 탄환이 더 강하고 멀리 나간다", "evo": 520,
		"range": 432.0, "dmg": 24.0, "rate": 1.8, "mag": 8, "reload": 0.36, "pellets": 9, "len": 42, "slug": 3.0},
	"rifle": {"name": "유탄 소총", "desc": "거리에 따른 피해 감소가 없다", "gain": "10발마다 유탄이 함께 나간다", "evo": 590,
		"life": 0.776, "dmg": 36.0, "rate": 9.5, "mag": 40, "len": 40, "grenade": 10},
	"flame": {"name": "백린 방사기", "desc": "적을 불태워 지속 피해를 준다", "gain": "사거리와 지속 피해가 늘어난다", "evo": 660,
		"dmg": 13.0, "mag": 120, "len": 43, "life": 0.62, "speed": 400.0, "blue": 2.0},
	"sniper": {"name": "대물 저격총", "desc": "공격력이 높고 적을 관통한다", "gain": "중갑도 관통한다", "evo": 730,
		"life": 0.9, "dmg": 420.0, "mag": 7, "len": 50, "pierce": 8, "armor_stop": 2, "piercing": true},
	"tesla": {"name": "썬더 캐논", "desc": "주변으로 전기가 옮겨붙는다", "gain": "[클릭 꾹] 굵은 번개가 적을 뚫고 나간다", "evo": 800,
		"life": 0.385, "dmg": 58.0, "mag": 30, "len": 45, "arc": 4, "bolt": 2.6, "charge": {"kind": "thunder", "time": 1.7}},
	"breaker": {"name": "헤비 브레이커", "desc": "단일 공격력이 가장 높다", "gain": "처치한 적이 뒤로 날아가 연달아 폭발한다", "evo": 870,
		"life": 0.5, "dmg": 900.0, "mag": 3, "len": 47, "nail": 2, "fling": true},
	"rpg": {"name": "유도 미사일", "desc": "넓은 범위에 폭발 피해를 준다", "gain": "첫 발은 바닥을 얼리고 둘째 발은 적을 따라간다", "evo": 950,
		"dmg": 260.0, "mag": 2, "rate": 1.0, "reload": 2.0, "len": 33, "volley": 2},
	"lmg": {"name": "미니건", "desc": "탄창 용량이 크다", "gain": "공격력과 공격 속도가 크게 늘어난다", "evo": 1030,
		"life": 0.682, "dmg": 32.0, "rate": 19.0, "mag": 240, "reload": 4.2, "spread": 2.6, "len": 46, "knock": 70.0, "pierce": 2},
	"laser": {"name": "입자포", "desc": "일직선의 적을 모두 공격한다", "gain": "광선이 굵어지고 넉백이 생긴다", "evo": 1120,
		"dmg": 34.0, "len": 43, "heat": 0.02, "beam": 11.0, "knock": 75.0},
}
const BLADES_2 := {
	"knife": {"name": "카람빗", "desc": "공격 속도가 빠르다", "gain": "[클릭 꾹] 던지고, 되돌아오며 또 벤다", "evo": 100, "dmg": 46.0, "reach": 42.0, "hits": 2, "charge": {"kind": "throw", "time": 0.7}},
	"bat": {"name": "철조망 배트", "desc": "넉백이 강하다", "gain": "[클릭 꾹] 적을 3명까지 날려 버린다", "evo": 150, "dmg": 78.0, "reach": 53.0, "hits": 4, "charge": {"kind": "launch", "time": 0.8, "sweet": true}},
	"spear": {"name": "할버드", "desc": "공격 범위가 가장 길다", "gain": "찌르기와 휘두르기를 번갈아 한다", "evo": 200, "dmg": 120.0, "reach": 96.0, "cd": 0.5, "hits": 4, "knock": 170.0, "combo": {"style": "swing", "reach": 80.0, "hits": 99, "wide": 16.0, "knock": 260.0}},
	"axe": {"name": "참수 도끼", "desc": "공격력이 높고 중갑을 쪼갠다", "gain": "[클릭 꾹] 돌면서 사방을 벤다", "evo": 300, "dmg": 230.0, "reach": 58.0, "hits": 3, "charge": {"kind": "spin", "time": 0.8, "sweet": true}},
	"shield": {"name": "플라즈마 방패", "desc": "정면에서 받는 피해를 막는다", "gain": "[클릭] 막은 피해를 모아 충격파로 날린다", "evo": 350, "dmg": 0.0, "block": 1.0, "ward": true, "burst": 95.0},
	"katana": {"name": "흑도", "desc": "닿는 적을 모두 공격한다", "gain": "[클릭 꾹] 끝까지 모으면 검기를 날린다", "evo": 500, "dmg": 115.0, "reach": 68.0, "wave": 0.7, "charge": {"kind": "wave", "time": 0.9}},
	"hammer": {"name": "지진 망치", "desc": "주변의 적을 넘어뜨린다", "gain": "[Space + 클릭] 내리꽂아 모두 넘어뜨린다", "evo": 550, "dmg": 185.0, "reach": 58.0, "cd": 1.0, "quake": 2, "slam": 115.0},
	"saw": {"name": "도살 전기톱", "desc": "누르는 동안 계속 공격한다", "gain": "이동 속도가 느려지지 않는다", "evo": 700, "dmg": 36.0, "reach": 54.0, "hits": 4, "slow": 1.0},
}
const TAP := 0.12  ## 이보다 오래 누르면 게이지가 뜬다. 모은 정도는 누른 순간부터 센다
const CLICK := 0.2  ## 이보다 빨리 놓으면 모은 것이 아니라 보통 공격이다
const TAP_KEEP := 0.35  ## 쉬는 틈에 짧게 누른 것을 기억하는 시간
const CHARGE_SLOW := 0.7
const CHARGE_POWER := [0.6, 0.8, 1.0]  ## 게이지 색마다의 위력: 빨강, 주황, 초록
const SWEET_HOLD := 0.4  ## 타이밍 무기가 초록에 머무는 시간
const LAUNCH_MAX := 3  ## 철조망 배트로 한 번에 날리는 수
const WARD_ANGLE := 1.05  ## 플라즈마 방패가 겨눈 쪽에서 위아래로 막는 각도
const WARD_SLOW := 0.7
const WARD_FULL := 0.5  ## 막은 피해가 최대 체력의 이만큼 쌓이면 가득 찬다
const WARD_LEAST := 0.2  ## 이만큼은 모여야 충격파가 나간다
const BURST_REACH := [85.0, 130.0, 190.0]  ## 충격파가 닿는 거리: 빨강, 주황, 초록 (gen_burst.py 의 SIZES)
const BURST_FLING := [430.0, 560.0, 720.0]  ## 날려 버리는 속도
const BURST_DMG := [1.0, 2.0, 3.2]
const WARD_CROWD := 4  ## 방패 앞이 이만큼 막히면 그다음 좀비는 뒤로 돌아간다
const SLAM_HANG := 0.16  ## 내리꽂기 전에 머리 위로 들고 떠 있는 시간
const SLAM_DROP := 0.25  ## 떨어지는 시간
const SLAM_LAG := 0.5  ## 내리꽂은 뒤의 빈틈
const SPIN_TIME := 1.5
const SPIN_LAP := 0.3  ## 한 바퀴에 걸리는 시간. 양쪽이 한 번씩 맞는다
const ICE_TIME := 3.0
const ICE_SLOW := 0.4
const FLING_MAX := 5  ## 날아가 터지는 시체가 이어지는 횟수
const FLING_LINE := 0.05
const HALF_BURN := 0.5  ## 백린이 소방관에게 주는 비율
## 넉백: 밀려나는 거리가 그 한 방이 깎은 체력 비율에 비례한다. 무게로 나누고, 계속 맞는 적은 KNOCK_ROOM까지만 한꺼번에 밀린다
const KNOCK := 330.0
const KNOCK_MAX := 460.0
const KNOCK_STOP := 420.0
const KNOCK_ROOM := 60.0
const KNOCK_FILL := 24.0
## 원래 무기와 진화한 무기를 한 목록에서 찾는다. base는 원래 id
static var WEAPONS := _both(GUNS, GUNS_2)
static var MELEE := _both(BLADES, BLADES_2)

## 앞의 넷은 한 번 사면 그 판 내내 쓴다. 뒤의 넷(daily)은 소모품이라 아침마다 한 번씩만 살 수 있고 달러로만 산다
const GEAR_ORDER := ["roll", "vest", "mag", "turret", "wire", "barricade", "mine", "medkit"]
const GEAR := {
	"roll": {"name": "전술 부츠", "desc": "Ctrl 키로 구를 수 있다. 구르는 동안 무적이다", "price": 120, "gold": 5},
	"mine": {"name": "지뢰", "desc": "3개를 설치한다. 적이 밟으면 폭발한다", "price": 30, "daily": true},
	"medkit": {"name": "구급상자", "desc": "체력이 30% 아래가 되면 35% 회복한다", "price": 40, "daily": true},
	"vest": {"name": "방탄조끼", "desc": "받는 피해가 25% 줄어든다", "price": 350, "gold": 10},
	"mag": {"name": "전술 탄창", "desc": "헤드샷을 맞히면 30% 확률로 탄약이 충전된다", "price": 450, "gold": 14},
	"barricade": {"name": "바리케이드", "desc": "3개를 설치한다. 길을 막고 적의 공격을 먼저 받는다", "price": 70, "daily": true},
	"wire": {"name": "철조망", "desc": "3개를 설치한다. 밟은 적에게 피해를 주고 느려지게 한다", "price": 50, "daily": true},
	"turret": {"name": "전투 드론", "desc": "머리 위를 따라다니며 적을 자동으로 공격한다", "price": 850, "gold": 22},
}
## 근접은 3번으로 무기를 들어야만 쓸 수 있다. 바꿔 들면 하던 장전은 취소된다.
const GRIP := Vector2(5, 9)  ## 창을 쥔 자리. 어깨에서 잰다 (tools/gen_sprites.py 의 GRIP)
const SWING := 0.2  ## 한 번 휘두르는 시간
const MELEE_ORDER := ["knife", "bat", "spear", "axe", "shield", "katana", "hammer", "saw"]
## style: spear는 마우스 쪽으로 찌르고, 창끝이 지나간 자리에 있는 적이 맞는다. around: 등 뒤까지 치고 넘어뜨린다
## hits: 한 번에 맞는 수, wide: 앞뒤(깊이)로 닿는 폭, down: 넘어진 적에게 곱하는 피해, block: 정면에서 막는 비율
const BLADES := {
	"knife": {"name": "단검", "desc": "공격 속도가 빠르다. 넘어진 적에게 공격력이 크게 올라간다", "price": 100, "gold": 4,
		"dmg": 20.0, "reach": 38.0, "knock": 60.0, "cd": 0.28, "hits": 1, "wide": 0.0, "style": "thrust", "down": 3.0},
	"bat": {"name": "야구 배트", "desc": "넉백이 강하다", "price": 150, "gold": 5,
		"dmg": 28.0, "reach": 50.0, "knock": 420.0, "cd": 0.6, "hits": 3, "wide": 6.0, "style": "swing"},
	"spear": {"name": "창", "desc": "공격 범위가 가장 길다", "price": 200, "gold": 7,
		"dmg": 38.0, "reach": 82.0, "knock": 120.0, "cd": 0.65, "hits": 2, "wide": 0.0, "style": "spear"},
	"hammer": {"name": "오함마", "desc": "주변의 적을 한꺼번에 넘어뜨린다", "price": 800, "gold": 20,
		"dmg": 60.0, "reach": 54.0, "knock": 180.0, "cd": 1.2, "hits": 99, "wide": 18.0, "style": "swing", "around": true},
	"axe": {"name": "소방 도끼", "desc": "공격 속도가 느리지만 공격력이 높다. 중갑도 쪼갠다", "price": 300, "gold": 9,
		"dmg": 85.0, "reach": 52.0, "knock": 250.0, "cd": 0.95, "hits": 2, "wide": 6.0, "style": "swing", "armor": true},
	"shield": {"name": "방패", "desc": "정면에서 받는 피해를 80% 막는다. 공격력이 낮다", "price": 350, "gold": 10,
		"dmg": 10.0, "reach": 38.0, "knock": 330.0, "cd": 0.6, "hits": 3, "wide": 10.0, "style": "thrust", "block": 0.8},
	"katana": {"name": "일본도", "desc": "넓게 베어 닿는 적을 모두 공격한다", "price": 700, "gold": 18,
		"dmg": 45.0, "reach": 66.0, "knock": 90.0, "cd": 0.5, "hits": 99, "wide": 18.0, "style": "swing"},
	"saw": {"name": "전기톱", "desc": "누르는 동안 계속 공격한다. 이동 속도가 느려진다", "price": 1100, "gold": 26,
		"dmg": 13.0, "reach": 48.0, "knock": 8.0, "cd": 0.1, "hits": 2, "wide": 6.0, "style": "saw", "slow": 0.6},
}
## 액티브 스킬: Q, E 두 칸. 일반부터 시작해 살 때마다 한 등급씩 오른다. 수치는 등급 차례(일반~신화)다
const ACTIVES := {
	"grenade": {"name": "수류탄 투척", "aimed": true, "desc": "조준한 넓은 범위에 수류탄 {c}개, 피해 {p}%", "count": [3, 3, 4, 4, 5, 6], "power": [100, 130, 150, 190, 230, 300], "cd": [10.0, 9.5, 9.0, 8.5, 8.0, 7.0]},
	"flare": {"name": "조명탄", "desc": "{c}초 동안 모든 좀비가 {p}% 느려진다", "count": [5, 5, 6, 6, 7, 8], "power": [45, 52, 58, 64, 70, 80], "cd": [20.0, 19.0, 18.0, 17.0, 16.0, 14.0]},
	"stim": {"name": "전투 자극제", "desc": "{c}초 동안 공격 속도, 이동 속도 +{p}%", "count": [5, 5, 6, 6, 7, 8], "power": [20, 28, 36, 44, 55, 70], "cd": [25.0, 24.0, 23.0, 22.0, 21.0, 19.0]},
	"molotov": {"name": "화염병", "aimed": true, "desc": "조준한 바닥이 {c}초 동안 불탄다. 피해 {p}%", "count": [4, 4, 5, 5, 6, 7], "power": [100, 130, 160, 200, 250, 330], "cd": [15.0, 14.5, 14.0, 13.0, 12.0, 11.0]},
	"decoy": {"name": "유인 장치", "aimed": true, "desc": "{c}초 동안 {p}m 안의 좀비를 끌어모은다", "count": [5, 5, 5, 6, 6, 7], "power": [180, 200, 220, 245, 270, 320], "cd": [26.0, 25.0, 24.0, 23.0, 22.0, 20.0]},
	"strike": {"name": "공습 요청", "aimed": true, "desc": "조준한 넓은 범위에 폭탄 {c}개, 피해 {p}%", "count": [5, 5, 6, 7, 8, 10], "power": [100, 120, 140, 165, 195, 250], "cd": [32.0, 31.0, 30.0, 28.0, 26.0, 23.0]},
	"sentry": {"name": "고정 포탑", "aimed": true, "desc": "{c}초 동안 자동 사격. 공격력 {p}%", "count": [10, 10, 11, 12, 13, 15], "power": [100, 125, 150, 185, 225, 300], "cd": [28.0, 27.0, 26.0, 25.0, 24.0, 22.0]},
	"flash": {"name": "섬광탄", "aimed": true, "desc": "조준한 곳의 {p}m 안의 적이 {c}초 기절한다", "count": [2, 2, 3, 3, 3, 4], "power": [85, 95, 105, 115, 130, 150], "cd": [18.0, 17.5, 17.0, 16.0, 15.0, 13.0]},
	"nitro": {"name": "액체 질소", "aimed": true, "desc": "적을 {c}초 얼린다. 받는 피해 +{p}%", "count": [2, 2, 3, 3, 3, 4], "power": [20, 26, 32, 40, 48, 60], "cd": [20.0, 19.0, 18.0, 17.0, 16.0, 14.0]},
	"stance": {"name": "방어 태세", "desc": "{c}초 동안 받는 피해 -{p}%", "count": [4, 4, 4, 5, 5, 6], "power": [60, 65, 70, 75, 80, 85], "cd": [30.0, 29.0, 28.0, 27.0, 26.0, 24.0]},
	"aid": {"name": "응급 처치", "desc": "밤마다 {c}번, 체력을 {p}% 회복한다", "count": [1, 1, 1, 2, 2, 3], "power": [20, 24, 28, 31, 35, 40], "cd": [20.0, 19.0, 18.0, 17.0, 16.0, 15.0]},
	"pulse": {"name": "전기 충격", "desc": "주변 적 넉백, {c}초 기절. 피해 {p}%", "count": [1, 1, 1, 2, 2, 3], "power": [100, 130, 165, 205, 255, 340], "cd": [16.0, 15.5, 15.0, 14.0, 13.0, 11.0]},
}
const FLAME_POOL := 27.0  ## 화염병: 1초 피해와 반경
const FLAME_RADIUS := 62.0
const BOMB_DMG := 120.0  ## 공습: 폭탄 하나의 피해, 떨어지기까지 걸리는 시간
const BOMB_WAIT := 0.9
const SENTRY := {"dmg": 11.0, "rate": 6.0, "range": 420.0}
const NITRO_RADIUS := 105.0
const PULSE_DMG := 45.0
const PULSE_RADIUS := 120.0
const BOMB_RADIUS := 70.0
const FAR := {"strike": 420.0, "sentry": 150.0}  ## 조준할 수 있는 거리. 없으면 THROW_FAR
const THROW_FAR := 280.0
const GRENADE_DMG := 110.0
const GRENADE_RADIUS := 78.0
const WIRE_DPS := 20.0
const WIRE_SLOW := 0.45
## 설치물은 바닥의 네모 칸에 맞춰 놓는다. 가로는 칸 수대로, 깊이는 여섯 줄
const CELL := Vector2(24.0, DEPTH / 6.0)
const CELL_ROWS := 6
const MINE_DIG := 0.6  ## 지뢰를 묻는 그림이 이어지는 시간. 밟히는 것은 바로 된다
const MINE_PRESS := 0.09  ## 밟히고 터지기까지
const CELLS := {"mine": Vector2i(1, 1), "barricade": Vector2i(1, 2), "wire": Vector2i(2, 2)}  ## 차지하는 칸
const PIECES := 3  ## 한 번 사면 받는 조각 수
const WALL_PATIENCE := 4.0  ## 바리케이드를 못 돌아가면 이만큼 뒤에 부수기 시작한다
const WIRE_X := 460.0  ## 봇이 까는 자리
const PET_ORDER := ["crow", "boar", "owl", "survivor"]
const PET_DAYS := [5, 10, 15, 20]  ## 이날 아침부터 달러로 살 수 있다
const PETS := {
	"crow": {"name": "까마귀", "desc": "달러 획득 범위가 증가하고, 달러를 2% 더 얻는다", "price": 300, "gold": 10},
	"boar": {"name": "멧돼지", "desc": "적이 6마리 이상 뭉치면 돌진해 넘어뜨린다", "price": 500, "gold": 15},
	"owl": {"name": "부엉이", "desc": "위험한 적을 표시해 받는 피해를 15% 증가시킨다", "price": 550, "gold": 16},
	"survivor": {"name": "생존자", "desc": "걸음이 느리지만 총을 정확하게 쏜다. 쓰러지면 다음 날 회복한다", "price": 900, "gold": 24},
}
const PICKUP_RANGE := 95.0
## 안 주운 달러(초): 그대로 있다가, 천천히 깜빡이고, 빠르게 깜빡이고, 가라앉는다
const CASH_STILL := 4.0
const CASH_SLOW := 2.5
const CASH_FAST := 1.5
const CASH_SINK := 0.7
const CASH_LIFE := CASH_STILL + CASH_SLOW + CASH_FAST  ## 이때까지 주울 수 있다
const CROW_PICKUP := 190.0
const CROW_RANGE := 340.0
const CROW_CASH := 1.02
## 부엉이가 앉는 자리. 장소마다 (x, 앉은 발의 높이). 어디에 서 있어도 하나는 화면에 들어온다
const PERCHES := [
	[Vector2(163, 78), Vector2(403, 78), Vector2(669, 58), Vector2(912, 78), Vector2(1161, 79), Vector2(1411, 64), Vector2(1578, 58), Vector2(1661, 79), Vector2(1905, 79)],
	[Vector2(89, 95), Vector2(261, 53), Vector2(508, 54), Vector2(620, 56), Vector2(744, 124), Vector2(900, 97), Vector2(968, 150), Vector2(1240, 118), Vector2(1413, 155), Vector2(1652, 89), Vector2(1776, 74)],
	[Vector2(79, 62), Vector2(240, 45), Vector2(588, 44), Vector2(664, 61), Vector2(750, 85), Vector2(883, 47), Vector2(1032, 90), Vector2(1232, 49), Vector2(1364, 94), Vector2(1475, 52), Vector2(1646, 52), Vector2(1774, 80)],
	[Vector2(96, 36), Vector2(334, 58), Vector2(534, 47), Vector2(633, 62), Vector2(772, 43), Vector2(988, 43), Vector2(1200, 53), Vector2(1384, 74), Vector2(1476, 68), Vector2(1660, 58), Vector2(1803, 66)],
]
const BOAR_PACK := 6
const BOAR_CD := 9.0
const BOAR_DMG := 14.0
const MARK_MULT := 1.15
const THREAT := {"walker": 1.0, "runner": 2.0, "dog": 2.2, "bird": 2.5, "spitter": 3.5, "armor": 4.0, "bomber": 5.0, "monkey": 2.4, "brute": 8.0, "fused": 9.0, "boss": 20.0, "final": 20.0}
## 생존자: 체력, 공격력 비율, 총을 쏘는 거리
const WHIP_REACH := 186.0  ## 반쪽의 늘어난 팔이 닿는 거리
const WHIP_LANE := 15.0
const VIAL_TIME := 0.75
const MIST_R := 40.0
const MIST_TIME := 4.5
const RUSH_TIME := 7.0
const DYING := 4.0  ## 주인공이 쓰러지고 정산으로 넘어가기까지
const ALLY_RISE := 1.5  ## 쓰러졌던 동료가 다음 날 일어서는 시간
const ALLY_HP := 120.0
const ALLY_POWER := 0.5
const ALLY_RANGE := 380.0
const ALLY_SPEED := 0.6  ## 다리를 절어서 주인공보다 느리다
const ALLY_SPREAD := 0.4  ## 대신 총이 덜 퍼지고 멀어도 약해지지 않는다
const BAR_X := 540.0  ## 봇이 놓는 자리
const PLACE_FAR := 130.0  ## 설치물을 놓을 수 있는 거리
const PLACE_TIME := 1.0  ## 싸우는 중에 설치하느라 멈춰 서는 시간
const PLACE_ORDER := ["mine", "wire", "barricade"]
const BAR_HP := 400.0
const MINE_X := [720.0, 900.0, 1080.0]
const MINE_DMG := 90.0
const VEST := 0.75
const KIT_BELOW := 0.3
const KIT_HEAL := 0.35
## 전술 탄창: 확률, 한 번에 차는 탄창의 비율(적어도 한 발), 다시 찰 수 있을 때까지의 시간
const MAG_CHANCE := 0.3
const MAG_SHARE := 0.05
const MAG_WAIT := 0.5
const TURRET := {"dmg": 9.0, "rate": 4.0, "range": 460.0}

## 능력치 강화: 등급이 높을수록 한 번에 많이 오른다. 이번 판에만 유효하다.
## 스킬: tier 등급으로만 나오고, 살 때마다 1단계씩 오른다.
const PERKS := {
	"dmg": {"name": "강화탄", "desc": "공격력 +%d%%", "unit": 0.10, "show": 10.0},
	"rate": {"name": "속사", "desc": "공격 속도 +%d%%", "unit": 0.07, "show": 7.0, "max": 10.0},
	"mag": {"name": "대용량 탄창", "desc": "탄창 용량 +%d%%", "unit": 0.18, "show": 18.0, "max": 10.0},
	"reload": {"name": "빠른 손", "desc": "장전 속도 +%d%%", "unit": 0.10, "show": 10.0, "max": 15.0},
	"crit": {"name": "약점 포착", "desc": "치명타 확률 +%d%%", "unit": 0.05, "show": 5.0, "max": 14.0},
	"hp": {"name": "튼튼한 몸", "desc": "최대 체력 +%d%%", "unit": 12.0, "show": 12.0},
	"speed": {"name": "경량화", "desc": "이동 속도 +%d%%", "unit": 0.05, "show": 5.0, "max": 8.0},
	"greed": {"name": "현상금", "desc": "달러 +%d%%", "unit": 0.08, "show": 8.0, "max": 12.0, "off": true},  # 이제 안 나온다. 하던 판에서 산 것만 남아 있다
	"critdmg": {"name": "치명상", "desc": "치명타 피해 +%d%%", "unit": 0.15, "show": 15.0, "max": 12.0},
	"armor": {"name": "보호구", "desc": "받는 피해 -%d%%", "unit": 0.03, "show": 3.0, "max": 10.0},
	"might": {"name": "완력", "desc": "근접 공격력 +%d%%", "unit": 0.12, "show": 12.0, "needs": "melee"},
	"legs": {"name": "무릎 부수기", "desc": "다리 피해 +{n}%", "n": [50, 100, 150], "tier": 1, "max": 3.0},
	"last": {"name": "마지막 탄환", "desc": "탄창의 마지막 총알은 피해 {n}배", "n": [3, 4, 5], "tier": 1, "max": 3.0},
	"first": {"name": "선제 사격", "desc": "체력이 가득 찬 적에게 피해 +{n}%", "n": [30, 60, 90], "tier": 1, "max": 3.0},
	"stomp": {"name": "짓밟기", "desc": "넘어진 적에게 근접 무기 피해 {n}배", "n": [3, 5], "tier": 1, "max": 2.0, "needs": "melee"},
	"exec": {"name": "처형인", "desc": "체력이 {n}% 아래인 적을 즉시 처치한다. 보스 제외", "n": [3, 5], "tier": 2, "max": 2.0},
	"demo": {"name": "폭발 반격", "desc": "피격 시 앞으로 수류탄 {n}개를 던진다", "n": [1, 2, 3], "tier": 3, "max": 3.0},
	"fire": {"name": "소이탄", "desc": "맞은 적이 불타며 지속 피해를 받는다", "tier": 2, "max": 3.0},
	"holster": {"name": "예비 장전", "desc": "넣어 둔 총이 천천히 장전된다", "tier": 2, "max": 1.0},
	"bounce": {"name": "도탄", "desc": "{n}% 확률로 총알이 옆의 적에게 튄다", "n": [25, 50, 75], "tier": 2, "max": 3.0},
	"leech": {"name": "생명력 흡수", "desc": "처치 시 체력 +{n}", "n": [1, 2, 3], "tier": 2, "max": 3.0},
	"pierce": {"name": "관통탄", "desc": "총알이 적 {n}명을 더 관통한다", "n": [1, 2, 3], "tier": 3, "max": 3.0},
	"boom": {"name": "시체 폭발", "desc": "처치한 적이 {n}% 확률로 폭발한다", "n": [18, 36, 54], "tier": 3, "max": 3.0},
	"rage": {"name": "최후의 저항", "desc": "체력이 절반 아래면 피해 +{n}%", "n": [60, 120], "tier": 4, "max": 2.0},
	"double": {"name": "이중 사격", "desc": "{n}% 확률로 한 발을 더 쏜다", "n": [20, 40], "tier": 4, "max": 2.0},
	"revive": {"name": "기사회생", "desc": "쓰러지면 체력 50%로 한 번 되살아난다", "tier": 5, "max": 1.0},
	"shove": {"name": "충격탄", "desc": "총기 넉백 +{n}%", "n": [100, 200, 300], "tier": 0, "max": 3.0},
	"swap": {"name": "빠른 교체", "desc": "무기 교체 시 3초 동안 공격 속도 +{n}%", "n": [30, 45, 60], "tier": 0, "max": 3.0},
	"near": {"name": "근거리 사격", "desc": "가까운 적에게 총기 피해 +{n}%", "n": [30, 45, 60], "tier": 0, "max": 3.0},
	"far": {"name": "원거리 사격", "desc": "먼 적에게 총기 피해 +{n}%", "n": [30, 45, 60], "tier": 0, "max": 3.0},
	"wide": {"name": "넓게 베기", "desc": "근접 공격 범위 +{n}%", "n": [30, 50], "tier": 0, "max": 2.0, "needs": "melee"},
	"cold": {"name": "냉각탄", "desc": "맞은 적이 2초 동안 {n}% 느려진다", "n": [25, 35, 45], "tier": 1, "max": 3.0},
	"aimed": {"name": "정밀 사격", "desc": "헤드샷 피해 +{n}%", "n": [25, 50, 75], "tier": 1, "max": 3.0},
	"opening": {"name": "첫 탄환", "desc": "장전한 뒤 첫 5발의 피해 +{n}%", "n": [40, 60, 80], "tier": 1, "max": 3.0},
	"rollshot": {"name": "회피 사격", "desc": "구른 뒤 2초 동안 피해 +{n}%", "n": [40, 60, 80], "tier": 1, "max": 3.0, "needs": "roll"},
	"ap": {"name": "철갑탄", "desc": "중갑의 몸통에도 피해가 {n}% 들어간다", "n": [30, 50, 70], "tier": 2, "max": 3.0},
	"focus": {"name": "집중 사격", "desc": "같은 적을 계속 맞힐수록 피해 증가. 최대 +{n}%", "n": [30, 50, 70], "tier": 2, "max": 3.0},
	"bleed": {"name": "출혈탄", "desc": "총기 피해의 {n}%만큼 3초 동안 출혈 피해", "n": [20, 35, 50], "tier": 2, "max": 3.0},
	"poison": {"name": "맹독탄", "desc": "맞은 적이 5초 동안 받는 피해 +{n}%", "n": [15, 22, 30], "tier": 2, "max": 3.0},
	"giant": {"name": "거물 사냥꾼", "desc": "보스와 중갑에게 피해 +{n}%", "n": [25, 40, 55], "tier": 2, "max": 3.0},
	"blade": {"name": "피의 칼날", "desc": "근접 무기로 처치 시 체력 +{n}", "n": [3, 5, 7], "tier": 2, "max": 3.0, "needs": "melee"},
	"rampage": {"name": "무쌍", "desc": "근접 처치 시 5초 동안 근접 공격 속도 +{n}%", "n": [30, 50], "tier": 2, "max": 2.0, "needs": "melee"},
	"thorns": {"name": "가시 갑옷", "desc": "때린 적에게 받은 피해의 {n}%를 돌려준다", "n": [300, 500, 800], "tier": 2, "max": 3.0},
	"drill": {"name": "동료 훈련", "desc": "동료와 전투 드론의 공격력 +{n}%", "n": [40, 70, 100], "tier": 2, "max": 3.0, "needs": "ally"},
	"shock": {"name": "전격탄", "desc": "{n}% 확률로 주변 적에게 전기가 옮겨붙는다", "n": [15, 25, 35], "tier": 3, "max": 3.0},
	"guard": {"name": "보호막", "desc": "매일 밤 처음 받는 공격 {n}번을 막는다", "n": [2, 3, 4], "tier": 3, "max": 3.0},
	"regen": {"name": "재생", "desc": "5초 동안 안 맞으면 체력이 1초에 {n} 회복. 60%까지", "n": [1, 2, 3], "tier": 3, "max": 3.0},
	"hunt": {"name": "사냥의 열기", "desc": "처치 시 3초 동안 공격 속도 +3%. 최대 +{n}%", "n": [15, 24, 33], "tier": 3, "max": 3.0},
	"breath": {"name": "숨 고르기", "desc": "웨이브를 막을 때마다 체력 {n}% 회복", "n": [5, 8, 11], "tier": 1, "max": 3.0},
}
const CRIT_MULT := 2.5
const CLIMB := 0.22  ## 연사할수록 총구가 위로 들리는 정도. 벌어진 각도에 곱한다
const WANDER := 0.62  ## 연사 때 총구가 좌우로 흔들리는 크기. 앞 발의 자리에서 이어서 흔들린다
const NEAR_DIST := 160.0  ## 화면 너비의 1/4
const FAR_DIST := 320.0  ## 화면 너비의 절반
const SWAP_TIME := 3.0
const CHILL_TIME := 2.0
const OPENING_SHOTS := 5
const ROLLSHOT_TIME := 2.0
const FOCUS_STEP := 0.05  ## 집중 사격: 한 번 맞힐 때마다 오르는 피해, 잊기까지의 시간
const FOCUS_TIME := 1.5
const BLEED_TIME := 3.0
const POISON_TIME := 5.0
const RAMPAGE_TIME := 5.0
const HUNT_STEP := 0.03
const HUNT_TIME := 3.0
const REGEN_WAIT := 5.0
const REGEN_LINE := 0.6
## 겹쳤을 때의 한도: 공격 속도 배수, 받는 피해의 최소 비율, 처치 회복(1초에 차는 양과 모아 두는 양)
const RATE_MAX := 4.0
const TAKEN_MIN := 0.1
const HUNGER_WAIT := 3.0  ## 허기: 이만큼 처치하지 못하면 체력이 준다
const GUARD_COLORS := [Color("4aa8ff"), Color("ffd84a"), Color("ff9a3c"), Color("ff7ad0")]  ## 보호막이 1, 2, 3, 4번 남았을 때
const KILL_HEAL := 5.0
const KILL_HEAL_ROOM := 15.0
const HOLSTER_TIME := 4.0
const FIRST_HIT := 0.3
const EXEC_BELOW := [0.0, 0.03, 0.05]  ## 단계마다 즉시 처치하는 체력 비율
const DOUBLE_SHOT := 0.2
const FIRE_DPS := 9.0
const FIRE_TIME := 2.5
## 바뀐 스킬과 계약. 하던 판에서 옛것을 가지고 있으면 새것으로 받는다
const RENAMED := {"wall": "first", "quick": "stim", "eye": "frenzy"}
const TURN_HOLD := 0.35  ## 쉬는 시간에 Q, E를 이만큼 누르고 있으면 갈아 끼운다
const TURN_STEP := 0.55
const COMBO_MAX := 5  ## 한 판에 켜지는 조합 수. 먼저 완성한 것부터다
## 두 특성을 함께 가지면 켜지는 조합 효과
const SYNERGIES := {
	"inferno": {"need": ["fire", "boom"], "name": "화염 폭발", "desc": "불타는 적 처치 시 무조건 폭발"},
	"pinball": {"need": ["bounce", "crit"], "name": "파편", "desc": "튄 총알은 무조건 치명타"},
	"vampire": {"need": ["leech", "crit"], "name": "피의 갈증", "desc": "치명타로 처치 시 체력 +4"},
	"train": {"need": ["pierce", "dmg"], "name": "관통 가속", "desc": "관통할 때마다 피해 +30%"},
	"carpet": {"need": ["grenade", "demo"], "name": "융단폭격", "desc": "수류탄 개수 두 배"},
	"reaper": {"need": ["last", "reload"], "name": "사신의 손", "desc": "마지막 총알로 처치 시 바로 장전"},
	"bait": {"need": ["decoy", "grenade"], "name": "미끼 폭격", "desc": "끌려온 적은 폭발 피해 두 배"},
	"sabot": {"need": ["ap", "pierce"], "name": "완전 관통", "desc": "중갑도 피해를 다 받고 뚫린다"},
	"zero": {"need": ["focus", "rate"], "name": "영점 조절", "desc": "집중 사격이 두 배 빨리 쌓인다"},
	"sepsis": {"need": ["bleed", "poison"], "name": "패혈증", "desc": "지속 피해가 두 배 빨리 들어간다"},
	"ice": {"need": ["cold", "shove"], "name": "빙판", "desc": "느려진 적은 넉백되면 넘어진다"},
	"conduct": {"need": ["shock", "cold"], "name": "전도체", "desc": "느려진 적에게서 무조건 전기가 튄다"},
	"blaze": {"need": ["molotov", "fire"], "name": "불바다", "desc": "불타는 적이 받는 피해 +30%"},
	"keen": {"need": ["aimed", "crit"], "name": "급소 저격", "desc": "헤드샷의 치명타 확률 두 배"},
	"slaughter": {"need": ["blade", "rampage"], "name": "연속 베기", "desc": "근접 처치 시 다음 공격 피해 +50%"},
	"retort": {"need": ["thorns", "demo"], "name": "반격 충격", "desc": "피격 시 주변 적이 넘어진다"},
	"ambush": {"need": ["rollshot", "near"], "name": "기습 사격", "desc": "구른 뒤 첫 발은 무조건 치명타"},
	"battery": {"need": ["sentry", "drill"], "name": "이중 포탑", "desc": "포탑을 2개 설치한다"},
}

## 맞은 부위마다 곱하는 피해. 부위의 자리는 그림에서 뽑은 hitbox.gd 에 있다
const HEAD_MULT := 1.6
const LEGS_MULT := 0.6
const FUSE := 1.0  ## 폭발 좀비가 부풀다 터지기까지
const BURST_RADIUS := 70.0
const KNEE_TIME := 1.0  ## 폭발 좀비가 다리를 맞고 무릎 꿇는 시간
const KNEE_REST := 2.0  ## 일어난 뒤 이만큼은 다시 안 꿇는다
const CAR_BLAST := 66.0  ## 고릴라가 던진 차가 떨어져 다치는 거리
const FLINCH := 0.06  ## 최대 체력의 이만큼을 한 번에 깎이면 움찔한다
const PACK := 0.35  ## 개와 비둘기가 무리로 나올 확률
const PRESS_HITS := 9.0  ## 의사는 짧은 사이 이만큼 맞으면 구른다
const PRESS_SHARE := 0.08  ## 사람일 때 체력의 이만큼을 한꺼번에 잃어도 구른다
const PRESS_FADE := 0.7  ## 안 맞는 동안 1초에 가라앉는 정도
const PRESS_WAIT := 2.5  ## 구른 뒤 다시 몰리기 시작할 때까지
const GUARD_TIME := 3.0  ## 머리를 맞고 살아남은 일반 좀비가 팔로 얼굴을 가리는 시간. 좀비마다 0.5초까지 다르다
const GUARD_MOVE := 0.09  ## 팔을 올리고 내리는 시간
const GUARD_SLOW := 0.8
const ARM_SHARE := 0.25  ## 팔 하나가 최대 체력의 이만큼 맞으면 떨어진다
const SHY_TIME := {"dog": 1.5, "monkey": 1.25}  ## 개와 원숭이는 넘어지지 않는다. 물러나 움츠리는 시간
const SHY_REST := 1.5  ## 정신 차린 뒤 이만큼은 다시 안 물러난다
const LEG_SHARE := 0.35  ## 다리에 최대 체력의 이만큼 맞으면 넘어진다
const DOWN_TIME := 2.2
const DOWN_MULT := 1.5
const FALL_TIME := 0.7  ## 앞으로 엎어지는 시간
const BACK_TIME := 0.48  ## 뒤로 나자빠지는 시간
const SETTLE_TIME := 0.34  ## 엎어진 뒤 고개를 들고 길 채비를 하는 시간
const RISE_TIME := 1.0  ## 일어서는 시간. 그동안 못 움직인다
## 다리를 맞으면 앞으로 넘어져 잠깐 못 움직이다가 기어온다. CRAWL_TIME쯤 기다가 다시 일어선다
const CRAWL_STUN := 1.1
const CRAWL_TIME := 4.0
const CRAWL_SPEED := 0.35
const CRAWL_WIDE := 44.0
const CRAWL_TALL := 20.0
const ARMOR_MULT := 0.08  ## 중갑의 머리와 몸통이 받는 비율
const ARMOR_BLAST := 0.5

const HEAL := 5.0  ## 치료 한 번에 차는 체력
const REROLL_PRICE := 30

const STAGES := ["폐허 도시", "지하철", "격리 병원"]
const CHAPTER := ["챕터 1", "구조 신호"]  ## 1일부터 30일까지가 한 챕터다
## 장전할 때 바닥에 떨어지는 것 (그림은 Hitbox.DROPS). 두 개면 둘 다 떨어진다
const DROPS := {"pistol": ["pistol"], "pistol2": ["pistol", "pistol"], "smg": ["smg"], "smg2": ["smg2"], "rifle": ["rifle"], "rifle2": ["rifle2"],
	"sniper": ["sniper"], "sniper2": ["sniper2"], "lmg": ["can", "links"], "lmg2": ["links", "links"], "flame": ["flame"], "flame2": ["flame2"],
	"rpg2": ["tube"], "tesla": ["cell"], "tesla2": ["cell2"]}
const FULL_MAG := {"flame2": "flame2_full"}  ## 장전하며 손에 드는 새 탄창이 빈 것과 다른 총
## 쏠 때마다 하나씩 튀어나오는 큰 탄피
## 총마다 튀어나오는 탄피 (art/casing.png 의 줄. 실제 탄의 크기표는 tools/gen_case.py)
## 0 9mm, 1 5.56, 2 7.62, 3 .338, 4 .50, 5 12게이지, 6 슬러그, 7 못 화약통, 8 큰 못 화약통, 9 탄띠 고리
const ROUNDS := {"pistol": [0], "pistol2": [0], "smg": [0], "smg2": [0], "rifle": [1], "rifle2": [1], "lmg": [2, 9], "lmg2": [2, 9], "shotgun": [5], "shotgun2": [6],
	"sniper": [3], "sniper2": [4], "breaker": [7], "breaker2": [8], "sentry": [1], "drone": [1]}
const TRACERS := {"rifle": 1, "lmg": 2, "sniper": 3}  ## 구경별 예광탄. 없으면 0 (9mm)
const HEFT := [0.0, 0.1, 0.2, 0.45, 0.8, 0.35, 0.4, 0.8, 1.0, 0.0]  ## 무거울수록 덜 튀고 천천히 돈다
const TINKS := ["tink1", "tink2", "tink2", "tink3", "tink4", "hull", "hull", "tink4", "tink4", ""]
const WOUNDS := [30.0, 105.0]  ## 한 번에 이만큼 넘게 다치면 피가 한 단계씩 커진다
const BOLTS := ["sniper", "breaker"]  ## 쏠 때마다 노리쇠를 당기는 총
const HEAVY := ["twin1", "twin2", "can", "flame", "flame2", "tube", "cell2", "smg2"]  ## 둔하게 떨어지는 것
const DRAW_TIME := 0.18  ## 바꿔 든 총이 올라오는 시간
## 마지막 밤의 연출: 암전, 화면이 밝아지며 제목, 멈춘 채 무전, 실험실 등이 켜지며 의사
const FINAL_DARK := 1.5
const FINAL_TITLE := 4.6
const FINAL_RADIO := 10.4
const BREATH := 2.6  ## 서 있을 때 숨 한 번 쉬는 시간

const RADIO := {
	1: ["\"…들리나. 백신을 만들었다. 병원이 포위돼 나갈 수 없다.\"", "\"버틸 수 있는 건 30일. 구하러 와라.\""],
	5: "\"식량을 아끼고, 소리를 죽여라.\"",
	10: "\"큰 놈이 그쪽으로 간다. 살아남길 기도하지.\"",
	11: ["\"지상은 막혔다. 지하철을 따라와라.\"", "\"백신만 나가면 다 끝난다.\""],
	15: "\"몇 명 남았지?\"",
	20: "\"불을 꺼라. 그래야 안 들킨다.\"",
	21: "\"병원이 보일 거다. 문은 열어 뒀다.\"",
	25: "\"물린 데는 없겠지? 깨끗해야 한다.\"",
	29: "\"거의 다 왔다. 침대를 비워 뒀다.\"",
	30: "\"30일. 정확하군.\"",
}
const FINAL_NAMES := ["의사", "반반 좀비", "30일째의 괴물"]
const FINAL_LINES := ["\"절반은 성공이다.\"", "\"네 몸이면 완성된다.\""]

## 특수한 밤. 보스 밤에는 안 나온다
const EVENTS := {
	"fog": {"name": "안개", "desc": "시야가 줄어든다"},
	"dark": {"name": "정전", "desc": "손전등이 닿는 곳만 보인다"},
	"blood": {"name": "피의 달", "desc": "좀비와 달러 획득량이 2배로 증가한다"},
}
const EVENT_FROM := 4
const EVENT_CHANCE := 0.3

## 위험한 거래: 공짜지만 대가가 있다. 되돌릴 수 없다
const CURSES := {
	"blood": {"name": "유리 심장", "good": "공격력 +50%", "bad": "최대 체력 절반"},
	"flesh": {"name": "허기", "good": "처치 시 체력 +2", "bad": "3초 동안 처치하지 못하면 체력이 1초에 1씩 감소"},
	"bone": {"name": "족쇄", "good": "치명타 확률 +25%", "bad": "이동 속도 -20%"},
	"frenzy": {"name": "광기", "good": "공격 속도 +40%", "bad": "받는 피해 +40%"},
	"jam": {"name": "폭주", "good": "장전 속도 +60%", "bad": "탄창 용량 절반"},
	"over": {"name": "과부하", "good": "액티브 대기 시간 절반", "bad": "최대 체력 -30%"},
}
const COMBO_TIER := 3  ## 조합은 재료가 모두 영웅 등급 이상이어야 켜진다
const CURSE_FROM := 3
const CURSE_CHANCE := 0.12
const CURSE_REST := 5  ## 한 번 뜨면 이만큼은 안 뜬다

## 연속 처치: 안 맞고 5마리 잡을 때마다 달러 +2%, 최대 +40%
const STREAK_STEP := 5
const STREAK_GAIN := 0.02
const STREAK_MAX := 0.4

## 골드로 올리는 영구 스탯. 밸런싱은 나중에 (임시 숫자)
const STAT_ORDER := ["hp", "atk", "reload", "speed", "crit", "income"]
const STATS := {
	"atk": {"name": "공격력", "per": 0.05, "max": 10},
	"hp": {"name": "체력", "per": 10.0, "max": 10},
	"speed": {"name": "이동 속도", "per": 0.03, "max": 10},
	"reload": {"name": "장전 속도", "per": 0.04, "max": 10},
	"crit": {"name": "치명타", "per": 0.02, "max": 10},
	"income": {"name": "수입", "per": 0.05, "max": 10},
}

const ZOMBIES := {
	"walker": {"hp": 29.0, "speed": 38.0, "dmg": 9.0, "cash": 8, "mass": 1.0, "from": 1, "weight": 10.0},
	"runner": {"hp": 22.0, "speed": 100.0, "dmg": 7.0, "cash": 10, "mass": 0.8, "from": 3, "weight": 5.0},
	"bomber": {"hp": 37.0, "speed": 58.0, "dmg": 26.0, "cash": 13, "mass": 1.2, "from": 6, "weight": 2.5},
	"spitter": {"hp": 38.0, "speed": 43.0, "dmg": 10.0, "cash": 14, "mass": 1.0, "from": 9, "weight": 3.0},
	"armor": {"hp": 72.0, "speed": 32.0, "dmg": 15.0, "cash": 24, "mass": 2.5, "from": 7, "weight": 2.0},
	"dog": {"hp": 18.5, "speed": 114.0, "dmg": 10.0, "cash": 12, "mass": 0.7, "from": 5, "weight": 3.0},
	"bird": {"hp": 13.0, "speed": 80.0, "dmg": 8.0, "cash": 13, "mass": 0.4, "from": 11, "weight": 2.5},
	"monkey": {"hp": 15.0, "speed": 116.0, "dmg": 7.0, "cash": 11, "mass": 0.5, "from": 4, "weight": 2.2},
	"brute": {"hp": 380.0, "speed": 21.0, "dmg": 24.0, "cash": 60, "mass": 14.0, "from": 99, "weight": 0.0},
	"fused": {"hp": 250.0, "speed": 13.0, "dmg": 18.0, "cash": 55, "mass": 11.0, "from": 99, "weight": 0.0},
	"boss": {"hp": 1100.0, "speed": 46.0, "dmg": 26.0, "cash": 260, "mass": 30.0, "from": 99, "weight": 0.0},
	"final": {"hp": 2600.0, "speed": 54.0, "dmg": 28.0, "cash": 0, "mass": 60.0, "from": 99, "weight": 0.0},
}
## 방어구 등급마다 덜 받는 피해. 경갑, 평갑, 중갑
const GRADES := ["경갑", "평갑", "중갑"]
const GRADE_CUT := [0.0, 0.1, 0.3]
const GRADE := {"runner": 0, "spitter": 0, "bird": 0, "monkey": 0, "walker": 1, "dog": 1, "bomber": 1, "armor": 2, "brute": 2, "fused": 2}
## 어둠(20일 보스)의 드릴: 뛰어올라 있는 시간, 떨어지는 시간, 박혀 있는 시간, 땅 밑을 기는 시간, 솟기 전 멈추는 시간
const DIVE_UP := 1.15
const DIVE_FALL := 0.2
const DIVE_STUCK := 1.9
const DIVE_RADIUS := 50.0
const DIG_TIME := 2.1
const DIG_SPEED := 200.0
const DIG_WAIT := 0.75
const DARK_TIME := 6.0  ## 불이 꺼져 있는 시간
const BOSS_CUT := {"boss10": 0.3, "boss20": 0.0, "final1": 0.1, "final2": 0.2, "final3": 0.3}
## 한 번에 한 마리만 나오는 큰 놈들: 처음 나오는 날과 나올 확률
const BIGS := {"brute": [13, 0.05], "fused": [17, 0.05]}
const SLAM_RADIUS := 46.0  ## 거인이 내리찍는 넓이
const SLAM_WAIT := 0.95
const HURL_WAIT := 1.25  ## 군체 좀비가 하나를 붙잡아 던지기까지
const HURL_TIME := 0.85  ## 날아가는 시간
const HURL_RADIUS := 20.0
const TREMBLE := 0.95  ## 터지기 전에 꿈틀대며 갈라지는 시간
const FUSE_NEAR := 92.0  ## 이만큼 붙으면 터져서 갈라진다
const CHAIN_FAST := 1.8  ## 지네 군체는 다른 군체보다 이만큼 빠르다
const FUSE_THROWS := 2  ## 자기 몸에서 뜯어 던질 수 있는 사람 수
## 군체 좀비의 몸에 엉킨 사람들. 일반 좀비의 줄 번호이고 뒤에서부터 던진다 (tools/fuse.py 의 MEMBERS 와 같다)
const MEMBERS := [[1, 0, 6, 2], [8, 7, 9, 3], [0, 4, 7, 1]]
## 모습마다 처음 나오는 날. 그 맵(1, 11, 21일부터 열흘)에서만 나온다. 차례는 bestiary.gd 의 KINDS 와 같다
const HOMES := {
	"walker": [11, 4, 1, 14, 7, 24, 1, 21, 21, 11],  # 회사원, 야구팬, 대학생, 경비원, 등산객, 할머니, 편의점 직원, 환자, 간호사, 역무원
	"runner": [3, 5, 21, 13, 23, 11],  # 배달 기사, 축구 선수, 러너, 태권도 선수, 자전거 선수, 택배 기사
	"dog": [11, 21, 8, 15, 5],  # 셰퍼드, 도베르만, 불도그, 허스키, 리트리버
	"monkey": [4, 11, 21],  # 일본원숭이, 거미원숭이, 침팬지
	"bomber": [6, 21, 11],  # 가스통, 고름, 익사체
	"armor": [7, 11, 21],  # 진압 경찰, 소방관, 군인
	"spitter": [21, 9, 11, 23, 9],  # 연구원, 요리사, 화학 공장, 방역 요원, 취객
	"bird": [14, 11, 21],  # 까마귀, 비둘기, 독수리
	"brute": [21, 13, 16],  # 비만, 근육, 건설 현장
	"fused": [21, 17, 22],  # 탑, 지네, 혹
}
const LOOKS := 10  ## 일반 좀비의 가짓수
const PERCH_HAND := 85.0  ## 가로등 아래쪽의 높이
const PERCH := 0.35  ## 원숭이가 가로등에 매달려 기다릴 확률
const STEAL_RANGE := 130.0
const FLEE_FAR := 215.0  ## 달러를 훔친 원숭이가 주인공에게서 물러나는 거리
const FLEE_TIME := 3.0

## 무장 좀비가 들고 나오는 근접 무기. far: 공격 거리에 더하는 값(단검의 38보다는 짧게), dmg: 피해 배수, wait: 휘두르기까지
const FOE_ARMS := {
	"baton": {"far": 3.0, "dmg": 1.2, "wait": 0.32},
	"fireaxe": {"far": 4.0, "dmg": 1.45, "wait": 0.44},
	"dagger": {"far": 0.0, "dmg": 1.2, "wait": 0.24},
}
const ARMOR_ARMS := ["baton", "fireaxe", "dagger"]  ## 중갑 그림의 줄 차례: 경찰, 소방관, 군인
const FIREMAN := 1
const ARMED_ARMOR := 0.4  ## 무장 좀비가 무기를 들 확률
## 산성 침: 하늘로 쏘고, 표시된 자리에 조금 뒤 떨어진다
const ACID_TIME := 1.6
const ACID_RADIUS := 36.0
const ACID_MAX := 3
const SPIT_FAR := 210.0  ## 이보다 가까우면 하늘 대신 앞으로 뱉는다
const SPIT_SPEED := 300.0
## 수류탄을 떨구는 돌연변이 새
const BOMBER_BIRD := 0.1
const BIRD_LOOKS := 3
const BIRD_BLAST := 62.0
const BIRD_FALL := 0.95
## 새마다 나는 버릇. up: 나는 높이, sway: 오르내리는 폭, beat: 날갯짓 빠르기, fast: 속도, wait: 덮치기 전에 멈칫하는 시간, fall: 내리꽂는 데 걸리는 시간
const BIRDS := [
	{"up": 104.0, "sway": 20.0, "beat": 14.0, "fast": 1.0, "wait": 0.35, "fall": 0.5},  # 까마귀: 중간과 조금 위를 오간다
	{"up": 74.0, "sway": 21.0, "beat": 34.0, "fast": 1.0, "wait": 0.35, "fall": 0.5},  # 비둘기: 낮게, 쉴 새 없이 퍼덕이며 들쭉날쭉
	{"up": 146.0, "sway": 6.0, "beat": 11.0, "fast": 1.45, "wait": 0.5, "fall": 0.36},  # 독수리: 가장 높고 빠르게 미끄러지다 내리꽂는다
	{"up": 88.0, "sway": 7.0, "beat": 17.0, "fast": 0.75, "wait": 0.45, "fall": 0.5},  # 폭탄 새: 무거워서 느리고 낮다
	{"up": 112.0, "sway": 13.0, "beat": 15.0, "fast": 1.1, "wait": 0.35, "fall": 0.5},  # 폭탄을 떨군 뒤
]
const CROW_SHY := 0.5  ## 까마귀가 총을 맞고 뒤로 물러설 확률
const BIRD_HOVER := 0.7  ## 폭탄 새가 머리 위를 맴도는 시간
const BIRD_FLEE := 1.6  ## 떨구고 달아나는 시간
const PIGEON := 1
const BIRD_TOP := 62.0  ## 새는 화면의 이 높이보다 위로 안 간다
const MAX_ALIVE := 60
const WAVE_REST := 20.0  ## 웨이브 사이에 쉬는 시간
const FIRST_REST := 5.0  ## 밤이 시작되고 첫 웨이브까지


static func _both(one: Dictionary, two: Dictionary) -> Dictionary:
	var out := {}
	for id in one:
		out[id] = one[id].merged({"base": id})
		out[id + "2"] = one[id].merged({"base": id, "evolved": true}).merged(two[id], true)
	return out


static func stage(n: int) -> int:
	return clampi((n - 1) / 10, 0, 2)


static func night_count(n: int) -> int:
	return 10 + int(n * 1.9)


## 하룻밤을 나누는 웨이브 수
static func wave_count(n: int) -> int:
	return 1 if n == LAST_NIGHT else 2 if n <= 5 or is_boss_night(n) else 3 if n <= 10 else 4 if n <= 20 else 5


## 웨이브마다 나올 마릿수. 뒤로 갈수록 많아지고 합은 그대로다
static func waves(n: int, total: int) -> Array[int]:
	var count := wave_count(n)
	var all := 0.0
	for i in count:
		all += 1.0 + 0.34 * i
	var out: Array[int] = []
	var left := total
	for i in count:
		var k := left if i == count - 1 else roundi(total * (1.0 + 0.34 * i) / all)
		out.append(k)
		left -= k
	return out


static func spawn_gap(n: int) -> float:
	return maxf(0.28, 0.95 - n * 0.025)


## 날마다 세지는 좀비. 맵이 바뀔 때 한 번에 오르고 맵 안에서는 조금씩 오른다. 빠르기는 안 오른다
## 맵마다 [첫날의 배수, 하루에 더하는 만큼]
const HP_GROWTH := [[1.0, 0.13], [2.9, 0.2], [6.0, 0.3]]
const DMG_GROWTH := [[1.0, 0.06], [1.9, 0.07], [2.9, 0.08]]


static func hp_mult(n: int) -> float:
	var g: Array = HP_GROWTH[stage(n)]
	return g[0] + g[1] * (n - 1 - stage(n) * 10)


static func dmg_mult(n: int) -> float:
	var g: Array = DMG_GROWTH[stage(n)]
	return g[0] + g[1] * (n - 1 - stage(n) * 10)


## 보스는 따로 센다. [체력, 피해]
static func boss_mult(n: int) -> Array:
	return [1.0 + 0.16 * (n - 1) + 0.008 * (n - 1) * (n - 1), 1.0 + 0.07 * (n - 1)]


## 그날 나오는 모습들. 마지막 밤에는 모두 나온다
static func looks(id: String, n: int) -> Array:
	var all: Array = HOMES.get(id, [])
	if n >= LAST_NIGHT:
		return range(all.size())
	var here := range(all.size()).filter(func(i): return stage(all[i]) == stage(n))
	var now := here.filter(func(i): return all[i] <= n)
	return now if now.size() else here if here.size() else range(all.size())  # 아직 안 나올 날이면 그 맵의 것, 그 맵에 없으면 아무거나


static func is_boss_night(n: int) -> bool:
	return BOSS_NAMES.has(n)


## 거리에 따른 피해 감소. fall = [줄기 시작하는 거리, 다 줄어드는 거리, 그때 남는 비율]. 없으면 안 준다
static func falloff(w: Dictionary, dist: float) -> float:
	if not w.has("fall"):
		return 1.0
	return lerpf(1.0, w.fall[2], clampf((dist - w.fall[0]) / (w.fall[1] - w.fall[0]), 0.0, 1.0))


## 카드에 적는 설명. have는 이미 가진 등급(-1이면 없음). 있으면 "지금 → 다음"으로 보여 준다
static func active_desc(id: String, tier: int, have := -1) -> String:
	var a: Dictionary = ACTIVES[id]
	var power: Array = a.power.map(func(v): return "%.1f" % (v / METER)) if a.desc.contains("{p}m") else a.power
	return a.desc.replace("{c}", _step(a.count, tier, have)).replace("{p}", _step(power, tier, have))


## have는 이미 산 단계
static func perk_desc(id: String, tier: int, have: int) -> String:
	var it: Dictionary = PERKS[id]
	if not it.has("tier"):
		return it.desc % roundi(it.show * TIER_POWER[tier])
	return it.desc.replace("{n}", _step(it.n, mini(have, it.n.size() - 1), have - 1)) if it.has("n") else it.desc


## 스킬의 지금 단계 수치. 안 샀으면 0
static func perk_n(id: String, have: float) -> float:
	return float(PERKS[id].n[mini(int(have), PERKS[id].n.size()) - 1]) if have >= 1.0 else 0.0


static func _step(list: Array, at: int, have: int) -> String:
	return str(list[at]) if have < 0 or list[have] == list[at] else "%s → %s" % [list[have], list[at]]


static func heal_price(day: int) -> int:
	return 10 + 2 * day


## 소모품 값. 날이 갈수록 좀비와 벌이가 같이 커지니 값도 오른다
static func daily_price(id: String, day: int) -> int:
	return int(GEAR[id].price * (1.0 + 0.12 * (day - 1)) / 5.0) * 5


static func night_cash(n: int) -> int:
	return 40 + 8 * n


static func night_gold(n: int) -> int:
	return 1 + n / 6


## 정산표. 줄마다 [이름, 수, 골드]
static func settle(days: int, kills: int, bosses: int, won: bool) -> Array:
	var stay := 0
	for n in range(1, days + 1):
		stay += night_gold(n)
	var hunt := 0
	for i in bosses:
		hunt += boss_gold((i + 1) * 10)
	var rows := [["버틴 날", "%d일" % days, stay], ["잡은 좀비", "%d마리" % kills, kills / 20], ["잡은 보스", "%d" % bosses, hunt]]
	if won:
		rows.append(["30일 생존", "", 30])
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


## 총알이 힘을 잃는 거리. 화살과 광선은 따로 적어 둔 값을 쓴다
static func gun_range(w: Dictionary) -> float:
	return float(w.get("range", float(w.speed) * float(w.life)))
