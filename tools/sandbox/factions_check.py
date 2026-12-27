#!/usr/bin/env python3
"""核对诸国诸部的人口、剑仙、军力、钱粮、难民与消息里程。只用标准库，不改文件。

  python3 tools/sandbox/factions_check.py            自检
  python3 tools/sandbox/factions_check.py --表        打印各方一览
  python3 tools/sandbox/factions_check.py --加派       添哨、增粮各若成真，北方五国几年后欠过三年
  python3 tools/sandbox/factions_check.py --消息       各条线路要走几日，各方几日后得讯
  python3 tools/sandbox/factions_check.py --去处       离乡两端、肯收、运粮、停垦一并对照
  python3 tools/sandbox/factions_check.py --收成       照收成日历逐月印出各家的存粮
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import geo

DATA = Path(__file__).resolve().parents[2] / "world/沙盘/数据"
load = lambda n: json.loads((DATA / f"{n}.json").read_text(encoding="utf-8"))
W, A, B = load("势力"), load("锚点"), load("营造")
F = {f["id"]: f for f in W["势力"]}
H = {h["id"]: h for h in W["首领"]}
FIVE = ["jun-guo", "huan-guo", "cheng-guo", "shuo-guo", "ming-guo"]
NORTH = ["qu-guo", "li-guo", "cang-guo", "ting-guo", "gukou-zhubu"]
RIVER = ["shang-jin-cheng", "sha-zao-cheng", "san-cha-cheng", "xia-jin-cheng", "jing-kou-cheng"]
INNER = ["chang-ling-meng", "yu-ling-ya", "yu-yin", "lan-yi", "da-huang"]
MONTHLY = 2.7 / 12  # 每人每月口粮，石


def months(f):
    """存粮够本地人口吃几个月。"""
    return f["钱粮"]["存粮_万石"] / f["人口_万"] / MONTHLY if f["人口_万"] else None


def campaign(f):
    """可动银撑得起几年出征。不含临时加赋与借款。"""
    m = f["军力"]
    cost = (m["出征_万"] or 0) * (m["战时每兵年费_两"] or 0)
    return f["钱粮"]["可动_万两"] / cost if cost else None


def arrears(fund=1010, years=30):
    """守城费升到 fund 万两后，各国第几年欠过三年。以平年额派计年数，实收率不变。"""
    fee = B["守城赋"]
    pay = fee["旧欠年补解率"] + fee["旧欠年核销率"]
    out = {}
    for i in FIVE:
        s = F[i]["守城赋"]
        owe, crossed = s["旧欠_万两"], None
        for n in range(1, years + 1):
            owe += s["额派_万两"] * fund / 1010 * (1 - s["当年实收率"]) - owe * pay
            if crossed is None and owe > 3 * s["额派_万两"]:
                crossed = n
        out[i] = (s["旧欠_万两"] / s["额派_万两"], crossed)
    return out


def exodus(thrift=False):
    """无人赈济时逐年离乡的人，万。thrift 取支流也只种一季粟的一端。只供裁定。"""
    book = lambda r: r["大河人口账"]["支流也种一季粟"] if thrift else r["大河人口账"]
    return {r["T"]: book(r)["当年离乡_万"] for r in load("天时")["逐年"]}


def full(folk, room):
    """累计离乡在哪一年超过 room 万，没有则返回 None。"""
    total = 0
    for t, n in folk.items():
        total += n
        if total > room:
            return t


def willing():
    """大河流域以外眼下三年肯收的人，万。五国须晏朝立册付钱，眼下不算。"""
    return sum(f["难民"].get("眼下肯收_万", f["难民"]["三年肯收_万"]) for i, f in F.items() if i not in RIVER)


def granary(i):
    """平年十二个月的月底存粮，万石，从五月排到次年四月。"""
    row = next(x for x in W["收成日历"]["表"] if x["id"] == i)
    left, eat, out = F[i]["钱粮"]["存粮_万石"], F[i]["人口_万"] * B["存粮"]["人均年_石"] / 12, []
    for m in [5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3, 4]:
        left += sum(r["净进_万石"] for r in row["进"] if r["月"] == m) - eat
        out.append((m, left, left / eat))
    return out


def show_granary():
    print("月底存粮，万石（够吃几个月）。平年")
    for x in W["收成日历"]["表"]:
        print(F[x["id"]]["名"] + "　" + "　".join(f"{m}月 {v:.0f}（{k:.1f}）" for m, v, k in granary(x["id"])))


def check():
    bad = []

    def ok(name, cond, note=""):
        print(f"[{'通过' if cond else '不符'}] {name}{'：' + str(note) if note != '' else ''}")
        if not cond:
            bad.append(name)

    def same(name, got, want, tol=0.0):
        ok(name, abs(got - want) <= tol + 1e-6, f"{got:,.6g}，应为 {want:,.6g}")

    pop = lambda ids: sum(F[i]["人口_万"] for i in ids)
    arm = lambda ids, k: sum(F[i]["军力"].get(k) or 0 for i in ids)
    cash = lambda ids, k: sum(F[i]["钱粮"][k] or 0 for i in ids)
    people, monks = (lambda k: A["人口"][k]["值"]), (lambda k: A["修行者"][k]["值"])
    human = [i for i, f in F.items() if f["边"] == "人族"]
    south = [i for i, f in F.items() if f["边"] == "蛮荒"]

    for name, ids, want in (
        ("人族人口", human, "人族"), ("中原人口", ["yan-chao"], "中原"), ("白芦川人口，含长城", ["bailu-chuan", "chang-cheng"], "白芦川"),
        ("北方五国人口", FIVE, "北方诸国"), ("沿海山地人口", ["yanhai-shandi"], "人族沿海与山地"),
        ("蛮荒人口", south, "蛮荒"), ("北境人口", NORTH, "北境"), ("大河流域人口", RIVER, "大河流域"),
        ("腹地其余人口", INNER, "腹地其余"), ("湖区人口", ["tan-mu-hui"], "湖区"), ("蛮荒沿海人口", ["donghai-shangmeng"], "蛮荒沿海")):
        same(name + "，万", pop(ids), people(want))
    same("人族剑仙", arm(human, "剑仙"), monks("人族剑仙"))
    same("长城常驻与后方剑仙", arm(["chang-cheng"], "剑仙"), monks("长城常驻剑仙") + monks("后方专刻剑仙"))
    same("蛮荒剑仙", arm(south, "剑仙"), monks("蛮荒剑仙"))
    same("蛮荒大修士", arm(south, "大修士_含剑仙"), monks("蛮荒大修士"))
    ok("各部大修士不少于剑仙", all(F[i]["军力"]["大修士_含剑仙"] >= F[i]["军力"]["剑仙"] for i in south))
    same("长城守军，万", F["chang-cheng"]["军力"]["常备_万"], people("守军"))
    print(f"      常备：人族 {arm(human, '常备_万') + F['yan-chao']['驻川禁军_万']:.1f} 万，蛮荒 {arm(south, '常备_万'):.1f} 万；"
          f"蛮荒自愿出征上限 {arm(south, '出征_万'):.1f} 万")

    grain = {r["地"]: r["存_万石"] for r in B["存粮"]["表"]}
    for name, ids in (("长城", ["chang-cheng"]), ("白芦川其余", ["bailu-chuan"]), ("中原", ["yan-chao"]), ("北方诸国", FIVE), ("蛮荒北境", NORTH)):
        same(name + "存粮，万石", cash(ids, "存粮_万石"), grain[name])
    crops = W["收成日历"]
    for x in crops["表"]:
        path = granary(x["id"])
        ok(f"{F[x['id']]['名']}的粮一年接得上", abs(path[-1][1] - F[x["id"]]["钱粮"]["存粮_万石"]) < 1 and min(v for _, v, _ in path) > 0, "最紧在 {}月底，够吃 {:.1f} 个月".format(*(lambda t: (t[0], t[2]))(min(path, key=lambda t: t[2]))))
    ok("收成日历的归并与存粮表相同", set(crops["归并"]) == set(grain) and {i for v in crops["归并"].values() for i in v} <= {x["id"] for x in crops["表"]})
    fee = B["守城赋"]
    for name, ids in (("中原", ["yan-chao"]), ("白芦川", ["bailu-chuan"]), ("北方诸国", FIVE), ("沿海与山地", ["yanhai-shandi"])):
        same(name + "岁入，万两", cash(ids, "岁入_万两"), fee["岁入_万两"][name])
    levy = lambda k: sum(F[i]["守城赋"][k] for i in FIVE)
    same("五国额派，万两", levy("额派_万两"), fee["额派_万两"]["北方诸国"])
    same("五国旧欠，万两", levy("旧欠_万两"), fee["旧欠分国_万两"]["北方诸国"])
    same("五国当年实收率", sum(F[i]["守城赋"]["额派_万两"] * F[i]["守城赋"]["当年实收率"] for i in FIVE) / levy("额派_万两"), fee["当年实收率"]["北方诸国"], .01)
    ok("五国启动时都没有欠过三年", all(v[0] < 3 for v in arrears().values()))
    ok("五国平年不加派，不会自己触线", all(v[1] is None for v in arrears().values()))
    same("白芦川赋税去向，万两", sum(F["bailu-chuan"]["赋税去向_万两"].values()), fee["岁入_万两"]["白芦川"])
    same("晏朝可动银，万两", F["yan-chao"]["钱粮"]["可动_万两"], B["朝廷财政"]["可动库银"])
    cost = F["yan-chao"]["军力"]["常备_万"] * 65
    ok("晏朝养得起常备", cost <= B["朝廷财政"]["岁出"]["边军禁军与北防"], f"{cost:.0f} 万两")
    heavy = [f["名"] for f in F.values() if f["钱粮"]["岁入_万两"] and not f["军力"]["自备马粮"] and f["id"] not in ("yan-chao", "zong-men")
             and f["军力"]["常备_万"] * (55 if f["边"] == "人族" else 35) > .55 * f["钱粮"]["岁入_万两"]]
    ok("其余各方军费不过岁入五成半", not heavy, "、".join(heavy))

    want = lambda ids: sum(F[i]["难民"]["三年肯收_万"] for i in ids)
    room = B["安置容量_万人"]
    same("北境容量，万", sum(F[i]["难民"]["容量_万_仅裁定者"] for i in NORTH), room["蛮荒北境余量_仅裁定者"])
    same("五国三年肯收，万", want(FIVE), 3 * room["北方诸国起初每年"])
    over = [f["名"] for f in F.values() if f["难民"]["容量_万_仅裁定者"] is not None and f["难民"]["三年肯收_万"] > f["难民"]["容量_万_仅裁定者"]]
    ok("没有哪家答应得比容得下的多", not over, "、".join(over))
    now, best = willing(), 600 + want(FIVE + ["donghai-shangmeng", "tan-mu-hui"]) + room["白芦川三年累计"] + room["长城临时"]
    for name, folk in (("人多的一端", exodus()), ("人少的一端", exodus(True))):
        leave = sum(n for t, n in folk.items() if t <= 0)
        ok(name + "，肯收的装不下要走的", now < best < leave,
           f"离乡 {leave:.0f}，肯收 {now:.0f}（T{full(folk, now):+d} 满），谈到最好 {best:.0f}（T{full(folk, best):+d} 满），仍缺 {leave - best:.0f} 万")
        ok(name + "，断流以前收得下", sum(n for t, n in folk.items() if t <= -18) < now)
    same("人口账起点，万", load("天时")["逐年"][0]["大河人口账"]["年初人口_万"], pop(RIVER))

    g = W["粮路"]
    fed = {i: min(F[i]["难民"]["三年肯收_万"], q / g["每人三年口粮_石"]) for i, q in g["各家三年放得出_万石"].items()}
    ok("每家肯收的都列了粮", set(fed) == {i for i, f in F.items() if f["难民"]["三年肯收_万"] and i not in RIVER})
    fed = {i: v for i, v in fed.items() if F[i]["难民"].get("眼下肯收_万", 1)}
    short = now - sum(fed.values())
    sea = geo.SEA
    ship = {x["等"]: (x["人族_艘"] + x["东海商盟_艘"]) * x["载货_吨"] for x in sea["船"]}
    ok("眼下肯收，正文、粮路与逐家相加相同", all(f"{now:.0f} 万" in t for t in ((DATA.parent / "诸国诸部.md").read_text(encoding="utf-8"), g["低端成立的条件"][4])), f"{now:.0f}")
    print(f"      自家的粮养得住 {sum(fed.values()):.0f} 万，另 {short:.0f} 万要靠外粮，三年共 {short * g['每人三年口粮_石']:.0f} 万石；全天下海船一趟载 {sum(ship.values()) / 1e4:.1f} 万吨")
    for k, v in g["海运一年_万吨"].items():
        ok(f"海运粮折人，{k}", abs(v / .2 - g["海运养得活_万人"][k]) < 4, f"{v} 万吨合 {v * 1000 / 75:.0f} 万石")
    for name, folk in (("人多", exodus()), ("人少", exodus(True))):
        leave = sum(n for t, n in folk.items() if t <= 0)
        ok(f"三条路用尽仍有人没着落，{name}的一端", best + g["海运养得活_万人"]["全数上阵"] < leave,
           f"还差 {leave - best - g['海运养得活_万人']['全数上阵']:.0f} 至 {leave - best - g['海运养得活_万人']['大力征调']:.0f} 万")
    k, u = W["湖区垦田"], W["上游停垦"]
    ok("停垦一半的粮与人相合", u["停一半少收_万石"] == k["公顷"] * 15 / 1e4 * k["净产_石每亩"] / 2 and u["停一半的垦户_万"] == k["耕种人口_万"] / 2)

    port = W["守港兵"]
    ok("守港兵都在本方兵额之内", port["芦口"]["人"] <= F["bailu-chuan"]["军力"]["常备_万"] * 1e4 and port["东角"]["人"] <= F["yanhai-shandi"]["军力"]["常备_万"] * 1e4)
    k = W["湖区垦田"]
    mu, eaten = k["公顷"] * 15 / 1e4, F["tan-mu-hui"]["人口_万"] * 2.7
    ok("湖区垦田摊得开", mu / F["tan-mu-hui"]["人口_万"] < 4 and 400 < k["每年引水_km3"] * 1e12 / (k["公顷"] * 1e4) < 900,
       f"{mu:.0f} 万亩，灌水 {k['每年引水_km3'] * 1e12 / (k['公顷'] * 1e4):.0f} 毫米，净产 {mu * k['净产_石每亩']:.0f} 万石，全区口粮 {eaten:.0f}")

    q = W["旱盟"]
    war = next(x for x in load("往事")["战史"] if x["T"] == -38)
    loss = load("往事")["T-38之战"]["伤亡_万"]
    same("旱盟出兵，万", sum(q["兵_万"].values()), war["攻_万"], 1e-3)
    same("旱盟阵亡，万", sum(q["死_万"].values()), loss["攻"], 1e-3)
    same("守方，万", people("守军") + sum(q["守方援军_万"].values()), war["守_万"], 1e-3)
    owed = {d["借"]: d["数"] for d in W["关系"]["粮债_万石"] if d["欠"] == "han-meng"}
    ok("旱盟粮债对得上三侯出粮", owed == {"qu-guo": q["粮_万石"]["渠"], "cang-guo": q["粮_万石"]["苍"], "ting-guo": q["粮_万石"]["汀"]})
    eat = sum(q["兵_万"].values()) * q["历时_月"] * MONTHLY
    ok("旱盟粮够兵吃，余下耗在途中", eat < sum(q["粮_万石"].values()), f"兵吃 {eat:.0f}，共出 {sum(q['粮_万石'].values())} 万石")

    scrap = {x["T"]: x["报废"] for x in load("往事")["战史"] if isinstance(x["T"], int)}
    ok("报废的砖合锚点末段战损的一半", scrap[-61] + scrap[-38] == 5300 == (load("锚点")["砌城阶段"]["各段"][-2][3] - 100) * 53 and war["报废"] < war["打坏"], f"T-61 {scrap[-61]}，T-38 {scrap[-38]}")

    m = W["攻守器械"]["T-38 两谷合计"]
    stone = m["每日可发_架"] * m["每架日发"] * m["交战日"] * 80 / 4800
    rub, hit = m["大修士贴墙人次"], m["齐击"]
    total = stone + rub["人"] * rub["日"] * rub["每日磨砖"] + hit["次"] * hit["每次砖"]
    ok("T-38 打坏的砖拼得出来", abs(total / war["打坏"] - 1) < .05, f"投石 {stone:,.0f}，合计 {total:,.0f} 块")
    pair = load("修行")
    find = lambda v: next((r for x in (v.values() if isinstance(v, dict) else v if isinstance(v, list) else ()) for r in [x if isinstance(x, dict) and "T-38投石打坏_块" in x else find(x)] if r), None)
    pair = find(pair)
    ok("T-38 投石与交战日合修行细则的对账", pair["交战日"] == m["交战日"] and pair["两谷每日_架"] == m["每日可发_架"] and abs(stone - pair["T-38投石打坏_块"]) < 50, f"{stone:,.0f} 块，{m['交战日']} 日")
    g, n = W["攻守器械"]["每架护机"], 300
    crew = n * (g["机班"] + g["弩手"] + g["幔网与盾"]) / 1e4
    print(f"      三百架要机班与护机 {crew:.1f} 万人、大修士 {n * g['大修士']:.0f} 位，尚未算木匠与运木")
    d = W["攻守器械"]["守方"]
    ok("守方器械用人不过重墙守军两成", d["床弩"] * d["每弩人"] + d["投石机"] * d["每机人"] <= .2 * 60000)

    need = lambda k: sum(x["T负30"] for x in W["会盟门槛"][k]["项"]) >= W["会盟门槛"][k]["要"]
    ok("启动时没有北伐合盟，没有共主，也没有诸国会认", not any(need(k) for k in ("北伐合盟", "共主名号", "诸国认定大举进攻")))
    ok("都城都在地点表", all(f["都城"] in geo.P for f in F.values()), "、".join(f["名"] for f in F.values() if f["都城"] not in geo.P))
    ok("首领都有其人，且归属相符", all(f["首领"] in H for i, f in F.items() if i != "zong-men") and all(h["势力"] in F for h in H.values()))
    names = [h["名"] for h in H.values()]
    ok("首领不重名", len(names) == len(set(names)))
    ok("隐秘条条标了知情", all(s.get("知情") for s in W["隐秘"]))
    group = set(F) | {"five-kingdoms", "ling-xiu-shijia"}
    ok("条件表的各方都认得", all(e["方"] in group for e in W["条件表"]))
    ok("八件事各有四方以上表态", all(sum(e["事"] == k for e in W["条件表"]) >= 4 for k in ("断流", "查账", "加赋", "议凿", "引水说破", "叩关", "添棚", "谈判")))
    ok("条件表条条写了代价", all(e.get("代价") for e in W["条件表"]))
    ok("共主四道门都有明路、开门的人和开不了的后果", len(W["共主之路"]["四道门"]) == 4 and all(d["明路"] and d["谁能开"] and d["开不了"] for d in W["共主之路"]["四道门"]))
    ok("得讯各段都走得通", all(heard(x) is not None for x in W["得讯"]))
    ok("消息线路都走得通", all(days(x) for x in W["消息"]["线路"]))
    print("\n" + ("全部通过" if not bad else f"{len(bad)} 项不符：" + "、".join(bad)))
    return not bad


def heard(x):
    """这一方几日后得讯。羽信按每日二百公里算。"""
    if "日" in x:
        return x["日"]
    total = 0
    for a, b, by in x["段"]:
        r = geo.route(a, b, "良马" if by == "羽信" else by)
        if not r:
            return None
        total += r[1] / 200 if by == "羽信" else r[0]
    return total


def days(x):
    r = geo.route(x["从"], x["到"], x.get("借路", x["走"]))
    return r and (r[1], r[1] / x["日行_km"] if "日行_km" in x else r[0])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for flag in ("--表", "--加派", "--消息", "--去处", "--收成"):
        ap.add_argument(flag, action="store_true")
    o = ap.parse_args()
    if getattr(o, "收成"):
        show_granary()
        sys.exit(0)
    if getattr(o, "表"):
        print("名　人口万　常备万　剑仙　大修士　存粮月　可动万两　出征万　撑几年")
        for f in F.values():
            m, c, a = months(f), campaign(f), f["军力"]
            print(f["名"], f["人口_万"], a["常备_万"], a["剑仙"], a.get("大修士_含剑仙", "无此计法"), f"{m:.1f}" if m else "-",
                  f["钱粮"]["可动_万两"], a["出征_万"], f"{c:.1f}" if c else "-", sep="　")
    elif getattr(o, "加派"):
        print("设从 T-30 的旧欠起算，照额摊，实收率不变。哪年升级由裁定者按营造钱粮的条件判，不写死年份")
        for name, fund in (("添哨", 1250), ("增粮", 1700)):
            res = arrears(fund)
            less = sum(F[i]["守城赋"]["额派_万两"] * (fund / 1010 - 1) * F[i]["守城赋"]["当年实收率"] for i in FIVE)
            print(f"{name}，守城费 {fund} 万两；五国全数拒认加派，一年少收约 {less:.0f} 万两")
            for i, (y, n) in res.items():
                print(f"  {F[i]['名']}：启动欠 {y:.2f} 年，" + (f"升级后第 {n} 年过三年" if n else "三十年内不过三年"))
    elif getattr(o, "去处"):
        rate = willing() / 3
        print(f"眼下三年肯收 {willing():.0f} 万，不含五国付钱后的 45 万，匀到一年 {rate:.0f} 万。收满以后再收，要另谈")
        for name, folk in (("人多的一端", exodus()), ("人少的一端，支流也只种一季粟", exodus(True))):
            print(name)
            total = 0
            for t, n in folk.items():
                total += n
                if n and t <= 0:
                    note = "，快过一年能收的" if n > rate else ""
                    print(f"  T{t:+d}　当年 {n} 万，累计 {total} 万{note}{'，已收满' if total > willing() else ''}")
        best = 743
        print("三条路合用，单位万人，不计各家谈不谈得成")
        for level in ("平年", "大力征调", "全数上阵"):
            food = W["粮路"]["海运养得活_万人"][level]
            left = [sum(n for t, n in exodus(x).items() if t <= 0) - best - food for x in (True, False)]
            print(f"  肯收谈到最好 {best}，海粮{level} {food}，还差 {left[0]:.0f} 至 {left[1]:.0f}")
        print(f"  若上游停垦一半，另有 {W['上游停垦']['停一半的垦户_万']} 万垦户要找饭吃，不在离乡数内")
    elif getattr(o, "消息"):
        for x in W["消息"]["线路"]:
            km, d = days(x)
            print(f"  {x['名']}（{x['走']}）：{km:,.0f} 公里，{d:.0f} 日")
        for x in W["得讯"]:
            print(f"  {x['事']}，{F[x['方']]['名']}：{heard(x):.0f} 日，{x['谁先看见']}")
    else:
        sys.exit(0 if check() else 1)
