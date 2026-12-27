#!/usr/bin/env python3
"""长城砖账、银账与告急日程。

默认打印平年基线和「大战一年」，并自检。每笔都从一个账户记到另一个账户。
  python3 tools/sandbox/ledger.py
  python3 tools/sandbox/ledger.py --情形 渐紧
  python3 tools/sandbox/ledger.py --情形 大战 --大战年 18 --供养 1.5 --摊派 1.2
  python3 tools/sandbox/ledger.py --情形 渐紧 --特拨 600
  python3 tools/sandbox/ledger.py --后队 850 --西程 200 --日上墙 40
一季一季推，用 season.py。
欠饷过「哗饷线」，银账就停表。渐紧一档整张表停在那年，后事交裁定者。
"""
import argparse
import contextlib
import io
import json
import sys
from collections import defaultdict
from math import erfc, sqrt
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "world/沙盘/数据"
A = json.loads((DATA / "锚点.json").read_text(encoding="utf-8"))
B = json.loads((DATA / "营造.json").read_text(encoding="utf-8"))
X5 = json.loads((DATA / "修行.json").read_text(encoding="utf-8"))["甲类"]
START, END = -30, 70     # 终点同天时.json。T+20 以前各行不因延长而变
P = B["推演"]
EPS = 1e-6


def a(group, key):
    return A[group][key]["值"]


class Book:
    """复式账。内部账户记余额，外部账户记累计流出流入。"""

    def __init__(self):
        self.bal = defaultdict(float)
        self.log = []

    def move(self, src, dst, n, t):
        if n < -EPS:
            raise ValueError(f"T{t:+d} {src}→{dst} 为负数 {n}")
        self.bal[src] -= n
        self.bal[dst] += n
        self.log.append((t, src, dst, n))

    def total(self, src=None, dst=None):
        return sum(n for _, s, d, n in self.log if src in (None, s) and dst in (None, d))


def growth(care):
    """供养倍数换成年长份数的比例。0、1、2 对应困顿、寻常、优养。"""
    lo, mid, hi = (a("刻砖", k) for k in ("困顿年长", "寻常壮年年长", "壮年优养年长"))
    g = lo + (mid - lo) * care if care <= 1 else mid + (hi - mid) * (min(care, 2) - 1)
    return g / mid


def step_for(t):
    return [s for s in B["渐紧倾向"] if s["从"] <= t][-1]


