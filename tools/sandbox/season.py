#!/usr/bin/env python3
"""一季的账。给季首状态与本季决定，印出季末的粮、银、砖、债、欠饷，和触发了哪条线。只用标准库。

  python3 tools/sandbox/season.py --新 --存 春初.json                 写出 T-30 元日的状态
  python3 tools/sandbox/season.py --状态 春初.json --决定 春.json --存 夏初.json
  python3 tools/sandbox/season.py --状态 夏初.json                    没有决定，照平季走
  python3 tools/sandbox/season.py --平年                              平年四季
  python3 tools/sandbox/season.py --修                                修冷泉谷四季
  python3 tools/sandbox/season.py --压力                              歉年、赋银晚到、一季大战
  python3 tools/sandbox/season.py --自检

决定是一个 JSON，各栏都可省：
  {"调砖": [{"从": "bei-cang", "到": "leng-quan-gu", "块": 380}], "新砖先给": "leng-quan-gu",
   "夫本城": 280, "夫外来": 0, "兵": 366, "工日": 29, "工地": "leng-quan-gu", "水井": 1,
   "补夫钱": true, "发饷": 1.0, "另支": [{"名": "买药", "对方": "qu-guo", "万两": 3}], "敌损": 12, "临急": {"凭": "正-T-30-0031", "三署": "正-T-30-0033"},
   "米到": 0.9, "米到缘故": "路损", "另占疫病条件": 0, "存砖战损": {"bei-cang": 20, "leng-quan-gu": 5},
   "城议准": [{"项": "大修", "段": "leng-quan-gu", "块": 8920, "份额": 1, "日": "T-30.2.1", "凭": "正-T-30-0016"},
             {"项": "调砖", "从": "bei-cang", "到": "leng-quan-gu", "块": 380, "日": "T-30.2.1", "凭": "正-T-30-0016"}],
   "朝廷准": [{"项": "大修", "段": "leng-quan-gu", "万两": 5, "日": "T-30.3.8", "起运": "T-30.2.21", "银到": "T-30.5.24", "凭": "正-T-30-0020"}],
   "大修份额": 0.5, "援军": 0, "战死": 30, "伤退": 10, "平年份": 1, "逃亡": 60,
   "未销名": 0, "裁空名": 0, "旧卒另册": 0, "钱庄停借": false}
「大修份额」是余砖给大修几成，不填只给超过全城自然耗尽的那份。两样准许逐项列，「凭」是事件号，要带 --记录 拿那条事件的「准」栏核：城议只认「表决」，朝廷只认有权者的「批文」。缺字段或对不上就退出。
准许存进状态，写过一回就够。同一笔银的身份是付款方、凭、段、「期」，不写期是第一期。银按段立袋，挪到别段写 {"项": "挪银", "从", "到", "万两", "日", "凭"}。
没列到的砖照旧报「须点头」，块数用完即止，跨季累计。朝廷准的「日」是批文到城那日，银另有「起运」「银到」；不另拨银的写 "出自": "城上现银"。
底存只有城议那一项写了 "底存": n 才动。「临急」凭冲突、战斗或险情，动过的砖记进「待补议」，三十日内写一项带 "追认": 临急事件号 的城议准。
调砖与大修的新砖要工日，从准许、银、砖三样到齐那日算起，准过的砖另要灰料银，每百块多少在 营造.json「大修常数」。不够便少砌，印出缺哪样。「朝廷应付」给 realm.py 出账。
「战死」「伤退」「敌损」只填战事另添的数，平年那份（每季 100、75、25）由脚本加。平年那份分兽、人两半，数在 营造.json「人账·平年两份」。真停战了，「平年份」写 0 到 1 的成数，只减人的那半，叩山兽照来。
「兽潮」写 {"凭": 险情的事件号, "战死": n, "伤退": n, "敌损": n}，是平年以外另添的，每季掷一回，率在 营造.json「人账·兽潮」。毁的砖算进存砖线，不算进添哨的二百五十块，那条线只数山南人马毁的。「逃亡」仍是本季全数，不填照平年。
两处同时开工，「工地」按段分写：{"leng-quan-gu": {"夫本城": 180, "兵": 200, "工日": 29}, "niu-ling-gu": {"夫本城": 100, "兵": 166, "工日": 20}}，顶层便不写夫、兵、工日、水井。各段的夫钱、灰料记各段的袋。
「收到」「名册」「到银」「另收_万两」由 realm.join 从在途表与各方的解赋得出，走 brief.py --结季 时不写，「到米」也一样。写了而与得出的不同，退出并印两个数。这里单跑只为试算。
「敌损」扣在墙的砖，「存砖战损」扣仓里、谷里还没砌上的砖，两栏不重填。
「调砖」只填已经砌上的。从和到可以是同一谷，就是本谷存砖就地砌。待砌时毁掉的，填进它出自的那个仓或谷。
「发饷」是本季军饷与夫钱发几成，「收到」是某处本季该到的银到几成，
「米到」是本季该进仓的米到几成。川里歉年上城少的米由 realm.py 从「出川减」得出，填在「上城少_万石」，不手写；米到是余下的那些到几成。低于一要写「米到缘故」：少解，米没有出川，留在白芦川仓里，抵赋的那份两头都记欠；路损，米已离仓，谁也不欠，只少进米。两样都有就写各占几成，如 {"少解": 0.3, "路损": 0.2}，加上米到等于一。少了抵赋的米，那份饷与河工照旧由城上改付银。
备战升级以后多出的岁费不自动加，由裁定者写进「另支」。「另支」每笔写收方，花在本城的写 chang-cheng，合计由脚本加。天气、水、疫病取 climate.py。
短借的利息不另计。份数、月份与规矩在 营造.json「季账」。缺一栏数，直接退出，不替人补。
"""
import argparse
import copy
import json
import math
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import climate as C
import geo
import ledger as L

B, Q, a = L.B, L.B["季账"], L.a
SEASON = ["春", "夏", "秋", "冬"]
SEG = {s["id"]: s for s in B["城段"]}
NORTH = "bei-cang"
FLOOR, KEEP, GOAL = B["底存"]["每谷"], 2500, L.P["存砖目标"]
FIELDS = {"调砖", "新砖先给", "夫本城", "夫外来", "兵", "工日", "工地", "水井", "补夫钱", "发饷", "收到", "另收_万两", "另支_万两", "敌损", "临急", "米到", "另占疫病条件", "存砖战损",
          "大修份额", "朝廷准", "城议准", "援军", "战死", "伤退", "逃亡", "来", "去", "未销名", "裁空名", "旧卒另册", "钱庄停借", "名册", "另支", "到银", "大修处置", "平年份", "兽潮", "上城少_万石", "米到缘故", "到米"}
CREW = {"夫本城", "夫外来", "兵", "工日", "水井"}
WARS = ("战死", "伤退", "敌损")                      # 单子只填战事另添的，平年那份脚本加
GONE = {"迟到": "写在付方：各方.<势力>.解赋到日", "发来": "写在付方：各方.<势力>.解赋"}
META = ("核过", "作废", "承", "已到", "挪过", "用过")          # 状态里自记的，不与单子比
EVEN = {str(m): 1 / 12 for m in range(1, 13)}
_W = json.loads((Path(__file__).parents[2] / "world/沙盘/数据/势力.json").read_text(encoding="utf-8"))
MONEY_WAY = (_W["季末简表"]["走法"]["银缺省"], set(_W["季末简表"]["走法"]["银"]))
SIDES = {x["id"] for x in _W["势力"]}
_ROWS = C.simulate()
_SIDE = C.others()


def share(t):
    return EVEN if isinstance(t, str) else t


def opening():
    """T-30 元日。各数都从 营造.json 取。"""
    debt = B["营造司债"]["总额_万两"]
    wall = {k: L.theory(s) - s["尚欠砖"] for k, s in SEG.items()}
    return {"T": L.START, "季": "春", "粮_万石": L.new_year("长城"), "账外": {"空名口粮_万石": 0.0}, "人": {"城民": Q["人账"]["城民"], "守军": Q["人账"]["守军"], "空名": Q["空名_人"], "旧卒另册": 0},
            "砖": {"在墙": wall, "年初在墙": sum(wall.values()), "存": {k: s["存砖"] for k, s in SEG.items()} | {NORTH: B["后营"]["北仓存砖"]}, "误季": 0.0, "年内战损": 0.0, "年内自调": {}},
            "银_万两": {"现银": 0.0, "债": debt, "年初债": debt, "欠饷": 0.0, "旧欠夫钱": next(x for x in B["城议公账"]["项"] if x["id"] == "qian-xiang")["数"]["夫钱"],
                     "权责净债": debt, "各国旧欠": dict(B["守城赋"]["旧欠分国_万两"]), "垫款未到期": 0.0}}


def year(s):
    """这一年的收支总数，与 ledger.run 平年同一算法。"""
    V, base, debt = B["守城赋"], L.A["粮钱"]["守城赋细目_万两"], s["银_万两"]["年初债"]
    owe = s["银_万两"]["各国旧欠"]
    got = {w: q * V["当年实收率"][w] + owe[w] * V["旧欠年补解率"] for w, q in V["额派_万两"].items()}
    got["城内税租"] = V["长城自有收入"]
    earth = max(L.P["土石下限"], base["土石河道"] - L.P["土石随债缩减"] * max(0, debt - B["营造司债"]["总额_万两"]))
    m, roll = s["人"], Q["人账"]["守军"] + Q["空名_人"]
    each = next(x["两"] for x in B["物价"] if x["物"] == "守卒岁费") / 1e4
    pay = {"军饷": base["守军"] + each * (m["守军"] + m["空名"] - roll + m["旧卒另册"] / 2), "剑仙薪养": base["剑仙薪养"], "粮运": base["粮运"], "抚恤": B["营造司债"]["抚恤_万两"], "土石河道": earth,
           "剑砖": sum(Q["砖_入库"]["城上自刻"] + Q["砖_入库"]["后方运来"]) * a("粮钱", "砖价") / 1e4, "利息": debt * B["营造司债"]["年息"]}
    return got, pay


def lake(t):
    """照 climate.simulate 的步骤取当年逐月水位与来水，自检里同年值核对。底稿，无人动坎。"""
    years = list(range(C.WARM, C.T1 + 1))
    zr, zf = (C.noise(C.SEED, k, len(years), .25) for k in ("湖区雨季", "入湖河水"))
    level = 1.1
    for i, y in enumerate(years):
        r, p = C.trend(y)
        r *= C.exp(.15 * (.75 * zr[i] + .66 * zf[i]) - .011)
        p *= C.exp(.09 * zr[i] - .004)
        out = []
        for m in range(12):
            area, q = C.AREA + C.SHORE * level, 0.0
            net = r * C.FLOW_M[m] + p * C.RAIN_M[m] * area / C.AREA - C.EVAP * C.EVAP_M[m] * area / 1000
            for _ in range(10):
                d = C.WEIR * max(0.0, level) ** 1.5 / 10
                q += d
                level += (net / 10 - d) * 1000 / (C.AREA + C.SHORE * level)
            up = max(0.0, q - C.LOSS_SHANGJIN)
            out.append((level, up * C.CMS, max(0.0, up + C.CHIJIAN[m] * C.exp(.3 * zr[i]) - C.LOSS_SANCHA) * C.CMS))
        if y == t:
            return out


def sickness(t, i, place, heads, wells, sky, more=0):
    """工地的痢疾。条件一项也不占便不掷。种子串与人的决定无关的部分只用地点与旬。"""
    hold = C.SICK["人口密度"]["接得住的数_每日"].get(place, 2000 * wells)     # 一处水井供两千人
    count = min(3, more + (heads > hold)) if heads else 0
    if not count:
        return {"条件": 0, "病": 0, "死": 0, "掷": []}
    d, on, left, sick, rolls = C.SICK["病"]["痢疾"], False, heads, 0.0, []
    for k in range(9):
        wet = any(sky[max(0, k - 1):k + 1].count(w) for w in "雨汛")
        seed = f"疫病/{C.SEED}/{place}/T{t}/旬{i * 9 + k + 1}"
        face = C.face(seed)
        rate = .2 if on else d["每旬起疫_每占一项"] * count + .05 * wet
        rolls.append({"种子串": seed, "率": rate, "面": round(face, 4), "问": "自歇" if on else "起疫"})
        on = (face >= rate) if on else (face < rate)
        if on:
            lo, hi = d["起疫后每旬发病率"]
            new = min(heads * (lo + (hi - lo) * (count - 1) / 2), .6 * heads - sick)
            sick += new
    return {"条件": count, "病": round(sick), "死": round(sick * sum(d["病者死亡率_壮年"]) / 2), "掷": rolls}


def permit(crown, city, now):
    """大修两样准许，给出缺什么、什么过了期。"""
    c, v = (x and stamp(x) for x in (crown, city))
    out = [f"大修缺{n}，不得动工" for n, x in (("朝廷准银", c), ("城议立案", v)) if x is None]
    life = B["官制"]["城议"]["大修章程"]["失效_日"]
    if any(x is not None and x > now + 89 for x in (c, v)):
        out.append("准许的日子在本季以后")
    if None not in (c, v) and (v - c > life["只有朝廷准银"] or c - v > life["只有城议立案"]):
        out.append("先到的那样准许已经失效，要重来")
    return out


KEPT = "留用银"                                     # 批文撤了而银留在城上，后来补准，用的是这笔
HOW = {"城议准": ("cheng-yi", "表决"), "朝廷准": ("chao-ting", "批文")}
face = lambda x: f"{x['项']} " + (SEG[x["段"]]["名"] if "段" in x else f"{x['从']} 到 {x['到']}")


def stop(what):
    raise SystemExit(f"[季账] 没有结。{what}")


def signer(e):
    return set(e.get("在场") or []) | {x.get("谁") for x in e.get("行动") or []} | {p for x in e.get("所见") or [] for p in x.get("发出") or []}


def granted(e, x, body, no=False):
    """凭的那条事件「准」栏里，与这一项同谁准、同项、同段的那一行。没有就退出。"""
    where = ("项", "段", "从", "到")
    rows = [r for r in e.get("准") or [] if r.get("谁准") == body and all(r.get(k) == x.get(k) for k in where) and r.get("期", 1) == x.get("期", 1)]
    if len(rows) != 1:
        stop(f"凭的 {e['id']}「准」栏里，{face(x)} 这一项该有一行，有 {len(rows)} 行")
    if rows[0].get("过") is not True and not no:
        stop(f"凭的 {e['id']} 记着 {face(x)} 没有过")
    return rows[0]


def proof(x, k, book, s):
    """拿凭的那条事件核这一项。缺字段、对不上，一律退出。"""
    body, kind = HOW[k]
    e = book.get(x["凭"])
    if not e:
        stop(f"「{k}」凭的 {x['凭']} 不在册，或已作废")
    if e.get("类") != kind:
        stop(f"「{k}」只认「{kind}」一类的事件，{x['凭']} 是「{e.get('类')}」")
    r, when = granted(e, x, body, no="追认" in x), stamp(e["时"])
    hush = [c for c in ("份额", "起运", "银到", "出自") if c in x and c not in r]
    if hush:
        stop(f"凭的 {x['凭']}「准」栏缺 {'、'.join(hush)}，核不了 {face(x)}")
    for c in ("块", "底存"):
        if c in x and c not in r:
            stop(f"凭的 {x['凭']}「准」栏缺「{c}」，核不了 {face(x)}")
    for c in ("块", "底存", "份额"):
        if c in x and c in r and x[c] > r[c] + 1e-9:
            stop(f"{face(x)} 写了{c} {x[c]:g}，{x['凭']} 只准 {r[c]:g}")
    if k == "城议准":
        t = r.get("票") or {}
        if not {"到会", "赞成"} <= set(t):
            stop(f"{x['凭']}「准」栏缺「票」（到会、赞成）")
        if r.get("过") and (t["到会"] < B["官制"]["城议"]["章程"]["开会_席"] or t["赞成"] < B["官制"]["城议"]["章程"]["通过_票"] or t["赞成"] > t["到会"]):
            stop(f"{x['凭']} 到会 {t['到会']}、赞成 {t['赞成']}，照章程不算过")
        if when != stamp(x["日"]):
            stop(f"{face(x)} 的准许日该是表决那日 {e['时']}，单子写 {x['日']}")
        return
    right = set(s.get("朝廷有权者") or Q["存砖规矩"]["准许怎样核"]["朝廷有权者"])
    if not right & signer(e):
        stop(f"批文 {x['凭']} 里看不出是谁准的。有权者 {'、'.join(sorted(right))}，要写在在场、行动或发出")
    if (x.get("万两") or 0) != (r.get("万两") or 0):
        stop(f"{face(x)} 写了 {x.get('万两', 0)} 万两，{x['凭']} 准的是 {r.get('万两', 0)}")
    for c in ("起运", "银到", "出自"):
        if c in r and r[c] != x.get(c) and (c != "出自" or {"城上现银", KEPT} & {r[c], x.get(c)}):    # 拨银的「出自」写哪个库都行
            stop(f"{face(x)} 的{c}写 {x.get(c)}，{x['凭']} 是 {r[c]}")
    way = geo.trek("wang-du", "zhong-cheng", "批文", ymd(when))[0]
    if stamp(x["日"]) < when + way:
        stop(f"批文 {e['时']} 发，路上 {way} 日，{x['日']} 到不了城")
    if "起运" in x and stamp(x["起运"]) < when:
        stop(f"银 {x['起运']} 起运，早于批文 {e['时']}")


