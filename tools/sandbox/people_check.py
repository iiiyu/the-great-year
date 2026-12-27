"""人物.json 自查，并同 锚点、地点、势力、营造、族群 各表对账。只用标准库。
在仓库根目录运行：python3 tools/sandbox/people_check.py"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
R = ROOT / "world" / "沙盘" / "数据"
load = lambda n: json.loads((R / n).read_text(encoding="utf-8"))
D, A = load("人物.json"), load("锚点.json")
a = lambda s, k: A[s][k]["值"]
XU = "萧凡"
START = a("纪年", "启动")
bad = 0


def ok(name, cond, detail=""):
    global bad
    bad += not cond
    if not cond or "-v" in sys.argv:
        print("[通过]" if cond else "[不合]", name, detail)


def group(title, items):
    """items: [(是否通过, 说明)]。全过只印一行。"""
    fails = [d for c, d in items if not c]
    ok(f"{title}（{len(items)} 项）", not fails, "；".join(fails[:6]))
    if not fails and "-v" not in sys.argv:
        print("[通过]", f"{title}（{len(items)} 项）")


def ids_in(o, out):
    if isinstance(o, dict):
        if isinstance(o.get("id"), str): out.add(o["id"])
        for v in o.values(): ids_in(v, out)
    elif isinstance(o, list):
        for v in o: ids_in(v, out)
    return out


P, U = D["人物"], D["尚未出生"]
by = {p["id"]: p for p in P}
ub = {u["id"]: u for u in U}
born = {**{p["id"]: p["生年_T"] for p in P}, **{u["id"]: u["预定生年_T"] for u in U}}

# 一　id
allids = [p["id"] for p in P] + [u["id"] for u in U]
ok("人物 id 唯一", len(allids) == len(set(allids)), str([i for i in set(allids) if allids.count(i) > 1]))
ok("id 都是小写拼音加连字符", all(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", i) for i in allids))
names = [p["姓名"] for p in P]
ok("姓名不重复", len(names) == len(set(names)))
need = ["id", "姓名", "生年_T", "所在", "势力", "目标", "恐惧", "资源", "欠", "关系", "知道", "不知道", "秘密", "修为", "习惯", "说话", "出身"]
group("每人字段齐全", [(all(k in p for k in need), p["id"]) for p in P])
group("说话样例两三句，城议小档一句", [((1 if p.get("城议小档") else 2) <= len(p["说话"]["样例"]) <= 3, p["id"]) for p in P])
group("年龄与生年相符", [(p["年龄_启动时"] == START - p["生年_T"] and p["生年_T"] <= START, p["id"]) for p in P])

# 二　关系存在且双向
it = []
for p in P:
    seen = set()
    for r in p["关系"]:
        o = r["对象"]
        it.append((o in by and o != p["id"], f"{p['id']}→{o} 对象不存在"))
        it.append((o not in seen, f"{p['id']}→{o} 重复"))
        seen.add(o)
        if o in by:
            back = [x for x in by[o]["关系"] if x["对象"] == p["id"]]
            it.append((len(back) == 1 and back[0]["强弱"] == r["强弱"], f"{p['id']}↔{o} 不双向或强弱不一"))
        it.append((r["强弱"] in ("强", "中", "弱"), f"{p['id']}→{o} 强弱"))
group("关系对象存在且双向", it)
group("人人至少有一条关系", [(len(p["关系"]) >= 1, p["id"]) for p in P])

# 三　所在地、势力、族
places = {x["id"] for x in load("地点.json")["地点"]}
group("所在地 id 在 地点.json", [(p["所在"] in places, f"{p['id']}:{p['所在']}") for p in P])
extra = {x["id"] for x in D["补充势力"]["表"]}
fpath = R / "势力.json"
if fpath.exists():
    F = load("势力.json")
    fac = {x["id"] for x in F["势力"]}
    heads = {x["id"]: x for x in F["首领"]}
    ok("补充势力与 势力.json 不撞 id", not (extra & fac), str(extra & fac))
    ok("原稿三人都在 势力.json 首领里", all(i in heads for i in ("wen-yan", "liao-yuan", "luo-shouzhuo")))
    group("与 势力.json 同 id 的人，姓名、年龄、势力相合",
          [(h["名"] == by[i]["姓名"] and h["年龄_T负30"] == by[i]["年龄_启动时"] and h["势力"] == by[i]["势力"], i)
           for i, h in heads.items() if i in by])
    hidden = {x["id"]: set(x["知情"]) for x in F["隐秘"]}
else:
    print("[提示] 势力.json 还没有，势力只对补充表"); fac, heads, hidden = set(), {}, {}
group("势力 id 存在", [(p["势力"] in fac | extra, f"{p['id']}:{p['势力']}") for p in P])
zu = {x["id"] for x in load("族群.json")["族群"]} if isinstance(load("族群.json")["族群"], list) else set(load("族群.json")["族群"])
group("族 id 在 族群.json", [(p["族"] in zu, f"{p['id']}:{p['族']}") for p in P])
south = {x["id"] for x in load("地点.json")["地点"] if any(k in str(x.get("归属")) for k in ("蛮荒", "大河", "天镜", "大荒"))}

# 四　亲子年龄
it = []
for q in D["亲子"]:
    x, y = q["长"], q["幼"]
    if born.get(x) is None or born.get(y) is None:
        it.append((False, f"{x}/{y} 缺生年")); continue
    gap = born[y] - born[x]
    lo, hi = {"亲生": (16, 60), "祖孙": (34, 110), "收养": (14, 80)}[q["类"]]
    female = (by.get(x) or {}).get("性别") == "女" or x == D["萧家"]["母亲"]
    if q["类"] == "亲生" and female: hi = 45
    it.append((lo <= gap <= hi, f"{x}→{y} 相差 {gap} 岁"))
group("亲子年龄合理", it)

# 四之二　辈分与称呼，从亲子表推
up = {}
for q in D["亲子"]:
    up.setdefault(q["幼"], []).append((q["长"], 2 if q["类"] == "祖孙" else 1))
def ancestors(x, d=0, out=None):
    out = {} if out is None else out
    for y, k in up.get(x, []):
        out[y] = d + k
        ancestors(y, d + k, out)
    return out
DOWN = {1: ("子", "女", "儿"), 2: ("孙",), 3: ("曾孙",)}
UP = {1: ("父", "母", "爹", "娘"), 2: ("爷爷", "祖父", "祖母", "奶奶"), 3: ("曾祖", "太爷")}
nm = {p["id"]: p["姓名"] for p in P}; nm.update({u["id"]: u["姓名"] for u in U})
spouse = {}
for x, y in D["夫妻"]: spouse[x] = y; spouse[y] = x
it = []
rel = lambda x, y: next((r["性质"] for r in by[x]["关系"] if r["对象"] == y), None) if x in by else None
for y in allids:
    for x, d in ancestors(y).items():
        t = rel(x, y)
        if t is not None:
            it.append((any(w in t for w in DOWN[d]) and not (d < 3 and "曾孙" in t) and not (d == 1 and "孙" in t), f"{x}→{y} 该是第 {d} 辈，写作「{t}」"))
            t2 = rel(y, x)
            t3 = t2
            for w in UP[d]: t3 = t3.replace(w, "")
            it.append((any(w in t2 for w in UP[d]) and not any(w in t3 for k in UP if k > d for w in UP[k]), f"{y}→{x} 称呼「{t2}」不合第 {d} 辈"))
        sp = spouse.get(y)
        if sp and x in by and sp in by and rel(x, sp) is not None:
            want = {1: "儿媳", 2: "孙媳"}.get(d) if (by[sp].get("性别") == "女") else {1: "女婿", 2: "孙婿"}.get(d)
            it.append((want in rel(x, sp) and not (d == 1 and "孙" in rel(x, sp)), f"{x}→{sp} 该称{want}，写作「{rel(x, sp)}」"))
        # 全条目里「称呼+名字」连写的地方
        if x in by:
            blob_x = json.dumps(by[x], ensure_ascii=False)
            for k, ws in {1: ("儿子", "独子", "女儿"), 2: ("孙子", "孙女"), 3: ("曾孙",)}.items():
                for w in ws:
                    hit = re.search("(?<!曾)" + w + nm[y] if w.startswith("孙") else w + nm[y], blob_x)
                    it.append((not hit or k == d, f"{x} 把 {nm[y]} 叫作{w}"))
for p in P:
    anc = set(ancestors(p["id"]).values())
    for t in (p["说话"]["样例"] + [p["恐惧"]] + p["资源"] if anc else []):
        if "太爷爷" in t or "曾祖" in t: it.append((3 in anc, f"{p['id']} 说太爷爷，表里没有第三辈"))
        elif re.search("(?<!太)爷爷|祖父", t): it.append((2 in anc, f"{p['id']} 说爷爷，表里没有第二辈"))
group("辈分与称呼合亲子表", it)
g3 = D["萧家"]["四代"][:3]
group("四代单传：前三代没有同胞", [(by[i].get("同胞") == 0 and not re.search("嫡长|兄长|弟弟|兄弟|姐|妹", by[i]["出身"]), i) for i in g3])

# 五　知情没有越权
secrets = {}
for p in P:
    for s in p["秘密"]:
        secrets.setdefault(s["id"], set()).update(s["知情"])
for s in D["受限消息"]:
    secrets.setdefault(s["id"], set()).update(s["知情"])
members = {}
for g_ in D["群体"]:
    for m_ in g_["册中成员"]: members.setdefault(m_, set()).add(g_["id"])
group("群体都写明指哪几个人，册中成员都在册", [(bool(g_.get("指哪几个人")) and all(m_ in allids for m_ in g_["册中成员"]), g_["id"]) for g_ in D["群体"]])
inlist = lambda pid, ks: pid in ks or bool(members.get(pid, set()) & set(ks))
it = []
for sid, ks in secrets.items():
    for k in sorted(ks):
        if k in fac | extra:
            out_ = [p["id"] for p in P if p["势力"] == k and p["id"] not in ks]
            it.append((not out_, f"{sid} 写了整个 {k}，册中这些人并未单列：{out_}"))
group("知情按人列，不拿整个势力顶替", it or [(True, "")])
valid = set(allids) | fac | extra | zu | {g["id"] for g in D["群体"]} | set(heads) | {"hu-bu"}
group("秘密的知情 id 都存在", [(k in valid, f"{sid}:{k}") for sid, ks in secrets.items() for k in ks])
group("持有秘密的人自己在知情里", [(p["id"] in s["知情"], f"{p['id']}:{s['id']}") for p in P for s in p["秘密"]])
group("同一秘密各处名单一致", [(set(s["知情"]) == secrets[s["id"]], f"{p['id']}:{s['id']}") for p in P for s in p["秘密"]])
alias = {"tian-zi": "wen-yan", "gong-zhu": "liao-yuan"}
zb = D["知情增补"]["表"]
it = []
for sid, ks in secrets.items():
    if sid in hidden:
        theirs = {alias.get(k, k) for k in hidden[sid]} - {"裁定者"}
        more = ks - theirs - set(zb.get(sid, {})) - {m_ for g_ in D["群体"] if g_["id"] in theirs for m_ in g_["册中成员"]}
        it.append((theirs <= ks, f"{sid} 少 {theirs - ks}"))
        it.append((not more, f"{sid} 多 {more}，须在「知情增补」写理由"))
group("别组隐秘的知情名单与别组相等", it or [(True, "")])
it, it2, it3, it4, it5, it6 = [], [], [], [], [], []
_pl = load("地点.json")["地点"]
pn_south = {x["名"] for x in _pl if x["id"] in south and len(x["名"]) >= 2}
pn_north = {x["名"] for x in _pl if x["id"] not in south and len(x["名"]) >= 2} | {"王都", "晏朝", "司天"}
mine = {}
for p in P:
    for s_ in p["秘密"]: mine.setdefault(p["id"], set()).add(s_["id"])
ban = D["人物不该出现的词"] + ["石蚌", "巢群", "九万头", "90,000 头", "吞甲兽", "招叩"]  # 后几样只归裁定者，见 兽与山的账
fen = re.compile(r"\d+(\.\d+)?\s*份(?!额|饷)|T\s*\+\s*\d|T\s*[-−]\s*([012]?\d)(?!\d)")
rel_year = re.compile(r"去年|前年|今年|明年|后年|[一二三四五六七八九十百\d]+\s*年前")
SHOWN = ("出身", "目标", "恐惧", "资源", "欠", "麻烦", "习惯", "软肋", "对修城与摊派")
def shown(p):
    out = [json.dumps(p.get(f, ""), ensure_ascii=False) for f in SHOWN]
    out += [k["事"] + k["来源"] for k in p["知道"]] + [r["性质"] for r in p["关系"]] + p["说话"]["样例"] + [p["说话"]["样子"]] + [q["事"] for q in p["秘密"]]
    return out
group("年份都写 T 字纪年，不写去年、前年、几年前", [(not rel_year.search(t), f"{p['id']}：{rel_year.search(t) and t[max(0, rel_year.search(t).start() - 8):rel_year.search(t).end() + 4]}") for p in P for t in shown(p)])
group("每条所知有「得知于」，与得知年相同", [(k.get("得知于") == "T%d" % k["得知_T"], f"{p['id']}：{k['事'][:10]}") for p in P for k in p["知道"]])
note = ("己组", "戊组", ".json", ".md", "原稿", "沙盘定案", "人选归")
it_ = []
for p in P:
    know_txt = {k["事"] for k in p["知道"]}
    for t in shown(p):
        for s_ in D["受限消息"]:
            if any(w in t for w in s_["关键词"]):
                it_.append((inlist(p["id"], s_["知情"]), f"{p['id']} 的处境或口吻里说到了 {s_['id']}：{t[:16]}"))
        it_.append((not any(re.search(w, t) for w in D["预知句式"]), f"{p['id']} 预知句式：{t[:16]}"))
        it_.append(("共主" not in t or p["势力"] == "lan-yi", f"{p['id']} 说了共主"))
group("给人物看的每一栏都过受限关键词与预知句式", it_)
xj = D["时延规则"]["表"][0]
ok("新君即位的消息写了各地最早到达日，山南有人的地方都在表里，岬南正月初二、下津二月廿三",
   xj["各地最早到达"].get("jia-nan") == "T-30.1.2" and xj["各地最早到达"].get("xia-jin") == "T-30.2.23"
   and all(p["所在"] in xj["各地最早到达"] for p in P if p["所在"] in south), str([p["id"] for p in P if p["所在"] in south and p["所在"] not in xj["各地最早到达"]]))
group("编写备注只在「编注」栏", [(not any(w in t for w in note), f"{p['id']}：{t[:16]}") for p in P for t in shown(p)])
group("势力表的首领都有人物档，简档带软肋", [(h in by and (not by[h].get("首领简档") or bool(by[h].get("软肋"))), h) for h in heads])
al = D["别名"]["表"]
blob_p = json.dumps(D["人物"], ensure_ascii=False)
ok("旧 id 只作别名登记，人物条目里不用", all(('"%s"' % a_) not in blob_p for v in al.values() for a_ in v) and all(k in by for k in al), str(al))
for p in P:
    side = "山南" if p["所在"] in south else "山北"
    for k in p["知道"]:
        t = k["事"]
        it.append((k["可信"] in ("真", "误", "只听过") and bool(k["来源"]), f"{p['id']} 可信或来源"))
        it.append((k["可信"] != "误" or bool(k.get("实情")), f"{p['id']} 误而无实情"))
        it.append((p["生年_T"] + 3 <= k["得知_T"] <= START, f"{p['id']} 得知年 {k['得知_T']}"))
        sid = k.get("秘密")
        if sid: it2.append((sid in secrets and inlist(p["id"], secrets[sid]), f"{p['id']} 不在 {sid} 的知情里"))
        for s in D["受限消息"]:
            if any(w in t for w in s["关键词"]):
                it2.append((inlist(p["id"], s["知情"]), f"{p['id']} 说到了 {s['id']}"))
                it2.append((sid is not None, f"{p['id']} 涉 {s['id']} 而没填秘密 id：{t[:14]}"))
        it5.append((not any(re.search(w, t) for w in D["预知句式"]), f"{p['id']}：{t[:16]}"))
        if k["得知_T"] == START and not re.search("亲|自己|当值|住在|家里|门口|城头|码头|对账|进货|译话", k["来源"]):
            other = pn_north if side == "山南" else pn_south
            it4.append((not any(n in t for n in other), f"{p['id']} 当年就知道山那边的事：{t[:14]}"))
        for n in p["不知道"]:
            it6.append((n not in t and t not in n, f"{p['id']} 既知道又不知道：{n[:14]}"))
        it3.append((not any(w in t for w in ban) and not fen.search(t), f"{p['id']}：{t[:16]}"))
        for r in D["时延规则"]["表"]:
            if any(w in t for w in r["关键词"]) and side != r["事发侧"]:
                arrive = (r.get("各地最早到达") or {}).get(p["所在"])
                if "各地最早到达" in r:
                    it4.append(((arrive is not None and tuple(map(int, arrive[1:].replace("T", "").split("."))) <= (-30, 1, 1)), f"{p['id']} 在 {p['所在']}，「{r['事']}」{arrive} 才到"))
                else:
                    it4.append((k["得知_T"] >= r["另一侧最早可知_T"], f"{p['id']} 太早知道「{r['事']}」"))
        it4.append((k["得知_T"] >= -400, p["id"]))
    for t in p["说话"]["样例"] + [p["目标"], p["恐惧"]]:
        it3.append((not any(w in t for w in ban if w != XU) and not fen.search(t), f"{p['id']}：{t[:16]}"))
        it5.append((not any(re.search(w, t) for w in D["预知句式"]), f"{p['id']}：{t[:16]}"))
        for r in D["时延规则"]["表"]:
            if any(w in t for w in r["关键词"]) and side != r["事发侧"]:
                it4.append((False, f"{p['id']} 嘴里说到了「{r['事']}」"))
group("知道的事有来源、可信度与得知年份", it)
group("知情没有越权", it2 or [(True, "")])
group("人物不知道后来的事，也不说份数与焦耳", it3)
group("消息时延", it4)
group("没有预知将来的句式", it5)
group("同一件事没有既知道又不知道", it6 or [(True, "")])
duizhang = re.compile(r"(\S{1,3})是\1[，。、].{0,3}(\S{1,3})是\2")
group("「某是某」的对仗只留给匡九思", [(p["id"] == "kuang-jiusi" or not any(duizhang.search(x) for x in p["说话"]["样例"]), p["id"]) for p in P])

# 六　修为
band = {0: (0, 2.99), 1: (3, 11.99), 2: (12, 29.99), 3: (30, 54.99), 4: (55, 99.99), 5: (80, 400)}
band4 = {0: (0, 2.99), 1: (3, 11.99), 2: (12, 29.99), 3: (30, 99.99), 4: (100, 400)}
minage = {0: 0, 1: 9, 2: 13, 3: 17, 4: 20, 5: 20}
gate, lose, brick = a("刻砖", "登境门槛"), a("刻砖", "失境门槛"), a("刻砖", "一砖")
fens = A["分境"]["份数"]
ok("分境表与本脚本的门槛一致", fens[:5] == [3, 12, 30, 55, 100] and gate == 100 and lose == 80)
it = []
for p in P:
    x = p["修为"]; b = (band if x["体系"] == "五境" else band4)[x["境"]]
    it.append((x["体系"] in ("五境", "四渡") and x.get("仅裁定者") is True, p["id"] + " 体系"))
    it.append((b[0] <= x["份"] <= b[1], f"{p['id']} {x['境']}境 {x['份']}份"))
    it.append((p["年龄_启动时"] >= minage[x["境"]], f"{p['id']} 年纪太小"))
    it.append((x["份"] <= 12 * max(0, p["年龄_启动时"] - 6), f"{p['id']} 长得比每年十二份还快"))
    if "化形" in p["出身"]: it.append((x["份"] >= 30, p["id"] + " 化形不足三十份"))
    l = p.get("履历")
    if "化形" in p["出身"]:
        it.append((bool(l), p["id"] + " 化形者须有履历"))
    if l:
        it.append((l["起学_T"] - p["生年_T"] >= 5, p["id"] + " 起学太早"))
        it.append((l["过三渡_T"] - l["起学_T"] >= 12, p["id"] + " 过三渡不足十二年"))
        it.append((l["塑成_T"] - l["过三渡_T"] >= 3 and l["塑成_T"] <= START, p["id"] + " 塑成不足三年"))
        it.append((l["过三渡_T"] - p["生年_T"] >= minage[3], p["id"] + " 过三渡时年纪太小"))
        if "过四渡_T" in l: it.append((x["境"] == 4 and l["过四渡_T"] - l["过三渡_T"] >= 8, p["id"] + " 四渡"))
        it.append((x["份"] - l["如今占化形份数"] >= 0 and l["如今占化形份数"] in range(0, 16), p["id"] + " 化形占份"))
group("修为份数合 修行细则 与锚点", it)
five = [p for p in P if p["修为"]["体系"] == "五境" and p["修为"]["境"] == 5]
ok("册中五境都在百份以上，起得了笔", all(p["修为"]["份"] >= gate for p in five), str([(p["id"], p["修为"]["份"]) for p in five]))

# 七　萧家四代、年表与锚点
X = D["萧家"]
g4 = X["四代"]
ok("四代名单", g4 == ["xiao-di", "xiao-qiming", "xiao-shen", "xiao-fan"])
ok("主角名是萧凡", ub["xiao-fan"]["姓名"] == XU)
blob = json.dumps(D, ensure_ascii=False)
ok("全表没有旧名与扩展区字", all(ord(c) < 0x20000 for c in blob))
ok("出生是纪年原点", born["xiao-fan"] == 0)
kids = {}
for q in D["亲子"]:
    if q["类"] == "亲生": kids.setdefault(q["长"], []).append(q["幼"])
ok("四代单传：每代只有一个孩子", all(kids.get(g4[i]) == [g4[i + 1]] for i in range(3)), str({k: kids.get(k) for k in g4[:3]}))
ok("父母俱全", ub["xiao-fan"]["父"] == "xiao-shen" and ub["xiao-fan"]["母"] == X["母亲"])
nb = {}
for r in X["年表"]: nb.setdefault(r["T"], []).append(r["事"])
find = lambda w: [t for t, ss in nb.items() if any(w in s for s in ss)]
ok("年表按年排序", [r["T"] for r in X["年表"]] == sorted(r["T"] for r in X["年表"]))
ok("启动、断流与锚点相合", find("沙盘启动") == [START] and find("首次断流") == [a("纪年", "断流")])
ok("学剑、夺魁、登境与锚点相合", find("学剑") == [a("纪年", "学剑")] and a("纪年", "夺魁") in find("夺魁") and a("纪年", "登境") in find("登境"))
ok("入行约六百年前", find("入行") == [a("纪年", "开篇") - A["纪年"]["距开篇_年"]["萧家入行"]])
for i, w in (("xiao-di", "萧砥生"), ("xiao-qiming", "萧启明生"), ("xiao-shen", "萧慎生"), ("fu-qingpu", "傅青圃生"), ("nie-ming", "聂鸣生")):
    ok(f"年表里 {w} 与人物生年一致", find(w) == [by[i]["生年_T"]])
ok("近百年里几次变卖田产", len(find("变卖田产")) >= 2 and all(a("纪年", "开篇") - 100 <= t <= START for t in find("变卖田产")))
ok("祖父经历过上一次大战，那时已登境", find("萧启明登境")[0] < -38 and -38 - born["xiao-qiming"] >= 20)
ok("萧启明登境不早于二十岁", find("萧启明登境")[0] - born["xiao-qiming"] >= 20)
ok("曾祖父中兴在接印以后", find("萧砥接印")[0] <= -61 and -61 - born["xiao-di"] >= 30)
z = X["曾祖父"]
ok("曾祖父不写死期，只给寿数区间与逐年的可能", not any("卒年" in k for k in z) and z["仅裁定者"] is True and len(z["寿数区间_岁"]) == 2)
ok("原稿里他已故：寿数上限早于夺魁", born["xiao-di"] + z["寿数区间_岁"][1] < a("纪年", "夺魁"))
ok("印没人接时各方怎样，写了五条以上", len(z["印没人接时"]) >= 5 and all(r["条件"] and r["各方"] for r in z["印没人接时"]))
ok("换页那年当家的不是萧父", born["xiao-shen"] > -33 - 10)
ok("祖母夺魁那年尚在世的年纪", a("纪年", "夺魁") - born["fu-qingpu"] <= 85)
ok("老妇人的丈夫出事时萧父已成年", 2 - born["xiao-shen"] >= 25 and find("何阿菱") == [2])
ok("何阿菱那时带得了几个孩子", 20 <= 2 - born["he-aling"] <= 42)
ok("老船主启动时十六岁", by["lu-shuisheng"]["年龄_启动时"] == 16)
ok("石场老人约一百七十岁时遇见萧凡", 165 <= 24 - born["fan-jiu"] <= 172)

M = X["母亲的账"]
f = M["四十块"]
ok("母亲的账只供裁定", M["仅裁定者"] is True)
ok("四十块付一百份", f["块"] * brick == f["共付_份"] == gate and f["每块_份"] == brick)
ok("许诺时与锚点的母亲份数相合", M["许诺时_份"] == a("刻砖", "母亲") and M["许诺_T"] == a("纪年", "夺魁"))
ok("刻五年、优养每年十份，与锚点相合", f["刻_年"] == a("刻砖", "母亲刻砖年数") and f["年长_份"] == a("刻砖", "壮年优养年长"))
ok("刻完剩一百二十份", M["许诺时_份"] - f["共付_份"] + f["刻_年"] * f["年长_份"] == f["刻完时_份"] == 120)
ok("再养五年回到原数，前后十年", f["刻完时_份"] + f["再养_年"] * f["年长_份"] == f["养回_份"] == M["许诺时_份"] and f["刻_年"] + f["再养_年"] == f["前后_年"] == 10)
low = min(M["许诺时_份"] - brick * k + f["年长_份"] * f["刻_年"] * k / f["块"] for k in range(f["块"]))
ok("每次起笔都满百份，没有跌境", low >= gate and f["刻完时_份"] >= lose, f"最低 {low:.1f}")
g = M["登境至许诺"]
ok("登境到许诺的二十年算得通", M["登境时_份"] + g["年数"] * g["年长_份"] - g["所刻_块"] * brick == M["许诺时_份"]
   and g["年数"] == M["许诺_T"] - M["登境_T"] and a("刻砖", "寻常壮年年长") <= g["年长_份"] <= a("刻砖", "壮年优养年长"))
ok("母亲登境年龄不早于二十八", M["登境_T"] - born["nie-ming"] >= 28)
c = M["案发前后"]
ok("案发前后的份数照同一笔账", abs(M["许诺时_份"] - (c["T"] - M["许诺_T"]) * (f["块"] / f["刻_年"] * brick - f["年长_份"]) - c["约_份"]) <= 1)
u = ub["xiao-fan"]
ok("未出生者写了父母处境、必要条件与不成时留下什么", all(x.get("父母在启动时") and x.get("出生的必要条件") and x.get("这一条不成时留下什么") for x in U))
white = {"id", "姓名", "码位", "预定生年_T", "身份", "父", "母", "父母在启动时", "出生的必要条件", "给裁定者", "这一条不成时留下什么", "保留分支", "不写", "年龄草案_T"}
group("未出生者只有名单内的栏目，不替他定结局", [(set(x) <= white, f"{x['id']} 多出 {set(x) - white}") for x in U])
ok("不成时也可以无人顶上", sum("也可以" in r["留下"] or "也许没有" in r["留下"] or "由推演定" in r["留下"] for r in u["这一条不成时留下什么"]) == len(u["这一条不成时留下什么"]))
ok("母亲的条目不预定她日后站在哪一头", "墙那一头" not in blob)

# 八　同营造对账
Y = load("营造.json")
seats = Y["官制"]["城议"]["席位"]
cy = D["城议"]
cnt = {}
for i_ in cy["在席"]:
    kind = by[i_].get("城议席", "").split("·")[0].split("，")[0] if i_ in by else ""
    cnt[kind] = cnt.get(kind, 0) + 1
ok("城议二十一席都有人物档，席位数与 营造.json 相合", cnt == seats and cy["席位"] == seats and len(set(cy["在席"])) == 21, str(cnt))
group("在席的人都写了对修城与摊派的态度", [(bool(by[i_].get("对修城与摊派")), i_) for i_ in cy["在席"] if i_ in by])
valley = {}
for i_ in cy["在席"]:
    x_ = by[i_]["城议席"]
    if x_.startswith("三谷剑仙"): valley[x_.split("·")[1][:3]] = valley.get(x_.split("·")[1][:3], 0) + 1
ok("三谷剑仙每谷三席", valley == {"牛铃谷": 3, "冷泉谷": 3, "迎潮谷": 3}, str(valley))
dj = {"chai": "chai-ruoqian", "wu": "wu-chongshan", "qi": "qi-heng", "lou": "lou-shian", "pei": "pei-wan"}
it = []
for h in Y["领修世家"]:
    if h["id"] in dj:
        p = by[dj[h["id"]]]
        it.append((p["姓名"] == h["当家"] and p["年龄_启动时"] == h["年"] and p["势力"] == h["id"], h["id"]))
        m = re.search(r"([三四五])境", h["身份"])
        if m: it.append((p["修为"]["境"] == "一二三四五".index(m.group(1)) + 1, h["id"] + " 境"))
        if "剑仙" in h["身份"]: it.append((p["修为"]["境"] == 5, h["id"] + " 剑仙"))
group("六家当家与 营造.json 相合", it)
old = next(x for x in Y["旧案"] if x["T"] == -33)
dz = {x["别处"]: x["本表"] for x in D["id对照"] if x["文件"] == "营造.json"}
ok("换过的一页：知情三人与营造相合", {dz.get(k, k) for k in old["知情"]} == secrets["mi-huan-ye"], str(secrets["mi-huan-ye"]))
ok("萧家底账：知情与营造相合", {dz.get(k, k) for k in Y["萧家底账_万两"]["知情"]} == secrets["mi-xiao-dizhang"])
ok("对照表里本表一侧的人物 id 都存在", all(x["本表"] in valid for x in D["id对照"] if re.fullmatch(r"[a-z0-9-]+", x["本表"])))

# 九　正文
md = ROOT / "world" / "沙盘" / "人物册.md"
if md.exists():
    t = md.read_text(encoding="utf-8")
    han = len(re.findall(r"[\u4e00-\u9fff\U00020000-\U0002ffff]", t))
    ok("正文八千汉字以内", han <= 8000, f"{han} 字")
    ok("议定记录以外不出现「曾孙」，全文没有过时的「对质」字样", "曾孙" not in t.split("## 议定记录")[0] and "对质" not in t)
    ok("正文用今名，没有旧名", XU in t and all(ord(ch) < 0x20000 for ch in t))
    group("每个人物在正文里有名字", [(p["姓名"] in t, p["姓名"]) for p in P])
    ok("开头有身份行，末尾有议定记录", "**沙盘定案**" in t[:400] and "## 议定记录" in t)
else:
    print("[提示] 人物册.md 还没有")

zs = sum(p["族"] != "ren-zu" for p in P)
print("\n机器只认字。换了说法的泄密、换了说法的预知、漏列的知情人，要靠人逐条读。")
print(f"人物 {len(P)}，其中异族 {zs}；未出生 {len(U)}；关系 {sum(len(p['关系']) for p in P) // 2} 对；秘密 {len(secrets)} 件。")
print("全部通过。" if not bad else f"{bad} 处不合。")
sys.exit(1 if bad else 0)
