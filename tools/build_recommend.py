"""음식·무기 추천 재료 표를 만든다.

입력
  tools/data/recipes.json   — 레시피 칸 구성 (Nightingale Labs 의 레시피 정보에서 필요한 것만 추림)
  tools/data/wiki_*.json    — 재료 능력치 표 (The Nightingale Wiki, CC BY-SA 4.0)
출력
  index.html 의 <!--REC:START--> ~ <!--REC:END--> 사이를 다시 쓴다.

방식
  레시피의 칸마다 들어갈 수 있는 재료 후보를 모으고, 그 음식·무기의 역할에 맞는 능력치
  가중치로 점수를 매겨 «재료 티어 ≤ 단계» 안에서 가장 높은 재료를 고른다.
  능력치는 종류마다 단위가 달라서 재료 계열 안의 최댓값으로 나눠 0~1 로 맞춘 뒤 더한다.

실행: python tools/build_recommend.py
"""
import json, os, re, sys, html

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "tools", "data")
INDEX = os.path.join(ROOT, "index.html")

# ───────────────────────── 능력치 이름 정리 ─────────────────────────
STAT = {
    "Maximum Health": "HMax", "Maximum Health#2": "HMax", "Health Regeneration (/m)": "HReg", "Health Regneration (/m)": "HReg",
    "Maximum Stamina": "SMax", "Maximum Stamina#2": "SMax", "Stamina Regeneration (/s)": "SReg", "Samina Regeneration (/s)": "SReg",
    "Critical Damage %": "Crit", "Magick Power %": "Magic", "Melee Damage %": "Melee", "Ranged Damage %": "Ranged",
    "Movement Speed %": "Speed", "Movement Speed %#2": "Speed", "Stealth Rating %": "Stealth", "Durability": "Dur",
    "Maximum Weight": "Weight", "Injury Resistance %": "Injury", "Environmental Resistance %": "Env", "Environmental Resist %": "Env",
    "Fire Resistance %": "Fire", "Fire Resist %": "Fire", "Ice Resistance %": "Ice", "Poison Resistance %": "Poison",
    "Maleficium Resistance %": "Malef", "Hunger Mitigation#2": "Hunger", "Fishing Rating": "Fishing",
}
KO_STAT = {
    "HMax": "최대 체력", "HReg": "체력 재생", "SMax": "최대 기력", "SReg": "기력 재생", "Crit": "치명타", "Magic": "마법력",
    "Melee": "근접", "Ranged": "원거리", "Speed": "이동 속도", "Stealth": "은신", "Dur": "내구도", "Weight": "무게 한도",
    "Injury": "부상 저항", "Env": "환경 저항", "Fire": "화염 저항", "Ice": "냉기 저항", "Poison": "독 저항",
    "Malef": "말레피시움 저항", "Hunger": "허기", "Fishing": "낚시",
}
# 날것으로 먹을 때의 수치(재료 보너스가 아님) — 표마다 앞쪽 열
RAW_COLS = {
    "plant": {"Effect Duration (s)", "Hunger Mitigation", "Maximum Health", "Maximum Stamina"},
    "meat": {"Effect Duration (s)", "Effect Duration (s)#2", "Hunger Mitigation", "Maximum Health", "Maximum Stamina", "Movement Speed %"},
}