def run(mode="基线", war_at=None, loss=None, care=1.0, levy=1.0, grant=0.0):
    bricks, silver, reserve = Book(), Book(), Book()
    wall0 = sum(theory(s) - s["尚欠砖"] for s in B["城段"])
    stock0 = sum(s["存砖"] for s in B["城段"]) + B["后营"]["北仓存砖"]
    guard = full = a("修行者", "长城常驻剑仙")
    bricks.move("期初", "墙", wall0, START)
    bricks.move("期初", "库", stock0, START)
    reserve.move("期初", "余量", full * P["余量上限_块每人"], START)
    silver.move("债主", "期初用掉", B["营造司债"]["总额_万两"], START)
    for who, n in B["守城赋"]["旧欠分国_万两"].items():
        silver.move("额派", "欠:" + who, n, START)
    owing = lambda: sum(silver.bal["欠:" + w] for w in B["守城赋"]["额派_万两"])
    rows, idle, events, refused, halted = [], 0.0, [], set(), False

    def snap(t, **kw):
        row = dict(T=t, 墙=bricks.bal["墙"], 库=bricks.bal["库"], 余量=reserve.bal["余量"], 剑仙=guard, **kw)
        if not halted or t == halted:
            row.update(债=-silver.bal["债主"], 拖欠=-silver.bal["拖欠"], 旧欠=owing(), 欠修=idle)
        rows.append(row)

    last = {}
    for t in range(START, END):
        snap(t, **last)
        if halted and mode == "渐紧":
            return dict(rows=rows, 砖=bricks, 银=silver, 余=reserve, 期初=(wall0, stock0), 事=events)
        # 欠着药钱，供养便跟着打折，至多折半
        fed = care if halted else care * (1 - min(.5, -silver.bal["拖欠"] / a("粮钱", "守城赋")))
        war = mode == "大战" and t == war_at
        step = step_for(t) if mode == "渐紧" else B["渐紧倾向"][0]
        level = B["备战"]["级"][step["级"]]
        # 砖
        make = (guard * a("长城", "长城剑仙年刻") + a("修行者", "后方专刻剑仙") * a("长城", "后方剑仙年刻")
                + a("修行者", "其余剑仙") * a("长城", "其余剑仙年刻"))
        peace, full_out = (B["备战"]["级"][i]["产砖"] for i in (0, 4))
        # 剑砖增产要一年见效，大战当年只得一半
        ramp = 1 + (full_out / peace - 1) * P["大战加产折半"] if war else level["产砖"] / peace
        make *= ramp * growth(fed)
        wear = bricks.bal["墙"] * a("长城", "砖自然年损") / 100
        hit = bricks.bal["墙"] * a("长城", "大战年损") / 100 if war else (step["战损"] if loss is None else loss)
        bricks.move("墙", "自然耗尽", wear, t)
        bricks.move("墙", "战损", hit, t)
        bricks.move("新刻", "库", make, t)
        used = 0.0
        if war:
            need = max(0, wear + hit - bricks.bal["库"])
            used = min(need, reserve.bal["余量"])
            reserve.move("余量", "透支刻砖", used, t)
            bricks.move("透支", "库", used, t)
        elif mode == "渐紧":
            short = max(0, wear + hit - max(0, bricks.bal["库"] - P["存砖不动线"]))
            used = min(short, reserve.bal["余量"], guard * P["渐紧动用余量_块每人"])
            reserve.move("余量", "透支刻砖", used, t)
            bricks.move("透支", "库", used, t)
        room = theory_total() - bricks.bal["墙"]
        have, lost, floor, goal = bricks.bal["库"], wear + hit, P["存砖不动线"], P["存砖目标"]
        if war:
            lay = min(lost, have)
        elif have - lost >= goal:
            lay = have - goal
        else:  # 先补当年的损，余砖一半入库、一半上墙。存砖到了不动线便停手
            lay = min(lost + max(0, make - lost) / 2, max(0, have - floor))
        lay = min(lay, room, bricks.bal["库"])
        bricks.move("库", "墙", lay, t)
        # 城上余量，阵亡者的余量一并带走
        grow = 0.0
        if war:
            dead = min(P["大战阵亡剑仙"], guard)
            reserve.move("余量", "随人折损", reserve.bal["余量"] * dead / guard, t)
            guard -= dead
        else:
            guard = min(full, guard + P["剑仙年补"])
            grow = max(0, min(guard * P["余量年复_块每人"] * growth(fed),
                              guard * P["余量上限_块每人"] - reserve.bal["余量"]))
            reserve.move("养回", "余量", grow, t)
        last = dict(产=make + used, 损=wear + hit)
        if halted:
            continue
        # 银，单位万两
        L = B["守城赋"]
        debt = -silver.bal["债主"]
        interest = debt * B["营造司债"]["年息"]
        base = A["粮钱"]["守城赋细目_万两"]
        need = B["备战"]["级"][4]["万两"] if war else level["万两"]
        feed = A["粮钱"]["砖价细目_两"]["药食供养"] / 1e4
        extra = (care - 1) * (make * feed + base["剑仙薪养"]) + grow * feed  # 加减供养，与战后养回余量的药钱
        if war or step["级"]:
            spend = max(0, need - interest)
            earth = B["备战"]["全面细目_万两"]["土石河道"] if war else base["土石河道"]
        else:
            earth = max(P["土石下限"], base["土石河道"] - P["土石随债缩减"] * max(0, debt - B["营造司债"]["总额_万两"]))
            spend = base["守军"] + base["剑仙薪养"] + base["粮运"] + B["营造司债"]["抚恤_万两"] + earth + make * a("粮钱", "砖价") / 1e4
        spend += extra
        idle += max(0, base["土石河道"] - earth)
        scale = levy * (P["大战额派倍数"] if war else need / B["备战"]["级"][0]["万两"])
        got = 0.0
        for who, quota in L["额派_万两"].items():
            rate = L["当年实收率"][who]
            old, more = silver.bal["欠:" + who], 0 if who in refused else P["加派部分实收率"]
            asked = min(scale, 1) if who in refused else scale  # 拒认之后，加派不再入账
            silver.move("额派", "欠:" + who, quota * asked, t)
            pay = quota * (min(scale, 1) * rate + max(0, scale - 1) * min(rate, more))
            silver.move("欠:" + who, "营造司", pay + old * L["旧欠年补解率"], t)
            silver.move("欠:" + who, "核销", old * L["旧欠年核销率"], t)
            got += pay + old * L["旧欠年补解率"]
            if who not in refused and silver.bal["欠:" + who] > P["抗派线_年额倍数"] * quota:
                refused.add(who)
                events.append((t + 1, f"抗派线。{who}旧欠 {silver.bal['欠:' + who]:,.0f} 万两，过三年额派，拒认加派"))
        silver.move("城内税租", "营造司", L["长城自有收入"], t)
        silver.move("营造司", "军需营造", spend, t)
        silver.move("营造司", "利息", interest, t)
        cash = silver.bal["营造司"]
        if cash < 0:
            lent = min(-cash, max(0, P["可借上限"] - debt))
            silver.move("债主", "营造司", lent, t)
            gift = min(-cash - lent, grant)
            grant -= gift
            silver.move("朝廷特拨", "营造司", gift, t)
            silver.move("拖欠", "营造司", -cash - lent - gift, t)  # 借不到的部分，成了欠饷欠工钱
        else:
            late = min(cash, -silver.bal["拖欠"])
            silver.move("营造司", "拖欠", late, t)
            silver.move("营造司", "债主", min(cash - late, -silver.bal["债主"]), t)
        last.update(支=spend + interest, 收=got + L["长城自有收入"])
        if -silver.bal["拖欠"] > P["哗饷线"]:
            halted = t + 1
            events.append((halted, f"哗饷线。欠饷欠工 {-silver.bal['拖欠']:,.0f} 万两，银账停表"))
    snap(END, **last)
    return dict(rows=rows, 砖=bricks, 银=silver, 余=reserve, 期初=(wall0, stock0), 事=events)


