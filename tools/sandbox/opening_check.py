#!/usr/bin/env python3
"""开局.json 的汇总与自检。只用标准库，在仓库根目录运行。

  python3 tools/sandbox/opening_check.py          核对引用、行程、总量与知情
  python3 tools/sandbox/opening_check.py --写     从别的 JSON 重算快照、在途与传播表，写回
  python3 tools/sandbox/opening_check.py --表     打印快照、在途与日程
  python3 tools/sandbox/opening_check.py --问 古渡 王都   查两地各种走法与接力
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import climate
import geo
import ledger

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "world/沙盘"
DATA = DOC / "数据"
PATH = DATA / "开局.json"
load = lambda n: json.loads((DATA / f"{n}.json").read_text(encoding="utf-8"))
O = load("开局")
SRC = {n + ".json": load(n) for n in ("锚点", "天时", "营造", "势力", "人物", "族群", "往事", "群体")}
F, H = SRC["势力.json"], SRC["人物.json"]
MODES = ("急递", "批文", "良马", "商队", "军队", "举族迁徙", "独行")
SOUTH = {"蛮荒北境", "大河流域", "天镜湖区", "蛮荒沿海", "南方大荒"}
NOW = -30 * 360
bad = 0


def ok(name, cond, note=""):
    global bad
    bad += not cond
    print("[通过]" if cond else "[不符]", name + (f"：{note}" if note else ""))


def each(name, items):
    """items 为 (是否通过, 说明)。只列出不通过的。"""
    wrong = [n for c, n in items if not c]
    ok(f"{name}（{len(items)} 项）", not wrong, "；".join(map(str, wrong[:6])))


def day(d):
    """纪年日折成一个整数，T-30 正月初一为 -10800。"""
    return d["T"] * 360 + (d["月"] - 1) * 30 + d["日"] - 1


def date(n):
    t, r = divmod(int(n), 360)
    return {"T": t, "月": r // 30 + 1, "日": r % 30 + 1}


say = lambda d: f"T{d['T']:+d} {d['月']}月{d['日']}日"

# ---------- 汇总 ----------
ROWS = {r["T"]: r for r in climate.simulate()}


def total(path):
    k = path.split("/", 1)[1]
    if k.startswith("元日粮/"):
        return new_year(k.split("/")[1])
    side = lambda s: round(sum(f["军力"]["常备_万"] for f in F["势力"] if f["边"] == s), 1)
    b = SRC["营造.json"]
    return {"去年丰水位": lambda: round(ROWS[-31]["丰水位"], 2), "前年丰水位": lambda: round(ROWS[-32]["丰水位"], 2),
            "人族常备": lambda: round(side("人族") + F["势力"][0]["驻川禁军_万"], 1), "蛮荒常备": lambda: side("蛮荒"),
            "额派合计": lambda: sum(b["守城赋"]["额派_万两"].values()),
            "空额": lambda: b["全城漏银_万两"]["守军空额"] * 10000 // 70 // 100 * 100}[k]()


def new_year(who):
    """元日存粮，万石。五月数加四个月口粮。who 是营造.json 的地名，或势力 id。"""
    g = SRC["营造.json"]["存粮"]
    row = next((x for x in g["表"] if x["地"] == who), None)
    f = next((x for x in F["势力"] if x["id"] == who), None)
    may, folk = (row["存_万石"], row["人口_万"]) if row else (f["钱粮"]["存粮_万石"], f["人口_万"])
    return round(may + folk * g["人均年_石"] * 4 / 12)


def dry(draws=()):
    """一次引水改动的结果：湖面丰水期哪年落到坎下，上津哪年全年无水，头一段连干到哪年，T-17 至 T+0 共干几年。"""
    rows = [x for x in climate.simulate(draws=draws) if -30 <= x["T"] <= 0]
    gone = [x["T"] for x in rows if x["上津月数"] == 0]
    end = gone[0] if gone else None
    while end is not None and end + 1 in gone:
        end += 1
    return {"低于坎_T": next((x["T"] for x in rows if x["丰水位"] < 0), None), "上津全年无水_T": gone[0] if gone else None,
            "头一段干到_T": end, "无水年数": len([t for t in gone if t >= -17])}


def look(path):
    """照「文件/键/列表里的 键=值」取数。算/ 开头的由 total 汇总。"""
    if path.startswith("算/"):
        return total(path)
    parts = path.split("/")
    if parts[0] == "营造账":
        return wall()
    cur = SRC[parts[0]]
    for p in parts[1:]:
        if isinstance(cur, list):
            k, v = p.split("=", 1)
            cur = next(x for x in cur if str(x.get(k)) == v)
        else:
            cur = cur[p]
    return cur


def wall():
    """在墙砖数：各城段砌满所需逐段加出，减去尚欠。锚点的五十七万八千是取整数，不用。"""
    return round(ledger.theory_total()) - sum(x["尚欠砖"] for x in SRC["营造.json"]["城段"])


# ---------- 行程 ----------
south = lambda i: geo.P[i]["归属"] in SOUTH


def leg(a, b, mode, month=None):
    """返回 (日数, 公里, 沿途)，走不通为 None。"""
    if a == b:
        return 0, 0, (a,)
    if mode == "羽信":
        r = geo.route(a, b, "良马") if south(a) and south(b) else None
        return r and (r[1] / 200, r[1], r[2])
    r = geo.route(a, b, mode, month)
    return r and (r[0], r[1], r[2])


def table(places, mode, month=None):
    return [[(lambda r: r and round(r[0], 1) if r else None)(leg(a, b, mode, month)) for b in places] for a in places]


def relay(places, month):
    """各走法接力。每换一手一日，不走猴儿道。"""
    n = len(places)
    best = [[0 if i == j else 1e9 for j in range(n)] for i in range(n)]
    for i, a in enumerate(places):
        for j, b in enumerate(places):
            for m in ("急递", "良马", "独行", "羽信", "商旅"):
                r = leg(a, b, m, month)
                if r and "hou-er-dao" not in r[2] and i != j:
                    best[i][j] = min(best[i][j], r[0])
    for k in range(n):
        for i in range(n):
            for j in range(n):
                if k not in (i, j):
                    best[i][j] = min(best[i][j], best[i][k] + best[k][j] + 1)
    return [[round(x, 1) if x < 1e8 else None for x in row] for row in best]


def travel(x):
    r = leg(x["起"], x["止"], x["走法"], x["动身"]["月"])
    if not r:
        return None
    start = day(x["动身"])
    gone, path = NOW - start, r[2]
    parts = [leg(a, b, x["走法"], x["动身"]["月"])[0] for a, b in zip(path, path[1:])]
    scale, acc, at = r[0] / sum(parts), 0, None
    for a, b, d in zip(path, path[1:], parts):
        if acc <= gone < acc + d * scale:
            at = [a, b]
        acc += d * scale
    return {"全程_日": round(r[0], 1), "公里": round(r[1]), "已走_日": gone, "还差_日": round(r[0] - gone, 1),
            "眼下在": at, "到达": date(-(-(start + r[0]) // 1))}


def sitting(x, d):
    """列席人 x 赴 d 日的会：会前一日到，会后次日回。日数进一。走不通为 None。"""
    n = day(d)
    r = leg(x["自"], x["_地"], x["走法"], date(n - 1)["月"])
    if not r:
        return None
    k = int(-(-r[0] // 1))
    return {"会日": dict(d), "全程_日": round(r[0], 1), "动身": date(n - 1 - k), "到": date(n - 1), "归": date(n + 1 + k)}


def seats(x):
    """一条会期里各人的行程。"""
    return [[sitting({**p, "_地": x["地"]}, d) for d in x["会"]["各场"]] for p in x["会"]["行程"]]


def landing():
    """头一批新砖到码头的日子：开工日起，照一砖日历数到水路走完。"""
    start = next(x for x in O["日程"] if x["id"] == "kai-gong")["日"]
    return date(day(start) + next(x for x in SRC["营造.json"]["一砖日历"] if x["事"].startswith("水路"))["止"] - 1)


def spread():
    places = O["传播"]["地点"]
    out = {m: table(places, m) for m in MODES}
    out |= {"商旅_正月": table(places, "商旅", 1), "商旅_五月": table(places, "商旅", 5), "羽信": table(places, "羽信"),
            "接力_正月": relay(places, 1), "接力_五月": relay(places, 5)}
    return out


def dump(o):
    """缩进一格，数字行不折。"""
    s = json.dumps(o, ensure_ascii=False, indent=1)
    return re.sub(r"\[\s*((?:null|-?[\d.]+)(?:,\s*(?:null|-?[\d.]+))+)\s*\]", lambda m: "[" + re.sub(r"\s+", " ", m[1]) + "]", s) + "\n"


def write():
    for q in O["快照"]:
        q["值"] = look(q["引"])
    for x in O["在途"]:
        x["算得"] = travel(x)
    for x in next(n for n in O["关键节点"] if n["id"] == "duan-liu")["试算"]:
        x["得"] = dry((tuple(x["引水"]),))
    for x in O["日程"]:
        if "会" in x:
            for p, got in zip(x["会"]["行程"], seats(x)):
                p["算得"] = got
    next(x for x in O["日程"] if x["id"] == "zhuan-dao")["日"] = landing()
    O["传播"]["各走法"] = spread()
    s = ledger.schedule()
    O["萧家案包"]["时日"] = {"引": "ledger.schedule()", "窗_日": [round(v, 1) for v in s["窗"]], "后队窗_km": [round(v) for v in s["后队窗"]],
                          "默认再攻_日": round(s["再攻"], 1)}
    PATH.write_text(dump(O), encoding="utf-8")
    print("已写", PATH.relative_to(ROOT))


# ---------- 自检 ----------
def check():
    people = {p["id"]: p for p in H["人物"]}
    heads = {x["id"]: x for x in F["首领"]}
    powers = {f["id"] for f in F["势力"]} | {x["id"] for x in H["补充势力"]["表"]}
    groups = {g["id"] for g in H["群体"]} | {g["id"] for g in SRC["群体.json"]["群体"]} | {f + "-chaoting" for f in powers}
    who = set(people) | set(heads) | powers | groups
    aware = who | {"公开", "裁定者"}
    hidden = {}
    for q in F["隐秘"]:
        hidden.setdefault(q["id"], set()).update(q["知情"])
    for p in H["人物"]:
        for q in p["秘密"]:
            hidden.setdefault(q["id"], set()).update(q["知情"])
    alias = {x["别名id"]: x["id"] for x in F["首领"] if "别名id" in x}
    for ks in hidden.values():
        ks |= {alias[k] for k in ks if k in alias}

    # 一　引用
    rows = O["正在办"] + O["日程"] + O["小场景"]
    each("地点都在地点.json", [(i in geo.P, i) for i in [x["地"] for x in rows] + [x[k] for x in O["在途"] for k in ("起", "止")] + O["传播"]["地点"]])
    each("人与势力都有其人", [(i in who, i) for x in rows + O["三年以外先要备的"] for i in x["人"]] +
         [(i in who, i) for x in O["在途"] for i in x["给谁"]] + [(x["方"] in powers, x["方"]) for x in O["正在办"]])
    allk = O["快照"] + O["正在办"] + O["在途"] + O["日程"] + O["三年以外先要备的"] + O["关键节点"]
    name = lambda x: x.get("项") or x.get("名") or x["事"]
    each("条条标了知情，id 都认得", [(bool(x.get("知情")) and set(x["知情"]) <= aware, name(x)) for x in allk])
    each("在途、日程、节点的 id 不重", [(len({x["id"] for x in O[k]}) == len(O[k]), k) for k in ("在途", "日程", "关键节点")])
    each("人在自己该在的地方", [(people[i]["所在"] == x["地"], f"{i} 在 {people[i]['所在']}") for x in O["小场景"] for i in x["人"] if i in people])

    # 二　总量
    each("快照的数与来源相同", [(q.get("值") == look(q["引"]), f"{q['项']} {q.get('值')} / {look(q['引'])}") for q in O["快照"]])
    a = SRC["锚点.json"]["人口"]
    ok("人口分项合得上", sum(f["人口_万"] for f in F["势力"]) == a["人族"]["值"] + a["蛮荒"]["值"])
    b = SRC["营造.json"]
    ok("存砖分段合得上", sum(x["存砖"] for x in b["城段"]) + b["后营"]["北仓存砖"] == SRC["锚点.json"]["长城"]["存砖"]["值"])
    ok("空额与名册说明相合", str(total("算/空额")) in "4800" and "四千八百" in b["全城漏银_万两"]["说明"])
    each("存粮写明是哪天的数", [("时点" in q, q["项"]) for q in O["快照"] if "存粮/表" in q["引"] or "元日粮" in q["引"]])
    may = {"蛮荒北境": ["qu-guo", "li-guo", "cang-guo", "ting-guo", "gukou-zhubu"], "北方诸国": ["jun-guo", "huan-guo", "cheng-guo", "shuo-guo", "ming-guo"]}
    ok("各家元日存粮合得上总数", all(abs(sum(map(new_year, v)) - new_year(k)) <= 3 for k, v in may.items()))

    now = [(x["起"], x["预计止"], x) for x in O["正在办"]]
    each("正在办的都写了起止，未定的写了再问的日子", [(day(a) <= NOW and ((b == "未定" and "再问" in x and day(x["再问"]) > NOW) or (b != "未定" and day(b) >= NOW)) and x.get("止") == b, x["事"][:16]) for a, b, x in now])

    # 三　行程
    for x in O["在途"]:
        x["_"] = travel(x)
    each("在途的都走得通", [(x["_"] is not None, x["名"]) for x in O["在途"]])
    each("元日那天都还在路上", [(day(x["动身"]) < NOW and x["_"]["还差_日"] > 0 and x["_"]["眼下在"], x["名"]) for x in O["在途"]])
    each("在途日数与重算相同", [(x.get("算得") == x["_"], x["名"]) for x in O["在途"]])
    fresh = spread()
    ok("传播表与重算相同", O["传播"].get("各走法") == json.loads(json.dumps(fresh)))
    idx = {p: i for i, p in enumerate(O["传播"]["地点"])}
    cell = lambda t, m, n: t[idx[m]][idx[n]]
    ok("急递与锚点相合", abs(cell(fresh["急递"], "zhong-cheng", "wang-du") - 1943 / 300) < .1)
    ok("接力不慢于单走商旅", all(r is None or s is None or r <= s + .05 for x, y in zip(fresh["接力_正月"], fresh["商旅_正月"]) for r, s in zip(x, y)))
    far = cell(fresh["接力_正月"], "jiu-du", "wang-du")
    ok("湖口报到王都，接力不慢于势力.json 的 72 日太多，也不快过七成", 50 <= far <= 72, f"处处有人接手 {far} 日，沿商路转手 72 日")

    # 四　日程
    each("日子合历法，都在头三年", [(1 <= x["日"]["月"] <= 12 and 1 <= x["日"]["日"] <= 30 and -30 <= x["日"]["T"] <= -28, x["id"]) for x in O["日程"]])
    each("起止不倒", [(day(x["日"]) <= day(x["止"]), x["id"]) for x in O["日程"] if "止" in x])
    sky = {y["T"]: y for y in SRC["天时.json"]["逐年"]}
    each("天时几条与底表相合，且只归裁定者", [(x["天时"] in (sky[x["日"]["T"]]["牧民到山口南坡"], sky[x["日"]["T"]]["上津"]) and x["知情"] == ["裁定者"], x["id"])
                                     for x in O["日程"] if "天时" in x])
    term = lambda i: next(x for x in O["日程"] if x["id"] == i)
    ok("在位满三年从即位日算", day(term("zai-wei-san-nian")["日"]) == day(O["即位消息"]["日"]) + 3 * 360)
    late = next(x for x in O["在途"] if x["id"] == "shang-jin-shuichi")["_"]["到达"]
    ok("水会年会在上津来信之后", day(late) < day(term("shui-hui")["日"]), say(late))
    book = b["季账"]
    due = next(x for x in O["在途"] if x["id"] == "kaigong-yin")["数目_万两"]
    ok("工料银的数目写进了季账的说明", due == 383 and "三百八十三万两" in book["收_说明"]["中原"], due)
    boat = next(x for x in O["在途"] if x["id"] == "liang-mai")
    ok("抵赋米船的石数合季账春季进粮", boat["数目_万石"] == next(x for x in book["粮_万石"]["季"] if x["季"] == "春")["其中抵赋"], boat["数目_万石"])
    silver = next(x for x in O["在途"] if x["id"] == "kaigong-yin")["_"]["到达"]
    ok("开工银照旧例赶不上二月初一也只差几日", 0 <= day(silver) - day(term("kai-gong")["日"]) <= 5, say(silver))

    ok("头一批新砖到岸合一砖日历", term("zhuan-dao")["日"] == landing(), say(landing()))
    crop = {(g["id"], r["月"]) for g in F["收成日历"]["表"] for r in g["进"]}
    ok("正月到四月各地没有收成，元日存粮的推法成立", min(m for _, m in crop) >= 5)
    for i, m, ids in (("mai-shou-zhongyuan", 5, ["yan-chao"]), ("mai-shou-beifang", 6, ["jun-guo", "huan-guo"]), ("chun-mai", 7, ["jun-guo", "shuo-guo"]), ("qiu-liang", 8, ["jun-guo"])):
        ok(f"{term(i)['事']}合收成日历", term(i)["日"]["月"] == m and all((f, m) in crop for f in ids))
    meet = [x for x in O["日程"] if "会" in x]
    ok("该有行程的会期都写了", {x["id"] for x in meet} >= {x["id"] for x in O["日程"] if re.match("城议|水会年会", x["事"])})
    walk = []
    for x in meet:
        c = x["会"]
        go, off = {p["人"]: p for p in c["行程"]}, {p["人"] for p in c["缺席"]}
        walk += [(day(c["各场"][0]) == day(x["日"]), f"{x['id']} 头一场不是日程那天")]
        walk += [(i in go or people[i]["所在"] == x["地"], f"{i} 不住当地，又没有行程") for i in x["人"]]
        walk += [(i in x["人"] and i not in off and people[i]["所在"] == p["自"], f"{i} 的行程同名单或住处不合") for i, p in go.items()]
        walk += [(i not in x["人"], f"{i} 既列席又缺席") for i in off]
        for (i, p), trips in zip(go.items(), seats(x)):
            walk.append((all(trips) and p.get("算得") == trips, f"{i} 的行程与重算不同，或走不通"))
            if all(trips):
                # 元日那场是已走完的去程，其余各场须从元日以后动身，且上一场已经到家
                walk += [(day(t["会日"]) == NOW or day(t["动身"]) >= NOW, f"{i} 要在元日以前动身才赶得上") for t in trips]
                walk += [(day(a["归"]) <= day(b["动身"]), f"{i} 上一场还没到家") for a, b in zip(trips, trips[1:])]
        for p in c["缺席"]:
            ride = next((w for w in O["在途"] if w["id"] == p.get("随")), None)
            walk.append((bool(p.get("缘由")) and bool(p.get("代")) and (not ride or (ride["止"] == x["地"] and day(ride["_"]["到达"]) < day(x["日"]))), f"{p['人']} 缺席，代的人没写清或赶不到"))
    each("会期列席的人，行程都算得通", walk)
    council = next(x for x in O["日程"] if x["id"] == "cheng-yi")
    ok("城议二十一席列满", len(council["人"]) == 21 and set(council["人"]) == set(next(g for g in H["群体"] if g["id"] == "cheng-yi")["册中成员"]), len(council["人"]))

    # 五　节点
    seen = []
    for n in O["关键节点"]:
        for c in n["出处"]:
            f = DOC / c["文件"]
            seen.append((f.exists() and c["原句"] in f.read_text(encoding="utf-8").replace("**", ""), f"{n['名']}：{c['原句'][:14]}"))
    each("节点引的原句在原稿里", seen)
    each("节点写明了不成立怎样办", [(bool(n["前提不成立时"]) and n["知情"] == ["裁定者"], n["名"]) for n in O["关键节点"]])
    t = SRC["锚点.json"]["纪年"]
    at = {n["id"]: n["T"] for n in O["关键节点"]}
    ok("节点年份合锚点", at["qi-dong"] == t["启动"]["值"] and at["duan-liu"] == t["断流"]["值"] and at["duo-kui"] == t["夺魁"]["值"] and at["deng-jing"] == t["登境"]["值"])
    base = dry()
    ok("无人改动时，湖面落坎与上津无水都在 T-17", base["低于坎_T"] == base["上津全年无水_T"] == -17, f"此后到 T+0 共干 {base['无水年数']} 年")
    probe = next(n for n in O["关键节点"] if n["id"] == "duan-liu")["试算"]
    each("停渠试算两个口径都与水账相同", [(dry((tuple(x["引水"]),)) == x.get("得"), f"{x['做法']} 得 {dry((tuple(x['引水']),))}") for x in probe])
    fixed = []
    for n in O["关键节点"]:
        for c in n["出处"] if n["身份"] == "已定方向" else ():
            t = (DOC / c["文件"]).read_text(encoding="utf-8")
            head = re.findall(r"^(?:#+ |\*\*)(已定方向|工作稿|待定|沙盘定案)", t[:t.find(c["原句"])] if c["原句"] in t else "", re.M)
            fixed.append((head[-1:] == ["已定方向"], f"{n['名']}：{c['原句'][:14]} 在{(head or ['无标题处'])[-1]}"))
        if n["身份"] == "工作稿":
            fixed.append((not n["作者定死"], f"{n['名']} 是工作稿，却写了定死的"))
    each("标已定方向的，原句确在已定方向之下", fixed)
    case, plan = O["萧家案包"], ledger.schedule()
    ok("案包没有启用，时日与营造账相同", case["状态"] == "未启用" and case["时日"].get("窗_日") == [round(v, 1) for v in plan["窗"]]
       and case["时日"].get("后队窗_km") == [round(v) for v in plan["后队窗"]])
    keep = b["底存"]["每谷"]
    gorge = [x for x in b["城段"] if x["类"] == "重墙"]
    ok("启动时存砖那一条确实不成立", not (b["后营"]["北仓存砖"] == 0 and b["后营"]["北仓存精石"] == 0 and all(x["存砖"] <= keep for x in gorge))
       and not next(x for x in case["物理条件"] if x["id"] == "bei-cang-kong")["启动时成立"])
    # 小说线的日子放得进那一年的天时
    novel = case["小说线"]; zero = day(novel["第零日"]); sky = SRC["天时.json"]["旬天气"]["逐年"]
    def xun(region, n):
        d = date(zero + n)
        return sky[region][str(d["T"])][(d["月"] - 1) * 3 + (d["日"] - 1) // 10]
    ok("小说线：开砌到试力毕，山口没有汛旬", all(xun("山口", n) != "汛" for n in range(novel["开砌_日"], novel["西段试力毕_日"] + 1)))
    ok("小说线：砖船离石码头到西码头，川里都是平旬，西渠不在旱季", all(xun("白芦川", n) == "平" and 2 <= date(zero + n)["月"] <= 9 for n in range(-4, 18)))
    ok("小说线：破口那夜入夜无月", 16 <= date(zero + novel["另一谷受攻_日"])["日"] <= 24)
    after = novel["其后"]
    ok("小说线：刻字三日三夜在平旬，先刻字后处决", after["收笔_日"] - after["起笔_日"] == 3 and all(xun("山口", n) == "平" for n in range(after["起笔_日"], after["收笔_日"] + 3))
       and novel["西段再攻_日"] < after["清查令到城_日"] < after["调砖一节审结_日"] < after["核文到城_日"] < after["起笔_日"] < after["萧父处决_日"])
    said = (ROOT / "world/沙盘/营造钱粮.md").read_text(encoding="utf-8") + (DOC / "开局.md").read_text(encoding="utf-8")
    ok("小说线：第零日各处写法相同", said.count("T+20 七月廿四") == 2 and (novel["第零日"]["月"], novel["第零日"]["日"]) == (7, 24))
    ok("案包条件六加六", len(case["物理条件"]) == len(case["人事条件"]) == 6)
    ok("物理条件启动时一条都不成立", not any(x["启动时成立"] for x in case["物理条件"]))

    # 六　知情
    each("带秘密的条目没有多告诉人", [(set(x["知情"]) - {"裁定者"} <= hidden[x["秘密"]] | who_ok(x), f"{name(x)}：{set(x['知情']) - hidden[x['秘密']]}")
                              for x in allk if "秘密" in x])
    sealed = re.compile(r"天时\.json/逐年/T=-30/|人口/(人族|蛮荒|大河流域)/|修行者/(人族|蛮荒)剑仙/|算/(人族|蛮荒)常备|存粮/表/|元日粮/(蛮荒北境|北方诸国)|墙中未查出的空砖")
    each("今年的天时与两边总数只归裁定者", [(q["知情"] == ["裁定者"], q["项"]) for q in O["快照"] if sealed.search(q["引"])])
    ban = O["只归裁定者的词"]
    text = lambda x: json.dumps({k: v for k, v in x.items() if k not in ("引", "依据")}, ensure_ascii=False)
    ahead = re.compile(r"(今年|明年)[^\"]{0,40}(水位|收成|牛群|旱季|断水)|(水位|收成|牛群|旱季|断水)[^\"]{0,20}(今年|明年)")
    each("给人物看的条目没有写进将来", [(not any(w in text(x) for w in ban + (O["条目禁写的词"] if "引" not in x else [])) and not ahead.search(text(x)), name(x)) for x in allk + O["小场景"] if x.get("知情") != ["裁定者"]])
    told = lambda p: " ".join(k["事"] for k in p["知道"]) + " ".join(r["性质"] for r in p["关系"])
    each("人物的「知道」里没有将来", [(not any(w in told(p) for w in ban) and all(k["得知_T"] <= -30 for k in p["知道"]), p["id"]) for p in H["人物"]])
    limits = [(set(q["知情"]), q["关键词"], q["id"]) for q in H["受限消息"]]
    each("受限的事没有落到旁人手里", [(p["id"] in ks or p["势力"] in ks, f"{p['id']}：{i}") for p in H["人物"] for ks, ws, i in limits
                              if any(w in told(p) for w in ws)])
    news = O["即位消息"]
    gap = NOW - day(news["日"])
    places = O["传播"]["地点"] + sorted({p["所在"] for p in H["人物"]} - set(O["传播"]["地点"]))
    row = relay(places, 12)[places.index(news["起"])]
    heard = {p: d for p, d in zip(places, row) if d is not None and d <= gap}
    each("知道新君即位的人，消息都已走到", [(p["所在"] in heard, f"{p['姓名']}在{p['所在']}，要 {row[places.index(p['所在'])]} 日")
                                 for p in H["人物"] if any(w in told(p) for w in news["关键词"])])
    ship = next(x for x in O["在途"] if x["id"] == "xunren-xin")["_"]["到达"]
    ok("北边换天子的话，元日还没有随船到山南", day(ship) > NOW and not any(any(w in told(p) for w in news["关键词"]) for p in H["人物"] if south(p["所在"])),
       f"岬南 {say(ship)}")
    each("收信人还不知道信里的事", [(not (x["id"].startswith("xinjun") and any(w in told(people[i]) for w in news["关键词"])), x["名"])
                             for x in O["在途"] for i in x["给谁"] if i in people])

    # 七　正文
    doc = (DOC / "开局.md")
    if doc.exists():
        s = doc.read_text(encoding="utf-8")
        n = len(re.findall(r"[\u3400-\u9fff\U00020000-\U0002ffff]", s))
        ok("正文不过四千五百汉字", n <= 4500, n)
        part = lambda a, b: s[s.index(a):s.index(b)] if a in s and b in s else ""
        snap = "\n".join(l for l in part("## 二", "### 各方手上").splitlines() if l.startswith("|"))
        rest, said = snap, []
        for q in O["快照"]:
            if "正文" in q:
                w, v = q["正文"], round(q["值"] / q["正文"]["除"], q["正文"]["位"])
                want = w["句"].format(f"{v:,.{max(w['位'], 0)}f}")
                said.append((want in snap, want))
                rest = rest.replace(want, "")
        rest = [x for x in re.findall(r"\d[\d,.]*", re.sub(r"T[-+]\d+", "", rest))]
        each("正文快照的数与 JSON 相同", said + [(not rest, f"多出没有来源的数 {rest}")])
        rows4 = {m[2]: (int(m[1]), m[3]) for m in re.finditer(r"^\| [^|]*?T([-+]\d+)[^|]*\| \[([^\]]+)\]\([^)]*\) \| ([^|]+) \|", part("## 四", "### 萧家案"), re.M)}
        listed = {n["正文名"]: n for n in O["关键节点"] if "正文名" in n}
        each("正文节点表的年份与身份同 JSON", [(rows4.get(k, (None,))[0] == n["T"] and rows4[k][1].startswith("工作稿") == (n["身份"] == "工作稿"), k) for k, n in listed.items()] + [(set(rows4) == set(listed), "节点名对不上")])
        dried = part("**断流能被人改", "天子的处理相同")
        years = {-30, -29, -28, -17} | {v for x in probe for k, v in [("起", x["引水"][0])] + list(x["得"].items()) if k != "无水年数" and v is not None}
        got = {int(t) for t in re.findall(r"T([-+]\d+)", dried)}
        each("正文断流一段的年份都在试算里", [(t in years, f"T{t:+d}") for t in got] + [(bool(got), "找不到这一段")])
        trip = part("**会期要算路程。**", "| 日子 | 在哪里")
        gos = [(people[p["人"]]["姓名"], short(p["算得"][-1]["动身"]), x["id"]) for x in meet for p in x["会"]["行程"]]
        each("正文写的动身日与算出的相同", [(n in trip and (d + "动身" in trip if i == "cheng-yi" else re.search(n + d + "从", trip)), f"{n} {d}") for n, d, i in gos])
        ok("正文案包物理条件六行", len(re.findall(r"^\| .+ \| 不成立", part("### 萧家案", "## 五"), re.M)) == 6)
        links = [u.split("#")[0] for u in re.findall(r"\]\(([^)]+)\)", s) if not u.startswith("http")]
        each("正文链接都在", [((DOC / u).exists(), u) for u in links])
        each("在途各件的到达日与正文相同", [(short(x["_"]["到达"]) in line(s, x), f"{x['名']} {short(x['_']['到达'])}") for x in O["在途"]])
        cols = {"商旅": ("商旅_正月", "商旅_五月")}
        got = []
        for m in re.finditer(r"^\| ([^|]+) \| ([^|]+) \| (\S+) ([\d.]+)(?: / ([\d.]+))? \| ([\d.]+) / ([\d.]+) \|$", s, re.M):
            u, v = geo.find(m[1]), geo.find(m[2])
            keys = cols.get(m[3], (m[3],)) + ("接力_正月", "接力_五月")
            nums = [float(x) for x in (m[4], m[5], m[6], m[7]) if x]
            real = [cell(fresh[k], u, v) for k in keys]
            got.append((len(nums) == len(real) and all(b is not None and abs(a - b) <= .5 for a, b in zip(nums, real)), f"{m[1]}到{m[2]} {real}"))
        ok("正文的传播表与算出的相同", len(got) >= 10 and all(c for c, _ in got), "；".join(n for c, n in got if not c) or f"{len(got)} 行")
    print("\n" + (f"{bad} 项不符" if bad else "全部通过"))
    sys.exit(bool(bad))


def who_ok(x):
    """秘密名单以外、但条目里写明只知道一部分的人。"""
    return set(x.get("各人所知", {})) 


CN = "初一 初二 初三 初四 初五 初六 初七 初八 初九 初十 十一 十二 十三 十四 十五 十六 十七 十八 十九 二十 廿一 廿二 廿三 廿四 廿五 廿六 廿七 廿八 廿九 三十".split()
MON = "正月 二月 三月 四月 五月 六月 七月 八月 九月 十月 冬月 腊月".split()
short = lambda d: MON[d["月"] - 1] + CN[d["日"] - 1]


def line(s, x):
    return next((l for l in s.splitlines() if l.startswith("| " + x["名"])), "")


def show():
    for q in O["快照"]:
        print(f"{q['组']}　{q['项']}：{q.get('值')} {q['单位']}　知情 {'、'.join(q['知情'])}")
    print()
    for x in O["在途"]:
        r = travel(x)
        at = "—".join(geo.P[i]["名"] for i in r["眼下在"]) if r["眼下在"] else "不在路上"
        print(f"{x['名']}　{geo.P[x['起']]['名']}到{geo.P[x['止']]['名']}，{x['走法']} {r['全程_日']} 日，已走 {r['已走_日']}，在{at}，{short(r['到达'])}到")
    print()
    for x in sorted(O["日程"], key=lambda x: day(x["日"])):
        print(f"T{x['日']['T']} {short(x['日'])}　{geo.P[x['地']]['名']}　{x['类']}　{x['事']}")


def ask(a, b):
    a, b = geo.find(a), geo.find(b)
    for m in MODES + ("商旅", "羽信"):
        for month in ((1, 5) if m == "商旅" else (None,)):
            r = leg(a, b, m, month)
            print(f"{m}{f'，{month}月' if month else ''}：" + (f"{r[1]:,.0f} 公里，{r[0]:.1f} 日" if r else "走不通"))
    places = list(dict.fromkeys(O["传播"]["地点"] + [a, b]))
    for month in (1, 5):
        print(f"接力，{month}月：{relay(places, month)[places.index(a)][places.index(b)]} 日")


if __name__ == "__main__":
    if "--写" in sys.argv:
        write()
    elif "--表" in sys.argv:
        show()
    elif "--问" in sys.argv:
        ask(*sys.argv[sys.argv.index("--问") + 1:][:2])
    else:
        check()