# ───────────────────────── 한국어 이름 ─────────────────────────
KO = {
    # 식물
    "Barberry": "매자", "Blueberry": "블루베리", "Chokecherries": "초크체리", "Mistberry": "미스트베리", "Sanguineberry": "생귀니베리",
    "Saskatoon": "사스카툰", "Oats": "귀리", "Wheat": "밀", "Titania's Crown": "티타니아의 왕관", "Cape Aloe": "알로에",
    "Chamomile": "캐모마일", "Dahlia": "달리아", "Delphinium": "델피니움", "Marigold": "금잔화", "Snapdragon": "금어초",
    "Sunflower": "해바라기", "Tulip": "튤립", "Wildflower": "들꽃", "Coffee Cherry": "커피 체리", "Pumpkin": "호박",
    "Tomato": "토마토", "Carnute Ichor": "카르누트 이코르", "Geist Mushroom": "가이스트 버섯", "Mushrooms": "버섯",
    "Portobello Mushroom": "포토벨로 버섯", "Shiitake Mushroom": "표고버섯", "Spyrys Mushroom": "스피리스 버섯",
    "Water Spinach": "공심채", "Halite (salt)": "암염(소금)", "Tea": "차", "Potato": "감자", "Carrot": "당근", "Onion": "양파",
    "Dulcet Lapis": "덜싯 라피스",
    # 물고기
    "Bronze Porcupinefish": "청동 가시복", "Chaparral Trout": "차파랄 송어", "Desert Fish": "사막 물고기", "Fen Catfish": "펜 메기",
    "Forest Fish": "숲 물고기", "Heath Gurnard": "히스 성대", "Leaf-Fin Soldierfish": "잎지느러미 얼게돔", "Muckbellow Fish": "머크벨로우",
    "Swamp Fish": "늪 물고기",
    # 동물
    "Achlis Deer": "아클리스 사슴", "Azazel": "아자젤", "Bandersnatch": "밴더스내치", "Bawcock's Fishgoat": "바우콕 물고기염소",
    "Beelzeboar": "벨제보어", "Bug": "벌레", "Carnute": "카르누트", "Death Weaver Spider": "데스위버 거미", "Elephas": "엘레파스",
    "Everhart Deer": "에버하트 사슴", "Feorrswine": "페오르스와인", "Galumph": "갈럼프", "Haddocks' Ox": "해덕 황소", "Haddock's Ox": "해덕 황소",
    "Harpy": "하피", "Hexham Mongrel": "헥섬 들개", "Hóe Flies": "호에 파리", "Humbaba": "훔바바", "Jabberwock": "재버워크",
    "Khepri's Scarab": "케프리 풍뎅이", "Leporidon": "레포리돈", "Magwytch": "매그위치", "Monarch Locust": "군주 메뚜기",
    "Pihrat": "피랫", "Predator": "포식자", "Prey": "먹이 동물", "Selket's Scorpion": "셀케트 전갈", "Sheliak": "셸리악",
    "Taweret's Hippo": "타웨렛 하마", "Tiddalik": "티달릭", "Waywolf": "웨이울프", "Weald Bear": "월드 곰",
    "Widower Spider": "위도워 거미", "Yex": "옉스", "Grendel Brute": "그렌델 브루트", "Bound Straps": "바운드 끈",
    "Fabled Carnute": "Fabled 카르누트", "Fabled Harpy": "Fabled 하피", "Fabled Humbaba": "Fabled 훔바바",
    # 금속
    "Tin": "주석", "Zinc": "아연", "Copper": "구리", "Shimmering": "쉬머링", "Lacunus": "라쿠누스", "Lacunus - Advanced": "고급 라쿠누스",
    "Bronze": "청동", "Brass": "황동", "Steel": "강철", "Iron": "철", "Magnesium": "마그네슘", "Nickel": "니켈", "Silver": "은",
    "Cobalt": "코발트", "Ayrium": "에이리움", "Pursuit": "퍼수트", "Hollow": "할로우", "Hollow - Lesser": "레서 할로우",
    "Hollow - Noble": "노블 할로우", "Gold": "금", "Platinum": "백금", "Titanium": "티타늄", "Einaidia": "에이나이디아",
    "Bismaltus - Noble": "노블 비스말투스", "Pellucidic": "펠루시딕", "Titan's Fingernail": "타이탄의 손톱", "Immured Metal": "이뮤어드 금속",
    # 목재
    "Wood": "목재", "Wood - Corrupted": "오염된 목재", "Yew": "주목", "Yew - Advanced": "고급 주목", "Ribbon Wood": "리본우드",
    "Sepelwood": "세펠우드", "Berlwood": "벌우드", "Ebonwood": "흑단", "Eoten Wood": "에오텐 목재", "Eoten Wood - Fabled": "Fabled 에오텐 목재",
    "Sere Eoten Wood": "마른 에오텐 목재", "Sere Eoten Wood - Fabled": "Fabled 마른 에오텐 목재", "Elder Eoten Wood": "엘더 에오텐 목재",
    "Elder Eoten Wood - Fabled": "Fabled 엘더 에오텐 목재", "Grendel Druid": "그렌델 드루이드 목재",
    # 보석·돌
    "Quartz": "석영", "Crown Glass": "크라운 유리", "Amber": "호박석", "Amethyst": "자수정", "Emerald": "에메랄드", "Pearl": "진주",
    "Ruby": "루비", "Sapphire": "사파이어", "Diamond": "다이아몬드", "Obsidian": "흑요석", "Etherian": "에테리안",
    "Abalonite": "아발로나이트", "Awenite": "아웨나이트", "Losrewn": "로스렌", "Pandora's Purity": "판도라의 순수",
    "Spyrys Obsidian": "스피리스 흑요석", "Star Ruby": "스타 루비", "Eoten Heart": "에오텐 심장", "Elder Eoten Heart": "엘더 에오텐 심장",
    "Sandstone": "사암", "Slate": "점판암", "Schist": "편암", "Gneiss": "편마암", "Granite": "화강암", "Marble": "대리석",
    "Automaton": "자동인형 원석", "Automaton Knight": "자동인형 나이트 원석", "Automaton Bishop": "자동인형 비숍 원석",
    "Automaton Queen": "자동인형 여왕 원석", "Automaton Pawn - Fabled": "Fabled 자동인형 폰 원석",
    "Automaton Rook - Fabled": "Fabled 자동인형 룩 원석", "Ichor - Fossilised": "화석 이코르", "Ichor - Petrified": "석화 이코르",
}
# 위키에 획득처가 없는 재료 — 추천 칸에 † 를 붙인다
UNKNOWN_SRC = {"Hollow", "Hollow - Lesser", "Pellucidic", "Platinum", "Immured Metal", "Etherian"}


