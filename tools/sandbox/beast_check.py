#!/usr/bin/env python3
"""核对 world/沙盘/数据/叩山兽.json。只用标准库。任何一项不符即以 1 退出。

用法：python3 tools/sandbox/beast_check.py [--安静]
取定值与推导值都写在 JSON 里。这里重算冲撞、种群收支、食物、砖耗、伤亡与各境头数，
对照锚点.json、营造.json、地点.json，再查三篇正文的数同 JSON 一致。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
QUIET = "--安静" in sys.argv
bad = []


def load(name):
    return json.loads((ROOT / "world/沙盘/数据" / name).read_text(encoding="utf-8"))


D, A, B, P = load("叩山兽.json"), load("锚点.json"), load("营造.json"), load("地点.json")


def ok(name, cond, note=""):
    if not cond:
        bad.append(name)
    if not cond or not QUIET:
        print(f"[{'通过' if cond else '不符'}] {name}{'：' + note if note else ''}")


def near(name, calc, stated, tol=.03):
    ok(name, abs(calc - stated) <= tol * abs(stated), f"算得 {calc:,.4g}，写作 {stated:,.4g}")


YEAR = A["历法"]["一年日数"]["值"]
R, C, K, S, F, Z = (D[k] for k in ("范围", "来犯", "杀", "生死", "食物", "砖"))

# 一　力气
for x in D["形态"]:
    if "冲撞_kJ" in x:
        near(f"{x['名']}冲撞", .5 * x["取样_kg"] * x["冲速_m每秒"] ** 2 / 1e3, x["冲撞_kJ"], .1)
        ok(f"{x['名']}取样在体重之内", x["体重_kg"][0] <= x["取样_kg"] <= x["体重_kg"][1])
grown = {x["名"]: x for x in D["形态"]}
ok("只有半大的攀得上坎顶", [x["名"] for x in D["形态"] if x.get("攀到坎顶")] == ["半大的"])
ok("成兽一撞不到一砖一瞬所能担", grown["成兽"]["冲撞_kJ"] < Z["一砖一瞬_kJ"])

# 二　地方与来去
near("面积", R["长_km"] * R["宽_km"], R["面积_km2"], 0)
near("每群几头", R["出洞的兽"] / R["巢群"], R["每群"], 0)
near("每天来几头次", R["巢群"] / C["每群几日一股"] * C["每股几头"], C["每天头次"], 0)
near("每年来几头次", C["每天头次"] * YEAR, C["每年头次"], 0)
ok("杀的三项相加", K["夜里下坎"] + K["白天脚班与随行修士"] + K["墙顶打下去"] == K["每年"])
ok("杀的不多过来的", K["每年"] < C["每年头次"])
ok("走得出来的洞口都在活动半径以内", R["最近洞口离坎脚_km"] < R["最远洞口离坎脚_km"] <= R["活动半径_km"])
near("真走进村子的同平民死数相称", C["筑城以后每年走进村子"] * C["筑城以前川里每年死"] / (C["筑城以前每天头次"] * YEAR * C["筑城以前进川成数"]), sum(D["伤亡_平年每年"]["平民"]) / 2, .35)


def places(o):
    if isinstance(o, dict):
        if "名" in o:
            yield o
        for v in o.values():
            yield from places(v)
    elif isinstance(o, list):
        for v in o:
            yield from places(v)


def xy(p):
    c = p.get("坐标") or p.get("坐标_km") or [p.get("x"), p.get("y")]
    return (c["x"], c["y"]) if isinstance(c, dict) else tuple(c)


where = {p["名"]: p for p in places(P)}
for name in ("半坡旧驿", "谷口城", "暖水城"):
    south = -xy(where[name])[1]
    ok(f"{name}在它们走得到的地方以外", south > R["最远洞口离坎脚_km"] + R["活动半径_km"], f"墙南 {south} 公里")

# 三　种群收支
near("雌兽", R["出洞的兽"] / 2, S["雌兽"], 0)
born = S["雌兽"] * S["当年产的成数"] * S["每窝"]
near("一年长成", born * S["活到出洞的成数"], S["长成"], .01)
ok("长成的同没了的相抵", sum(S["死"].values()) == S["长成"], f"{sum(S['死'].values()):,}")
ok("城上杀的两处一致", S["死"]["城上杀"] == K["每年"])

# 四　食物
near("出洞的一年吃", R["出洞的兽"] * F["出洞的每头每日_MJ"] * YEAR / 1e6, F["出洞的一年_TJ"], .01)
near("幼兽一年吃", F["幼兽存栏"] * F["幼兽每头每日_MJ"] * YEAR / 1e6, F["幼兽一年_TJ"], .01)
ok("两项相加", F["出洞的一年_TJ"] + F["幼兽一年_TJ"] == F["合计_TJ"])
near("摊到每平方米", F["合计_TJ"] * 1e9 / (R["面积_km2"] * 1e6), F["每平方米_kJ"], .02)
near("折到最底一层", F["合计_TJ"] * 1e9 / (R["面积_km2"] * 1e6) / F["底层折算成数"], F["底层每平方米_kJ"], .01)
near("合几克碳", F["底层每平方米_kJ"] / F["每克碳_kJ"], F["底层每平方米_克碳"], .03)
src = F["来源_每平方米_kJ"]
near("暗河带进的", F["地面草木年产每平方米_kJ"] * F["暗河汇水面积倍数"] * F["带进洞的成数"], src["暗河带进的枯叶、淤泥与鱼虫"], .01)
near("兽占来处几成", F["底层每平方米_kJ"] / sum(src.values()) * 100, F["兽占来处_百分比"], .02)

# 五　砖
near("脚砖", Z["砖道"] * Z["砖道宽_m"] * Z["脚砖高_m"] / Z["一块砖面_m2"], Z["脚砖"], 0)
near("磨废一块", Z["磨废要几个_80kJ"] * Z["一砖一瞬_kJ"] / 1e3, Z["磨废一块_MJ"], 0)
hits = Z["兽占"] * Z["磨废一块_MJ"] * 1e3 / grown["成兽"]["冲撞_kJ"]
near("落在砖道的撞", hits, Z["落在砖道的撞_每年"], .01)
near("每天几撞", hits / YEAR, Z["每天"], .02)
share = hits / (C["每年头次"] * C["每头次撞几回"]) * 100
near("占全部撞", share, Z["占全部撞_百分比"], .01)
width = Z["砖道"] * Z["砖道宽_m"] / (R["长_km"] * 1e3) * 100
near("砖道占墙长", width, Z["砖道占墙长_百分比"], .01)
near("比随意撞高几倍", share / width, Z["比随意撞高_倍"], .05)
near("平年战损同营造", B["渐紧倾向"][0]["战损"], Z["平年战损"], 0)

# 六　伤亡
L = D["伤亡_平年每年"]
calm = B["季账"]["人账"]["平年_每年"]
for k in ("战死", "伤退"):
    ok(f"{k}各项相加", sum(L[k]["分"].values()) == L[k]["兽"] and L[k]["兽"] + L[k]["人"] == L[k]["合计"], str(L[k]["合计"]))
    near(f"平年{k}同营造", calm[k], L[k]["合计"], 0)
ok("一天至少一个人没有回来", L["战死"]["兽"] >= YEAR)
near("守军同营造", B["季账"]["人账"]["守军"], L["守军"], 0)
rate = (L["战死"]["合计"] + L["伤退"]["合计"]) / L["守军"]
near("守满一辈子死或残", (1 - (1 - rate) ** L["守满年数"]) * 100, L["一辈子死或残_百分比"], .02)
X, Y = L["下坎的"], A["修行者"]
down = (L["战死"]["分"]["夜里下坎接人"] + L["伤退"]["分"]["夜里下坎接人"]) / Y["其中下坎"]["值"]
near("下坎的一年折几成", down * 100, X["一年折_百分比"], .02)
near("下坎的干满年数死或残", (1 - (1 - down) ** X["干满年数"]) * 100, X["干满死或残_百分比"], .02)
near("下坎的每夜当值", Y["其中下坎"]["值"] / 3, X["每夜当值"], 0)
ok("下坎的不多过城上四境，城上不多过天下", Y["其中下坎"]["值"] < Y["城上四境"]["值"] < Y["四境"]["值"] and Y["城上三境"]["值"] < Y["三境"]["值"])
ok("下坎的折数供得起", down * Y["其中下坎"]["值"] < .3 * Y["四境"]["值"] / 55)      # 四境在境约五十五年
T = D["休战十年"]
near("休战后每里几人", T["守军"] / T["班"] / 300, T["每里"], .02)
near("休战后守城赋同营造", sum(v for v in B["停战十年"]["守城赋去向_万两"].values()), T["守城赋_万两"], .01)

# 七　各境
G = dict(zip(A["分境"]["各境"], A["分境"]["可用储能_kJ"]))
for x in D["对付"]["成兽"]:
    full = G[x["谁"]] / x["每头付_kJ"]
    ok(f"{x['谁']}头数", round(full) == x["满蓄头数"] and round(full * D["对付"]["当值蓄成"]) == x["当值头数"], f"{full:.1f}，当值 {full * D['对付']['当值蓄成']:.1f}")
for x in D["分级"]:
    if "几年一回" in x:
        near(f"{x['级']}每季的率", 1 / x["几年一回"] / 4, x["每季率"], .03)
ok("地动各率在零与一之间", all(0 < v < 1 for k, v in D["地动"].items() if "率" in k))

# 八　正文同 JSON 一致
def fill(text):
    def one(m):
        path, _, spec = m[1].partition(":")
        if path == "千分.墙裂":
            return format(D["地动"]["墙裂坎崩_每年率"] * 1000, "g")
        o = D
        for k in path.split("."):
            o = o[k]
        return format(o, spec)
    return re.sub(r"\{([^}]+)\}", one, text)


for name, items in D["核文"].items():
    text = (ROOT / name).read_text(encoding="utf-8")
    miss = [fill(t) for t in items if fill(t) not in text]
    ok(f"{name} 的数同 JSON", not miss, "缺 " + "、".join(miss) if miss else f"{len(items)} 处")
    gone = [u for u in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", text) if "://" not in u and not ((ROOT / name).parent / u).exists()]
    ok(f"{name} 的链接都在", not gone, "、".join(gone))
account = (ROOT / "world/沙盘/兽与山的账.md").read_text(encoding="utf-8")
row = lambda *cells: "| " + " | ".join(str(c) for c in cells) + " |"
lost = [x["谁"] for x in D["对付"]["成兽"] if row(x["谁"], f"{x['每头付_kJ']} kJ", x["满蓄头数"], x["当值头数"]) not in account]
ok("各境头数表同 JSON", not lost, "、".join(lost))
pairs = zip(L["战死"]["分"].values(), L["伤退"]["分"].values())
ok("死伤表同 JSON", all(f"| {a} | {b} |" in account for a, b in pairs) and f"**{L['战死']['兽']}** | **{L['伤退']['兽']}**" in account)
ok("没了多少那张表同 JSON", all(f"| {v:,} |" in account for v in S["死"].values()))
ok("往事年份在群山一节", all(f"T−{-v}" in (ROOT / "world/天地与地理.md").read_text(encoding="utf-8") for v in D["地动"]["往事_T"].values()))
public = (ROOT / "world/叩山兽.md").read_text(encoding="utf-8")
leak = [w for w in ("石蚌", "吞甲兽", "巢群", "新砖招叩", "幼兽", "引兽", "菌毯", "90,000", "15,000") if w in public]
ok("公开篇没有漏出只给裁定者的事", not leak, "、".join(leak))

print(f"共 {len(bad)} 项不符" if bad else "全部相符")
sys.exit(1 if bad else 0)