def register(s, plan, k, book, notes, now):
    """新写的准许核过，存进状态。返回这一季新收的几项。"""
    v, mine, new = plan.get(k) or [], s["准许"][k], []
    if not isinstance(v, list):
        stop(f"「{k}」要逐项列：准什么、多少、哪日、凭哪条事件。只写日子不算数")
    for x in v:
        item, own, kept = x.get("项"), x.get("出自") == "城上现银", x.get("出自") == KEPT
        must = {"项", "日", "凭"} | ({"段"} if item == "大修" else {"从", "到"})
        must |= {"块"} if k == "城议准" else set() if own else {"万两"} if item == "挪银" or kept else {"万两", "起运", "银到"}
        may = {"份额"} if item == "大修" and k == "城议准" else {"底存", "追认"} if k == "城议准" else {"期", "出自"} if own or kept else {"期", "走"} if item == "大修" else set()
        if item not in (("大修", "调砖") if k == "城议准" else ("大修", "挪银")):
            stop(f"「{k}」不认得这一项：{x}")
        if must - set(x) or set(x) - must - may:
            stop(f"「{k}」{item}一项，缺 {'、'.join(sorted(must - set(x))) or '无'}，不认得 {'、'.join(sorted(set(x) - must - may)) or '无'}：{x}")
        if {x.get("段", NORTH), x.get("从", NORTH), x.get("到", NORTH)} - set(SEG) - {NORTH} or min(x.get("块", 1), x.get("万两", 1), x.get("期", 1), x.get("底存", 1), x.get("份额", 1)) <= 0:
            stop(f"「{k}」的段或数写得不对：{x}")
        if not re.search(r"-T[-+]\d+-\d{4}$", str(x["凭"])):
            stop(f"「{k}」的「凭」不是事件号：{x['凭'] or '空'}")
        ident = lambda y: (y["凭"], y["项"], y.get("段"), y.get("从"), y.get("到"), y.get("期", 1), y.get("追认"))
        old = next((y for y in mine + new if ident(y) == ident(x)), None)
        if old:
            if old.get("作废"):
                stop(f"{face(x)} 凭 {x['凭']} 的准许已经作废（{old['作废']}），要重新提")
            was = {c: y for c, y in old.items() if c not in META}
            odd = [c for c in was.keys() | x.keys() if was.get(c) != x.get(c)]
            if book is not None and odd and set(odd) <= {"块", "份额", "底存"} and all(x.get(c, 0) >= was.get(c, 0) for c in odd):
                proof(x, k, book, s)                  # 上回少抄了，事件没变，补到事件所准以内
                old.update(x)
                notes.append(f"{face(x)} 的准许由 {'、'.join(f'{c} {was.get(c)} 补到 {x[c]}' for c in odd)}")
                continue
            if odd == ["日"] and old.get("承"):        # 承接来的，批文重发的到城日以这回为准
                proof(x, k, book, s) if book is not None else None
                old["日"] = x["日"]
                continue
            if odd:
                stop(f"{face(x)} 凭 {x['凭']} 已在册，" + "，".join(f"{c}记的是 {was.get(c)}，这回写 {x.get(c)}" for c in sorted(odd)) + "。要改，先在事件册补一条，写「更正」指明这条")
            notes.append(f"{face(x)} 的准许早已在册，不重计")
            continue
        if stamp(x["日"]) > now + 89 and (k == "城议准" or kept):
            stop(f"{face(x)} 的准许日 {x['日']} 在本季以后")
        life = B["官制"]["城议"]["大修章程"]["失效_日"]["只有城议立案"]
        if k == "城议准" and "追认" not in x and now > stamp(x["日"]) + life:
            stop(f"{face(x)} 的准许 {x['日']} 起满 {life} 日，已作废，要重新提")
        if "起运" in x:
            if stamp(x["起运"]) > now + 89:
                stop(f"银 {x['起运']} 才起运，等到那一季再写")
            by = x.get("走", MONEY_WAY[0])
            if by not in MONEY_WAY[1]:
                stop(f"银的走法只认 {'、'.join(MONEY_WAY[1])}，写了 {by}")
            way = geo.trek("wang-du", "zhong-cheng", by, ymd(stamp(x["起运"])))[0]
            if stamp(x["银到"]) < stamp(x["起运"]) + way:
                stop(f"银 {x['起运']} 起运，走{by}要 {way} 日，{x['银到']} 到不了城")
            twin = next((y for y in mine + new if y["项"] == "大修" and "万两" in y and not y.get("作废") and y["段"] == x["段"] and y.get("期", 1) == x.get("期", 1)), None)
            if twin:
                stop(f"{SEG[x['段']]['名']}第 {x.get('期', 1)} 期的银已经凭 {twin['凭']} 记过，{x['凭']} 没有写更正它。若是改前一道，事件里写「更正」: {twin['凭']}，旧账由新条承接")
        if book is not None:
            proof(x, k, book, s)
        new.append(dict(x, 核过=book is not None))
    mine += new
    if new and book is None:
        notes.append(f"「{k}」没有带 --记录，凭的事件没有核")
    return new


def stamp(x):
    t, m, d = map(int, str(x).split("至")[0].lstrip("T").split("."))
    return t * 360 + (m - 1) * 30 + d - 1