def ko(name):
    base = name.replace(" - Fabled", "")
    k = KO.get(name) or KO.get(base) or name
    if " - Fabled" in name and not k.startswith("Fabled"):
        k = "Fabled " + k
    return k


def num(v):
    try:
        return float(str(v).replace(",", "").strip())
    except ValueError:
        return None


def load_table(fname, kind=None):
    rows = []
    for t in json.load(open(os.path.join(DATA, fname), encoding="utf-8")):
        for r in t["rows"]:
            name = (r.get("Name") or "").strip()
            tier = num(r.get("Tier"))
            if not name or tier is None:
                continue
            bonus = {}
            for col, v in r.items():
                if kind and col in RAW_COLS[kind]:
                    continue
                key = STAT.get(col)
                x = num(v)
                if key and x:
                    bonus[key] = bonus.get(key, 0) + x
            flags = {c for c, v in r.items() if (v or "").strip() == "*"}
            rows.append({"name": name, "tier": int(tier), "type": (r.get("Type") or r.get("Subtype") or "").strip(),
                         "bonus": bonus, "flags": flags})
    return rows


PLANTS = load_table("wiki_plants.json", "plant")
MEATS = load_table("wiki_meats.json", "meat")
WOODS = load_table("wiki_woods.json")
ORES = load_table("wiki_ores.json")
GEMS = load_table("wiki_gems.json")
STONES = load_table("wiki_stones.json")
HIDES = load_table("wiki_hides.json")
RECIPES = json.load(open(os.path.join(DATA, "recipes.json"), encoding="utf-8"))

# ───────────────────────── 음식 재료 후보 ─────────────────────────
EDIBLE_TYPES = {"Berry", "Fruit", "Vegetable", "Mushroom", "Tuber"}  # «Raw Edible Plants» 로 추정
plants = [p for p in PLANTS if p["type"] not in ("Fibre", "Fiber", "Ichor", "Oil")]
meat_pool = [m for m in MEATS if m["type"] in ("Meat", "Insect")]
fish_pool = [m for m in MEATS if m["type"] == "Fish"]

