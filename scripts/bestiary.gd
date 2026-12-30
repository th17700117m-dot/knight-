class_name Bestiary
extends RefCounted
## 좀비 도감. 처치한 수와 잡아 본 모습은 Save.beasts 에 남는다. 메뉴와 상점에서 같이 쓴다

## 차례대로 늘어놓는다. 이름, 특징. 약점은 직접 부딪혀 알아내게 적지 않는다. 등급과 모습 수는 data.gd 와 그림에서 읽는다
const FOES := {
	"walker": ["일반 좀비", "머리를 맞고 버티면 팔로 얼굴을 가린다"],
	"runner": ["질주 좀비", "빠르게 달려와 뛰어 덮친다"],
	"dog": ["개 좀비", "웅크렸다가 덮친다. 가끔 무리로 온다"],
	"monkey": ["원숭이 좀비", "장애물을 뛰어넘고 바닥의 달러를 훔친다"],
	"bomber": ["폭발 좀비", "가까이 오면 1초 동안 부풀다 터진다"],
	"armor": ["무장 좀비", "머리와 몸통이 총알 피해를 92% 막는다"],
	"spitter": ["산성 좀비", "멀리서는 하늘로, 가까우면 앞으로 산성 침을 뱉는다"],
	"bird": ["새 좀비", "내리꽂아 공격한다. 돌연변이는 수류탄을 떨군다"],
	"brute": ["거인 좀비", "멈추지 않고 걸어온다. 바닥을 내리찍고 바리케이드도 부순다"],
	"fused": ["군체 좀비", "멈추지 않고 걸어온다. 몸에 엉킨 좀비를 뜯어 던지고, 붙으면 터져서 갈라진다"],
}
const BOSSES := {
	"boss10": ["변이 고릴라", "차를 던지고 좀비를 부른다. 체력이 절반 아래면 빨라진다"],
	"boss20": ["어둠", "팔을 드릴로 꼬아 내리꽂고, 땅을 파고들고, 불을 끈다"],
	"final1": ["의사", "거리를 벌리고 소총을 쏜다. 구르는 동안 안 맞는다"],
	"final2": ["반반 좀비", "메스와 약병을 던지고 팔을 늘여 훑는다. 제 목에 주사를 놓는다"],
	"final3": ["30일째의 괴물", "돌진하고, 땅을 울리고, 무장 좀비를 부른다"],
}
## 모습마다의 종류. rows() 의 차례다
const KINDS := {
	"walker": ["회사원", "야구팬", "대학생", "경비원", "등산객", "할머니", "편의점 직원", "환자", "간호사", "역무원"],
	"runner": ["배달 기사", "축구 선수", "러너", "태권도 선수", "자전거 선수", "택배 기사"],
	"dog": ["셰퍼드", "도베르만", "불도그", "허스키", "리트리버"],
	"monkey": ["일본원숭이", "거미원숭이", "침팬지"],
	"bomber": ["가스통", "고름", "익사체"],
	"armor": ["진압 경찰", "소방관", "군인"],
	"spitter": ["연구원", "요리사", "화학 공장", "방역 요원", "취객"],
	"bird": ["까마귀", "비둘기", "독수리", "폭탄 새"],
	"brute": ["비만 거인", "근육 거인", "건설 현장 거인"],
	"fused": ["탑 군체", "지네 군체", "혹 군체"],
}
const STAGES := 3  ## 의사의 단계 수

static var picked := "walker"  ## 펼쳐 본 칸


static func entry(id: String) -> Array:
	return FOES[id] if FOES.has(id) else BOSSES[id]


## 처치한 좀비를 적는다. 의사는 세 단계를 다 거쳐야 쓰러지니 한 번에 셋이 열린다
static func note(z: Zombie) -> void:
	if z.type == "final":
		for i in STAGES:
			_add("final%d" % (i + 1), 0)
	else:
		_add(z.sheet() if z.is_boss() else z.type, look(z))


## 종류마다 한 줄씩. 수류탄을 떨군 새, 몸의 사람을 뜯어 낸 군체처럼 같은 놈의 다른 상태는 따로 세지 않는다
static func rows(id: String) -> Array:
	return range(Data.BIRD_LOOKS + 1) if id == "bird" else [0, 3, 6] if id == "fused" else range(Art.rows(id))


## 그 상태가 어느 종류의 것인가
static func home(id: String, row: int) -> int:
	return mini(row, Data.BIRD_LOOKS) if id == "bird" else row / 3 * 3 if id == "fused" else row


## 어떤 모습인가. 기어 다녀도 옷차림은 서 있을 때와 같다
static func look(z: Zombie) -> int:
	var up := z.sheet().trim_suffix("_low")
	return home(up, z.row() if up == z.sheet() else mini(int(z.tint * Art.rows(up)), Art.rows(up) - 1))


static func _add(id: String, row: int) -> void:
	var b: Dictionary = Save.beasts.get_or_add(id, {"n": 0, "looks": []})
	b.n += 1
	if not b.looks.has(row):
		b.looks.append(row)


## 저장에서 읽은 것을 거른다. 기록이 없던 옛 저장이면 빈 도감이다
static func clean(from) -> Dictionary:
	var out := {}
	if not from is Dictionary:
		return out
	for id in from:
		var b = from[id]
		if not (FOES.has(id) or BOSSES.has(id)) or not b is Dictionary:
			continue
		var n = b.get("n", 0)
		if not (n is float or n is int) or n < 1:
			continue
		var looks := []
		if b.get("looks") is Array:
			for q in b.looks:
				if (q is float or q is int) and q >= 0 and not looks.has(int(q)):
					looks.append(int(q))
		out[id] = {"n": int(n), "looks": looks}
	return out


static func count(id: String) -> int:
	return int(Save.beasts[id].n) if Save.beasts.has(id) else 0