ymd = lambda n: (n // 360, n % 360 // 30 + 1, n % 30 + 1)
say = lambda n: "T{:+d}.{}.{}".format(*ymd(n))


class Book(dict):
    """在册的事件，按号取。fix 是更正的承接：旧号到新号。old 连作废的也在。"""
    fix, old = {}, {}


def heir(book, i):
    """一条作废的事件，承接它的是哪条。更正可以一条接一条。"""
    fix = getattr(book, "fix", None) or {e.get("更正"): j for j, e in book.items() if e.get("更正")}
    while i not in book and i in fix:
        i = fix[i]
    return i if i in book else None


def book_of(folder):
    """分支里没有作废的事件，按号取整条。"""
    ev = [json.loads(l) for l in (Path(folder) / "事件.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    void = {e.get("更正") for e in ev}
    out = Book({e["id"]: e for e in ev if e["id"] not in void})
    out.fix, out.old = {e["更正"]: e["id"] for e in ev if e.get("更正")}, {e["id"]: e for e in ev}
    return out


def money_name(x, more=""):
    return SEG[x["段"]]["名"] + (f"第{x['期']}期" if x.get("期", 1) > 1 else "") + "大修银" + more


def admit(s, plan, book, notes, now):
    """准许这一层：过期、更正承接、新写的核过入册。返回要晏朝出账或改账的几行。grants 与 settle 都走这里。"""
    fix, dues = s["大修"], []
    live = lambda k, item, **w: [x for x in s["准许"][k] if x["项"] == item and not x.get("作废") and "追认" not in x and all(x.get(c) == v for c, v in w.items())]
    life = B["官制"]["城议"]["大修章程"]["失效_日"]["只有城议立案"]
    for x in sorted(s["准许"]["城议准"], key=lambda x: stamp(x["日"])):
        if x["项"] == "调砖" and "追认" not in x and not x.get("作废") and now > stamp(x["日"]) + life:
            x["作废"] = "过期"
            for key, n in ((f"{x['从']}>{x['到']}", x["块"]), ("底存/" + x["从"], x.get("底存", 0))):
                fix["准用"][key] = max(0, fix["准用"].get(key, 0) - n)      # 已用的随它销去，先准的先用
            notes.append(f"{face(x)} 的准许 {x['日']} 起满 {life} 日，已作废，要重新提")

    todo, held = list(plan.get("大修处置") or []), fix.setdefault("待补准", {})

    def told(name):
        """晏朝名下对这笔已到城的银写的处置。"""
        rows = [y for y in todo if y["名"] == name]
        if len(rows) > 1:
            stop(f"「{name}」写了 {len(rows)} 条处置，只留一条")
        if rows:
            todo.remove(rows[0])
        return rows[0] if rows else None

    def give_back(name, seg, term, n, left, why):
        """已到城的银退回晏朝。袋里不够的由城上现银垫。"""
        if n - left > 1e-9:
            fix["_垫"] = fix.get("_垫", 0.0) + n - left
            notes.append(f"{name} 追还 {n:g} 万两，袋里只剩 {left:.2f}，城上现银垫 {n - left:.2f}")
        dues.append({"势力": "chang-cheng", "名": name + "追还", "对方": "yan-chao", "万两": n, "起运": say(now), "走": MONEY_WAY[0], "凭": why, "段": seg, "期": term})

    def short():
        """更正以后，准的数不得少于已用的。"""
        for key, n in fix["准用"].items():
            if key.startswith("底存/"):
                got = sum(x.get("底存", 0) for x in live("城议准", "调砖", 从=key[3:]))
            else:
                got = sum(x["块"] for x in live("城议准", "调砖", 从=key.split(">")[0], 到=key.split(">")[1]))
            if got < n - 1e-6:
                stop(f"更正以后 {key} 只准 {got:g} 块，已经用了 {n:g} 块。砖在墙上，准的数不能少于已用的")
        for k, n in fix["已砌"].items():
            got = sum(x["块"] for x in live("城议准", "大修", 段=k))
            if got < n - 1e-6:
                stop(f"更正以后 {SEG[k]['名']}大修只准 {got:g} 块，已经砌了 {n:g} 块。准的数不能少于已用的")

    if book is not None:
        moved = False
        for k, rows in s["准许"].items():
            for x in [x for x in rows if not x.get("作废")]:
                if x["凭"] in book:
                    if not x["核过"]:
                        proof(x, k, book, s)
                        x["核过"] = True
                    continue
                was, new = x["凭"], heir(book, x["凭"])
                if not new:
                    stop(f"{face(x)} 凭的 {was} 不在册，也没有哪条事件更正它")
                moved, body = True, HOW[k][0]
                r = next((r for r in book[new].get("准") or [] if r.get("谁准") == body and all(r.get(c) == x.get(c) for c in ("项", "段", "从", "到")) and r.get("期", 1) == x.get("期", 1)), None)
                if not r or r.get("过") is not True and "追认" not in x:
                    if x.get("挪过"):                 # 准过又撤了的挪银，照数挪回
                        bags = fix["余银_万两"]
                        if bags.get(x["到"], 0) < x["万两"] - 1e-9:
                            stop(f"{new} 撤了 {face(x)} 的挪银 {x['万两']:g} 万两，{x['到']} 那一袋只剩 {bags.get(x['到'], 0):.2f}，挪不回。另写一道批文准已用的数")
                        bags[x["到"]], bags[x["从"]] = bags[x["到"]] - x["万两"], bags.get(x["从"], 0) + x["万两"]
                    elif x.get("已到"):
                        name, do, bag = money_name(x), told(money_name(x)), fix["余银_万两"].get(x["段"], 0.0)
                        left = min(bag, x["万两"])
                        if not do:
                            stop(f"{new} 更正 {was}，不再准「{name}」，可 {x['万两']:g} 万两已经到城，袋里剩 {left:.2f}。要改数的，新事件照写这一项，段与期同旧条；真没准的，在 各方.yan-chao.银处置 写一行 " + json.dumps({"名": name, "对方": "chang-cheng", "处置": "追还 或 留用待补准", "凭": new}, ensure_ascii=False))
                        fix["余银_万两"][x["段"]] = bag - left
                        if do["处置"] == "追还":
                            give_back(name, x["段"], x.get("期", 1), x["万两"], left, do["凭"])
                        else:
                            held[name] = {"段": x["段"], "期": x.get("期", 1), "万两": x["万两"], "余": left, "凭": do["凭"]}
                        x["作废"] = f"{new} 更正，{do['处置']}"
                        notes.append(f"{name}：{new} 更正了 {was}，不再准，{do['处置']}")
                        continue
                    if "万两" in x and x["项"] == "大修":
                        dues.append({"改": money_name(x), "名": money_name(x, "（更正）"), "段": x["段"], "期": x.get("期", 1), "原": x["万两"], "万两": 0, "起运": x["起运"], "到": x["银到"], "原到": x["银到"], "凭": new})
                    x["作废"] = f"{new} 更正，不再准"
                    notes.append(f"{face(x)}：{new} 更正了 {was}，不再准")
                    continue
                old = next((o for o in (getattr(book, "old", {}).get(was) or {}).get("准") or [] if o.get("谁准") == body and all(o.get(c) == x.get(c) for c in ("项", "段", "从", "到"))), {})
                before = dict(x)
                for c in ("块", "份额", "底存"):       # 单子照旧条写满的，跟着新条走；只取了一部分的，不超过新条
                    if c in x and c in r:
                        x[c] = r[c] if before[c] == old.get(c, before[c]) else min(before[c], r[c])
                for c in ("万两", "起运", "银到"):
                    if c in x and c in r:
                        x[c] = r[c]
                x["凭"], x["承"], x["核过"] = new, was, True
                if k == "城议准":
                    x["日"] = book[new]["时"].split("至")[0]
                proof(x, k, book, s)
                notes.append(f"{face(x)}：{new} 更正了 {was}，已记的砖、银、日期由新条承接")
                if x["项"] == "挪银" and x.get("挪过") and x["万两"] != before["万两"]:
                    more = x["万两"] - before["万两"]
                    bags = fix["余银_万两"]
                    if min(bags.get(x["从"], 0) - more, bags.get(x["到"], 0) + more) < -1e-9:
                        stop(f"挪银由 {before['万两']:g} 改成 {x['万两']:g} 万两，袋里已不够补这个差额")
                    bags[x["从"]], bags[x["到"]] = bags.get(x["从"], 0) - more, bags.get(x["到"], 0) + more
                if x["项"] == "大修" and "万两" in x and any(x[c] != before[c] for c in ("万两", "起运", "银到")):
                    more = x["万两"] - before["万两"]
                    if not x.get("已到"):
                        dues.append({"改": money_name(x), "名": money_name(x, "（更正）"), "段": x["段"], "期": x.get("期", 1), "原": before["万两"], "万两": x["万两"], "起运": x["起运"], "到": x["银到"], "原到": before["银到"], "凭": new})
                    elif more > 0:
                        dues.append({"势力": "yan-chao", "名": money_name(x, "补差"), "段": x["段"], "期": x.get("期", 1), "万两": more, "起运": say(now), "走": x.get("走", MONEY_WAY[0]), "凭": new})
                    elif more < 0:
                        if fix["余银_万两"].get(x["段"], 0) < -more - 1e-9:
                            stop(f"{face(x)} 由 {before['万两']:g} 改成 {x['万两']:g} 万两，{SEG[x['段']]['名']}那一袋只剩 {fix['余银_万两'].get(x['段'], 0):.2f}，退不出 {-more:g}")
                        fix["余银_万两"][x["段"]] += more
                        dues.append({"势力": "chang-cheng", "名": money_name(x, "退差"), "对方": "yan-chao", "万两": -more, "起运": say(now), "走": x.get("走", MONEY_WAY[0]), "凭": new})
        for y in s["待补议"]:                          # 临急凭的事件改过，跟着改号
            y["凭"] = heir(book, y["凭"]) or y["凭"]
        for was in [w for w in s["砖"]["临急已动"] if w not in book and heir(book, w)]:
            s["砖"]["临急已动"][heir(book, was)] = s["砖"]["临急已动"].pop(was)
        if moved:
            register(s, plan, "城议准", book, notes, now)      # 同一季另有新表决的，先收进来再比
            short()
    rows = {k: register(s, plan, k, book, notes, now) for k in HOW} if book is None or not moved else {"朝廷准": register(s, plan, "朝廷准", book, notes, now)}
    for x in rows["朝廷准"]:
        if x.get("出自") == KEPT:                      # 留在城上的银补准了，解冻，不另付
            h = held.pop(money_name(x), None)
            if not h or abs(h["万两"] - x["万两"]) > 1e-9:
                stop(f"{face(x)} 写了留用银 {x['万两']:g} 万两，城上留着待补准的这一期是 {h['万两'] if h else 0:g} 万两")
            fix["余银_万两"][x["段"]] = fix["余银_万两"].get(x["段"], 0.0) + h["余"]
            x["已到"] = True
            notes.append(f"{money_name(x)} 补准，留用的 {h['余']:.2f} 万两放回袋里")
        elif x["项"] == "大修" and "万两" in x:
            dues.append({"势力": "yan-chao", "名": money_name(x), "段": x["段"], "期": x.get("期", 1), "万两": x["万两"], "起运": x["起运"], "到": x["银到"], "走": x.get("走", MONEY_WAY[0]), "凭": x["凭"]})
    for name in list(held):                            # 前几季留用的，也可以改成追还
        do = told(name)
        if do and do["处置"] == "追还":
            h = held.pop(name)
            give_back(name, h["段"], h["期"], h["万两"], h["余"], do["凭"])
        else:
            notes.append(f"{name} 留用待补准，{held[name]['余']:.2f} 万两冻在城上，还没有补准")
    if todo:
        stop("处置对不到：" + "、".join(f"「{y['名']}」{y['处置']}" for y in todo) + "。追还、留用待补准只写给已经到城、批文后来撤了的大修银")
    return dues, live


def ready(state):
    """补上状态里后来才有的栏。旧写法对不上的退出。"""
    s = copy.deepcopy(state)
    s.setdefault("人", opening()["人"])
    s["砖"].setdefault("年内自调", {})
    s["砖"].setdefault("临急已动", {})
    s.setdefault("待补议", [])
    s.setdefault("准许", {"城议准": [], "朝廷准": []})
    fix = s.setdefault("大修", {"余银_万两": {}, "已砌": {}, "准用": {}})
    if s.pop("在途银", None) or not isinstance(fix["余银_万两"], dict) and (fix["余银_万两"] or fix["已砌"] or fix["准用"] or fix.get("银已记")):
        stop("状态是旧写法：在途的银如今都在各方那份状态里，大修银按段分袋。从元日的状态起重结各季")
    if not isinstance(fix["余银_万两"], dict):
        fix["余银_万两"] = {}
    return s


def grants(state, plan=None, ids=None):
    """只走准许这一层，给出晏朝要出、要改的大修银。realm.py 拿去入在途表。"""
    s = ready(state)
    return admit(s, plan or {}, ids, [], s["T"] * 360 + SEASON.index(s["季"]) * 90)[0]


def spare_cash(s, num, months):
    """城上现银付完当季各项还剩多少。大修只许用这一份，不为它借债。"""
    got, pay = year(s)
    mi = Q["米抵_万两"]
    x = s["银_万两"]["现银"] + num("另收_万两") - num("另支_万两") - (s["银_万两"]["旧欠夫钱"] if num("补夫钱", False) else 0)
    for m in months:
        for k, v in got.items():
            w = "白芦川现银" if k == "白芦川" else k
            x += (v - (sum(mi.values()) if k == "白芦川" else 0)) * share(Q["收_月份"][w]).get(m, 0) * num("收到", {}).get(w, num("收到", {}).get(k, 1))
        x += sum(y["万两"] for y in num("到银", []) if y.get("赋") and stamp(y["到日"]) // 30 == s["T"] * 12 + int(m) - 1)
        x -= sum((v - mi.get(k, 0)) * share(Q["支_月份"][k]).get(m, 0) for k, v in pay.items())
    return max(0.0, x)


def rice_in(plan, i, less=0.0):
    """这一季上城的米去了哪里。less 是「出川减」已经扣掉的。先扣减，余下的再照「米到」分。
    realm.py 与这里都从这一处取数。单位万石，抵赋的两项是万两。"""
    row, got, why = Q["粮_万石"]["季"][i], plan.get("米到", 1), plan.get("米到缘故")
    if isinstance(got, bool) or not isinstance(got, (int, float)) or not 0 <= got <= 1:
        stop(f"「米到」取 0 至 1，写的是 {got}")
    if got > 1 - 1e-9:
        if why:
            stop("「米到」是一，不写「米到缘故」")
        why = {}
    elif not why:
        stop(f"「米到」写了 {got:g}，没有写「米到缘故」，不给结。少解（米留在白芦川仓里，抵赋的两头记欠）或路损（米已离仓，谁也不欠），两样都有就写各占几成")
    why = {why: 1 - got} if isinstance(why, str) else why
    if not isinstance(why, dict) or set(why) - {"少解", "路损"} or any(isinstance(n, bool) or not isinstance(n, (int, float)) or n < 0 for n in why.values()) or abs(sum(why.values()) + got - 1) > 1e-6:
        stop(f"「米到缘故」写得不对：{plan.get('米到缘故')}。只认 少解、路损；写成数的，各成加上米到 {got:g} 要等于一")
    if not 0 <= less <= row["进"] + 1e-9:
        stop(f"「上城少_万石」写了 {less:g}，这一季平年只进 {row['进']:g}")
    sent = row["进"] - less
    held, lost = sent * why.get("少解", 0), sent * why.get("路损", 0)
    worth = row["其中抵赋"] * B["守城赋"]["官折米价"] / row["进"]      # 每万石里抵赋的那份值多少
    return {"进": sent - held - lost, "减": less, "少解": held, "路损": lost, "抵赋欠_万两": (less + held) * worth, "抵赋缺_万两": (less + held + lost) * worth}


def settle(state, plan=None, ids=None):
    """走一季。返回 (季末状态, 这一季的单子)。不改传进来的状态。ids 是 book_of 取出的在册事件，给了就核「凭」。"""
    s, plan = ready(state), dict(plan or {})
    if set(plan) & set(GONE):
        stop("；".join(f"「{k}」这一栏撤了，{GONE[k]}" for k in GONE if k in plan))
    if set(plan) - FIELDS:
        raise SystemExit(f"决定里有不认得的栏：{sorted(set(plan) - FIELDS)}")
    fix = s["大修"]
    if s.get("停"):
        raise SystemExit(f"这一支已停：{s['停']}")
    if s["季"] not in SEASON or s["T"] > C.T1:
        raise SystemExit(f"状态的季或年不对。天时只到 T{C.T1:+d}")
    i, t = SEASON.index(s["季"]), s["T"]
    months = [str(i * 3 + k) for k in (1, 2, 3)]
    br, ag = s["砖"], s["银_万两"]
    num = lambda k, d=0: plan.get(k, d)
    outgo = num("另支", [])
    for x in outgo:
        if not {"名", "对方", "万两"} <= set(x) or set(x) - {"名", "对方", "万两", "起运", "到日", "走", "另一笔", "凭"} or not x["名"] or x["万两"] <= 0:
            stop(f"「另支」一笔要写 名、对方、万两，可添 起运、到日、走、另一笔、凭：{x}")
        if x["对方"] not in SIDES:
            stop(f"「另支」{x['名']} 的收方 {x['对方']} 不在势力表。花在本城的写 chang-cheng")
    total = sum(x["万两"] for x in outgo)
    if abs(num("另支_万两", total) - total) > 1e-6:
        stop(f"「另支_万两」写了 {num('另支_万两'):g}，「另支」逐笔写明收方的合计 {total:g}。每一笔都要写收方")
    if outgo:
        plan["另支_万两"] = total
    if any(num(k) < 0 for k in ("夫本城", "夫外来", "兵", "工日", "另收_万两", "另支_万两", "敌损", "援军", "战死", "伤退", "逃亡", "来", "去", "未销名", "裁空名", "旧卒另册")) or not 0 <= num("大修份额", 0) <= 1 or not 0 <= num("发饷", 1) <= 1 or num("工日") > 90:
        raise SystemExit("人数、银数、战损不能为负，发饷取 0 至 1，工日至多 90")
    site = num("工地", "工地")
    if isinstance(site, dict):                         # 几段同时开工，各有各的夫、兵、工日
        if CREW & set(plan):
            stop(f"「工地」已按段分写，顶层不再写 {'、'.join(sorted(CREW & set(plan)))}")
        for k, c in site.items():
            if k not in SEG or not isinstance(c, dict) or set(c) - CREW or "工日" not in c or min(c.values()) < 0 or c["工日"] > 90:
                stop(f"「工地」的 {k} 写得不对：{c}。段写 id，里头写 夫本城、夫外来、兵、工日（至多 90）、水井")
        crews = {k: {x: c.get(x, 1 if x == "水井" else 0) for x in CREW} for k, c in site.items()}
    else:
        crews = {None: {x: num(x, 1 if x == "水井" else 0) for x in CREW}}
    gang = lambda k: crews[None] if None in crews else crews.get(k) or stop(f"{SEG[k]['名']}有砖要砌，「工地」里没有写这一段的夫、兵与工日")
    troops, hands = (sum(c[x] for c in crews.values()) for x in ("兵", "夫本城"))
    if not 0 <= num("平年份", 1) <= 1:
        stop("「平年份」取 0 至 1")
    halves = Q["人账"]["平年两份_每年"]               # 停战只减人的那半，兽的那半照旧
    foe = {k: halves["人"][k] / 4 * num("平年份", 1) for k in WARS}
    calm = {k: halves["兽"][k] / 4 + foe[k] for k in WARS}
    tide = num("兽潮", {}) or {}
    if tide and (set(tide) != {"凭", *WARS} or not isinstance(tide["凭"], str) or not all(isinstance(tide[k], (int, float)) and tide[k] >= 0 for k in WARS)):
        stop("「兽潮」要写成 {\"凭\": 险情的事件号, \"战死\": n, \"伤退\": n, \"敌损\": n}，没有的写 0")
    surge = {k: tide.get(k, 0) for k in WARS}
    if set(num("收到", {})) - set(Q["收_月份"]) - {"白芦川"}:
        raise SystemExit("「收到」里有不认得的来处")
    for x in num("到银", []):
        if not {"名", "从", "万两", "到日"} <= set(x) or not t * 360 + i * 90 <= stamp(x["到日"]) < t * 360 + (i + 1) * 90 or x.get("赋") and x["赋"] not in ag["各国旧欠"]:
            stop(f"「到银」写得不对，或不在这一季到：{x}")
    if "到银" in plan:                                 # 大修银进袋，赋银销欠，其余就是另收
        rest = sum(x["万两"] for x in num("到银", []) if not x.get("大修") and not x.get("赋"))
        if abs(num("另收_万两", rest) - rest) > 1e-6:
            stop(f"「另收_万两」手填 {num('另收_万两'):g}，在途表这季到长城的是 {rest:g}")
        plan["另收_万两"] = rest
    if troops > s["人"]["守军"] or hands > s["人"]["城民"]:
        stop(f"兵与夫多过在册的人：守军 {s['人']['守军']:,.0f}，城民 {s['人']['城民']:,.0f}")
    lines, notes, ask = [], [], []
    now = t * 360 + i * 90

    # 准许。新写的核过存进状态，旧的跨季累计
    book, first = ids, num("新砖先给", None)
    if tide and book is None:
        notes.append("「兽潮」没有带 --记录，凭的事件没有核")
    elif tide:
        e = book.get(tide["凭"])
        if not e or e.get("类") != "险情" or not t * 360 + i * 90 <= stamp(e["时"]) < t * 360 + (i + 1) * 90:
            stop(f"「兽潮」凭的 {tide['凭']} 不是这一季在册的险情")
    if first and first not in SEG:
        stop(f"没有这一段：{first}")
    owed_by_court, live = admit(s, plan, book, notes, now)
    if "_垫" in fix:                                   # 追还不够的由城上现银出
        plan["另支_万两"] = num("另支_万两") + fix.pop("_垫")
    bags, had, came_at = fix["余银_万两"], {}, {}
    had.update(bags)
    for x in [x for x in num("到银", []) if x.get("大修")]:
        k = x["大修"]["段"]
        bags[k] = bags.get(k, 0.0) + x["万两"]
        came_at.setdefault(k, []).append(stamp(x["到日"]))
        for y in live("朝廷准", "大修", 段=k):
            if "万两" in y and y.get("期", 1) == x["大修"].get("期", 1):
                y["已到"] = True
    for x in s["准许"]["朝廷准"]:                      # 挪到别段的银
        if x["项"] == "挪银" and not x.get("挪过") and stamp(x["日"]) < now + 90:
            if bags.get(x["从"], 0) < x["万两"] - 1e-9:
                stop(f"{x['从']} 那一袋只有 {bags.get(x['从'], 0):.2f} 万两，挪不出 {x['万两']:g}")
            bags[x["从"]] -= x["万两"]
            bags[x["到"]] = bags.get(x["到"], 0.0) + x["万两"]
            came_at.setdefault(x["到"], []).append(stamp(x["日"]))
            x["挪过"] = True

    # 临急。凭一条战事或险情，有上限，过后补城议
    sos, R = num("临急", None) or None, Q["存砖规矩"]["临急"]
    if sos is not None:
        if not isinstance(sos, dict) or "凭" not in sos or set(sos) - {"凭", "三署"}:
            stop("「临急」要写成 {\"凭\": 事件号}，过一百块另写 \"三署\": 事件号")
        if book is None:
            notes.append("「临急」没有带 --记录，凭的事件没有核")
        else:
            e = book.get(sos["凭"])
            if not e or e.get("类") not in ("冲突", "战斗", "险情"):
                stop(f"「临急」要凭一条冲突、战斗或险情，{sos['凭']} {'是「%s」' % e.get('类') if e else '不在册，或已作废'}")
            if not now - R["几日内的事件_日"] <= stamp(e["时"]) < now + 90:
                stop(f"「临急」凭的 {sos['凭']} 是 {e['时']} 的事，不在这一季")
    signed = {}
    if sos and "三署" in sos:
        if book is None:
            signed = None
        else:
            e = book.get(sos["三署"])
            rows = [r for r in (e or {}).get("准") or [] if r.get("谁准") == "san-shu" and r.get("项") == "调砖" and r.get("过") is True]
            if not rows or any(len(set(r.get("署") or [])) < R["三署_人"] or not {"从", "到", "块"} <= set(r) for r in rows):
                stop(f"三署凭的 {sos['三署']}「准」栏要有一行：谁准 san-shu、从、到、块、署三人、过")
            for r in rows:
                signed[f"{r['从']}>{r['到']}"] = signed.get(f"{r['从']}>{r['到']}", 0) + r["块"]

    # 调砖。同一起讫的几行先并起来
    pulls = {}
    for m in num("调砖", []):
        if set(m) != {"从", "到", "块"} or m["从"] not in br["存"] or m["到"] not in SEG or m["块"] <= 0:
            stop(f"调砖写得不对：{m}")
        pulls[(m["从"], m["到"])] = pulls.get((m["从"], m["到"]), 0) + m["块"]

    # 大修。取头一对没有过期的准许
    go, mine, lack = False, None, []
    if first:
        crowns, votes = (sorted(live(k, "大修", 段=first), key=lambda x: stamp(x["日"])) for k in ("朝廷准", "城议准"))
        life = B["官制"]["城议"]["大修章程"]["失效_日"]["两样都有而没动工"]
        for c, v in [(c, v) for v in votes or [None] for c in crowns or [None]]:
            why = permit(c and c["日"], v and v["日"], now)
            if c and v and not why and not fix["已砌"].get(first) and now > max(stamp(c["日"]), stamp(v["日"])) + life:
                why = ["两样准许满一年没有动工，已经失效"]
            lack = lack or why
            if not why:
                go, mine, lack = True, (c, v), []
                break
        ask += lack
    allowed = sum(x["块"] for x in votes if stamp(x["日"]) >= stamp(mine[1]["日"])) if go else 0

    # 哪几段开工，各从哪日算起，银从哪一袋出
    end, K, hauls = now + 90, Q["大修常数"]["每百块"], Q["存砖规矩"]["砖到_日"]

    def haul(src, dst):
        if src == dst:
            return 0
        if src == NORTH:
            return hauls["北仓到"][dst]
        order = list(SEG)
        p, q = sorted((order.index(src), order.index(dst)))
        far = (SEG[order[p]]["长_里"] / 2 + sum(SEG[k]["长_里"] for k in order[p + 1:q]) + SEG[order[q]]["长_里"] / 2) / 2
        return math.ceil(far / B["运砖"]["沿城陆运_km日"])

    leave = {}
    for (src, dst), n in pulls.items():
        rows = live("城议准", "调砖", 从=src, 到=dst)
        leave[src, dst] = min(n, max(0, sum(x["块"] for x in rows) - fix["准用"].get(f"{src}>{dst}", 0)))
    paid_by_court = {x["段"] for x in s["准许"]["朝廷准"] if x["项"] == "大修" and "万两" in x} | {x["到"] for x in s["准许"]["朝廷准"] if x["项"] == "挪银"}
    till = {k for k in SEG if k not in paid_by_court or live("朝廷准", "大修", 段=k, 出自="城上现银")}
    silver = lambda k: min(came_at[k]) if k in came_at and had.get(k, 0) <= 1e-9 and k not in till else now
    open_at = {}
    for (src, dst), n in pulls.items():
        rows = live("城议准", "调砖", 从=src, 到=dst)
        okay = max([now] + [stamp(x["日"]) for x in rows]) if leave[src, dst] else now
        if sos and book is not None and not leave[src, dst]:
            okay = max(now, stamp(book[sos["凭"]]["时"]))
        open_at[src, dst] = max(okay + haul(src, dst), silver(dst) if leave[src, dst] else now)
    if go:
        open_at["大修"] = max(now, stamp(mine[0]["日"]), stamp(mine[1]["日"]), silver(first))
    spot = lambda key: first if key == "大修" else key[1]
    for k, c in crews.items():
        c["名"] = SEG[k]["名"] if k else ""
        starts = [v for key, v in open_at.items() if gang(spot(key)) is c]
        if starts and c["工日"] > end - min(starts):
            c["工日"] = max(0, end - min(starts))
            notes.append(f"{c['名']}准许、银、砖三样到齐以后只剩 {c['工日']} 日，工日照 {c['工日']} 算")
    want_by = {}                                      # 各段想砌多少，只用来分夫钱
    for (src, dst), n in leave.items():
        want_by[dst] = want_by.get(dst, 0) + n
    if go:
        want_by[first] = want_by.get(first, 0) + max(1, min(allowed - fix["已砌"].get(first, 0), Q["砖_入库"]["城上自刻"][i] + Q["砖_入库"]["后方运来"][i]))
    want_by = {k: n for k, n in want_by.items() if n}
    active, wage_of = bool(want_by), {}
    for c in crews.values():
        c["活"] = sum(n for k, n in want_by.items() if gang(k) is c)
        c["夫钱"] = (c["夫本城"] + c["夫外来"]) * c["工日"] * a("粮钱", "壮工日钱") / 1e4
        c["到工"], c["砌过"] = 0.0 if c["活"] else 1.0, []
    pool = pool0 = spare_cash(s, num, months) if till & set(want_by) else 0.0
    purse = {k: bags.get(k, 0.0) for k in want_by}
    share_of = {k: n / gang(k)["活"] for k, n in want_by.items()}
    for k in want_by:
        w = gang(k)["夫钱"] * share_of[k]
        have = purse[k] + (pool if k in till else 0.0)
        if w > have:
            notes.append(f"{SEG[k]['名']}大修缺银：到手 {have:.2f} 万两，不够付夫钱 {w:.2f} 万两，夫没有开工")
            continue
        gang(k)["到工"] += share_of[k]
        wage_of[k] = w
        part = min(w, purse[k])
        purse[k] -= part
        pool -= w - part
    limed_by, laid_by = {}, {}
    for c in crews.values():
        if c["到工"] < 1 - 1e-9:
            c["夫本城"], c["夫外来"] = c["夫本城"] * c["到工"], c["夫外来"] * c["到工"]
        c["日砌"] = (c["夫本城"] + c["夫外来"] + c["兵"]) * 100 / K["工日"]
        c["够砌"] = int(c["日砌"] * c["工日"] + 1e-9)
    by_work = sum(c["够砌"] for c in crews.values())
    by_cash = int((sum(purse.values()) + pool) * 100 / K["灰料银_万两"] + 1e-9) if active else 0

    def room(k, at):
        """这一段的人从 at 那日起还能砌几块。晚开的工只许用晚的日子。"""
        c = gang(k)
        each_day, days, used = c["日砌"], c["工日"], c["砌过"]
        return max(0, min(int(each_day * min(days, end - q) - sum(n for d, n in used if d >= q) + 1e-9) for q in {now, at} | {d for d, _ in used if d <= at}))

    def cash(k):
        return max(0, int((purse.get(k, 0.0) + (pool if k in till else 0.0)) * 100 / K["灰料银_万两"] + 1e-9))

    def lime_out(k, n):
        nonlocal pool
        cost = n * K["灰料银_万两"] / 100
        part = min(cost, purse.get(k, 0.0))
        purse[k] = purse.get(k, 0.0) - part
        pool -= cost - part

    def tell(what, want, done, at, k, money=None):
        if done < want - 1e-6:
            why = [f"从 {say(at)} 算起，工日用完"] * (room(k, at) <= 0) + [f"到手的银用完"] * (money is not None and cash(money) <= 0)
            notes.append(f"{what}要砌 {want:,.0f} 块，只砌了 {done:,.0f} 块：" + ("，".join(why) or "准许的块数或墙上的空处用完") + f"（全季工日够 {gang(k)['够砌']:,} 块" + (f"，银够 {by_cash:,} 块" if active else "") + "）")

    # 天时
    sky = {g: C.sky(_ROWS, _SIDE, g, t)[0][i * 9:i * 9 + 9] for g in ("白芦川", "山口")}
    water = [dict(zip(("湖面对旧坎_m", "上津_m3每秒", "三汊_m3每秒"), (round(m[0], 2), round(m[1]), round(m[2])))) for m in lake(t)[i * 3:i * 3 + 3]]

    # 粮。六十万人的口粮已含本城的夫与守卒，只另加重活多吃的五成
    g = B["存粮"]
    each = g["人均年_石"] / 360 / 1e4
    ppl, H = s["人"], Q["人账"]
    norm = {k: v / 4 for k, v in H["平年_每年"].items()}
    was = dict(ppl)
    ill, sick = {"条件": 0, "病": 0, "死": 0, "掷": []}, {"夫": 0.0, "兵": 0.0}
    for k, c in crews.items():
        heads = (c["夫本城"] + c["夫外来"] + c["兵"]) if c["工日"] else 0
        x = sickness(t, i, k or site, heads, c["水井"], sky["山口"], num("另占疫病条件"))
        ill = {"条件": max(ill["条件"], x["条件"]), "病": ill["病"] + x["病"], "死": ill["死"] + x["死"], "掷": ill["掷"] + x["掷"]}
        for w, n in (("夫", c["夫本城"]), ("兵", c["兵"])):
            sick[w] += x["死"] * n / heads if heads else 0
    whole = ppl["城民"] + ppl["守军"]
    flow = {k: calm[k] + num(k) + surge[k] for k in ("战死", "伤退")} | {k: num(k, norm[k]) for k in ("逃亡", "来", "去")}
    roll = plan.get("名册")
    if roll is not None:
        if set(roll) != {"来", "去", "逃亡"} or min(roll.values()) < 0:
            stop(f"「名册」要写来、去、逃亡三个数，由 realm.py 得出：{roll}")
        for k, n in roll.items():
            if k == "逃亡" and (not n or k in plan and plan[k] >= n - .5):      # 逃卒有去向的已在全数里，不另扣
                flow[k] = num(k, norm[k])
                continue
            if k in plan and abs(plan[k] - norm[k] - n) > .5:
                stop(f"手填「{k}」{plan[k]:,.0f} 口，平年散客 {norm[k]:,.0f} 加名册 {n:,.0f}，该是 {norm[k] + n:,.0f}")
            flow[k] = norm[k] + n
    elif {"来", "去"} & set(plan):
        notes.append("「来」「去」是手填的，没有名册可对")
    flow |= {"出生": norm["出生"] * whole / (H["城民"] + H["守军"]), "城民病故": norm["城民病故"] * ppl["城民"] / H["城民"],
             "守军病故": norm["守军病故"] * ppl["守军"] / H["守军"], "年老出营": norm["年老出营"] * ppl["守军"] / H["守军"],
             "疫死_夫": sick["夫"], "疫死_兵": sick["兵"]}
    if num("裁空名") > ppl["空名"] or num("未销名") > flow["战死"] + flow["逃亡"]:
        raise SystemExit("裁空名不得多过空名，未销名不得多过战死与逃亡")
    ppl["守军"] -= sum(flow[k] for k in ("战死", "伤退", "逃亡", "守军病故", "年老出营", "疫死_兵"))
    ppl["城民"] += flow["出生"] + flow["来"] + flow["伤退"] + flow["年老出营"] - flow["去"] - flow["城民病故"] - flow["疫死_夫"]
    flow["募补"] = min(1500, max(0, H["守军"] - ppl["守军"]))
    ppl["守军"] += flow["募补"]
    ppl["城民"] -= flow["募补"]
    ppl["空名"] += num("未销名") - num("裁空名")
    ppl["旧卒另册"] += num("旧卒另册")
    if min(ppl.values()) < 0:
        raise SystemExit("人账扣成了负数")
    if H["守军"] - ppl["守军"] > .5:
        notes.append(f"守军缺 {H['守军'] - ppl['守军']:,.0f} 人，募补一季至多一千五百")
    folk = (whole + ppl["城民"] + ppl["守军"]) / 2
    row, start = Q["粮_万石"]["季"][i], s["粮_万石"]
    eat = folk * each * 90
    hard = sum((c["夫本城"] + c["兵"]) * each * .5 * c["工日"] for c in crews.values())
    guest = sum(c["夫外来"] * each * g["长城底线"]["重活加食倍数"] * c["工日"] for c in crews.values()) + num("援军") * each * 90
    grain = rice_in(plan, i, num("上城少_万石"))
    got_in = grain["进"] + sum(x["万石"] for x in num("到米", []))
    for x in num("到米", []):                          # 补运的与买来的，realm.py 从粮在途表得出
        notes.append(f"「{x['名']}」{x['到日']} 到，进米 {x['万石']:.1f} 万石" + (f"，抵饷 {x['抵饷_万两']:.1f} 万两" if x["抵饷_万两"] else "") + (f"，销白芦川欠 {x['销欠_万两']:.1f} 万两" if x["销欠_万两"] else ""))
        if x["销欠_万两"]:
            s.setdefault("补到_万两", {})
            s["补到_万两"]["白芦川"] = s["补到_万两"].get("白芦川", 0) + x["销欠_万两"]
    for k, tail in (("少解", "留在白芦川仓里，抵赋的记欠"), ("路损", "已离白芦川的仓，不记欠")):
        if grain[k]:
            notes.append(f"上城的米{k} {grain[k]:.1f} 万石，{tail}")
    if num("上城少_万石"):
        notes.append(f"川里歉收，上城的米这一季少 {num('上城少_万石'):.1f} 万石")
    s["粮_万石"] = start + got_in - row["仓耗"] - eat - hard - guest
    ghost = ppl["空名"] * g["人均年_石"] / 4e4
    s["账外"]["空名口粮_万石"] += ghost
    base = g["长城底线"]["月"] * folk * each * 30
    slope = (s["粮_万石"] - start) / 90
    if start >= base > s["粮_万石"]:
        n = int((start - base) / -slope)
        notes.append(f"{i * 3 + n // 30 + 1} 月第 {n % 30 + 1} 日，墙下的粮跌破五个月")
    elif start < base <= s["粮_万石"]:
        n = int((base - start) / slope)
        notes.append(f"{i * 3 + n // 30 + 1} 月第 {n % 30 + 1} 日，墙下的粮回到五个月以上")
    if min(start, s["粮_万石"]) < Q["缺粮线_月"] * folk * each * 30 - 1e-6:
        lines.append("缺粮线·不足三个月")
    elif i == 3 and s["粮_万石"] < (Q["缺粮线_月"] + 6) * folk * each * 30 - 1e-6:
        lines.append("缺粮线·撑到新米以前必破三个月")
    if s["粮_万石"] < 0:
        n = int(start / -slope)
        lines.append("断粮")
        notes.append(f"{i * 3 + n // 30 + 1} 月第 {n % 30 + 1} 日仓底见空，到季末缺 {-s['粮_万石']:.1f} 万石。停这一支，交裁定者")
        s["停"] = "断粮"

    # 砖。先调拨，再损耗，再进新砖
    store, moved, limed = br["存"], 0, 0
    hot = 0
    for (src, dst), n in pulls.items():
        key, heavy = f"{src}>{dst}", src in SEG and SEG[src]["类"] == "重墙"
        named = sum(x.get("底存", 0) for x in live("城议准", "调砖", 从=src)) - fix["准用"].get("底存/" + src, 0)
        low = FLOOR - max(0, named) if heavy else 0
        if store[src] - n < low:
            stop(f"{src} 调不出 {n} 块：现有 {store[src]:.0f}，须留 {low}" + ("。底存平时临急都不动，要城议点名" if heavy else ""))
        if n > L.theory(SEG[dst]) - br["在墙"][dst]:
            stop(f"{dst} 砌不下 {n} 块")
        under, at = leave[src, dst], open_at[src, dst]
        most = min(under, cash(dst)) + n - under
        laid = min(most, room(dst, at))
        charged = min(laid, min(under, cash(dst)))
        gang(dst)["砌过"].append((at, laid))
        laid_by[dst] = laid_by.get(dst, 0) + laid
        lime_out(dst, charged)
        limed_by[dst] = limed_by.get(dst, 0) + charged
        fix["准用"][key] = fix["准用"].get(key, 0) + charged
        limed += charged
        own, over = laid - charged, n - under
        if src == dst:
            rule = Q["存砖规矩"]["主将自调"]
            tried = br["年内自调"].get(src, 0) + over
            br["年内自调"][src] = br["年内自调"].get(src, 0) + own
            if over > rule["每谷每季_块"] or over and tried > rule["每谷每年_块"]:
                if not sos:
                    ask.append(f"{SEG[src]['名']}主将本季自调 {over} 块，年内 {tried} 块，过了每季三十、每年八十，要城议十一票")
                else:
                    s["待补议"].append({"从": src, "到": dst, "块": own, "凭": sos["凭"], "限": say(end + R["补议_日"] - 1)})
        elif over and not sos:
            ask.append(f"动北仓或跨谷调砖，{src} 到 {dst} 有 {over} 块没有城议准许，要十一票")
        elif over:
            done = br["临急已动"].setdefault(sos["凭"], {"合计": 0, "未署": 0})
            by_three = over if signed is None else min(over, max(0, signed.get(key, 0) - done.get(key, 0)))
            bare = over - by_three
            if bare and (src != NORTH or done["未署"] + bare > R["统领先拨_块"]):
                stop(f"临急从 {src} 到 {dst} 调 {over} 块，三署只签了 {by_three}。统领只能先拨北仓 {R['统领先拨_块']} 块，这件事已拨 {done['未署']}")
            if done["合计"] + over > R["一事上限_块"]:
                stop(f"临急一件事至多调 {R['一事上限_块']:,} 块，{sos['凭']} 已调 {done['合计']}，又要 {over}")
            done["合计"] += own
            done["未署"] += min(bare, own)
            done[key] = done.get(key, 0) + max(0, own - bare)
            hot += own
            if own:
                s["待补议"].append({"从": src, "到": dst, "块": own, "凭": sos["凭"], "限": say(end + R["补议_日"] - 1)})
        store[src] -= laid
        if heavy and store[src] < FLOOR:
            fix["准用"]["底存/" + src] = fix["准用"].get("底存/" + src, 0) + min(laid, FLOOR - store[src])
        br["在墙"][dst] += laid
        moved += laid
        tell(f"{src} 到 {dst} 的调砖", n, laid, at, dst, dst if under else None)
    for x in [x for x in s["准许"]["城议准"] if "追认" in x and not x.get("用过")]:
        rest = x["块"]
        for y in [y for y in s["待补议"] if (y["凭"], y["从"], y["到"]) == (x["追认"], x["从"], x["到"])]:
            n = min(rest, y["块"])
            y["块"], rest = y["块"] - n, rest - n
        if rest:
            stop(f"追认 {x['从']} 到 {x['到']} {x['块']} 块，比待补的多出 {rest} 块")
        x["用过"] = True
        if book is not None and granted(book[x["凭"]], x, "cheng-yi", no=True)["过"] is not True:
            notes.append(f"城议不认 {x['追认']} 临急调的 {x['块']} 块。砖已上墙，怎样处置由事件写")
    s["待补议"] = [y for y in s["待补议"] if y["块"] > 0]
    for y in s["待补议"]:
        (ask if stamp(y["限"]) < end else notes).append(f"临急从 {y['从']} 到 {y['到']} 动的 {y['块']} 块，凭 {y['凭']}，{'过了' if stamp(y['限']) < end else '须在'} {y['限']}{'还没有补城议' if stamp(y['限']) < end else ' 以前补城议'}")
    if moved and not sos and sum(store.values()) < KEEP:
        stop(f"平季动存砖不得低于 {KEEP:,}，调完只剩 {sum(store.values()):,.0f}")
    if moved / B["运砖"]["每日上墙上限"] > 90:
        raise SystemExit("一季砌不完这么多")
    ruin = num("存砖战损", {})
    for k, n in ruin.items():
        if k not in store or not 0 <= n <= store[k]:
            raise SystemExit(f"存砖战损写得不对：{k} {n} 块，现有 {store.get(k, 0):.0f}")
        store[k] -= n
    ruined = sum(ruin.values())
    floor = sum(store.values())                       # 新砖补回以前，存砖最低到过多少
    wear = br["年初在墙"] * a("长城", "砖自然年损") / 100 / 4
    hit = calm["敌损"] + num("敌损") + surge["敌损"]
    wall0 = sum(br["在墙"].values())
    lost = {k: v / wall0 * (wear + hit) for k, v in br["在墙"].items()}
    for k, v in lost.items():
        br["在墙"][k] -= v
    br["年内战损"] += foe["敌损"] + num("敌损") + ruined      # 添哨只数山南人马毁的
    far = Q["砖_入库"]["后方运来"][i] + br["误季"]
    br["误季"] = Q["砖_入库"]["后方运来"][i] / 9 if sky["白芦川"][8] == "汛" and i < 3 else 0.0
    if br["误季"]:
        notes.append(f"末旬白芦川有汛，{br['误季']:.0f} 块砖误到下季")
    fresh = left = Q["砖_入库"]["城上自刻"][i] + far - br["误季"]

    def lay(k, n):
        n = max(0.0, min(n, left, L.theory(SEG[k]) - br["在墙"][k]))
        br["在墙"][k] += n
        return n

    for k in lost:                                    # 当季战损，新砖不够才动存砖
        left -= lay(k, lost[k] * hit / (wear + hit) if hit else 0)
    short = hit - (fresh - left)
    if short > 1e-6:
        free = {k: max(0.0, v - (FLOOR if k in SEG and SEG[k]["类"] == "重墙" else 0)) for k, v in store.items()}
        tot = sum(free.values())
        take = min(short, tot)
        if take < short - 1e-6:
            notes.append(f"战损还差 {short - take:.0f} 块没有砖补，底存不动，留作欠砖")
        for k in store:
            store[k] -= take * free[k] / tot if tot else 0
        for k in lost:
            br["在墙"][k] += take * lost[k] / sum(lost.values())
        floor = min(floor, sum(store.values()))
    want = {k: (SEG[k]["存砖"] if k in SEG else B["后营"]["北仓存砖"]) - v for k, v in store.items()}
    for k, n in want.items():                         # 还存砖
        n = max(0.0, min(n, left))
        store[k] += n
        left -= n
    built = 0.0
    if go:                                            # 不另定时，只给余砖里超过自然耗尽的那份
        whole_year = sum(Q["砖_入库"]["城上自刻"] + Q["砖_入库"]["后方运来"]) - B["渐紧倾向"][0]["战损"]
        plain = max(0.0, 1 - wear * 4 / whole_year)
        part, top = num("大修份额", plain), mine[1].get("份额", plain)
        at = open_at["大修"]
        if part > top + 1e-9:
            ask.append(f"大修份额填了 {part:.2f}，城议只准 {top:.2f}")
        want = left * min(part, top)
        built = lay(first, max(0.0, min(want, room(first, at), cash(first), allowed - fix["已砌"].get(first, 0))))
        left -= built
        limed += built
        gang(first)["砌过"].append((at, built))
        laid_by[first] = laid_by.get(first, 0) + built
        lime_out(first, built)
        limed_by[first] = limed_by.get(first, 0) + built
        fix["已砌"][first] = fix["已砌"].get(first, 0) + built
        tell(SEG[first]["名"] + "大修的新砖", want, built, at, first, first)
    spread = left
    for k in lost:
        left -= lay(k, spread * lost[k] / sum(lost.values()))
    for k in sorted(SEG, key=lambda k: br["在墙"][k] - L.theory(SEG[k])):
        left -= lay(k, left)
    store[NORTH] += left

    # 银。逐月走现银，另按四分记权责
    got, pay = year(s)
    mi = Q["米抵_万两"]
    rice = row["其中抵赋"] * B["守城赋"]["官折米价"]
    cash_in = {("白芦川现银" if k == "白芦川" else k): v - (sum(mi.values()) if k == "白芦川" else 0) for k, v in got.items()}
    cash_out = {k: v - mi.get(k, 0) for k, v in pay.items()}
    for k, w in wage_of.items():
        if w > 1e-9 and laid_by.get(k, 0) < 1e-6:
            notes.append(f"{SEG[k]['名']}一块砖没有砌，夫钱照记了 {w * 1e4:,.0f} 两。核一下工日与准许，或把那一段的夫撤掉")
    for k, c in crews.items():
        if k and not c["活"] and c["夫钱"] > 1e-9:
            notes.append(f"{c['名']}没有准过的砖可砌，夫钱 {c['夫钱'] * 1e4:,.0f} 两由城上现银出" + ("" if laid_by.get(k) else "，一块砖没有砌"))
    each_site = {k: {"夫钱": wage_of.get(k, 0.0), "灰料": limed_by.get(k, 0) * K["灰料银_万两"] / 100, "上墙": laid_by.get(k, 0)} for k in {**wage_of, **laid_by}}
    spent = {"夫钱": sum(wage_of.values()), "灰料": limed * K["灰料银_万两"] / 100}
    wages, own_bill = sum(c["夫钱"] for c in crews.values() if not c["活"]), pool0 - pool    # 先用本段那一袋，不够才动城上现银，季末付
    bags.update(purse)
    late, rate, low, borrowed = {}, num("发饷", 1), ag["现银"], 0.0
    came, paid, peak = {}, {}, 0.0
    miss = grain["抵赋缺_万两"]                 # 抵赋的米没到，那份饷与河工只好付银
    if grain["抵赋欠_万两"]:
        s.setdefault("少解_万两", {})
        s["少解_万两"]["白芦川"] = s["少解_万两"].get("白芦川", 0) + grain["抵赋欠_万两"]
    ag["权责净债"] += miss
    ag["权责净债"] += (sum(pay.values()) - sum(got.values())) / 4 + wages + own_bill + num("另支_万两") - num("另收_万两")

    def spend(k, n, wage=False):
        """付一笔。现银不够先短借，借不到才欠。"""
        nonlocal borrowed
        gap = max(0.0, n - ag["现银"])
        lent = 0.0 if num("钱庄停借", False) else min(gap, max(0.0, L.P["可借上限"] - ag["债"]))
        ag["现银"] += lent
        ag["债"] += lent
        borrowed += lent
        real = min(n, ag["现银"])
        ag["现银"] -= real
        paid[k] = paid.get(k, 0) + real
        if n - real > 1e-9:
            ag["欠饷"] += n - real
            late[k] = late.get(k, 0) + n - real

    extra = max(0, flow["战死"] - norm["战死"]) * next(x["两"] for x in B["物价"] if x["物"] == "守卒阵亡抚恤") / 1e4
    ag["权责净债"] += extra
    crossed = None
    for j, m in enumerate(months):
        for x in [x for x in num("到银", []) if x.get("赋") and stamp(x["到日"]) // 30 == t * 12 + int(m) - 1]:
            ag["现银"] += x["万两"]
            ag["权责净债"] -= x["万两"]
            came["补到·" + x["名"]] = came.get("补到·" + x["名"], 0) + x["万两"]
            s.setdefault("补到_万两", {})          # 年底才减旧欠，免得年中改了当年的补解
            s["补到_万两"][x["赋"]] = s["补到_万两"].get(x["赋"], 0) + x["万两"]
        for x in [x for x in num("到米", []) if x["抵饷_万两"] and stamp(x["到日"]) // 30 == t * 12 + int(m) - 1]:
            ag["现银"] += x["抵饷_万两"]                # 补到的抵赋米顶掉一份饷，省下现银
            ag["权责净债"] -= x["抵饷_万两"]
            came["补米抵饷·" + x["名"]] = came.get("补米抵饷·" + x["名"], 0) + x["抵饷_万两"]
        for k, n in cash_in.items():
            n *= share(Q["收_月份"][k]).get(m, 0)
            real = n * num("收到", {}).get(k, num("收到", {}).get("白芦川", 1) if k == "白芦川现银" else 1)
            ag["现银"] += real
            came[k] = came.get(k, 0) + real
            ag["权责净债"] += n - real                 # 该到没到的，净债照实加回
            s.setdefault("少解_万两", {})
            if n - real > 1e-9:
                w = "白芦川" if k == "白芦川现银" else k
                s["少解_万两"][w] = s["少解_万两"].get(w, 0) + n - real
        ag["现银"] += num("另收_万两") / 3
        if num("补夫钱", False) and ag["旧欠夫钱"] > 0 and ag["现银"] >= ag["旧欠夫钱"]:
            n, ag["旧欠夫钱"] = ag["旧欠夫钱"], 0.0
            ag["现银"] -= n
            ag["债"] -= n
            notes.append(f"{m} 月补清旧欠夫钱 {n:g} 万两")
        due = {k: n * share(Q["支_月份"][k]).get(m, 0) for k, n in cash_out.items()}
        due |= {"夫钱": wages / 3, "大修": own_bill * (j == 2), "另支": num("另支_万两") / 3, "补米银": miss / 3, "加恤": extra / 3}
        for k, n in due.items():
            hold = n * (1 - rate) if k in ("军饷", "夫钱") else 0
            if hold:
                ag["欠饷"] += hold
                late[k] = late.get(k, 0) + hold
            spend(k, n - hold)
        low = min(low, ag["现银"])
        peak = max(peak, ag["欠饷"] + ag["旧欠夫钱"])
        if crossed is None and peak > L.P["哗饷线"]:
            crossed = m
    back = min(ag["现银"], ag["欠饷"]) if rate == 1 else 0      # 有余银先还欠饷
    ag["现银"] -= back
    ag["欠饷"] -= back
    ag["垫款未到期"] = 0.0 if i == 3 else pay["剑砖"] * (i + 1) / 4
    if i == 3:                                        # 腊月底，余银还债，换年
        n = min(ag["现银"], ag["债"])
        ag["现银"] -= n
        ag["债"] -= n
        V = B["守城赋"]
        for w, old in ag["各国旧欠"].items():
            ag["各国旧欠"][w] = old + V["额派_万两"][w] - got[w] - old * V["旧欠年核销率"] + s.get("少解_万两", {}).get(w, 0) - s.get("补到_万两", {}).get(w, 0)
        s["少解_万两"], s["补到_万两"] = {}, {}

    # 线
    bricks, owed = sum(store.values()), ag["欠饷"] + ag["旧欠夫钱"]
    war = ruined > 0 or num("敌损") + surge["敌损"] > 0 or bool(sos)
    if peak > L.P["哗饷线"]:
        notes.append(f"{crossed} 月实欠过二百八十万，城上哗饷")
        if owed <= L.P["哗饷线"]:
            notes.append(f"季中实欠到过 {peak:.0f} 万两，季末补回")
        lines.append("哗饷线")
    if ag["债"] >= L.P["可借上限"] - 1e-6:
        lines.append("借款到顶")
    lines += [f"抗派线·{w}" for w, n in ag["各国旧欠"].items() if n > L.P["抗派线_年额倍数"] * B["守城赋"]["额派_万两"][w]]
    if i == 3 or war:
        if war and floor < KEEP <= bricks:
            notes.append(f"存砖当日低到 {floor:.0f} 块，季末新砖补回")
        bricks = min(bricks, floor) if war else bricks
        lines += ["调匠·存砖不足一千五"] if bricks < 1500 - 1e-6 else ["增粮·存砖不足二千五"] if bricks < KEEP - 1e-6 else []
    if br["年内战损"] > 250:
        lines.append("添哨·战损过二百五十")
    calamity = sos and book is not None and book[sos["凭"]].get("类") == "险情"      # 墙塌、水毁不是仗
    fought = num("敌损") > 0 or bool(sos) and not calamity or ruined > 0 and not calamity
    if fought and not {"战死", "伤退"} <= set(plan):
        notes.append("有战事而战死、伤退没有填，人账只算了平年那份。战事另添多少，照修行细则附表填，没有就写 0")
    if any(num(k) for k in WARS) or num("平年份", 1) < 1:
        notes.append("，".join(f"{k} {calm[k] + num(k):g}（平年 {calm[k]:g}，另添 {num(k):g}）" for k in WARS))
    if tide:
        notes.append("兽潮另添 " + "，".join(f"{k} {surge[k]:g}" for k in WARS) + f"，凭 {tide['凭']}")
    wall = sum(br["在墙"].values())
    bill = {"T": t, "季": s["季"], "决定": plan,
            "粮": {"季初": start, "进": got_in, "口粮": eat, "重活加食": hard, "外来口粮": guest, "仓耗": row["仓耗"], "季末": s["粮_万石"], "账外空名": ghost},
            "砖": {"新到": fresh, "自然耗尽": wear, "战损": hit, "存砖战损": ruined, "存砖最低": floor, "调用": moved, "在墙": wall, "存砖": sum(store.values()), "欠砖": L.theory_total() - wall,
                  "各段欠砖": {k: L.theory(SEG[k]) - v for k, v in br["在墙"].items()}},
            "人": {"季初": was, "季末": dict(ppl), "合计": ppl["城民"] + ppl["守军"], "出入": flow},
            "银": {"现银收": sum(came.values()) + num("另收_万两"), "收细目": came, "现银支": sum(paid.values()), "支细目": paid, "米抵": rice - miss, "短借": borrowed, "现银": ag["现银"], "债": ag["债"],
                  "净债": ag["债"] - ag["现银"] + ag["欠饷"], "权责净债": ag["权责净债"], "欠饷": ag["欠饷"], "实欠": owed, "季中实欠最高": peak, "新欠": late, "垫款未到期": ag["垫款未到期"]},
            "天气": sky, "水": water, "疫病": ill, "大修": {"本季上墙": limed, "工日够砌": by_work, "银够砌": by_cash if active else None, "银支": spent, "分段": each_site, "余银": sum(bags.values()), "余银分段": {k: v for k, v in bags.items() if v}, "各段上墙": limed_by, "累计新砖": dict(fix["已砌"])}, "朝廷应付": owed_by_court, "到银": num("到银", []), "长城付出": [x for x in outgo if x["对方"] != "chang-cheng"],
            "触线": lines, "待补议": copy.deepcopy(s["待补议"]), "须点头": ask, "记": notes}
    if i == 3:
        br["年初在墙"], br["年内战损"], ag["年初债"], br["年内自调"] = wall, 0.0, ag["债"], {}
    s["季"], s["T"] = SEASON[(i + 1) % 4], t + (i == 3)
    return s, bill


def run(plans, s=None, ids=None):
    """只推长城这一头，自检与样例用。朝廷的银照应付的日子到，真推演由 realm.join 管在途。"""
    s, out, road = s or opening(), [], []
    for p in plans:
        now, p = s["T"] * 360 + SEASON.index(s["季"]) * 90, dict(p or {})
        road += [{"名": x["名"], "从": "yan-chao", "万两": x["万两"], "到日": x["到"], "大修": {"段": x["段"], "期": x["期"]}} for x in grants(s, p, ids) if "改" not in x]
        come = [x for x in road if stamp(x["到日"]) < now + 90]
        road = [x for x in road if x not in come]
        if come:
            p["到银"] = p.get("到银", []) + come
        s, b = settle(s, p, ids)
        out.append(b)
    return s, out


FLAT = [{}] * 4
V0 = "自检-T-30-0001"
VOTE = [{"项": "大修", "段": "leng-quan-gu", "块": 8920, "份额": 1, "日": "T-30.2.1", "凭": V0}]
DRAW = [{"项": "调砖", "从": k, "到": "leng-quan-gu", "块": n, "日": "T-30.2.1", "凭": V0} for k, n in ((NORTH, 380), ("leng-quan-gu", 80))]
OWN_CASH = [{"项": "大修", "段": "leng-quan-gu", "日": "T-30.2.3", "出自": "城上现银", "凭": V0}]
GRANT = [{"项": "大修", "段": "leng-quan-gu", "万两": 5, "日": "T-30.3.8", "起运": "T-30.2.21", "银到": "T-30.5.24", "凭": "自检-T-30-0002"}]
crew = {"夫本城": 280, "兵": 366, "工地": "leng-quan-gu", "大修份额": 1}
FIX = [crew | {"朝廷准": OWN_CASH + GRANT, "城议准": VOTE + DRAW, "工日": 29, "补夫钱": True, "调砖": [{"从": "leng-quan-gu", "到": "leng-quan-gu", "块": 80}, {"从": NORTH, "到": "leng-quan-gu", "块": 380}], "新砖先给": "leng-quan-gu"},
       crew | {"工日": 61, "新砖先给": "leng-quan-gu"}, crew | {"工日": 90, "新砖先给": "leng-quan-gu"}, crew | {"工日": 90, "新砖先给": "leng-quan-gu"}]


BAD_CROP = [{}, {}, {"米到": .55, "米到缘故": "少解"}, {"米到": .55, "米到缘故": "少解"}, {}, {}]
LATE_IN = {"到银": [{"名": "春季赋银", "从": "yan-chao", "万两": year(opening())[0]["中原"] * sum(share(Q["收_月份"]["中原"]).get(m, 0) for m in "123"), "到日": "T-30.7.3", "赋": "中原"}]}
LATE = [{"收到": {"中原": 0}}, {}, LATE_IN, {}]
LATE_SHUT = [{"收到": {"中原": 0}, "钱庄停借": True}, {"钱庄停借": True}]
WAR = [{}, {"敌损": 1675, "临急": {"凭": "自检-T-30-0009"}, "援军": 50000, "战死": 1380, "伤退": 460, "逃亡": 300, "另支": [{"名": "大战军费", "对方": "chang-cheng", "万两": 322}]}]
STRESS = {"歉年，秋冬的米只到五成五": BAD_CROP, "中原春银迟半年，钱庄肯借": LATE, "中原春银迟半年，钱庄停借": LATE_SHUT, "夏季大战": WAR}


def wear_part():
    """余砖里该留给全城自然耗尽的那一份。"""
    return sum(opening()["砖"]["在墙"].values()) * a("长城", "砖自然年损") / 100 / (sum(Q["砖_入库"]["城上自刻"] + Q["砖_入库"]["后方运来"]) - B["渐紧倾向"][0]["战损"])


def table(bills):
    print("季末　　　粮万石　现银收　现银支　　现银　　　债　　实欠　权责净债　　新砖　　损耗　　存砖　　　在墙　冷泉欠砖　触线")
    for b in bills:
        g, z, y = b["粮"], b["砖"], b["银"]
        print(f"T{b['T']:+d}{b['季']} {g['季末']:9.2f} {y['现银收']:8.1f} {y['现银支']:8.1f} {y['现银']:7.1f} {y['债']:8.1f} {y['实欠']:7.1f} {y['权责净债']:8.1f}"
              f" {z['新到']:7.0f} {z['自然耗尽'] + z['战损'] + z['存砖战损']:7.0f} {z['存砖']:7.0f} {z['在墙']:10,.0f} {z['各段欠砖']['leng-quan-gu']:8,.0f}　{'，'.join(b['触线']) or '无'}")
    for b in bills:
        for n in b["记"] + ["须点头：" + x for x in b["须点头"]]:
            print(f"  T{b['T']:+d}{b['季']}　{n}")


def check():
    bad = []

    def ok(name, cond, note=""):
        print(("  合  " if cond else "  不合 ") + name + (f"　{note}" if note else ""))
        if not cond:
            bad.append(name)

    near = lambda x, y, e=1e-6: abs(x - y) <= e * max(1, abs(y))
    print("季账自检")
    one = [v for t in ("收_月份", "支_月份") for v in Q[t].values()]
    ok("各项月份合一", all(near(sum(share(v).values()), 1) for v in one))
    V, grain = B["守城赋"], Q["粮_万石"]["季"]
    mi = sum(Q["米抵_万两"].values())
    ok("抵赋的米合一百一十万两", near(sum(x["其中抵赋"] for x in grain) * V["官折米价"], mi) and mi == V["白芦川以米抵"])
    made = [sum(Q["砖_入库"][k]) for k in ("城上自刻", "后方运来")]
    ok("城上与后方的砖合年产", near(made[0], a("修行者", "长城常驻剑仙") * a("长城", "长城剑仙年刻")) and sum(made) == a("长城", "平年产砖"), f"{made}")
    ring, flat = L.run("基线"), run(FLAT * 4)
    s, bills = flat
    for y in range(1, 5):
        r, b = ring["rows"][y], bills[4 * y - 1]
        ok(f"平年第 {y} 年，四季合年账", near(b["砖"]["在墙"], r["墙"]) and near(b["砖"]["存砖"], r["库"]) and near(b["银"]["债"], r["债"]) and near(b["银"]["欠饷"], r["拖欠"]),
           f"墙 {b['砖']['在墙']:,.0f}，债 {b['银']['债']:.1f}")
        ok(f"平年第 {y} 年，权责与现银年底相合", near(b["银"]["权责净债"], b["银"]["净债"]))
    ok("各国旧欠合年账", near(sum(s["银_万两"]["各国旧欠"].values()), ring["rows"][4]["旧欠"]))
    ok("平年粮仓一年一回", all(near(b["粮"]["季末"], L.new_year("长城")) for b in bills[3::4]))
    ok("平年不哗饷，也不碰别的线", not any(b["触线"] for b in bills), f"实欠最高 {max(b['银']['实欠'] for b in bills):.0f} 万两")
    first = bills[:4]
    ok("平年自然耗尽不动存砖", all(near(b["砖"]["存砖"], GOAL) for b in first))
    may = s0 = opening()["粮_万石"] - 4 * L.works()["月"]
    ok("五月初一合营造钱粮的数", near(may, next(x for x in B["存粮"]["表"] if x["地"] == "长城")["存_万石"]) and near(first[1]["粮"]["季末"], L.works()["六月底"]), f"{s0:.0f} 万石，六月底 {first[1]['粮']['季末']:.0f}")
    _, fix = run(FIX)
    w = 646 * 2.7 / 360 * .5 * 270 / 1e4
    pay = 280 * 270 * a("粮钱", "壮工日钱") / 1e4
    ok("修冷泉谷，粮只多吃重活那五成", near(first[3]["粮"]["季末"] - fix[3]["粮"]["季末"], w), f"一年 {w:.3f} 万石")
    lime = sum(b["大修"]["本季上墙"] for b in fix) * Q["大修常数"]["每百块"]["灰料银_万两"] / 100
    ok("修冷泉谷，净债只多出新夫钱与灰料，旧夫钱不重算", near(fix[3]["银"]["净债"] - first[3]["银"]["净债"] + 5 - fix[3]["大修"]["余银"], pay + lime), f"夫钱 {pay:.2f}，灰料 {lime:.2f} 万两")
    ok("修冷泉谷，全城的砖没有多出来", near(fix[3]["砖"]["在墙"] + fix[3]["砖"]["存砖"], first[3]["砖"]["在墙"] + first[3]["砖"]["存砖"]))
    ok("修冷泉谷，动去四百六十，春季新砖补回六十五，不触线", near(fix[0]["砖"]["存砖"], GOAL - 460 + Q["砖_入库"]["城上自刻"][0] - 25) and not any(b["触线"] for b in fix))
    ok("各段欠砖合全城欠砖", all(near(sum(b["砖"]["各段欠砖"].values()), b["砖"]["欠砖"]) for b in bills + fix))
    _, none = run([{"收到": {"中原": 0, "白芦川": 0, "北方诸国": 0, "沿海与山地": 0}}, {"收到": {"沿海与山地": 0}}, {"收到": {"白芦川": 0, "北方诸国": 0}}, {"收到": {"中原": 0, "白芦川": 0, "北方诸国": 0, "沿海与山地": 0}}])
    ok("一年收不到赋银，先借到顶，再哗饷", "借款到顶" in none[2]["触线"] and "哗饷线" in none[3]["触线"] and "哗饷线" not in none[1]["触线"], "，".join(f"{b['季']}实欠 {b['银']['实欠']:.0f}" for b in none))
    ok("欠着时，权责与现银仍相合", near(none[3]["银"]["权责净债"], none[3]["银"]["净债"]))
    _, dry = run([{}, {}, {"米到": .5, "米到缘故": "少解"}, {}])
    ok("新米少到一半，粮、欠赋与银都跟着走", near(first[2]["粮"]["季末"] - dry[2]["粮"]["季末"], grain[2]["进"] / 2) and near(dry[3]["银"]["权责净债"], dry[3]["银"]["净债"]) and dry[3]["银"]["净债"] > first[3]["银"]["净债"])
    _, hold = run([{"发饷": 0}, {"发饷": 0}, {"发饷": 0}])
    ok("压着饷不发，第三季哗饷", ["哗饷线" in b["触线"] for b in hold] == [False, False, True], "，".join(f"{b['银']['实欠']:.0f}" for b in hold))
    _, war = run([{"敌损": 675}])
    ok("战损打掉存砖，当季就算触线", "增粮·存砖不足二千五" in war[0]["触线"] and "添哨·战损过二百五十" in war[0]["触线"], f"存砖 {war[0]['砖']['存砖']:.0f}")
    tight = opening()
    tight["银_万两"].update(债=900, 欠饷=230)
    mid = settle(tight)[1]
    ok("季中越过哗饷线，季末补回也算", "哗饷线" in mid["触线"] and mid["银"]["实欠"] < 280 < mid["银"]["季中实欠最高"])
    burnt = settle(opening(), {"存砖战损": {NORTH: 520, "leng-quan-gu": 20}})[1]["砖"]
    line = settle(opening(), {"存砖战损": {NORTH: 520, "leng-quan-gu": 20}})[1]["触线"]
    ok("存砖被毁，当日跌破就报，新砖补回也算", near(burnt["存砖最低"], GOAL - 540) and burnt["存砖"] >= KEEP and "增粮·存砖不足二千五" in line and "添哨·战损过二百五十" in line, f"最低 {burnt['存砖最低']:.0f}，季末 {burnt['存砖']:.0f}")
    ok("存砖战损恰好从全城总数里扣去", near(first[0]["砖"]["在墙"] + first[0]["砖"]["存砖"] - burnt["在墙"] - burnt["存砖"], 540))
    own = settle(opening(), {"兵": 366, "工日": 9, "调砖": [{"从": "leng-quan-gu", "到": "leng-quan-gu", "块": 80}]})[1]["砖"]
    ok("本谷存砖就地砌，总数不变", near(own["在墙"] + own["存砖"], first[0]["砖"]["在墙"] + first[0]["砖"]["存砖"]) and own["存砖最低"] == GOAL - 80)
    for name, p in (("存砖战损不得多过现存", {"存砖战损": {"leng-quan-gu": 501}}), ("平季不许动到二千五以下", {"兵": 366, "工日": 60, "调砖": [{"从": NORTH, "到": "leng-quan-gu", "块": 600}]}), ("不许动底存", {"调砖": [{"从": "leng-quan-gu", "到": "leng-quan-gu", "块": 81}]}), ("不认得的栏不放过", {"调転": 1})):
        try:
            settle(opening(), p)
            ok(name, False)
        except SystemExit:
            ok(name, True)
    H = Q["人账"]
    y = H["平年_每年"]
    ok("人账合锚点，平年自平", H["城民"] + H["守军"] == a("人口", "长城沿线") * 1e4 and H["守军"] == a("人口", "守军") * 1e4
       and y["出生"] + y["来"] == sum(y[k] for k in ("城民病故", "守军病故", "战死", "逃亡", "去")) and all(near(b["人"]["合计"], 600000) and near(b["人"]["季末"]["守军"], 80000) for b in bills), "四年十六季都是六十万")
    flow = lambda b: b["人"]["季初"]["城民"] + b["人"]["季初"]["守军"] + sum(b["人"]["出入"][k] for k in ("出生", "来")) - sum(b["人"]["出入"][k] for k in ("城民病故", "守军病故", "战死", "逃亡", "去", "疫死_夫", "疫死_兵"))
    book = {k: run(p) for k, p in STRESS.items()}
    ok("人账逐季进出相抵", all(near(flow(b), b["人"]["合计"]) for b in bills + fix + [b for _, v in book.values() for b in v]))
    _, crop = book["歉年，秋冬的米只到五成五"]
    ok("歉年：当年腊月就响，来春破三个月，来夏断粮", [[x for x in b["触线"] if "粮" in x and "增粮" not in x] for b in crop[2:]] == [[], ["缺粮线·撑到新米以前必破三个月"], ["缺粮线·不足三个月"], ["缺粮线·不足三个月", "断粮"]], crop[5]["记"][-1].split("，")[0])
    late, slow = book["中原春银迟半年，钱庄肯借"]
    s4 = run(FLAT)[0]
    ok("春银迟半年，钱庄肯借：债涨上去，不哗饷，年底仍合", not any(b["触线"] for b in slow) and near(slow[3]["银"]["债"], first[3]["银"]["债"]) and near(slow[2]["银"]["收细目"]["补到·春季赋银"], first[0]["银"]["收细目"]["中原"]) and near(sum(late["银_万两"]["各国旧欠"].values()), sum(s4["银_万两"]["各国旧欠"].values())), f"债最高 {max(b['银']['债'] for b in slow):.0f} 万两")
    _, shut = book["中原春银迟半年，钱庄停借"]
    ok("春银迟半年，钱庄停借：夏季哗饷", "哗饷线" not in shut[0]["触线"] and "哗饷线" in shut[1]["触线"], next((x for x in shut[1]["记"] if "哗饷" in x), ""))
    _, big = book["夏季大战"]
    ok("夏季大战：添哨、调匠当季响，守军补不满，粮多吃", {"添哨·战损过二百五十", "调匠·存砖不足一千五"} <= set(big[1]["触线"]) and big[1]["人"]["季末"]["守军"] < 80000 and big[1]["粮"]["季末"] < first[1]["粮"]["季末"] - 3, f"存砖 {big[1]['砖']['存砖']:.0f}，守军 {big[1]['人']['季末']['守军']:,.0f}，粮 {big[1]['粮']['季末']:.1f}")
    ok("压力例子里权责与现银都相合", all(near(b["银"]["权责净债"], b["银"]["净债"]) for b in (slow[3], crop[3])))
    _, sent = run([{}] * 6 + [{"到银": [{"名": "桓国补银", "从": "huan-guo", "万两": 11.6, "到日": "T-29.8.3", "赋": "北方诸国"}]}, {}])
    ok("补银到了才入现银、减旧欠", near(sent[3]["银"]["现银"], first[3]["银"]["现银"]) and near(sent[6]["银"]["收细目"]["补到·桓国补银"], 11.6) and near(sent[7]["银"]["权责净债"], sent[7]["银"]["净债"]) and near(bills[7]["银"]["债"] - sent[7]["银"]["债"], 11.6))
    cut = settle(opening(), {"裁空名": 4800, "旧卒另册": 1600})[0]
    ok("裁空名省三十三万六千，旧卒另册花五万六千", near(year(opening())[1]["军饷"] - year(cut)[1]["军饷"], 28) and settle(cut)[1]["粮"]["账外空名"] == 0)
    own = lambda n: [{"兵": 366, "工日": 9, "调砖": [{"从": "leng-quan-gu", "到": "leng-quan-gu", "块": n}]}]
    _, shi = run([own(n)[0] for n in (80, 65, 35, 80)])
    ok("石敢全年抽二百六十块，季季都报", all(b["须点头"] for b in shi) and not run(own(30))[1][0]["须点头"] and [bool(b["须点头"]) for b in run(own(30) * 3)[1]] == [False, False, True])
    lone = settle(opening(), {"新砖先给": "leng-quan-gu", "朝廷准": OWN_CASH})[1]["须点头"]
    ok("只有朝廷准银，不得动工；过期要重来", lone == ["大修缺城议立案，不得动工"] and permit("T-30.5.11", "T-30.11.12", -30 * 360 + 270) and not permit("T-30.5.11", "T-30.6.1", -30 * 360 + 90) and not any(b["须点头"] for b in fix))
    E = Q["估册"]

    def rich():                                       # 只为数年头，把两样准许与九十万两先放进状态
        s = opening()
        s["大修"] = {"余银_万两": {"leng-quan-gu": 90.0}, "已砌": {}, "准用": {}}
        s["准许"] = {"城议准": [VOTE[0] | {"日": "T-30.1.1", "块": 12000, "核过": True}], "朝廷准": [GRANT[0] | {"万两": 90, "日": "T-30.1.1", "核过": True}]}
        return s

    gap = lambda p: (lambda b: (b[0]["砖"]["各段欠砖"]["leng-quan-gu"], b[-1]["砖"]["各段欠砖"]["leng-quan-gu"]))(run([p] * 40, rich())[1][3::4])
    base = {"新砖先给": "leng-quan-gu", "夫本城": 280, "兵": 366, "工日": 60, "大修份额": max(0.0, 1 - wear_part())}
    pace = [(x - y) / 9 for x, y in (gap(base), gap(base | {"大修份额": 1}))]
    ok("估册的年数", near(E["欠砖"] / pace[0], E["照净余_年"], .02) and near(E["欠砖"] / pace[1], E["全部余砖_连本谷耗尽_年"], .02), f"照净余 {E['欠砖'] / pace[0]:.1f} 年，全给 {E['欠砖'] / pace[1]:.1f} 年")
    # 第二位裁定者验收时的错，照原样再犯一遍
    pull = lambda n, **k: {"兵": 366, "工日": 20, "调砖": [{"从": "leng-quan-gu", "到": "leng-quan-gu", "块": n}], "新砖先给": "leng-quan-gu", "大修份额": 1, "朝廷准": OWN_CASH, "城议准": VOTE} | k
    st, b1 = settle(opening(), pull(30))
    st2, b2 = settle(st, pull(30))
    _, b3 = settle(st2, pull(30))
    ok("写了大修的准许，主将自调照样累计，带到下一季", (st["砖"]["年内自调"]["leng-quan-gu"], st2["砖"]["年内自调"]["leng-quan-gu"]) == (30, 60) and not b1["须点头"] + b2["须点头"] and len(b3["须点头"]) == 1, b3["须点头"][0][:24])
    over = settle(opening(), pull(80, 调砖=[{"从": NORTH, "到": "leng-quan-gu", "块": 100}, {"从": "niu-ling-gu", "到": "leng-quan-gu", "块": 20}]))[1]["须点头"]
    ok("大修的准许管不到北仓与跨谷", len(over) == 2)
    part = settle(opening(), pull(80, 城议准=VOTE + [DRAW[0] | {"块": 100}], 调砖=[{"从": NORTH, "到": "leng-quan-gu", "块": 100}]))
    again = settle(part[0], pull(80, 城议准=[], 朝廷准=[], 调砖=[{"从": NORTH, "到": "leng-quan-gu", "块": 1}]))[1]["须点头"]
    ok("准一百块便只有一百块，下一季再用要重议", not part[1]["须点头"] and len(again) == 1)
    def out(plan, book=None, st=None):                # 拦下就返回那句话，放行返回空
        try:
            b = settle(st or opening(), plan, book)[1]
            return "须点头：" + b["须点头"][0] if b["须点头"] else ""
        except SystemExit as e:
            return str(e)

    ok("只写日子的旧写法不算数", "逐项列" in out(pull(30, 城议准="T-30.2.1")))
    # 复验人拆台，照原样各犯一遍。先立一本事件
    LQ, NL = "leng-quan-gu", "niu-ling-gu"
    E9 = lambda n: f"自检-T-30-{n:04d}"
    ev = lambda n, when, kind, rows=(), **k: {"id": E9(n), "时": when, "类": kind, "准": [dict(r) for r in rows]} | k
    vote = lambda yes=13, 过=True, **k: {"谁准": "cheng-yi", "项": "大修", "段": LQ, "块": 8920, "份额": 1, "票": {"到会": 21, "赞成": yes}, "过": 过} | k
    haulv = lambda src, dst, n, 过=True, **k: {"谁准": "cheng-yi", "项": "调砖", "从": src, "到": dst, "块": n, "票": {"到会": 21, "赞成": 13 if 过 else 9}, "过": 过} | k
    court = lambda **k: {"谁准": "chao-ting", "项": "大修", "段": LQ, "万两": 5, "起运": "T-30.2.21", "银到": "T-30.5.24", "过": True} | k
    by = {"在场": ["wen-yan"]}
    book = {e["id"]: e for e in (
        ev(1, "T-30.1.5", "天时"), ev(2, "T-30.2.1", "表决", [vote(9, False)]), ev(3, "T-30.2.1", "表决", [vote(), haulv(NORTH, LQ, 380), haulv(NORTH, NL, 300)]),
        ev(4, "T-30.2.21", "批文", [court(), court(段=NL, 万两=3), court(期=2, 万两=4)], **by), ev(5, "T-30.2.21", "批文", [court()], 在场=["feng-jizhi"]), ev(6, "T-30.2.1", "谈判", [vote()]),
        ev(7, "T-30.2.1", "表决", [vote(10)]), ev(8, "T-30.2.20", "冲突"), ev(9, "T-30.3.30", "表决", [haulv(NORTH, LQ, 380)]), ev(10, "T-30.2.22", "行动", [haulv(NORTH, LQ, 800, 谁准="san-shu", 署=["甲", "乙", "丙"])]),
        ev(11, "T-30.5.1", "表决", [haulv(NORTH, LQ, 100)]), ev(12, "T-30.5.1", "表决", [haulv(LQ, LQ, 180, 底存=100)]), ev(13, "T-30.5.1", "表决", [haulv(NORTH, LQ, 100, False)]),
        ev(14, "T-30.4.10", "批文", [{"谁准": "chao-ting", "项": "挪银", "从": LQ, "到": NL, "万两": 2, "过": True}], **by), ev(15, "T-30.2.21", "批文", [court()], **by))}
    draw = lambda n=3, k=380, day="T-30.2.1": [{"项": "调砖", "从": NORTH, "到": LQ, "块": k, "日": day, "凭": E9(n)}]
    fixv = lambda n=3, k=8920: [VOTE[0] | {"凭": E9(n), "块": k}]
    gift = lambda n=4, **k: GRANT[0] | {"凭": E9(n)} | k
    men = {"夫本城": 280, "兵": 366, "工日": 29, "工地": LQ}
    mv = lambda src, dst, n: {"从": src, "到": dst, "块": n}
    big_fix = men | {"新砖先给": LQ, "大修份额": 1}
    tries = [("凭天时事件调砖", men | {"调砖": [mv(NORTH, LQ, 380)], "城议准": draw(1)}, "只认「表决」"), ("凭没过的表决", big_fix | {"城议准": fixv(2)}, "没有过"), ("城议凭「谈判」", big_fix | {"城议准": fixv(6)}, "只认「表决」"),
             ("十票也写成过", big_fix | {"城议准": fixv(7)}, "不算过"), ("凭没写到这一项的表决", men | {"城议准": [draw()[0] | {"到": "ying-chao-gu"}]}, "有 0 行"), ("块数多过表决", men | {"城议准": draw(k=381)}, "只准 380"),
             ("朝廷准凭城议的事件", big_fix | {"朝廷准": [OWN_CASH[0] | {"凭": E9(3)}]}, "只认「批文」"), ("批文里没有有权的人", big_fix | {"朝廷准": [gift(5)]}, "看不出是谁准的"), ("万两与批文不同", big_fix | {"朝廷准": [gift(万两=6)]}, "准的是 5"),
             ("凭不在册", men | {"城议准": draw(99)}, "不在册"), ("批文当天就到", big_fix | {"朝廷准": [gift(日="T-30.2.22")]}, "到不了城"), ("银到早于路程", big_fix | {"朝廷准": [gift(银到="T-30.3.9")]}, "到不了城"),
             ("银到早于起运", big_fix | {"朝廷准": [gift(起运="T-30.3.20", 银到="T-30.3.9")]}, "到不了城")]
    for name, p, why in tries:
        said = out(p, book)
        ok("拦下：" + name, why in said, said[:70])
    ok("凭对了类、对了段、数不超，放行", not out(big_fix | {"城议准": fixv() + draw(), "朝廷准": [gift()]}, book))
    ok("自调拆成两行，合在一起算", "本季自调 60 块" in out(men | {"调砖": [mv(LQ, LQ, 30)] * 2}, book) and not out(men | {"调砖": [mv(LQ, LQ, 15)] * 2}, book))
    sos = lambda *m, **k: men | {"工日": 38, "临急": {"凭": E9(8)} | k, "调砖": list(m)}
    ok("临急不写凭、凭不是战事、没有三署过了一百块、三署那条没有准栏，都拦下", all(w in out(p, book) for w, p in (("要写成", men | {"临急": True}), ("冲突、战斗或险情", men | {"临急": {"凭": E9(1)}}), ("统领只能先拨", sos(mv(NORTH, LQ, 101))),
       ("统领只能先拨", sos(mv(NL, LQ, 10))), ("栏要有一行", sos(mv(NORTH, LQ, 200), 三署=E9(3))))))
    s1, b1 = settle(opening(), sos(mv(NORTH, LQ, 100)), book)
    ok("临急拨一百块，同一件事下一季不许再拨，过期没补城议不许结季", b1["砖"]["调用"] == 100 and "已拨 100" in out(sos(mv(NORTH, LQ, 1)) | {"临急": {"凭": E9(8)}}, book | {E9(8): book[E9(8)] | {"时": "T-30.4.2"}}, s1) and "没有补城议" in out({}, book, s1), out({}, book, s1)[:60])
    back = lambda n: {"城议准": [draw(n, 100, "T-30.5.1")[0] | {"追认": E9(8)}]}
    ok("补了城议就结得了，城议不认也算补过，印一句", not out(back(11), book, s1) and any("城议不认" in x for x in settle(s1, back(13), book)[1]["记"]))
    ok("三署签了八百块，北仓可调到八百", settle(opening(), sos(mv(NORTH, LQ, 300), 三署=E9(10)), book)[1]["砖"]["调用"] == 300)
    ok("底存临急也不动，城议点名才动", "底存平时临急都不动" in out(sos(mv(LQ, LQ, 81)), book) and not out(men | {"工日": 40, "调砖": [mv(LQ, LQ, 100)], "城议准": [{"项": "调砖", "从": LQ, "到": LQ, "块": 180, "底存": 100, "日": "T-30.5.1", "凭": E9(12)}]}, book, settle(opening())[0]))
    beaten = settle(opening(), {"敌损": 2475})
    ok("战损再大，自动补墙也不吃底存", all(beaten[0]["砖"]["存"][k] >= FLOOR - 1e-6 for k in SEG if SEG[k]["类"] == "重墙") and any("底存不动" in x for x in beaten[1]["记"]))
    late_yes = settle(opening(), men | {"工日": 90, "调砖": [mv(NORTH, LQ, 380)], "城议准": draw(9, day="T-30.3.30")}, book)[1]
    ok("季末最后一日才准，砖还在路上，一块也砌不上", late_yes["砖"]["调用"] == 0, next(x for x in late_yes["记"] if "调砖" in x)[:60])
    mid = settle(opening(), men | {"工日": 90, "调砖": [mv(NORTH, LQ, 380)], "城议准": draw()}, book)[1]
    ok("二月初一准，砖十一日到，工日从二月十二算起", any("只剩 49 日" in x for x in mid["记"]))
    a1, c1 = settle(opening(), {"城议准": fixv(), "朝廷准": [gift(), gift(段=NL, 万两=3), gift(期=2, 万两=4)]}, book)
    ok("同一道批文的两段、两期各是一笔", [(x["段"], x["期"], x["万两"], x["势力"]) for x in c1["朝廷应付"]] == [(LQ, 1, 5, "yan-chao"), (NL, 1, 3, "yan-chao"), (LQ, 2, 4, "yan-chao")] and len({x["名"] for x in c1["朝廷应付"]}) == 3)
    ok("同一笔银改一日再写，退出；另一道批文写同一期，也退出", "要改，先在事件册补一条" in out({"朝廷准": [gift(银到="T-30.5.25")]}, book, a1) and "没有写更正它" in out({"朝廷准": [gift(15)]}, book, a1))
    ok("原样再抄一遍，不重付", not settle(a1, {"朝廷准": [gift()]}, book)[1]["朝廷应付"] and any("不重计" in x for x in settle(a1, {"朝廷准": [gift()]}, book)[1]["记"]))
    only = settle(opening(), {"城议准": fixv() + [draw(k=300)[0] | {"到": NL}], "朝廷准": [gift()]}, book)[0]
    land = lambda n=5, k=LQ, when="T-30.5.24", 期=1: {"到银": [{"名": "大修银", "从": "yan-chao", "万两": n, "到日": when, "大修": {"段": k, "期": 期}}]}
    other = settle(only, land() | men | {"工日": 25, "工地": NL, "调砖": [mv(NORTH, NL, 300)]}, book)[1]
    ok("冷泉谷的银不花在牛铃谷，那一袋原封不动", near(other["大修"]["余银分段"][LQ], 5) and other["砖"]["调用"] == 300 and near(other["银"]["支细目"]["大修"], 300 * .004 + 280 * 25 * .2 / 1e4))
    shift = settle(only, land() | {"朝廷准": [{"项": "挪银", "从": LQ, "到": NL, "万两": 2, "日": "T-30.5.3", "凭": E9(14)}]}, book)
    ok("另有批文才挪到别段，那一袋不够便退出", (shift[1]["大修"]["余银分段"] == {LQ: 3.0, NL: 2.0}) and "挪不出" in out({"朝廷准": [{"项": "挪银", "从": NL, "到": LQ, "万两": 2, "日": "T-30.5.3", "凭": E9(14)}]}, None, only))
    # 用过再更正，新条承接旧账
    def mend(was, n, when, kind, rows, **k):
        full = book | {E9(n): ev(n, when, kind, rows, 更正=E9(was), **k)}
        b = Book({i: e for i, e in full.items() if i != E9(was)})
        b.fix, b.old = {E9(was): E9(n)}, full
        return b

    nul = mend(3, 20, "T-30.4.1", "账", [])
    ok("更正而不再准：没用过的作废；事件整条不见的退出", "没有城议准许" in out(men | {"调砖": [mv(NORTH, NL, 300)]}, nul, only) and "不在册" in out({}, {k: v for k, v in book.items() if k != E9(3)}, only))
    half = settle(opening(), men | {"调砖": [mv(NORTH, LQ, 250)], "城议准": draw()}, book)[0]
    vb = lambda n: mend(3, 21, "T-30.2.1", "表决", [vote(), haulv(NORTH, LQ, n)])
    more = lambda n: men | {"调砖": [mv(NORTH, LQ, n)]}
    ok("更正表决，已用二百五十块承接：准四百只剩一百五，重列一遍也一样，改到二百退出", "有 50 块没有" in out(more(200), vb(400), half) and not out(more(150), vb(400), half) and "有 50 块没有" in out(more(200) | {"城议准": draw(21, 400)}, vb(400), half) and "已经用了 250" in out({}, vb(200), half))
    cb = lambda **k: mend(4, 22, "T-30.2.21", "批文", [court(**k)], **by)
    sent1 = settle(opening(), {"城议准": fixv(), "朝廷准": [gift()]}, book)[0]
    ok("更正批文错字：旧条的银由新条承接，重列不重列都不另付", all(not settle(sent1, p, cb())[1]["朝廷应付"] and settle(sent1, p, cb())[0]["准许"]["朝廷准"][0]["凭"] == E9(22) for p in ({}, {"朝廷准": [gift(22)]})))
    got1 = settle(sent1, land())[0]
    d6 = settle(sent1, {}, cb(万两=6))[1]["朝廷应付"]
    d7 = settle(got1, {}, cb(万两=6))[1]["朝廷应付"]
    s8, b8 = settle(got1, {}, cb(万两=4))
    ok("更正批文改数，只补差额：在途的改那一笔，到了城的补一万或退一万", (d6[0]["原"], d6[0]["万两"]) == (5, 6) and (d7[0]["名"], d7[0]["万两"]) == ("冷泉谷大修银补差", 1) and s8["大修"]["余银_万两"][LQ] == 4 and b8["朝廷应付"][0]["对方"] == "yan-chao")
    ok("更正批文却把已记的一期写成第二期，退出", "段与期同旧条" in out({"朝廷准": [gift(22, 期=2)]}, cb(期=2), got1))
    ok("少抄了块数，下季补到事件所准，不算第二笔", not out(more(60) | {"城议准": draw(k=300)}, book, settle(opening(), more(240) | {"城议准": draw(k=250)}, book)[0]))
    off = cb(过=False)
    used = copy.deepcopy(got1)
    used["大修"]["余银_万两"][LQ] = 3.0
    hand = lambda how, n="冷泉谷大修银": {"大修处置": [{"名": n, "对方": "chang-cheng", "处置": how, "凭": E9(22)}]}
    ok("银到了城，批文更正为没准：不写处置就停，并说明写在哪", "追还 或 留用待补准" in out({}, off, used) and "处置对不到" in out(hand("追还", "牛铃谷大修银"), book, used))
    s9, b9 = settle(used, hand("追还"), off)
    base9 = settle(used, {}, book)[1]
    ok("追还：退回整五万，袋里剩三万，城上现银垫两万", s9["大修"]["余银_万两"][LQ] == 0 and [(x["名"], x["万两"], x["对方"]) for x in b9["朝廷应付"]] == [("冷泉谷大修银追还", 5, "yan-chao")] and near(b9["银"]["净债"] - base9["银"]["净债"], 2))
    s10, b10 = settle(used, hand("留用待补准"), off)
    again = Book({**off, E9(23): ev(23, "T-30.5.1", "批文", [{"谁准": "chao-ting", "项": "大修", "段": LQ, "万两": 5, "出自": KEPT, "过": True}], **by)})
    again.fix, again.old = off.fix, off.old
    back = {"朝廷准": [{"项": "大修", "段": LQ, "万两": 5, "日": "T-30.8.1", "出自": KEPT, "凭": E9(23)}]}
    s11, b11 = settle(s10, back, again)
    ok("留用待补准：三万冻住，不得动用；补准以后放回袋里，不另付；没有留用的写不得", s10["大修"]["余银_万两"][LQ] == 0 and s10["大修"]["待补准"]["冷泉谷大修银"]["余"] == 3 and not b10["朝廷应付"] and s11["大修"]["余银_万两"][LQ] == 3 and not s11["大修"]["待补准"] and not b11["朝廷应付"] and "是 0 万两" in out(back, book | {E9(23): again[E9(23)]}, used))
    s12, b12 = settle(s10, hand("追还"), off)
    ok("留用的银下一季改追还，照样退整五万", not s12["大修"]["待补准"] and b12["朝廷应付"][0]["万两"] == 5)
    # 手算一例。五万两五月廿四到城，夏季夫 280、兵 366 干二十日：
    # 夫钱 280×20×0.2 两＝1,120 两。新砖 60 块先补战损 25，余 35 块，灰料每百块四千两＝1,400 两。共用 0.252 万两，袋里剩 4.748
    # 秋季批文更正为没准。追还：退整五万，袋出 4.748，城上现银垫 0.252，十月到王都。算到头，晏朝不赔不赚，城上净多花 0.252，就是用在墙上的那笔
    # 留用：秋季两头都不动，4.748 冻着。冬季改追还，城上垫的仍是 0.252，当季到王都
    import realm
    r0, w0, summer = realm.opening(), opening(), {"夫本城": 280, "兵": 366, "工日": 20, "新砖先给": LQ, "大修份额": 1}
    act = lambda how: {"各方": {"yan-chao": {"银处置": [{"名": "冷泉谷大修银", "对方": "chang-cheng", "处置": how, "凭": E9(22)}]}}}

    def years(*steps):
        r, w, out_ = r0, w0, []
        for p, b in steps:
            r, _, w, wb, _ = realm.join(r, w, p, b)
            out_.append((r["各方"]["yan-chao"]["银_万两"], wb["银"]["净债"], w["大修"], r["银在途"]))
        return out_

    start = [({"城议准": fixv(), "朝廷准": [gift()]}, book), (summer, book)]
    still, sent_back, kept = years(*[({}, book)] * 5), years(*start, (act("追还"), off), ({}, off), ({}, off)), years(*start, (act("留用待补准"), off), (act("追还"), off), ({}, off))
    gap = lambda x, k: (round(x[k][0] - still[k][0], 6), round(x[k][1] - still[k][1], 6))
    ok("手算撤准银·夏：袋里剩 4.748", near(sent_back[1][2]["余银_万两"][LQ], 4.748, 1e-9) and gap(sent_back, 1) == (-5, 0))
    ok("手算撤准银·追还：秋季城上垫 0.252、五万在途，冬季晏朝收回，差额归零", gap(sent_back, 2) == (-5, .252) and [x["万两"] for x in sent_back[2][3]] == [5] and gap(sent_back, 3) == (0, .252) and not sent_back[3][3] and near(sent_back[3][2]["余银_万两"][LQ], 0))
    ok("手算撤准银·留用：秋季两头不动，冻 4.748；冬季改追还，城上垫 0.252，当季晏朝收回", gap(kept, 2) == (-5, 0) and near(kept[2][2]["待补准"]["冷泉谷大修银"]["余"], 4.748, 1e-9) and gap(kept, 3) == (0, .252) and not kept[3][2]["待补准"])
    # 战事另添
    fl = lambda p: settle(opening(), p)[1]
    hurt = fl({"战死": 300, "伤退": 0, "敌损": 40})
    ok("战死、伤退、敌损只填另添的，平年那份脚本加：战死 400、伤退 75、敌损 65", (hurt["人"]["出入"]["战死"], hurt["人"]["出入"]["伤退"], hurt["砖"]["战损"]) == (400, 75, 65) and any("另添 300" in x for x in hurt["记"]) and near(hurt["银"]["权责净债"] - fl({})["银"]["权责净债"], 300 * 120 / 1e4))
    ok("停战：平年份写零，只减人的那半，兽的 97.5、73、23.75 照旧；超出一的退出", (lambda b: (b["人"]["出入"]["战死"], b["人"]["出入"]["伤退"], b["砖"]["战损"]) == (97.5, 73, 23.75))(fl({"平年份": 0})) and "取 0 至 1" in out({"平年份": 1.2}))
    half = Q["人账"]["平年两份_每年"]
    ok("平年两份合平年数", all(half["兽"][k] + half["人"][k] == v for k, v in (("战死", y["战死"]), ("伤退", y["伤退"]), ("敌损", B["渐紧倾向"][0]["战损"]))))
    flood = {"凭": E9(26), "战死": 400, "伤退": 300, "敌损": 200}
    wild = book | {E9(26): ev(26, "T-30.2.1", "险情")}
    tb, t4 = settle(opening(), {"兽潮": flood}, wild)[1], run([{"兽潮": flood}] + [{}] * 3)[1]
    ok("兽潮取到顶：战死 500、伤退 375、敌损 225，抚恤多四万八，不推添哨，不提醒有战事，守军当季补得满", (tb["人"]["出入"]["战死"], tb["人"]["出入"]["伤退"], tb["砖"]["战损"]) == (500, 375, 225) and near(tb["银"]["权责净债"] - fl({})["银"]["权责净债"], 4.8)
       and not tb["触线"] and not any("有战事" in x for x in tb["记"]) and near(tb["人"]["季末"]["守军"], 80000) and not any(b["触线"] for b in t4), f"存砖最低 {tb['砖']['存砖最低']:.0f}")
    ok("兽潮缺栏、凭的不是险情、不在这一季，都退出", "要写成" in out({"兽潮": {"战死": 100}}) and all("不是这一季在册的险情" in out({"兽潮": flood}, b) for b in (book, book | {E9(26): ev(26, "T-30.2.1", "冲突")}, book | {E9(26): ev(26, "T-30.5.1", "险情")})))
    risk, fray = book | {E9(24): ev(24, "T-30.3.1", "险情")}, book | {E9(24): ev(24, "T-30.3.1", "冲突")}
    say_war = lambda b, **k: any("有战事" in x for x in settle(opening(), {"兵": 100, "工日": 60, "临急": {"凭": E9(24)}, "调砖": [mv(NORTH, LQ, 50)]} | k, b)[1]["记"])
    ok("险情没有战斗，不提醒有战事；冲突或另填了敌损的照提醒", not say_war(risk) and say_war(fray) and say_war(risk, 敌损=5))
    # 两处同时开工。冷泉谷一袋五万，牛铃谷一袋三万
    duo = book | {E9(25): ev(25, "T-30.2.1", "表决", [vote(), haulv(NORTH, LQ, 100), haulv(NORTH, NL, 200)])}
    both = {"城议准": draw(25, 100) + [{"项": "调砖", "从": NORTH, "到": NL, "块": 200, "日": "T-30.2.1", "凭": E9(25)}], "调砖": [mv(NORTH, LQ, 100), mv(NORTH, NL, 200)]}
    rich = copy.deepcopy(only)
    rich["准许"]["朝廷准"] += [dict(rich["准许"]["朝廷准"][0], 段=NL, 万两=3)] if not any(x.get("段") == NL and "万两" in x for x in rich["准许"]["朝廷准"]) else []
    rich["大修"]["余银_万两"] = {LQ: 5.0, NL: 3.0}
    two = settle(rich, both | {"工地": {LQ: {"夫本城": 100, "兵": 100, "工日": 20}, NL: {"夫本城": 180, "兵": 220, "工日": 20}}})[1]["大修"]
    ok("两处同时开工：夫钱、灰料各记各的袋，砖各由各的人砌", near(two["余银分段"][LQ], 5 - 100 * 20 * .2 / 1e4 - .4) and near(two["余银分段"][NL], 3 - 180 * 20 * .2 / 1e4 - .8) and (two["分段"][LQ]["上墙"], two["分段"][NL]["上墙"]) == (100, 200))
    lazy = settle(rich, both | {"工地": {LQ: {"夫本城": 100, "兵": 100, "工日": 20}, NL: {"夫本城": 5, "工日": 1}}})[1]
    ok("没砌砖的段记了夫钱，提醒；这一段的人不顶那一段的工", any("牛铃谷一块砖没有砌" in x for x in lazy["记"]) and lazy["大修"]["分段"][LQ]["上墙"] == 100, [x for x in lazy["记"] if "没有砌" in x])
    ok("按段分写时，顶层另写夫、段名写错、有砖没写人的段，都退出", "顶层不再写" in out(both | {"兵": 5, "工地": {LQ: {"工日": 3}}}, duo) and "写得不对" in out({"工地": {"冷泉谷": {"工日": 3}}}) and "没有写这一段" in out(both | {"工地": {LQ: {"工日": 3}}}, duo))
    ok("撤掉的旧栏给出去处", "解赋到日" in out({"迟到": {"中原": 2}}) and "解赋" in out({"发来": []}))
    for miss in ("起运", "银到"):
        thin = book | {E9(4): ev(4, "T-30.2.21", "批文", [{k: v for k, v in court().items() if k != miss}], **by)}
        ok(f"拦下：朝廷拨银，批文「准」栏缺{miss}", f"栏缺 {miss}" in out({"朝廷准": [gift()]}, thin), out({"朝廷准": [gift()]}, thin)[:60])
    bare = lambda e, c: book | {E9(4): e | {"准": [{k: v for k, v in r.items() if k != c} for r in e["准"]]}}
    cashp = {"朝廷准": [OWN_CASH[0] | {"日": "T-30.3.8", "凭": E9(4)}]}
    till_ev = ev(4, "T-30.2.21", "批文", [{"谁准": "chao-ting", "项": "大修", "段": LQ, "出自": "城上现银", "过": True}], **by)
    ok("拦下：「准」栏缺出自、缺份额", "栏缺 出自" in out(cashp, bare(till_ev, "出自")) and not out(cashp, bare(till_ev, "无")) and "栏缺 份额" in out({"城议准": [fixv(4)[0]]}, bare(ev(4, "T-30.2.1", "表决", [vote()]), "份额")))
    aged = settle(opening(), men | {"调砖": [mv(NORTH, LQ, 100)], "城议准": draw()}, book)[0]
    for _ in range(4):
        aged = settle(aged, {}, book)[0]
    old_use = lambda st: out(men | {"调砖": [mv(NORTH, LQ, 100)]}, book, st)
    aged2, told = settle(aged, {}, book)
    anew = book | {E9(16): ev(16, "T-29.7.1", "表决", [haulv(NORTH, LQ, 100)])}
    ok("调砖的准许满三百六十日作废，不能照抄复活，重新提的从头计数", "没有城议准许" in old_use(aged) and any("要重新提" in x for x in told["记"]) and "已经作废" in out({"城议准": draw()}, book, aged2)
       and not out(men | {"工日": 40, "调砖": [mv(NORTH, LQ, 100)], "城议准": draw(16, 100, "T-29.7.1")}, anew, aged2), "T-29 夏")
    five = settle(opening())[0]
    for _ in range(4):
        five = settle(five)[0]
    ok("空走五季，第六季才头一回写进头年二月的表决，一样拦下", "满 360 日，已作废" in out(men | {"调砖": [mv(NORTH, LQ, 380)], "城议准": draw()}, book, five) and "满 360 日，已作废" in out({"城议准": fixv()}, book, five))
    med = {"名": "买药", "对方": "qu-guo", "万两": 3}
    paid_out = settle(opening(), {"另支": [med]})[1]
    ok("长城付出的银没写收方、收方不在册、合计不符，都退出", all(w in out(p) for w, p in (("都要写收方", {"另支_万两": 5}), ("要写 名、对方", {"另支": [{"名": "买药", "万两": 3}]}), ("不在势力表", {"另支": [med | {"对方": "渠国"}]}), ("合计 3", {"另支_万两": 5, "另支": [med]}))))
    ok("写明收方的照付，单子另列给各方核", near(paid_out["银"]["净债"] - first[0]["银"]["净债"], 3) and paid_out["长城付出"] == [med] and paid_out["决定"]["另支_万两"] == 3 and not big[1]["长城付出"])
    ok("兵多过守军，退出", "多过在册" in out({"兵": 90000, "工日": 1}))
    usual = y["来"] / 4
    ok("手填的来与名册不一致就退出，一致或不填都照名册", f"该是 {usual + 900:,.0f}" in out({"来": 1000, "名册": {"来": 900, "去": 0, "逃亡": 0}}) and all(settle(opening(), p)[1]["人"]["出入"]["来"] == usual + 900 for p in ({"名册": {"来": 900, "去": 0, "逃亡": 0}}, {"来": usual + 900, "名册": {"来": 900, "去": 0, "逃亡": 0}})))
    grant = GRANT
    job = {"夫本城": 280, "兵": 366, "工地": "leng-quan-gu", "新砖先给": "leng-quan-gu", "大修份额": 1, "城议准": VOTE, "朝廷准": grant}
    gone = lambda b: b[-1]["砖"]["各段欠砖"]["leng-quan-gu"]
    idle = run([job, job, job | {"夫本城": 0, "兵": 0, "工日": 0}])[1]
    ok("夫与工日填零，大修一块也不上墙，冷泉谷同平年", near(gone(idle), gone(first[:3])) and idle[2]["大修"]["本季上墙"] == 0 and any("工日用完" in x for x in idle[2]["记"]), next((x for x in idle[2]["记"] if "工日用完" in x), ""))
    few = run([job, job, job | {"夫本城": 0, "兵": 100, "工日": 40}])[1][2]
    ok("一百人四十日只砌一百块", few["大修"]["本季上墙"] == 100 and near(few["大修"]["银支"]["灰料"], .4))
    far = [grant[0] | {"银到": "T-30.11.24"}]
    dry3 = run([job | {"朝廷准": far}, job | {"朝廷准": far}, job | {"工日": 80, "朝廷准": far}])[1]
    ok("朝廷的银没到，夫不开工，砖不上墙", near(gone(dry3), gone(first[:3])) and any("大修缺银" in x for x in dry3[2]["记"]), next(x for x in dry3[2]["记"] if "缺银" in x))
    late2 = settle(opening(), crew | {"朝廷准": OWN_CASH, "城议准": VOTE + DRAW, "工日": 29, "新砖先给": "leng-quan-gu", "调砖": [{"从": NORTH, "到": "leng-quan-gu", "块": 380}], "收到": {"中原": 0}})[1]
    ok("城上现银没到，也不许借债动工", late2["大修"]["本季上墙"] == 0 and late2["砖"]["存砖"] == GOAL)
    full = run([job, job | {"工日": 20}, job | {"工日": 80}, job | {"工日": 60}])
    ok("朝廷应付只印一回，银袋进出相抵，不碰城上的债", [len(b["朝廷应付"]) for b in full[1]] == [1, 0, 0, 0] and near(sum(full[0]["大修"]["余银_万两"].values()) + sum(sum(b["大修"]["银支"].values()) for b in full[1]), 5) and near(full[1][3]["银"]["净债"], first[3]["银"]["净债"]),
       f"全年砌 {sum(b['大修']['本季上墙'] for b in full[1]):.0f} 块，支 {5 - sum(full[0]['大修']['余银_万两'].values()):.2f} 万两")
    C1 = Q["大修常数"]
    ok("每百块的常数与最小例子、估册相合", 460 * C1["每百块"]["工日"] / 100 <= 646 * 29 and near(985 * C1["每百块"]["工日"] / 100, 39400) and near(985 * C1["每百块"]["灰料银_万两"] / 100, 3.94) and near(8920 * 40 * .2 / 1e4, 7.1, .01))
    m = lake(-30)
    row = next(r for r in _ROWS if r["T"] == -30)
    ok("逐月的水合天时年值", near(max(x[0] for x in m), row["丰水位"]) and near(sum(x[1] for x in m) / 12, row["上津"]) and near(sum(x[2] for x in m) / 12, row["三汊"]))
    ok("状态存成 JSON 再读，结果相同", settle(json.loads(json.dumps(opening())))[1] == first[0])
    camp = settle(opening(), {"夫外来": 5000, "工日": 90, "工地": "leng-quan-gu"})[1]["疫病"]
    ok("五千人一口井才掷疫，六百人不掷", camp["条件"] == 1 and len(camp["掷"]) == 9 and fix[0]["疫病"]["条件"] == 0)
    print("自检通过" if not bad else f"有 {len(bad)} 项不合")
    return not bad


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--状态", help="季首状态 JSON")
    p.add_argument("--决定", help="本季决定，JSON 文件，或直接写一段 JSON")
    p.add_argument("--记录", help="分支目录。决定里有准许或临急时必带，拿事件的「准」栏逐项核")
    p.add_argument("--存", help="季末状态写到哪里，下一季接着用")
    p.add_argument("--单子", help="这一季的明细写到哪里")
    for k in ("新", "平年", "修", "压力", "自检"):
        p.add_argument("--" + k, action="store_true")
    x = p.parse_args()
    if x.自检:
        sys.exit(0 if check() else 1)
    if x.压力:
        for name, plans in STRESS.items():
            print("\n" + name)
            table(run(plans)[1])
        return
    if x.平年 or x.修:
        s, bills = run(FIX if x.修 else FLAT)
        table(bills)
    elif x.新:
        s, bills = opening(), None
        print("T-30 元日的状态")
    elif x.状态:
        text = x.决定 or "{}"
        plan = json.loads(text if text.lstrip().startswith("{") else Path(text).read_text(encoding="utf-8"))
        if not x.记录 and {"城议准", "朝廷准", "临急"} & set(plan):
            stop("决定里有准许或临急，要带 --记录 分支目录，核它凭的事件")
        if x.存 and ({"收到", "到银", "另收_万两", "名册", "来", "去"} & set(plan) or grants(json.loads(Path(x.状态).read_text(encoding="utf-8")), plan, book_of(x.记录) if x.记录 else None) or any(y.get("对方") != "chang-cheng" for y in plan.get("另支", []))):
            stop("这一季有进出别方的银或人，单跑算不全，不存。走 brief.py --结季")
        s, bills = settle(json.loads(Path(x.状态).read_text(encoding="utf-8")), plan, book_of(x.记录) if x.记录 else None)
        table([bills])
        print("  收：" + "，".join(f"{k} {v:.1f}" for k, v in bills["银"]["收细目"].items() if v) + f"。另有米抵 {bills['银']['米抵']:.1f}")
        print("  支：" + "，".join(f"{k} {v:.1f}" for k, v in bills["银"]["支细目"].items() if v) + f"。短借 {bills['银']['短借']:.1f}")
        print(f"  天气　白芦川 {bills['天气']['白芦川']}，山口 {bills['天气']['山口']}。账外空名口粮累计 {s['账外']['空名口粮_万石']:.3f} 万石")
        q, w = bills["人"], bills["大修"]
        if w["本季上墙"] or bills["朝廷应付"] or w["余银"]:
            print(f"  大修　上墙 {w['本季上墙']:.0f} 块，工日够砌 {w['工日够砌']:,}，银够砌 {w['银够砌']}。支夫钱 {w['银支']['夫钱']:.2f}、灰料 {w['银支']['灰料']:.2f} 万两，朝廷的银还余 {w['余银']:.2f}")
            print("  朝廷应付　" + json.dumps(bills["朝廷应付"], ensure_ascii=False))
        print(f"  人　城民 {q['季末']['城民']:,.0f}，守军 {q['季末']['守军']:,.0f}，空名 {q['季末']['空名']:,.0f}。" + "，".join(f"{k} {v:,.0f}" for k, v in q["出入"].items() if v) )
        print(f"  水　{bills['水']}　疫病　{'没有起疫的条件' if not bills['疫病']['条件'] else '病 %s，死 %s' % (bills['疫病']['病'], bills['疫病']['死'])}")
    else:
        p.error("要 --新、--状态、--平年、--修 或 --自检")
    if x.状态 and x.存 and bills["须点头"]:
        stop("有须点头的事，季末状态没有存")
    for path, data in ((x.存, s), (x.单子, bills)):
        if path and data is not None:
            Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