FOOD_POOL = {
    "Raw Edible Plants": [p for p in plants if p["type"] in EDIBLE_TYPES],
    "Raw Berries": [p for p in plants if p["type"] == "Berry"],
    "Raw Fruit": [p for p in plants if p["type"] in ("Berry", "Fruit")],
    "Mushroom": [p for p in plants if p["type"] == "Mushroom"],
    "Potato": [p for p in plants if p["name"] == "Potato"],
    "Oats": [p for p in plants if p["name"] == "Oats"],
    "Coffee": [p for p in plants if p["name"] == "Coffee Cherry"],
    "Halite": [p for p in plants if p["name"].startswith("Halite")],
    "Flower": [p for p in plants if p["type"] == "Flower" and p["name"] != "Coffee Cherry"],
    "Spice": [p for p in plants if "Spice" in p["flags"]],
    "Oil": [p for p in plants if "Plant Oil" in p["flags"]],
    "Refined Flour": [p for p in plants if "Refined Flour" in p["flags"]],
    "Raw Meat": meat_pool,
    "Fabled Meat": [m for m in meat_pool if "Fabled" in m["name"]],
    "Raw Fish": fish_pool,
    "Meator Fruit": meat_pool + [p for p in plants if p["type"] in ("Berry", "Fruit")],
    "Gem": [g for g in GEMS if g["name"] != "Crown Glass"],
}
# 반제품: 칸 하나가 여러 재료로 만들어진다 (재료의 보너스가 그대로 넘어간다고 가정)
COMPOSITE = {
    "Dough": ["Refined Flour", "Oil"],
    "Broth": ["Oil", "Spice"],          # 뼈 1 은 고정(능력치 표 없음)
    "Marinade": ["Oil", "Spice"],
    "Aromatic": ["Flower", "Oil"],
    "Salad": ["Raw Edible Plants", "Raw Edible Plants", "Spice"],
    "Bread": ["Refined Flour", "Oil"],
}
SLOT_KO = {
    "Raw Edible Plants": "생식용 식물", "Raw Berries": "베리", "Raw Fruit": "과일", "Mushroom": "버섯", "Potato": "감자",
    "Oats": "귀리", "Coffee": "커피", "Halite": "암염", "Flower": "꽃", "Spice": "향신료", "Oil": "기름", "Refined Flour": "밀가루",
    "Raw Meat": "고기", "Fabled Meat": "Fabled 고기", "Raw Fish": "생선", "Dough": "반죽", "Broth": "육수", "Marinade": "마리네이드",
    "Aromatic": "향료", "Salad": "샐러드", "Bread": "빵", "Glass": "유리", "Gem": "보석", "Seed": "씨앗", "Bound Ichor": "바운드 이코르",
    "Meator Fruit": "고기 또는 과일",
}
FOOD_KO = {
    "Artisanal Loaf": "장인 빵", "Beef Wellington": "비프 웰링턴", "Black Pudding": "블랙 푸딩", "Bread": "빵",
    "Captain's Plate": "선장의 접시", "Catch of the Day": "오늘의 생선", "Coffee": "커피", "Coffee and Crumpets": "커피와 크럼핏",
    "Cured Meat": "절인 고기", "Dumpling": "덤플링", "Fish Cutlet": "생선 커틀릿", "Fish Fingers": "피시 핑거", "Gazpacho": "가스파초",
    "Grilled Fish": "구운 생선", "Hearty Stew": "하티 스튜", "Lunar Nectar": "루나 넥타", "Mixed Plants": "섞은 식물",
    "Nectar": "넥타", "Oatmeal": "오트밀", "Perfect Steak": "퍼펙트 스테이크", "Pie": "파이", "Pot Pie": "팟 파이",
    "Ritual Fabled Meat": "의식용 Fabled 고기", "Ritual Meat": "의식용 고기", "Roasted Berries": "구운 베리", "Roasted Meat": "구운 고기",
    "Roasted Seeds": "구운 씨앗", "Salad": "샐러드", "Sashimi": "사시미", "Spiced Latte": "스파이스 라테", "Spiced Tubers": "양념 감자",
    "Spring Rolls": "춘권", "Stew": "스튜", "Surf and Turf": "서프 앤 터프", "Tack": "건빵", "Tender Steak": "스테이크",
    "Vegetable Medley": "채소 모둠", "Wasna": "와스나",
}

# 음식 역할 → 가중치. 기본 버프에서 판단한다.
ROLE = {
    "health": {"HMax": 1, "HReg": 1, "Injury": .3, "Env": .2},
    "stamina": {"SMax": 1, "SReg": 1, "Speed": .3, "Env": .2},
    "both": {"HMax": 1, "HReg": .8, "SMax": 1, "SReg": .8},
    "combat": {"Crit": 1, "Magic": 1, "Melee": 1, "Ranged": 1, "HMax": .4},
}
ROLE_KO = {"health": "체력형", "stamina": "기력형", "both": "체력+기력", "combat": "전투형"}


def food_role(b):
    if any(k in b for k in ("MagicPower", "WeakPointDamage")):
        return "combat"
    h = (b.get("HealthMax", 0) / 350) + (b.get("HealthRegenRate", 0) / 500)
    s = (b.get("StaminaMax", 0) / 75) + (b.get("StaminaRegenRate", 0) / 9)
    if h and s and min(h, s) / max(h, s) > .35:
        return "both"
    return "health" if h >= s else "stamina"


def norm_max(pool):
    mx = {}
    for it in pool:
        for k, v in it["bonus"].items():
            mx[k] = max(mx.get(k, 0), v)
    return mx


ALL_FOOD = plants + meat_pool + fish_pool
FOOD_MAX = norm_max(ALL_FOOD)


def score(it, weights, mx):
    return sum(w * it["bonus"].get(k, 0) / mx[k] for k, w in weights.items() if mx.get(k))