## 모은 모습. 그림이 바뀌어 없어진 줄은 안 세고, 옛 저장에 따로 적힌 상태는 제 종류로 묶는다
static func looks(id: String) -> Array:
	var out := []
	for q: int in Save.beasts[id].looks if Save.beasts.has(id) else []:
		if q < Art.rows(id) and not out.has(home(id, q)):
			out.append(home(id, q))
	return out


static func grade(id: String) -> String:
	var cut: float = Data.BOSS_CUT[id] if BOSSES.has(id) else Data.GRADE_CUT[Data.GRADE[id]]
	var at := Data.GRADE_CUT.find(cut)
	var less := "피해 -%d%%" % roundi(cut * 100.0) if cut > 0.0 else ""
	return less if at < 0 else Data.GRADES[at] + ("  (%s)" % less if less != "" else "")


static func open(parent: Node, back: Callable) -> void:
	Ui.book(parent)
	var met := FOES.keys().filter(func(id): return count(id) > 0).size() + BOSSES.keys().filter(func(id): return count(id) > 0).size()
	Ui.label(parent, Rect2(32, 20, 220, 20), "좀비 도감  %d / %d" % [met, FOES.size() + BOSSES.size()], Ui.TEXT, Ui.FONT)
	var again := func(id: String):
		Sfx.play("click")
		picked = id
		Ui.clear(parent)
		open(parent, back)
	for part in [[FOES, 44], [BOSSES, 220]]:
		if part[0] == BOSSES:
			Ui.label(parent, Rect2(32, 202, 100, 16), "보스", Ui.BLOOD.lightened(0.2), Ui.FONT)
		var i := 0
		for id: String in part[0]:
			_cell(parent, Rect2(32 + i % 5 * 68, part[1] + i / 5 * 78, 64, 74), id, again)
			i += 1
	_page(parent, picked)
	Ui.button(parent, Rect2(240, 320, 160, 26), "돌아가기", back)


static func _cell(parent: Node, r: Rect2, id: String, pick: Callable) -> void:
	var known := count(id) > 0
	var on := picked == id
	var b := Ui.button(parent, r, "", pick.bind(id), Ui.HOT if on else Ui.TEXT)
	Ui.skin(b, Ui.box(Color("3a3027"), Ui.HOT) if on else Ui.box(Color(0.05, 0.055, 0.065, 0.8), Color(1, 1, 1, 0.12)))
	var pic := BeastView.new()
	pic.id = id
	pic.known = known
	pic.face_up = true
	pic.row = looks(id)[0] if looks(id).size() else 0
	parent.add_child(pic)
	pic.position = r.position + Vector2(3, 3)
	pic.size = r.size - Vector2(6, 19)
	var title: String = entry(id)[0] if known else "???" if BOSSES.has(id) else "?"
	title = title.replace("좀비 ", "").replace(" 좀비", "").replace("변이 ", "").replace("30일째의 ", "")
	Ui.label(parent, Rect2(r.position + Vector2(0, r.size.y - 16), Vector2(r.size.x, 14)), title, Ui.HOT if on else Ui.TEXT if known else Ui.DIM, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_CENTER)


## 오른쪽: 고른 좀비 한 쪽
static func _page(parent: Node, id: String) -> void:
	var known := count(id) > 0
	var it := entry(id)
	var x := 380.0
	var pic := BeastView.new()
	pic.id = id
	pic.known = known
	var mine := looks(id)
	pic.row = mine[0] if mine.size() else 0
	Slab.lay(parent, Rect2(x, 44, 232, 174), 0.5)
	parent.add_child(pic)
	pic.position = Vector2(x + 2, 46)
	pic.size = Vector2(228, 170)
	Ui.label(parent, Rect2(x, 20, 160, 20), it[0] if known else "???" if BOSSES.has(id) else "?", Ui.TEXT if known else Ui.DIM, Ui.FONT)
	if known:
		Ui.label(parent, Rect2(x + 112, 20, 120, 20), "처치 %d" % count(id), Ui.HOT, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_RIGHT)
	var kinds := rows(id)
	var all := kinds.size()
	var name_ := func() -> String: return KINDS[id][kinds.find(pic.row)] + " 좀비" if pic.known else "???"
	var tag: Label = Ui.label(parent, Rect2(x + 90, 49, 134, 16), name_.call(), Ui.TEXT, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_RIGHT) if KINDS.has(id) else null
	if all > 1:  # 모습을 넘겨 본다. 못 잡아 본 모습은 실루엣이다
		var turn := func(step: int):
			Sfx.play("click")
			pic.row = kinds[posmod(kinds.find(pic.row) + step, all)]
			pic.known = mine.has(pic.row)
			tag.text = name_.call()
		if known:
			Ui.arrow(parent, Rect2(x + 2, 117, 22, 26), -1, turn.bind(-1))
			Ui.arrow(parent, Rect2(x + 208, 117, 22, 26), 1, turn.bind(1))
	var y := 224.0
	for line: Array in [["방어구", grade(id) if known else "?"], ["특징", it[1] if known else "?"], ["모습", "%d / %d" % [mine.size(), all]]]:
		if line[0] == "모습" and all < 2:
			continue
		var tall := 32.0 if line[0] == "특징" else 18.0
		Slab.lay(parent, Rect2(x, y, 232, tall), 0.36)
		Ui.label(parent, Rect2(x + 8, y, 42, tall), line[0], Ui.DIM, Ui.FONT, Ui.SIZE)
		Ui.label(parent, Rect2(x + 50, y, 178, tall), line[1], Ui.TEXT if known else Ui.DIM, Ui.FONT, Ui.SIZE, HORIZONTAL_ALIGNMENT_LEFT, true)
		y += tall + 3.0