def theory(s):
    """一段城满高所需的砖，重墙含归城砖道。"""
    li, zhang = a("长城", "里"), a("长城", "丈")
    face = a("长城", "砖长") * a("长城", "砖高")
    heavy = s["类"] == "重墙"
    n = s["长_里"] * li * a("长城", "重墙高" if heavy else "轻墙高") * zhang / face
    return n + s["归城砖道"] * a("长城", "砖道宽") * a("长城", "高坎") * zhang / face


def theory_total():
    return sum(map(theory, B["城段"]))


def hidden():
    """墙里没查出的空砖。返回（巡到就查得出, 照验砖误差漏过, 每轮漏过的比例）。"""
    v, x = B["验字"], X5["验砖"]
    seen = x["漏网率"]["在墙空砖"]
    miss = erfc((seen["起疑线_成"] - seen["读数中心_成"]) / x["误差_成"]["在墙敲听"] / sqrt(2)) / 2
    yearly = (theory_total() - sum(s["尚欠砖"] for s in B["城段"])) * a("长城", "砖自然年损") / 100
    turn = v["巡完一轮_年"]
    return yearly * turn / 2, yearly * (turn / 2 + turn * miss / (1 - miss)), miss


def new_year(place):
    """元日存粮，万石。五月数加四个月口粮，其间没有收成，也不计净进账。"""
    row = next(x for x in B["存粮"]["表"] if x["地"] == place)
    return row["存_万石"] + row["人口_万"] * B["存粮"]["人均年_石"] * 4 / 12


def works():
    """两万民夫干一季，要多少粮、多少钱，墙下的粮哪天跌破底线。

    本城的夫，平常口粮已在六十万人里，只另加重活多吃的五成。外来的夫没有算过，另加全份。"""
    g, f = B["存粮"], B["存粮"]["长城底线"]
    row = next(x for x in g["表"] if x["地"] == "长城")
    month = row["人口_万"] * g["人均年_石"] / 12
    eat = f["民夫_人"] * g["人均年_石"] * f["一季_日"] / 360 / 1e4
    local, guest = eat * (f["重活加食倍数"] - 1), eat * f["重活加食倍数"]
    left = lambda extra: (row["存_万石"] - extra - f["月"] * month) / month * 30
    return {"粮": eat, "本城夫另加": local, "外来夫另加": guest, "钱": f["民夫_人"] * f["一季_日"] * a("粮钱", "壮工日钱") / 1e4, "月": month,
            "底线": f["月"] * month, "破线": left(0), "添本城夫破线": left(local), "添外来夫破线": left(guest), "六月底": row["存_万石"] - 2 * month}