def best(pool, stage, weights, mx):
    """단계(stage) 이하 티어 중 점수 최고. 같은 이름의 여러 티어는 단계에 가장 가까운 것만 본다."""
    by_name = {}
    for it in pool:
        if it["name"] in UNKNOWN_SRC:
            continue  # 어디서 구하는지 모르는 재료는 추천하지 않는다
        if it["tier"] <= stage:
            cur = by_name.get(it["name"])
            if cur is None or it["tier"] > cur["tier"]:
                by_name[it["name"]] = it
    cands = sorted(by_name.values(), key=lambda it: (score(it, weights, mx), it["tier"]), reverse=True)
    if not cands or score(cands[0], weights, mx) <= 0:
        return None
    return cands[0]


def top_stats(it, weights, n=2):
    ks = sorted(it["bonus"], key=lambda k: (weights.get(k, 0) > 0, it["bonus"][k] / (FOOD_MAX.get(k) or WMAX.get(k) or 1)), reverse=True)
    return [KO_STAT[k] for k in ks[:n]]


def label(it, weights=None):
    t = f'{ko(it["name"])}'
    if any(o["name"] == it["name"] and o["tier"] != it["tier"] for o in ALL_FOOD + WOODS + HIDES + ORES + GEMS):
        t += f' T{it["tier"]}'
    if it["name"] in UNKNOWN_SRC:
        t += "†"
    return t


def fill_slot(cat, stage, weights):
    """칸 하나를 채운다. 반제품이면 안쪽 재료를 고른다."""
    if cat in COMPOSITE:
        parts = [fill_slot(c, stage, weights) for c in COMPOSITE[cat]]
        inner = " + ".join(p for p in parts if p)
        return f'{SLOT_KO.get(cat, cat)}({inner})' if inner else SLOT_KO.get(cat, cat)
    pool = FOOD_POOL.get(cat)
    if not pool:
        return SLOT_KO.get(cat, cat)
    it = best(pool, stage, weights, FOOD_MAX)
    if not it:
        return SLOT_KO.get(cat, cat)
    return label(it, weights)


def food_rows():
    out = []
    foods = [r for r in RECIPES if r["kind"] == "food"]
    foods.sort(key=lambda r: (r["tier"] or 0, FOOD_KO.get(r["name"], r["name"])))
    for r in foods:
        role = food_role(r["base_stats"])
        w = ROLE[role]
        slots = r["slots"] or []
        if not any(s["category_or_item"] in FOOD_POOL or s["category_or_item"] in COMPOSITE for s in slots):
            continue  # 재료 선택지가 없는 음식(커피 1칸 등)은 뺀다
        cells = []
        for stage in range(1, 6):
            if stage < (r["tier"] or 1):
                cells.append(None)
                continue
            picks = []
            for s in slots:
                q = int(s.get("qty") or 1)
                p = fill_slot(s["category_or_item"], stage, w)
                if q == 1:
                    picks.append(p)
                elif q == 2:
                    picks += [p, p]
                else:
                    picks.append(f"{p}×{q}")
            cells.append(picks)
        # 같은 조합이 이어지면 «위와 같음»
        out.append({"name": r["name"], "tier": r["tier"], "role": role, "slots": slots, "cells": cells, "base": r["base_stats"]})
    return out


# ───────────────────────── 무기·도구 ─────────────────────────
# 레시피 칸 → 재료 계열
FAMILY = {}
for k in ["Ingot", "Alloy Ingot", "Etched Ingot", "Precious Metal Ingot", "Etched Alloy Ingot", "Blade", "Gilded Blade", "Shaft", "Guard",
          "Barrel", "Marksman Barrel", "Action", "Refined Action", "Fasteners", "Ornament", "Filigree", "Wire", "Reservoir", "Pick Head",
          "Axe Head", "Hammer Head", "Point", "Hardened Pick Head", "Martial Axe Head", "Reinforced Hammer Head", "Artisanal Pick Head",
          "Artisanal Axe Head", "Forged Handle", "Gears", "Metal Plate", "Masterwork Toolhead", "Masterwork Barrel", "Masterwork Action",
          "Masterwork Ornament", "Masterwork Sheath"]:
    FAMILY[k] = "metal"
for k in ["Milled Lumber", "Carved Wood", "Pole", "Hilt", "Stock", "Handle", "Log", "Masterwork Handle", "Masterwork Bowarms", "Bowarms"]:
    FAMILY[k] = "wood"
for k in ["Leather", "Reinforced Leather", "Straps", "Wrap", "Grip", "Hide", "Line", "Animal Fibre", "Masterwork Grip"]:
    FAMILY[k] = "hide"
for k in ["Cut Gem", "Gem"]:
    FAMILY[k] = "gem"
for k in ["Stone Block", "Counter Balance", "Carved Stone"]:
    FAMILY[k] = "stone"
