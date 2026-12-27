#!/usr/bin/env python3
"""开篇.json 自查：名字不重、年岁合生年、寿数不破、几笔账加得拢。只用标准库。
在仓库根目录运行：python3 tools/sandbox/opening_snapshot_check.py    加 -v 逐项列出"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "world" / "沙盘"
load = lambda n: json.loads((DOC / "数据" / n).read_text(encoding="utf-8"))
O, H, Z, A, G = load("开篇.json"), load("人物.json"), load("族群.json"), load("锚点.json"), load("地点.json")
NOW = O["说明"]["时点"]["T"]
bad = 0


def ok(name, cond, note=""):
    global bad
    bad += not cond
    if not cond or "-v" in sys.argv:
        print("[通过]" if cond else "[不合]", name + (f"：{note}" if note else ""))


def each(name, items):
    wrong = [n for c, n in items if not c]
    ok(f"{name}（{len(items)} 项）", not wrong, "；".join(map(str, wrong[:8])))


P = O["人物"]
by = {p["id"]: p for p in P}
old = {p["id"]: p for p in H["人物"]}
born = {**{i: p["生年_T"] for i, p in old.items()}, **{p["id"]: p["生年_T"] for p in P}, "xiao-fan": 0}
name = {**{i: p["姓名"] for i, p in old.items()}, **{p["id"]: p["姓名"] for p in P}}

# 一　名字
ids = [p["id"] for p in P]
ok("id 唯一，且不同人物.json 相撞", len(ids) == len(set(ids)) and not set(ids) & set(old), str(set(ids) & set(old)))
ok("id 都是小写拼音加连字符", all(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", i) for i in ids))
names = [p["姓名"] for p in P] + [p["别名"] for p in P if p.get("别名")]
oldnames = {p["姓名"] for p in H["人物"]} | {"萧凡"}
ok("新名彼此不重", len(names) == len(set(names)), str([n for n in set(names) if names.count(n) > 1]))
ok("新名不同在册旧人相撞", not set(names) & oldnames, str(set(names) & oldnames))
# 人族的名（去掉姓）彼此不重，也不同旧人的名相重；别族整名已核
given = lambda n: n[1:]
ren_new = [p["姓名"] for p in P if p["族"] == "ren-zu"]
ren_old = [p["姓名"] for p in H["人物"] if p["族"] == "ren-zu" and 2 <= len(p["姓名"]) <= 3]
g_new = [given(n) for n in ren_new]
ok("人族的名去了姓也不重", len(g_new) == len(set(g_new)), str([g for g in set(g_new) if g_new.count(g) > 1]))
ok("人族的名不同旧人的名相重", not set(g_new) & {given(n) for n in ren_old}, str(set(g_new) & {given(n) for n in ren_old}))
# 字形相近：等长的两个名字只差一个字，且不是一家人
kin = lambda a, b: a[0] == b[0]
allnames = sorted(set(names) | oldnames)
near = [(a, b) for a in names for b in allnames if a < b and len(a) == len(b) >= 3 and not kin(a, b) and sum(x != y for x, y in zip(a, b)) == 1]
ok("没有只差一个字的名字（同姓的一家人除外）", not near, str(near[:6]))
need = ["号", "id", "姓名", "性别", "族", "生年_T", "年岁_T16", "所在", "势力", "职位", "来路", "想要", "怕", "习惯", "知道", "不知道", "名字"]
each("每人字段齐全且不空", [(all(p.get(k) not in (None, "", []) for k in need), p["id"]) for p in P])
ok("底稿五十七个空位：撤一位，余五十六位都有名字", {p["号"] for p in P if p["号"] <= 57} == set(range(1, 58)) - {x["号"] for x in O["撤去的空位"]})
extra = [p for p in P if p["号"] > 100]
ok("另添的不过十位", len(extra) <= 10, str(len(extra)))
ok("重中之重三位都立了长档", {p["id"] for p in P if p.get("要紧")} == {"ning-jie", "liang-zhun", "gao-song"})

# 二　年岁、所在、势力、族
each("年岁合生年", [(p["生年_T"] + p["年岁_T16"] == NOW, p["id"]) for p in P])
each("在册旧人的年岁合人物.json", [(o["id"] in old and old[o["id"]]["生年_T"] == o["生年_T"] and o["年岁_T16"] == NOW - o["生年_T"]
                          and o["姓名"] == old[o["id"]]["姓名"], o["id"]) for o in O["在册旧人"]])
places = {x["id"] for x in G["地点"]}
facs = {x["id"] for x in load("势力.json")["势力"]} | {x["id"] for x in H["补充势力"]["表"]}
zus = Z["族群"] if isinstance(Z["族群"], list) else list(Z["族群"].values())
span = {z["id"]: z["常人寿数"][1] for z in zus}
each("所在、势力、族的 id 都存在", [(p["所在"] in places and p["势力"] in facs and p["族"] in span, p["id"]) for p in P])

# 三　寿数。人族一至四境多活 3、8、15、25 年，五境到 180；别族照本族常人上限同比放大，四渡比照五境
EXT = {0: 0, 1: 3, 2: 8, 3: 15, 4: 25}


def cap(zu, jing):
    k = span[zu] / span["ren-zu"]
    return round((180 if jing >= 5 else span["ren-zu"] + EXT[jing]) * k) if jing < 5 else round(180 * k)


def limit(pid):
    if pid in by:
        p = by[pid]
        return cap(p["族"], 5 if p.get("渡", 0) >= 4 else max(p.get("境", 0), p.get("渡", 0)))
    p = old[pid]
    x = p["修为"]
    lv = x.get("境", x.get("渡", 0)) or 0
    return cap(p["族"], 5 if (x.get("体系") != "五境" and lv >= 4) else lv)


each("新立的人眼下都没有过寿数上限", [(p["年岁_T16"] <= limit(p["id"]), f"{p['姓名']} {p['年岁_T16']}>{limit(p['id'])}") for p in P])
Q = O["取定"]
gm = Q["祖母与存票"]
ok("傅青圃故时八十三岁，不过一境上限", gm["故"]["T"] - born["fu-qingpu"] == gm["故"]["岁"] <= cap("ren-zu", 1) and old["fu-qingpu"]["修为"]["境"] == 1,
   f"{gm['故']['T'] - born['fu-qingpu']} 对 {cap('ren-zu', 1)}")
ok("她活到案后次年", gm["故"]["T"] == A["纪年"]["萧家案"]["值"] + 1 if "萧家案" in A["纪年"] else gm["故"]["T"] == 21)
must = O["骰"]["掷亡而不取"]
# 必到的人到时候没有过寿数上限。褚三没有修为，只要他活到开篇
each("必到的人到那一年都没有过上限", [(v["至少到_T"] - born[k] <= limit(k) if k != "chu-san" else NOW - born[k] <= span["ren-zu"],
                              f"{v['姓名']} T{v['至少到_T']:+d} {v['至少到_T'] - born[k]} 岁") for k, v in must.items()])
ok("樊九 T+24 约一百七十岁，同 people_check 一致", 165 <= 24 - born["fan-jiu"] <= 172)
ok("掷亡而不取的人不再列在存亡骰里", not set(must) & set(O["骰"]["存亡"]))
each("掷亡的旧人不再出现在在册旧人里", [(o["id"] not in O["骰"]["存亡"], o["姓名"]) for o in O["在册旧人"]])

# 四　亲子
GAP = {"亲生": (16, 60), "祖孙": (34, 110), "叔侄": (5, 60), "祖孙辈": (34, 110)}
it = []
for p in P:
    q = p.get("亲")
    if q:
        gap = p["生年_T"] - born[q["长"]]
        lo, hi = GAP[q["类"]]
        female = (old.get(q["长"]) or by.get(q["长"]) or {}).get("性别") == "女"
        it.append((lo <= gap <= (45 if q["类"] == "亲生" and female else hi), f"{name[q['长']]}→{p['姓名']} 相差 {gap} 岁"))
each("亲子叔侄的年岁差说得通", it)
for u in H["尚未出生"]:
    if u["id"] in {p.get("旧id") for p in P}:
        p = next(x for x in P if x.get("旧id") == u["id"])
        ok(f"{p['姓名']}的生年合人物.json 的预定", p["生年_T"] == u["预定生年_T"], f"{p['生年_T']} 对 {u['预定生年_T']}")

# 五　联署
ls = Q["联署"]
ok("三位联署：祖父在内，都是在册旧人", len(ls["三位"]) == 3 and "xiao-qiming" in ls["三位"] and all(i in old for i in ls["三位"]))
east = [i for i in ls["三位"] if old[i]["所在"] == "dong-cheng"]
west = [i for i in ls["三位"] if old[i]["所在"] == "xi-cheng"]
ok("东边两位、冷泉谷一位", len(east) == 2 and len(west) == 1 and "冷泉谷" in old[west[0]]["出身"] and all("迎潮谷" in old[i]["出身"] for i in east))
ok("三位都登了境，到 T+20 没有过上限", all(old[i]["修为"]["境"] == 5 and 20 - born[i] <= 180 and ls["T+20 年岁"][i] == 20 - born[i] for i in ls["三位"]))
ok("三位都没有掷亡", not set(ls["三位"]) & set(O["骰"]["存亡"]))
ok("能说动贺见潮的人里有萧启明", "xiao-qiming" in old["he-jianchao"]["立场"]["谁能说动"])

# 六　日子
D0 = Q["拟结与核准"]["第零日"]
dn = lambda d: (d["月"] - D0["月"]) * 30 + d["日"] - D0["日"]
each("拟结、核准、起笔、收笔、处决的第几日合日子", [(dn(v) == v["第几日"] and v["T"] == D0["T"], k) for k, v in Q["拟结与核准"].items() if isinstance(v, dict) and "第几日" in v])
qq = Q["拟结与核准"]
ok("拟结九月廿六，核文十月十二，照审二日子", (qq["拟结"]["月"], qq["拟结"]["日"], qq["核文到城"]["月"], qq["核文到城"]["日"]) == (9, 26, 10, 12))
ok("拟结、核文、画押、起笔、收笔依次", qq["拟结"]["第几日"] < qq["核文到城"]["第几日"] < qq["画押"]["第几日"] < qq["起笔"]["第几日"] < qq["收笔"]["第几日"] < qq["处决"]["第几日"])
x = O["萧凡"]
ok("萧凡眼下十六岁八个月", abs((NOW * 12 + 12 - x["生月"]) / 12 - x["岁"]) < 0.05, f"{(NOW * 12 + 12 - x['生月']) / 12:.2f}")
ok("归零时二十岁半", (20 * 12 + qq["收笔"]["月"] - x["生月"]) / 12 == 20.5 == H["小说线"]["他"]["归零_T"])
she = by["ning-jie"]
ok("宁芥小他一岁，抄那一联时十九，生月在八月以前", she["生年_T"] == 1 and she["生月"] < 8 and 20 - she["生年_T"] == 19 and she["生年_T"] == H["小说线"]["她"]["生年_T"])
ok("存票五年到期，四年后才到手，那年他二十六", gm["送到"]["T"] - gm["故"]["T"] >= 4 and gm["送到"]["T"] - 0 == 26 and gm["银"] == 3500 and gm["托给"] in old
   and gm["何阿菱须活到"] - born["he-aling"] <= span["ren-zu"])

# 七　账
W = next(g for g in O["快照"] if g["组"] == "墙")
full = 578119
ok("各段在墙加得拢", sum(s["在墙"] for s in W["段"]) == W["在墙"], str(sum(s["在墙"] for s in W["段"])))
ok("各段欠砖加得拢，在墙加欠砖是满高", sum(s["欠砖"] for s in W["段"]) == W["欠砖"] and W["在墙"] + W["欠砖"] == full)
ok("各段存砖连北仓加得拢", sum(s["存砖"] for s in W["段"]) + W["北仓存砖"] == W["存砖"])
ok("驻军连后营八千是八万，剑仙连后营三十是三百五十六", sum(s["驻军"] for s in W["段"]) + 8000 == W["守军名册"] and sum(s["剑仙"] for s in W["段"]) + 30 == W["剑仙"])
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ledger

th = {s["名"] if "名" in s else s["段"]: ledger.theory(s) for s in ledger.B["城段"]}
ok("满高合计同 ledger 相合", abs(sum(th.values()) - full) < 10, f"{sum(th.values()):.0f}")
each("各段在墙加欠砖是 ledger 那一段的满高（差十块以内是取整）", [(s["段"] in th and abs(s["在墙"] + s["欠砖"] - th[s["段"]]) <= 10,
                                             f"{s['段']} {s['在墙'] + s['欠砖']} 对 {th.get(s['段'], 0):.0f}") for s in W["段"]])
M = next(g for g in O["快照"] if g["组"] == "银钱_万两")
ok("欠领修各家加起来是营造司债", sum(M["欠领修"].values()) == M["营造司债"])
ok("各国旧欠分项加得拢（差一以内是四舍五入）", abs(sum(v for k, v in M["各国旧欠"].items() if k != "合") - M["各国旧欠"]["合"]) <= 1
   and abs(sum(M["五国旧欠"].values()) - M["各国旧欠"]["北方诸国"]) <= 1)
ok("领修份额合十成", abs(sum(next(g for g in O["快照"] if g["组"] == "领修")["份额_成"].values()) - 10) < 1e-9)
X = next(g for g in O["快照"] if g["组"] == "萧家_万两")
a, b = X["资产"], X["负债"]
ok("萧家急卖得 77.2 万", abs(a["田宅"] * .6 + a["石场与船股"] * .4 + a["存料"] * .5 + a["现银"] - X["急卖得"]) < 1e-9)
ok("萧家钱庄借款是同兴号已用加平码堂", b["钱庄借款"] == X["同兴号已用"] + X["平码堂"] and X["同兴号已用"] <= X["同兴号额度"])
ok("萧家资产 316、负债 203", sum(a.values()) == 316 and sum(b.values()) == 203 and a["公家欠款"] == M["欠领修"]["萧"])
C = O["案时萧家_万两"]
a, b = C["资产账面"], C["负债"]
sale = a["田宅"] * .6 + a["石场与船股"] * .4 + a["存料"] * .5 + a["现银"]
first = a["田宅"] * .6 + a["石场与船股"] * .4
ok("案时急卖 71.2 万，同兴号先得 59.2 万", abs(sale - C["急卖得"]) < 1e-9 and abs(first - C["同兴号先得"]) < 1e-9)
rest = sum(v for k, v in b.items() if k != "同兴号")
ok("余下十二万分给一百万的债，一两拿回一钱二", abs(sale - first - C["余下可分"]) < 1e-9 and rest == 100 and abs(C["余下可分"] / rest - C["后三项清偿率"]) < 1e-9)
T = next(g for g in O["快照"] if g["组"] == "天时")
ok("离乡的人取中，去处加得拢", sum(T["去处_万_取中"].values()) == sum(T["离乡累计_万"]) / 2)
ok("周转银借的不多于缺的", O["周转银_T20"]["借_万两"] <= O["周转银_T20"]["缺_万两"])

# 八　在任与城议
R = O["在任"]
seats = [i for v in R["城议"].values() for i in v]
want = H["城议"]["席位"]
ok("城议二十一席，各类席数照旧，没有人占两席", len(seats) == len(set(seats)) == 21 and all(len(R["城议"][k]) == n for k, n in want.items()))
flat = [v for v in R.values() if isinstance(v, str)] + list(R["领修当家"].values()) + seats
each("在任的人都在世、都有档", [((i in by or i in old) and i not in O["骰"]["存亡"], i) for i in flat])
ok("蓼远仍是共主，鹭脚数灶只管册子", R["共主"] == "liao-yuan" and "共主" not in by["lujiao-shuzao"]["职位"].split("，")[0])
ok("萧慎兼营造司提调", R["提调"] == "xiao-shen")

# 九　正文
md1 = (DOC / "开篇快照.md").read_text(encoding="utf-8")
md2 = (DOC / "开篇人物.md").read_text(encoding="utf-8")
each("人人都写进了开篇人物", [(p["姓名"] in md2, p["姓名"]) for p in P])
ok("正文里没有剩下的空位", "【空" not in md1 + md2)
ok("两篇都标了仅裁定者与剧透", all("仅裁定者" in m[:600] and "剧透" in m[:600] and "作者可改" in m[:600] for m in (md1, md2)))
num = lambda n: f"{n:,}"
each("各段在墙的数同正文一致", [(f"| {s['段']} | {num(s['在墙'])} | {num(s['欠砖'])} |" in md1, s["段"]) for s in W["段"]])

print(f"开篇快照：{len(P)} 人新立，{len(O['在册旧人'])} 位旧人，" + ("全部通过" if not bad else f"{bad} 项不合"))
sys.exit(1 if bad else 0)