def show_public():
    print("城议公账，启动时")
    for x in B["城议公账"]["项"]:
        n = "，".join(f"{k} {v}" for k, v in x["数"].items()) if isinstance(x["数"], dict) else f"{x['数']:,}"
        print(f"  {x['名']}　{n} {x['单位']}　{x['谁报']}，{x['多久']}")


def schedule(rear=None, west_km=None, per_day=None):
    """告急以后各条路的完工日，与再攻日的窗口。第 0 日为一谷受创。"""
    c, h, e = B["萧家案预算"], B["运砖"], B["萧家案预算"]["再攻"]
    fork = c["首批越过分船口_日"]
    haul = h["码头到墙_km"] / h["上坡重车_km日"]
    daily = per_day or min(h["砖车_辆"] / h["砖车往返_日"], h["每日上墙上限"])
    tail = lambda n: h["卸船_日"] + haul + n / daily + h["试力_日"]
    west = (west_km or h["分船口到西码头_km"]) / h["重船逆水_km日"]
    east = h["分船口到东码头_km"] / h["重船逆水_km日"]
    back = h["分船口到东码头_km"] / h["空船顺水_km日"]
    reply = c["查损报缺_日"] + 2 * c["军报单程_日"] + c["朝廷议决_日"]
    n = c["来砖"]
    seal = c["查损报缺_日"] + c["沿城急递_日"] + c["东城请两人_日"] + c["驰往城西_日"] + c["印信到分船口_日"]
    again = lambda km: e["传令_日"] + km / e["行军_km日"] + e["整备_日"]
    default = next(x["到墙_km"] for x in e["后队驻地"] if x["id"] == e["默认"])
    act, wait = max(fork, seal) + west + tail(n), reply + west + tail(n)
    verdict = lambda d: "怎样走水路都迟" if d < act else "只有当场转舵来得及" if d < wait else "等回文也来得及"
    return {
        "日": {
            "三署凑齐、印信到分船口": seal, "官文回到城上": reply,
            "当场转西，六百块试力毕": act, "照旧往东，六百块试力毕": fork + east + tail(n),
            "对分，西边三百块试力毕": max(fork, seal) + west + tail(n / 2),
            "船停分船口等回文，再往西": wait,
            "先往东，得回文后折回西边": reply + h["卸船_日"] + back + west + tail(n),
            "东码头卸下，沿城陆运到西": reply + a("行程", "沿城路长") / h["沿城陆运_km日"] + n / daily + h["试力_日"],
        },
        "窗": (act, wait), "后队窗": tuple((d - e["传令_日"] - e["整备_日"]) * e["行军_km日"] for d in (act, wait)),
        "再攻": again(rear if rear is not None else default),
        "各地": [(x["名"], x["到墙_km"], again(x["到墙_km"]), verdict(again(x["到墙_km"]))) for x in e["后队驻地"]],
        "判": verdict, "赔": 1 + h["重船逆水_km日"] / h["空船顺水_km日"],
    }


def show_schedule(s):
    print("\n告急日程，第 0 日一谷受创。各项都是条件，不是既定史")
    for k, v in s["日"].items():
        print(f"  第 {v:4.1f} 日　{k}")
    lo, hi = s["窗"]
    print(f"  两难的窗口，再攻在第 {lo:.1f} 至 {hi:.1f} 日。后队离墙约 {s['后队窗'][0]:.0f} 至 {s['后队窗'][1]:.0f} 公里")
    for name, km, d, v in s["各地"]:
        print(f"  后队在{name}，{km} 公里，第 {d:4.1f} 日再攻　{v}")
    print(f"  本次所取再攻日，第 {s['再攻']:.1f} 日　{s['判'](s['再攻'])}")


def show(r, title):
    print(f"\n{title}")
    print(" T年初    在墙砖    存砖  城上余量  剑仙 | 上年产   上年损 | 上年支  上年收  营造司债  欠饷工钱  各国旧欠  河工欠修")
    for x in r["rows"]:
        near_war = r.get("大战年") is not None and -1 <= x["T"] - r["大战年"] <= 3
        if (x["T"] - START) % 5 and not near_war and x is not r["rows"][-1]:
            continue
        f = lambda k, w: f"{abs(x[k]):>{w},.0f}" if k in x else " " * (w - 1) + "-"
        print(f"{x['T']:>+5}", f("墙", 10), f("库", 7), f("余量", 8), f("剑仙", 6), "|", f("产", 6), f("损", 8), "|",
              f("支", 6), f("收", 7), f("债", 8), f("拖欠", 9), f("旧欠", 9), f("欠修", 9))
    for t, note in r["事"]:
        print(f"  T{t:+d} 年初　{note}")
    if any("哗饷线" in note for _, note in r["事"]):
        print("  往后的出口：" + "，".join(x["路"] for x in B["触线"]["出口"]))
        print("  渐紧到此停表。" if r["名"] == "渐紧" else "  此后只列砖账，假设次年已找到出口，供养照旧。")