FAM_KO = {"metal": "금속", "wood": "목재", "hide": "가죽", "gem": "보석", "stone": "돌"}
PRECIOUS_SLOTS = {"Precious Metal Ingot", "Gilded Blade"}
ALLOY_SLOTS = {"Alloy Ingot", "Etched Alloy Ingot", "Hardened Pick Head", "Martial Axe Head"}

# 크리처 전용 금속(자동인형·바운드 드롭)은 일반 채굴 재료가 아니라 뺀다
CREATURE_METAL = re.compile(r"Automaton|Bombardier|Bound Sentinel|Kyrosiphon|Sun Giant")
metals = [o for o in ORES if not CREATURE_METAL.search(o["name"])]
FAM_POOL = {
    "metal": metals,
    "wood": [w for w in WOODS if "Hybrid" not in w["name"] and "Crude" not in w["name"] and "Ichor" not in w["name"] and "Lacunus" not in w["name"]],
    "hide": HIDES,
    "gem": [g for g in GEMS if g["name"] not in ("Crown Glass",)],
    "stone": [s for s in STONES if "Crude" not in s["name"]],
}
WMAX = {}
for pool in FAM_POOL.values():
    for k, v in norm_max(pool).items():
        WMAX[k] = max(WMAX.get(k, 0), v)
FAM_MAX = {f: norm_max(p) for f, p in FAM_POOL.items()}

GOALS = {
    "melee": ("근접 무기", {"Melee": 1, "Crit": .5, "Dur": .15}),
    "crit": ("치명타형 (칼·검)", {"Crit": 1, "Melee": .6, "Stealth": .2}),
    "ranged": ("원거리 무기", {"Ranged": 1, "Crit": .5, "Dur": .1}),
    "magic": ("마법형 (주문)", {"Magic": 1, "SReg": .3, "SMax": .2}),
    "tool": ("채집 도구", {"Dur": 1, "Melee": .4, "Injury": .2}),
    "utility": ("이동·보조 (우산·랜턴)", {"SReg": 1, "Speed": .8, "SMax": .4, "HReg": .3}),
}
WEAPON_KO = [
    # (영문 키워드, 한국어, 목표)
    ("Sword", "검", "crit"), ("Dagger", "단검", "crit"), ("Hunting Knife", "사냥 칼", "crit"), ("Knife", "사냥 칼", "crit"),
    ("Maul", "메이스", "melee"), ("Hammer", "망치", "melee"), ("Sickle", "낫", "melee"),
    ("Axepick", "도끼곡괭이", "tool"), ("Wood Axe", "나무 도끼", "tool"), ("Axe", "나무 도끼", "tool"), ("Mining Pick", "채굴 곡괭이", "tool"),
    ("Pick", "채굴 곡괭이", "tool"), ("Climbing Picks", "등반 곡괭이", "tool"), ("Fishing Rod", "낚싯대", "tool"),
    ("Short Bow", "단궁", "ranged"), ("Longbow", "장궁", "ranged"), ("Slingbow", "슬링보우", "ranged"), ("Launcher", "런처", "ranged"),
    ("Revolver", "리볼버", "ranged"), ("Lancaster", "랭커스터", "ranged"), ("Porter Pistol", "포터 피스톨", "ranged"),
    ("Bolt-Action Rifle", "볼트액션 소총", "ranged"), ("Lever-Action Rifle", "레버액션 소총", "ranged"), ("Shotgun", "산탄총", "ranged"),
    ("Blunderbuss", "블런더버스", "ranged"), ("Throwing Knife Sheath", "투척 단검", "ranged"),
    ("Umbrella", "우산", "utility"), ("Lantern", "랜턴", "utility"),
]
GRADES = ["Simple", "Refined", "Rugged", "Ornate", "Dauntless", "Mystic", "Masterwork"]


def weapon_key(name):
    for en, k, goal in WEAPON_KO:
        if en in name:
            return k, goal
    return None, None


def grade_of(name):
    for g in GRADES:
        if name.startswith(g):
            return g
    return "Refined" if not name.startswith(("Makeshift",)) else None


def weapon_table():
    table = {}
    for r in RECIPES:
        if r["kind"] not in ("weapon", "tool") or not r.get("slots") or "Debug" in r["name"] or "Test" in r["name"]:
            continue
        k, goal = weapon_key(r["name"])
        g = grade_of(r["name"])
        if not k or not g or "Aristocratic" in r["name"] or "Pioneer" in r["name"]:
            continue
        fams = []
        for s in r["slots"]:
            f = FAMILY.get(s["category_or_item"])
            if f and f not in fams:
                fams.append(f)
        table.setdefault((k, goal), {})[g] = {"slots": r["slots"], "fams": fams, "tier": r["tier"]}
    return table