def check(runs):
    bad = []

    def ok(name, cond, note=""):
        print(("  合  " if cond else "  不合 ") + name + (f"　{note}" if note else ""))
        if not cond:
            bad.append(name)

    near = lambda x, y, tol=.01: abs(x - y) <= tol * max(abs(y), 1)
    print("\n自检")
    for name, r in runs.items():
        b, s, m = r["砖"], r["银"], r["余"]
        end = r["rows"][-1]
        born = sum(r["期初"]) + b.total(src="新刻") + b.total(src="透支")
        gone = b.total(dst="自然耗尽") + b.total(dst="战损")
        ok(f"{name}，砖守恒", near(born - gone, end["墙"] + end["库"], 1e-9), f"{born:,.0f} − {gone:,.0f} = {end['墙'] + end['库']:,.0f}")
        ok(f"{name}，余量守恒", near(m.total(dst="余量") - m.total(src="余量"), end["余量"], 1e-9))
        ok(f"{name}，透支砖数等于付出的余量", near(m.total(dst="透支刻砖"), b.total(src="透支"), 1e-9))
        owed = sum(s.total(src=k) - s.total(dst=k) for k in ("债主", "拖欠"))
        end = [x for x in r["rows"] if "债" in x][-1]
        spent = s.total(dst="军需营造") + s.total(dst="利息")
        income = s.total(dst="营造司") - sum(s.total(src=k, dst="营造司") for k in ("债主", "拖欠"))
        ok(f"{name}，债与拖欠等于旧债加历年支减收", near(owed, B["营造司债"]["总额_万两"] + spent - income + s.bal["营造司"], 1e-9)
           and near(owed, end["债"] + end["拖欠"], 1e-9), f"{owed:,.0f} 万两")
        ok(f"{name}，各账无负数", min(min(x[k] for k in ("墙", "库", "余量", "旧欠", "债", "拖欠") if k in x) for x in r["rows"]) >= -EPS)
        halt = [t for t, note in r["事"] if "哗饷线" in note]
        ok(f"{name}，欠饷过线便停表", all(x.get("拖欠", 0) <= P["哗饷线"] or x["T"] in halt for x in r["rows"]))
        ok(f"{name}，墙砖不超过满高", max(x["墙"] for x in r["rows"]) <= theory_total() + EPS)
    segs = B["城段"]
    tot = lambda k: sum(x[k] for x in segs)
    ok("城长三百里，重墙九十里", tot("长_里") == a("长城", "城长") and sum(x["长_里"] for x in segs if x["类"] == "重墙") == a("长城", "重墙长"))
    ok("满高用砖合锚点", near(theory_total(), a("长城", "在墙砖")), f"{theory_total():,.0f}")
    ok("启动时在墙五十六万块", near(theory_total() - tot("尚欠砖"), 560000, 1e-4))
    ok("驻军与剑仙合锚点", tot("驻军") + B["后营"]["驻军"] == a("人口", "守军") * 1e4 and tot("剑仙") + B["后营"]["轮休与机动剑仙"] == a("修行者", "长城常驻剑仙"))
    ok("存砖三千", tot("存砖") + B["后营"]["北仓存砖"] == a("长城", "存砖"))
    ok("归城砖道二百二十五道", tot("归城砖道") == 225)
    v, (low, real, miss) = B["验字"], hidden()
    ok("墙里没查出的空砖合验砖误差", near(v["墙中未查出的空砖"], real) and near(v["验房估数"], low) and v["未查出_区间"][0] <= real <= v["未查出_区间"][1],
       f"巡到就查得出 {low:,.0f}，每轮漏 {miss:.1%} 时 {real:,.0f} 块")
    fee = A["粮钱"]["砖价细目_两"]["药食供养"] + A["粮钱"]["砖价细目_两"]["剑仙酬劳"]
    thin = next(x for x in X5["验砖"]["造假"] if x["名"] == "薄字")["付出_份"] / a("刻砖", "一砖")
    ok("薄字照实定作半等，得钱少于所付", v["半等"]["供养酬劳_成"] / 10 < thin, f"付 {thin:.0%} 修为，得 {fee * v['半等']['供养酬劳_成'] / 10:.0f} 两，足等 {fee} 两")
    pub = {x["id"]: x["数"] for x in B["城议公账"]["项"]}
    ok("城议公账合各表", (pub["di-cun"], pub["cun-zhuan"], pub["qian-zhuan"], pub["cun-liang"], pub["jiu-qian"])
       == (B["底存"]["每谷"], a("长城", "存砖"), tot("尚欠砖"), round(new_year("长城")), B["守城赋"]["旧欠_万两"]))
    ok("欠夫钱装得进营造司债其余一项", near(pub["qian-xiang"]["夫钱"], 10000 * 90 * a("粮钱", "壮工日钱") / 1e4) and pub["qian-xiang"]["夫钱"] < B["营造司债"]["欠谁"]["其余"])
    ok("空砖与空额不进公账", not any(w in json.dumps(B["城议公账"]["项"], ensure_ascii=False) for w in ("空砖", "空额")) and B["城议公账"]["知情"]["不进公账"] == ["裁定者"])
    seats, rule = sum(B["官制"]["城议"]["席位"].values()), B["官制"]["城议"]["章程"]
    ok("城议二十一席，十一票是全席过半", seats == 21 and rule["通过_票"] == seats // 2 + 1 <= rule["开会_席"])
    hut = B["营房"]
    ok("营房住得下歇着的两班，修缮装得进土石河道", near(sum(hut["各段住_人"].values()), hut["间"] * hut["一间住_人"], 1e-3) and sum(x["驻军"] for x in B["城段"]) * 2 // 3 == hut["间"] * hut["一间住_人"]
       and near(hut["间"] * hut["每间每年修缮_两"] / 1e4, hut["每年修缮_万两"]) and hut["每年修缮_万两"] < .01 * A["粮钱"]["守城赋细目_万两"]["土石河道"], f"{hut['每年修缮_万两']} 万两")
    N, card, men, cadre = B["季账"]["空名三情形"], B["守卒"]["岁费分账_两"], B["季账"]["人账"]["守军"], B["季账"]["人账"]["城上修士"]
    each, ghosts, cut = sum(card.values()), B["季账"]["空名_人"], N["从哪里匀"]
    ok("空名的饷正是活人的灶与甲上匀去的，各有归处", near(each * men / 1e4, A["粮钱"]["守城赋细目_万两"]["守军"]) and near(ghosts * each / men, cut["每人匀去_两"])
       and near(cut["灶与衣甲_册上_两"] - cut["每人匀去_两"], cut["灶与衣甲_实花_两"]) and near(cut["灶与衣甲_册上_两"], card["灶上菜盐柴"] + card["衣甲弓弦"]) and sum(N["归处_人"].values()) == ghosts,
       f"每人 {ghosts * each / men:.2f} 两")
    ok("药名顶得上四境的半份药", near(N["归处_人"]["药名"] * each, A["修行者"]["城上四境"]["值"] * cadre["四境药食_两每年"] / 2, .01))
    j, foot = B["牛绞"], B["守卒"]["脚班"]
    ok("五头牛一刻吊得起一趟，脚班上得完", j["一趟_吨"] * 1e3 * 10 * j["升_m"] / j["起落总效率"] / (24.35 * 3600 / 96) <= j["每架牛"] * 480 and foot["合计"] == foot["每道"] * tot("归城砖道") and foot["合计"] / 2 / j["一趟_人"] / j["架"] < 3)
    k = works()
    ok("两万民夫一季吃不空仓，工钱才重", k["外来夫另加"] < .02 * new_year("长城") and k["钱"] > 10 * k["粮"] * a("粮钱", "米价"),
       f"本城夫另加 {k['本城夫另加']:.2f}，外来夫 {k['外来夫另加']:.2f} 万石，工钱 {k['钱']:.0f} 万两")
    ok("墙下的粮在五月下旬跌破五个月", 15 < k["添外来夫破线"] < k["添本城夫破线"] < k["破线"] < 30, f"底线 {k['底线']:.1f} 万石，五月第 {k['破线']:.0f} 日，添本城夫早 {k['破线'] - k['添本城夫破线']:.1f} 日，外来夫早 {k['破线'] - k['添外来夫破线']:.1f} 日，六月底 {k['六月底']:.0f} 万石")
    import season
    with contextlib.redirect_stdout(io.StringIO()):
        fine = season.check()
    ok("季账四季合年账，细目见 season.py --自检", fine)
    L, F = B["守城赋"], B["朝廷财政"]
    quota = sum(L["额派_万两"].values())
    ok("额派合守城赋细目", quota == sum(A["粮钱"]["守城赋细目_万两"].values()), f"{quota} 万两")
    ok("各国岁入合锚点", sum(L["岁入_万两"].values()) == a("粮钱", "岁入"))
    ok("旧欠分国合总数", sum(L["旧欠分国_万两"].values()) == L["旧欠_万两"])
    ok("旧欠增减大致相抵", near(sum(q * (1 - L["当年实收率"][w]) for w, q in L["额派_万两"].items()), L["旧欠_万两"] * (L["旧欠年补解率"] + L["旧欠年核销率"]), .02))
    ok("抚恤加借息合锚点", near(B["营造司债"]["抚恤_万两"] + B["营造司债"]["总额_万两"] * B["营造司债"]["年息"], A["粮钱"]["守城赋细目_万两"]["抚恤借息"], .02))
    ok("营造司债分项", sum(B["营造司债"]["欠谁"].values()) == B["营造司债"]["总额_万两"] == sum(x["放营造款"] for x in B["钱庄"]))
    ok("朝廷收支差", sum(F["岁出"].values()) - F["岁入"] == F["岁亏"], f"{F['岁亏']} 万两")
    ok("领修份额十成", near(sum(x["份额_成"] for x in B["领修世家"]) + B["散商份额_成"], 10, 1e-9))
    ok("石场年供合年产", sum(x["年供砖坯"] for x in B["石场"]) == a("长城", "平年产砖"))
    ok("全面备战细目三千万两", sum(B["备战"]["全面细目_万两"].values()) == a("粮钱", "备战守城赋"))
    r = B["备战"]["全面年刻率"]
    ok("全面年刻率合产砖", near(sum(a("修行者", k) * r[j] for k, j in (("长城常驻剑仙", "常驻"), ("后方专刻剑仙", "后方"), ("其余剑仙", "其余"))), B["备战"]["级"][4]["产砖"]))
    ok("日历首尾相接", all(y["起"] == x["止"] + 1 for x, y in zip(B["一砖日历"], B["一砖日历"][1:])) and B["一砖日历"][-1]["累计付_两"] + A["粮钱"]["砖价细目_两"]["利息与经手"] == a("粮钱", "砖价"))
    ok("剑砖漏银", near(sum(B["漏银_每砖两"].values()) * a("长城", "平年产砖") / 1e4, B["全城漏银_万两"]["剑砖"]), f"每砖 {sum(B['漏银_每砖两'].values())} 两")
    ok("新政首年银账", sum(B["新政"]["首年银账_万两"].values()) == B["新政"]["版本"][-1]["首年要银"])
    X = B["萧家底账_万两"]
    owe, net = sum(X["负债"].values()), sum(X["资产"].values()) - sum(X["负债"].values())
    quick = sum(n * X["急卖折扣"][k] for k, n in X["资产"].items())
    ok("萧家账面有余，急卖不够还", net > 0 and quick < owe, f"净产 {net}，急卖 {quick:.0f}，须还 {owe} 万两")
    c, s = B["萧家案预算"], schedule()
    brk = c["缺口宽_m"] * a("长城", "重墙高") * a("长城", "丈") / 2
    ok("缺口减去现砖，约合首批", near(brk - c["西谷存砖"] - c["就地急砖"], c["来砖"], .03), f"缺口 {brk:.0f} 块")
    src, cold = c["就地急砖来历"], next(x for x in B["城段"] if x["id"] == "leng-quan-gu")
    ok("就地急砖等于精石加粗坯，石匠赶得及", sum(src.values()) == c["就地急砖"] and src["精石"] == cold["存精石"]
       and src["粗坯"] * B["石匠工日"]["急砖"] <= cold["驻段精修石匠"] * s["窗"][0])
    ok("告急窗口有宽度", s["窗"][1] > s["窗"][0], f"第 {s['窗'][0]:.1f} 至 {s['窗'][1]:.1f} 日")
    ok("启动时存砖足够，两难不成立", cold["存砖"] + c["就地急砖"] + B["后营"]["北仓存砖"] >= brk)
    old, rule = c["旧砖与石料"], X5["刻字"]["重刻"]
    ok("旧砖口径与修行细则相同", all(old[x] == rule[y] for x, y in (("可用比例", "可用比例"), ("每块石匠工", "石匠工"), ("全城年可用_块", "全城年可用_块"))))
    retired = (theory_total() - tot("尚欠砖")) * a("长城", "砖自然年损") / 100
    lo, hi = (retired * r for r in old["可用比例"])
    ok("一年能再用的旧砖在百块上下，补不上来砖", lo <= old["全城年可用_块"] <= hi and hi < c["来砖"], f"{lo:.0f} 至 {hi:.0f} 块，推演未计入")
    blast = brk * X5["验砖"]["损耗"]["超载每废一砖_kJ"] / 1e6
    ok("借势一击撞得开缺口", near(blast, c["缺口成因"]["约费_GJ"], .02) and blast < a("能量", "借势上限"), f"{blast:.2f} 吉焦")
    d = B["戴罪刻字"]["旁人代刻"]
    cap, done = d["先例_块"]["总数"] * d["上限_成"] / 10, d["先例_块"]["代刻"]
    ok("贺兰舟先例在代刻一成以内", done <= cap, f"上限 {cap:.1f} 块，补了 {done} 块")
    w = B["悬石井"]
    ok("悬石放力乘效率，正好托一人", near(w["石重_kg"] * 10 * w["井深_m"] * w["起落总效率"], 80 * 10 * 100) and w["井深_m"] * w["滑轮倍数"] == 100)
    W = B["停战十年"]
    ok("停战后每年自然耗尽要补的砖，叩山兽撞废的另加", near(theory_total() * a("长城", "砖自然年损") / 100, W["砖仍须年产"], .005))
    print("自检通过" if not bad else f"有 {len(bad)} 项不合")
    return not bad


def main():
    p = argparse.ArgumentParser(description="长城砖账与银账")
    p.add_argument("--情形", choices=["基线", "渐紧", "大战"], help="只打印一种，默认打印基线与大战")
    p.add_argument("--大战年", type=int, default=10)
    p.add_argument("--战损", type=float, help="每年战损块数，覆盖平年与渐紧的取值")
    p.add_argument("--供养", type=float, default=1.0, help="0 困顿，1 寻常，2 优养")
    p.add_argument("--摊派", type=float, default=1.0, help="额派倍数")
    p.add_argument("--特拨", type=float, default=0.0, help="朝廷肯补的库银总数，万两，欠饷时先用")
    p.add_argument("--后队", type=float, help="敌军后队离墙公里数")
    p.add_argument("--西程", type=float, help="分船口到西码头公里数")
    p.add_argument("--日上墙", type=float, help="每日上墙块数")
    p.add_argument("--公账", action="store_true", help="只印城议人人看得到的账")
    p.add_argument("--自检", action="store_true", help="只自检")
    x = p.parse_args()
    if x.公账:
        return show_public()
    if not START <= x.大战年 < END:
        p.error(f"大战年须在 {START} 至 {END - 1} 之间")
    if not 0 <= x.供养 <= 2 or x.摊派 < 0 or (x.战损 or 0) < 0 or x.特拨 < 0:
        p.error("供养取 0 至 2，摊派、战损与特拨不能为负")
    if (x.后队 or 0) < 0 or any(v is not None and v <= 0 for v in (x.西程, x.日上墙)):
        p.error("后队不能为负，西程与日上墙须大于零")
    runs = {}
    for mode in ("基线", "渐紧", "大战"):
        runs[mode] = run(mode, x.大战年 if mode == "大战" else None, x.战损, x.供养, x.摊派, x.特拨)
        runs[mode]["名"] = mode
        if mode == "大战":
            runs[mode]["大战年"] = x.大战年
    if not x.自检:
        print("砖与余量以块计，银以万两计。余量指城上剑仙不失起笔资格时还能刻的块数。")
        for mode in ([x.情形] if x.情形 else ["基线", "大战"]):
            show(runs[mode], {"基线": "平年基线", "渐紧": "渐紧，断流后边情逐级变坏的一种倾向", "大战": f"假想空前大战一年，放在 T{x.大战年:+d}"}[mode])
        show_schedule(schedule(x.后队, x.西程, x.日上墙))
    sys.exit(0 if check(runs) else 1)


if __name__ == "__main__":
    main()