def fam_pick(fam, stage, weights, slot=None):
    pool = FAM_POOL[fam]
    if fam == "metal" and slot in PRECIOUS_SLOTS:
        pool = [m for m in pool if m["type"].lower().startswith("precious")]
    elif fam == "metal" and slot in ALLOY_SLOTS:
        pool = [m for m in pool if m["type"].lower().startswith("alloy")]
    return best(pool, stage, weights, FAM_MAX[fam])


# ───────────────────────── HTML ─────────────────────────
E = html.escape


def stat_line(it, weights):
    shown = [k for k in sorted(it["bonus"], key=lambda k: -weights.get(k, 0)) if weights.get(k, 0) > 0][:2]
    if not shown:
        shown = list(it["bonus"])[:1]
    return " · ".join(f'{KO_STAT[k]} {fmt(it["bonus"][k])}' for k in shown)


def fmt(v):
    return str(int(v)) if float(v).is_integer() else f"{v:g}"


def render():
    parts = []
    # 1) 음식
    parts.append('<div class="blk"><h3>음식 — 단계별 추천 재료</h3>')
    parts.append('<p class="prose">칸마다 그 음식의 역할(체력형·기력형·전투형)에 맞는 능력치를 가장 많이 주는 재료를 골랐습니다. '
                 '«단계»는 <b>쓸 수 있는 재료의 티어</b>입니다 — T1은 어베이언스에서 바로 구하는 재료, T4·T5는 후반 렐름·보스 재료입니다. '
                 '음식 티어보다 낮은 단계는 비워 두었습니다. 반죽·육수·향료처럼 다른 재료로 만드는 칸은 괄호 안에 그 재료를 적었습니다.</p>')
    parts.append('<div class="tw"><table class="rec"><thead><tr><th>음식</th><th>칸 구성</th><th>T1</th><th>T2</th><th>T3</th><th>T4</th><th>T5</th></tr></thead><tbody>')
    prev = None
    for f in food_rows():
        slots = " + ".join(f'{SLOT_KO.get(s["category_or_item"], s["category_or_item"])}'
                           f'{"×" + str(s["qty"]) if (s.get("qty") or 1) > 1 else ""}' for s in f["slots"])
        tds = []
        last = None
        for c in f["cells"]:
            if c is None:
                tds.append('<td class="na">–</td>')
                continue
            txt = " + ".join(c)
            if txt == last:
                tds.append('<td class="same">〃</td>')
            else:
                tds.append(f"<td>{E(txt)}</td>")
            last = txt
        nm = FOOD_KO.get(f["name"], f["name"])
        parts.append(f'<tr class="s"><td>{E(nm)} <span class="en">{E(f["name"])}</span><br><span class="bdg t">T{f["tier"]} · {ROLE_KO[f["role"]]}</span></td>'
                     f'<td>{E(slots)}</td>{"".join(tds)}</tr>')
    parts.append("</tbody></table></div>")
    # 특수 버프 재료
    parts.append('<h4 class="prose">특수 버프를 노릴 때 바꿔 넣을 재료</h4>')
    parts.append('<p class="prose">위 표는 음식 본래 역할 기준입니다. 고기·생선·식물 칸에 아래 재료를 넣으면 그 능력치가 음식에 붙습니다.</p>')
    parts.append('<div class="tw"><table><thead><tr><th>노리는 능력치</th><th>식물</th><th>고기</th><th>생선</th></tr></thead><tbody>')
    for key in ["Melee", "Ranged", "Magic", "Crit", "Stealth", "Speed", "Env", "Weight", "Injury"]:
        w = {key: 1}
        cells = []
        for pool in (plants, meat_pool, fish_pool):
            ranked = {}
            for it in pool:
                v = it["bonus"].get(key)
                if v and (it["name"] not in ranked or it["tier"] > ranked[it["name"]]["tier"]):
                    ranked[it["name"]] = it
            items = sorted(ranked.values(), key=lambda it: -it["bonus"][key])[:3]
            cells.append(", ".join(f'{ko(it["name"])} (T{it["tier"]}, {fmt(it["bonus"][key])})' for it in items) or "–")
        parts.append(f'<tr class="s"><td>{KO_STAT[key]}</td>' + "".join(f"<td>{E(c)}</td>" for c in cells) + "</tr>")
    parts.append("</tbody></table></div></div>")

    # 2) 무기: 목표 × 단계 × 재료 계열
    parts.append('<div class="blk"><h3>무기·도구 — 단계별 추천 재료</h3>')
    parts.append('<p class="prose">무기는 부품(칼날·손잡이·총열…)을 거쳐 결국 <b>금속·목재·가죽·보석·돌</b> 다섯 계열의 재료로 만들어집니다. '
                 '아래 첫 표에서 내 무기의 목표를 찾고, 그 목표 줄에서 지금 구할 수 있는 티어의 재료를 쓰세요. '
                 '귀금속 칸(도금 칼날·귀금속 주괴)과 합금 칸(경화 곡괭이 머리 등)은 따로 골랐습니다.</p>')
    parts.append('<div class="tw"><table class="rec"><thead><tr><th>목표</th><th>재료</th><th>T1</th><th>T2</th><th>T3</th><th>T4</th><th>T5</th></tr></thead><tbody>')
    for gk, (gko, w) in GOALS.items():
        lines = []  # (이름, [단계별 재료])
        for fam in ["metal", "wood", "hide", "gem", "stone"]:
            picks = [fam_pick(fam, stage, w) for stage in range(1, 6)]
            if any(picks):
                lines.append((FAM_KO[fam], picks))
        if gk in ("melee", "crit", "tool"):
            picks = [fam_pick("metal", stage, w, slot="Precious Metal Ingot") for stage in range(1, 6)]
            if any(picks):
                lines.append(("귀금속 칸", picks))
        for i, (fname, picks) in enumerate(lines):
            rows = []
            last = None
            for it in picks:
                if not it:
                    rows.append('<td class="na">–</td>')
                    last = None
                    continue
                txt = label(it, w)
                if txt == last:
                    rows.append('<td class="same">〃</td>')
                else:
                    rows.append(f'<td>{E(txt)}<br><span class="en">{E(stat_line(it, w))}</span></td>')
                last = txt
            # rowspan 은 검색으로 첫 줄이 숨으면 표가 깨져서, 목표 이름을 줄마다 넣고 이어지는 줄은 흐리게
            head = f'<td>{E(gko)}</td>' if i == 0 else f'<td class="rep">{E(gko)}</td>'
            parts.append(f'<tr class="s goal-{gk}">{head}<td>{fname}</td>{"".join(rows)}</tr>')
    parts.append("</tbody></table></div>")
    parts.append('<p class="prose">수치가 더 높지만 위키에 획득처가 없어 추천에서 뺀 재료: '
                 '<b>펠루시딕</b>(근접 8~14%), <b>할로우·레서 할로우</b>(치명타·은신), <b>백금</b>(내구 50·마법 10%), '
                 '<b>이뮤어드 금속</b>(내구 40·근접 4%), <b>에테리안</b>(마법 4%). 손에 넣었다면 같은 목표 줄의 재료 대신 써도 됩니다. '
                 '«자동인형 … 원석»은 자동인형 계열 크리처를 곡괭이로 분해해서 얻는 보석 재료입니다. '
                 '귀금속 칸이 «–»인 단계는 그 목표에 도움 되는 귀금속이 없다는 뜻이니 가장 구하기 쉬운 구리를 넣으면 됩니다.</p>')

    # 무기별 칸 구성
    parts.append('<h4 class="prose">무기별 목표와 등급마다 들어가는 재료 계열</h4>')
    parts.append('<div class="tw"><table><thead><tr><th>무기</th><th>목표</th>' + "".join(f"<th>{g}</th>" for g in GRADES) + "</tr></thead><tbody>")
    wt = weapon_table()
    order = {k: i for i, (_, k, _) in enumerate(WEAPON_KO)}
    for (k, goal), grades in sorted(wt.items(), key=lambda x: order.get(x[0][0], 99)):
        tds = []
        for g in GRADES:
            info = grades.get(g)
            if not info:
                tds.append('<td class="na">–</td>')
            else:
                tds.append("<td>" + E("·".join(FAM_KO[f] for f in info["fams"]) or "–") + "</td>")
        parts.append(f'<tr class="s"><td>{E(k)}</td><td>{E(GOALS[goal][0])}</td>{"".join(tds)}</tr>')
    parts.append("</tbody></table></div></div>")
    return "\n".join(parts)


def main():
    frag = render()
    src = open(INDEX, encoding="utf-8").read()
    start, end = "<!--REC:START-->", "<!--REC:END-->"
    if start not in src:
        sys.exit("index.html 에 REC 표식이 없습니다")
    new = src[: src.index(start) + len(start)] + "\n" + frag + "\n" + src[src.index(end):]
    open(INDEX, "w", encoding="utf-8", newline="\n").write(new)
    print("ok", len(frag), "chars")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--print":
        print(render())
    else:
        main()
