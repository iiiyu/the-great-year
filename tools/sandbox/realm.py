#!/usr/bin/env python3
"""长城以外十三方的季账：人口、来去、粮、银、债、欠解。只用标准库，不改数据表。长城归 season.py。

  python3 tools/sandbox/realm.py --新 --存 春初.json                    写出 T-30 元日的状态
  python3 tools/sandbox/realm.py --状态 春初.json --决定 春.json --存 夏初.json
  python3 tools/sandbox/realm.py --平年                                 平年四季，印简表
  python3 tools/sandbox/realm.py --规矩 qu-guo                          这一方的安置与上报规矩
  python3 tools/sandbox/realm.py --年景 song-gang                       白芦川的年景哪天传到，可配 --年 -30
  python3 tools/sandbox/realm.py --自检

决定是一个 JSON，两栏都可省：
  {"来去": [{"名": "三汊十一户", "从": "san-cha-cheng", "到": "qu-guo", "口": 52, "动身": "T-30.1.5", "走": "商旅", "凭": "正-T-30-0008"}, {"名": "三汊十一户", "路上死": 1, "日": "T-30.2.3", "凭": "正-T-30-0011"}],
   "各方": {"qu-guo": {"拨粮": [{"给": "三汊十一户", "石": 400, "起": {"T": -30, "月": 2, "日": 5}}], "安置": {"三汊十一户": {"在": "乡", "井": 1, "另占": {"棚热": 1}}},
                       "落户": [{"名": "三汊十一户", "口": 30, "日": {"T": -30, "月": 6, "日": 1}}], "买粮_万石": 0, "卖粮_万石": 0, "另收_万两": 0, "另支_万两": 0,
                       "解赋": [{"万两": 11.6, "到日": {"T": -29, "月": 8, "日": 3}}], "解赋成": 1.0, "年景": 1.0,
                       "自收": [{"名": "三汊十一户", "起": {"T": -30, "月": 9, "日": 20}}],
                       "另支": [{"名": "修路银", "对方": "yan-chao", "万两": 5, "起运": "T-30.1.5", "走": "良马"}]}}}
「从」「到」写势力 id 或地点 id，地点换算到所属方，认不出就退出。沿河诸城等账外的方只记人口增减。
没了牲口的角族，在「安置」里写「食量倍」3，省了每口月_石便照三口发。
「自收」是来人自己种的，不出仓，石数省了照每户头年一季的常数。「落户」不扣安置银，要扣就在那一条写「安置_每口两」。
跨方的银只在付方写「另支」，写明对方，起运日省了算本季头一天。另支、解赋、朝廷大修银、长城付出，都进状态「银在途」这一张表，到日由脚本给收方入账。「另收」可以不写，写了与在途表不同就退出。「另支_万两」「另收_万两」只写国内花销。账外的方也可写另支。
给长城的银填在「另支」，对方写 chang-cheng。长城付出的银写在长城的「另支」。两边由 join 一起结，--结季 走的就是它。
「来去」与 season.py 共用。到日可省，由 geo.trek 照「走」算；写了的不得早于路程。「走」必填，只认 势力.json「季末简表／走法」里的名。启动以前就已动身的，只在头一季列，不写动身。元日已经在那里的写 "注": "元日前已在"，不写走法与动身，凭当季点数的事件。跨季才到的留在状态「路上」，到日自动进到达方，不要再列。自、至两个地点也可省，取两方都城。
从长城出去的一批要写「身」：城民 或 逃卒。逃卒算在长城「逃亡」的全数里，不另扣。
来去每批与「路上死」都要有「凭」，写事件号。一批人的身份是出发地、到达地、起运日、口数、凭据，同身份再列就退出。
银出了岔子，付方写「银处置」：[{"名": "路银", "对方": "yan-chao", "起运": 可省, "处置": "催收｜收下｜改期｜退回｜丢失", "到日": 改期才写, "凭": 事件号}]。已到城的大修银，批文后来更正为没准，写「追还」或「留用待补准」。催收只能拖一季，下一季选收下或别的。长城付出的，写在「各方」的 chang-cheng 名下。
「拨粮」照每口每月的份发，写「每口月_石」可改，发完为止，逐旬算吃到几成。「落户」以后自种自吃，并入人口；口数省了便是整批。
「解赋」是平年该交以外另押的银，押出当季减银，到日那季才销欠，一季押两笔以上的都要写名。「解赋成」是平年该交的银交了几成（白芦川抵赋的米不在内，少解写长城那头的「米到」与「米到缘故」），「解赋到日」写了就整笔上路，那日才到。长城收到几成由这几栏得出，不在长城那头填。
死亡是期望值，留小数，印时取整。路上的死伤脚本不算，由事件定，在「来去」里另列一条「路上死」。每方的「触线」与「线」同是一样东西。白芦川的「年景」只在低过口粮占净收的成数（营造.json「川粮去向」，约四成四）时才短口粮；高过它，少的是酒、饲料与出川的粮。「年景」是成数，八成二写 0.82，一年一个，不写就取天时.json 当年的底稿值，印在单子上。
出川要减时（约八成六以下），夏季那一结在 bailu-chuan 名下写「出川减」：{"北运": 592, "出海": 0, "上城": 0, "少买": {"jun-guo": 190, "huan-guo": 80, "cheng-guo": 80, "shuo-guo": 100, "ming-guo": 0}, "凭": 事件号}。前三项合计等于该减的数，不写不给结，报错里印建议。钧桓澄朔买的是中原拿川米替出的麦粟，少买的算在北运里，余下由中原的酒与饲料担；溟国的算在出海里。各国少买与长城少进的米由脚本落账，别处不再写。粮价与银不随着动。
少解留在川仓的米，白芦川写「补米」：[{"名": "补秋米", "石": 100000, "起运": "T-29.1.5", "到日": 可省, "凭": 事件号}]，不得多过留存的。起运日川仓减，到城日长城进米、抵饷，并照留存里抵赋的成数销欠。
各方买卖写「买粮」或「卖粮」：[{"名": "春籴", "对方": "yan-chao", "万石": 20, "万两": 50, "起运": 可省, "到日": 可省, "走": 可省, "自": 可省, "至": 可省, "凭": 事件号}]。在册的必写「凭」。对方在册的只在一头写，另一头的粮与粮款由脚本得出，粮款同日起运。卖给长城的写在卖方，长城那笔另支由脚本补。对方不在册的写 "对方": "册外" 与「说明」，只写万石、万两，这一季逐旬进出。白芦川仓里只记留着吃的粮，余粮外卖写册外。同两方一年内粮数相同的两笔，换名、跨季、各写一头都算，后一笔要写「另一笔」（一句缘故）与另一条「凭」，否则不给结。「另支」与一年内的粮款同方同额，也照此写。「粮款·」开头的名留给脚本。
旧栏「买粮_万石」「卖粮_万石」没有对方，照算，单子提醒。
粮在路上同银一样留在状态「粮在途」，到日自动入仓。出了岔子，发粮的一方写「粮处置」：[{"名", "对方", "处置": "改期｜退回｜丢失", "到日": 改期才写, "款": 退回与丢失必写, "凭"}]。「款」写 退款、照付，或扣几成（0.3 是扣三成）：款还在路上的，扣下的当季回买方；已到卖方的，由卖方起运退还。补米没有款，不写。补米丢了算路损，那份欠也销掉。
疫病照天时.json 逐旬掷。份数与规矩在 势力.json「季末简表」「收成日历」。
"""
import argparse
import contextlib
import copy
import functools
import io
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import climate as C
import geo

DATA = Path(__file__).resolve().parents[2] / "world/沙盘/数据"
load = lambda n: json.loads((DATA / f"{n}.json").read_text(encoding="utf-8"))
W, B = load("势力"), load("营造")
R, CAL = W["季末简表"], W["收成日历"]
F = {f["id"]: f for f in W["势力"]}
CROP = {x["id"]: x["进"] for x in CAL["表"]}
WALL = "chang-cheng"
IDS = [i for i in CROP if i != WALL]
PLACE = {i: k for k, v in CAL["归并"].items() for i in v} | {"yanhai-shandi": "沿海与山地"}
SEASON = ["春", "夏", "秋", "冬"]
MONTHLY = B["存粮"]["人均年_石"] / 12
LEAN = B["川粮去向"]["歉年次序"]              # 白芦川歉年先少余粮：酒与饲料，再是出川的，最后才是口粮
ZONE = {"bailu-chuan": "白芦川", "yanhai-shandi": "东海"} | {i: "山南草原" for i in CAL["归并"]["蛮荒北境"]}
FIELDS = {"拨粮", "安置", "落户", "买粮_万石", "卖粮_万石", "另收_万两", "另支_万两", "解赋", "解赋成", "解赋到日", "年景", "自收", "另收", "另支", "银处置", "出川减", "补米", "买粮", "卖粮", "粮处置"}
WAYS = R["走法"] | {"粮": {"商旅": "车船换乘", "商队": "走陆路，不上船"}, "粮缺省": "商旅"}
AWAY = "册外"                                      # 散商、海外、没有粮账的地方
CHUAN, FLOW = "bailu-chuan", B["川粮去向"]["平年_万石"]
NORTH4, SEA = ("jun-guo", "shuo-guo", "huan-guo", "cheng-guo"), "ming-guo"      # 北运先断的在前
BUYS = {i: sum(r["净进_万石"] for r in CROP[i] if r["类"] == "买入") for i in (*NORTH4, SEA)}
RICE = B["季账"]["粮_万石"]["季"]
FLOW = FLOW | {"上城": sum(x["进"] for x in RICE[2:])}        # 全年 168，春夏那三万五千石在夏收结账前已上了城，减不着
RICE_TAX = sum(B["季账"]["米抵_万两"].values())        # 白芦川一年以米抵的赋，值多少万两
_ROWS, _SIDE = C.simulate(), C.others()
OUTER = [i for i in F if i not in IDS and i != WALL and F[i]["人口_万"]]     # 账外的方，只记人口增减
HOME = {k: v for k, v in R["地点归属"]["表"].items()}
for _k, _p in geo.P.items():
    _own = [i for i in F if F[i].get("都城") == _k and F[i]["人口_万"]]
    _zone = {"白芦川": "bailu-chuan", "无门长城": WALL}.get(_p.get("归属"))
    if _k not in HOME and (len(_own) == 1 or _zone):
        HOME[_k] = _own[0] if len(_own) == 1 else _zone
THERE = "元日前已在"
PROOF = re.compile(r"-T[-+]\d+-\d{4}$")          # 事件号，与 season.py 同一写法
YEARS = {y["T"]: y for y in load("天时")["逐年"]}


def num(d):
    """日子折成一个整数。认 {T,月,日}，也认 T-30.2.5。"""
    if isinstance(d, str):
        m = re.fullmatch(r"T([+-]?\d+)\.(\d+)\.(\d+)", d)
        if not m:
            raise SystemExit(f"日期写法不对：{d}")
        d = dict(zip(("T", "月", "日"), map(int, m.groups())))
    if not (1 <= d["月"] <= 12 and 1 <= d["日"] <= 30):
        raise SystemExit(f"没有这一天：{d}")
    return d["T"] * 360 + (d["月"] - 1) * 30 + d["日"] - 1


date = lambda n: {"T": n // 360, "月": n % 360 // 30 + 1, "日": n % 30 + 1}
say = lambda n: "T{T:+d}.{月}.{日}".format(**date(n))


def owner(x):
    """势力 id 或地点 id 换成所属方。认不出的一律退出。"""
    if x == WALL or x in IDS or x in OUTER:
        return x
    if x in HOME:
        return HOME[x]
    raise SystemExit(f"「{x}」认不出是哪一方的人。" + ("这处地方两家相争或没有主，请写势力 id" if x in geo.P else "请写势力 id 或地点表里的 id"))


payee = lambda x: x if x in F else owner(x)          # 收付银的一方，没有人口的也算


def placed(x):
    """来去的一条，把写成地点的从、到换成所属方，地点留作起讫。"""
    x = dict(x)
    for side, seat in (("从", "自"), ("到", "至")):
        if side not in x:
            raise SystemExit(f"来去缺「{side}」：{x}")
        own = owner(x[side])
        if own != x[side]:
            x.setdefault(seat, x[side])
            x[side] = own
    return x


def tax(i):
    """这一方守城赋的额派、平年实收率与地名。没有的返回 None。"""
    own, V, k = F[i].get("守城赋"), B["守城赋"], PLACE.get(i, "")
    k = {"白芦川其余": "白芦川"}.get(k, k)
    if own:
        return own["额派_万两"], own["当年实收率"], k
    return (V["额派_万两"][k], V["当年实收率"][k], k) if k in V["额派_万两"] else None


def due(i, owed, q):
    """这一季平年该到长城的赋银：当年实收加旧欠补解，照季账的月份。q 给 None 是全年。"""
    t = tax(i)
    if not t:
        return 0.0
    share = B["季账"]["收_月份"]["白芦川现银" if t[2] == "白芦川" else t[2]]
    part = sum(v for m, v in share.items() if q is None or (int(m) - 1) // 3 == q)
    return (t[0] * t[1] + owed * B["守城赋"]["旧欠年补解率"]) * part


def outer():
    return {i: F[i]["人口_万"] * 1e4 for i in OUTER}


def opening():
    """T-30 元日。"""
    out, debts = {}, W["关系"]["债_万两"]
    for i in IDS:
        f, k = F[i], {"yan-chao": "中原", "bailu-chuan": "白芦川", "yanhai-shandi": "沿海与山地"}.get(i)
        owed = f["守城赋"]["旧欠_万两"] if "守城赋" in f else B["守城赋"]["旧欠分国_万两"][k] if k else 0.0
        out[i] = {"人口_万": f["人口_万"], "粮_万石": f["钱粮"]["存粮_万石"] + f["人口_万"] * MONTHLY * 4, "银_万两": f["钱粮"]["可动_万两"],
                  "债_万两": sum(d["数"] for d in debts if d["欠"] == i), "欠解_万两": owed, "年初欠解": owed, "年内解": 0.0, "来人": [], "饿旬": 0, "断旬": 0}
    return {"T": -30, "季": "春", "路上": [], "银在途": [], "账外_口": outer(), "各方": out}


trek = functools.lru_cache(maxsize=None)(geo.trek)


def journey(x, kind, a, b, go):
    """照「走」算最早到日。kind 是「人」「银」或「粮」。走法不在表里、走不通的都退出。"""
    ways = WAYS
    by = x.get("走", ways[kind + "缺省"])
    if by not in ways[kind]:
        raise SystemExit(f"「{x.get('名')}」的走法「{by}」不在表里。{kind}只认：{'、'.join(ways[kind])}")
    if not a or not b:
        raise SystemExit(f"{x.get('名')} 认不出从哪到哪，写明「自」「至」")
    got = trek(a, b, by, tuple(date(go).values()))
    if not got:
        raise SystemExit(f"「{x.get('名')}」照{by}从 {a} 到 {b} 走不通，换一种走法：{'、'.join(m for m in ways[kind] if m != by)}")
    return go + got[0]


def timed(x, kind, a, b, go):
    """写了到日就核，没写就算。返回到日。"""
    at = journey(x, kind, a, b, go)
    if "到日" not in x:
        return at
    if num(x["到日"]) < at:
        raise SystemExit(f"「{x.get('名')}」写的到日 {say(num(x['到日']))} 早于路程。{say(go)} 动身，照{x.get('走', WAYS[kind + '缺省'])}最早 {say(at)} 到")
    return num(x["到日"])


def arrive(x):
    """一批人的动身日与到日。"""
    if "动身" not in x:
        if "到日" not in x:
            raise SystemExit(f"{x.get('名')} 没有动身日，也没有到日")
        journey(x | {"名": x.get("名")}, "人", seat(x, "自", "从"), seat(x, "至", "到"), num(x["到日"])) if "走" in x else None
        return None, num(x["到日"])
    go = num(x["动身"])
    return go, timed(x, "人", seat(x, "自", "从"), seat(x, "至", "到"), go)


seat = lambda x, place, side: x.get(place) or F[x[side]].get("都城")


def news_day(place, t, official=False):
    """白芦川 t 年的年景哪天传到 place。返回 (T, 月, 日)，走不通返回 None。"""
    n = R["年景消息"]
    if place not in geo.P:
        raise SystemExit(f"地点表里没有 {place}")
    best = [x[1] for x in (geo.trek(n["起"], place, m, (t, n["传出"]["月"], n["传出"]["日"])) for m in n["官走" if official else "走"]) if x]
    return min(best) if best else None


def starve(full, half, none):
    """这一旬饿死几成，与更新后的连饿旬数、断粮旬数。full 是吃到几成。"""
    h = R["挨饿"]
    if full >= h["够"]:
        return 0.0, 0, 0
    half += 1
    if full >= h["半饱"][0]:
        return h["半饱每旬死"]["头九旬" if half <= 9 else "九旬以后"], half, 0
    none += 1
    return list(h["断粮每旬死"].values())[min(none, 6) - 1], half, none


def illness(b, i, n, wet, cold):
    """一批来人这一旬的病。返回病死几口，并把掷法记进 b。"""
    ill, dead, sick = C.SICK["病"], 0.0, 0.0
    weak = b["饿旬"] >= 9
    camp = b["在"] == "营"
    extra = b.get("另占", {})
    for name in ("痢疾", "水乡热", "棚热"):
        k = extra.get(name, 0) + (weak and name != "水乡热")
        if name == "痢疾":
            k += camp and b["口"] > 2000 * b["井"]
        k, state = min(3, k), b.setdefault("病中", {})
        if not k and not state.get(name):
            continue
        rate = (.2 if k else .5) if state.get(name) else ill[name]["每旬起疫_每占一项"] * k + .05 * (wet if name == "痢疾" else cold if name == "棚热" else 0)
        face = C.face(f"疫病/{C.SEED}/{i}·{b['名']}/T{n // 360}/旬{n % 360 // 10 + 1}/{name}")
        b["掷"].append([say(n), name, "自歇" if state.get(name) else "起疫", round(rate, 3), round(face, 4)])
        state[name] = (face >= rate) if state.get(name) else (face < rate)
        if not state[name]:
            continue
        lo, hi = ill[name]["起疫后每旬发病率"]
        room = max(0.0, min(.2 * b["口"] - sick, .6 * (b["口"] + b["死"]) - b["病过"]))
        new = min(b["口"] * (lo + (hi - lo) * max(0, k - 1) / 2), room)
        young = R["流民"]["壮年成数"]
        rate = young * sum(ill[name]["病者死亡率_壮年"]) / 2 + (1 - young) * sum(ill[name]["病者死亡率_老幼"]) / 2
        sick, dead = sick + new, dead + new * rate * (2 if weak else 1)
        b["病过"] += new
    return dead


def must_cut(y):
    """这个年景，出川要减多少万石。酒与饲料先担两千万，再减出川的，至多全断。"""
    return max(0.0, min(LEAN["川里净收"] * (1 - y) - LEAN["酒与饲料先担_万石"], FLOW["北运中原"] + FLOW["出海"] + FLOW["上城"]))


def advise(n):
    """照「川里连旱怎样过」的次序分：北运先，出海后，上城最后。中原先留自己的，四国先断。"""
    n = round(n, 1)
    north = min(n, FLOW["北运中原"])
    sea = min(round(n - north, 1), FLOW["出海"])
    out, left = {"北运": north, "出海": sea, "上城": round(n - north - sea, 1), "少买": {}}, north
    for i in NORTH4:
        out["少买"][i] = min(left, BUYS[i])
        left = round(left - out["少买"][i], 1)
    out["少买"][SEA] = round(sea * FLOW["其中溟国"] / FLOW["出海"], 1)
    return out | {"凭": "定这件事的事件号"}


def harvest(s, acts, t, q):
    """白芦川这一年的年景与出川减。年景一年一个，记在状态「川年」；出川减只写在夏季，管到年底。"""
    for i, p in acts.items():
        y = p.get("年景", 1) if isinstance(p, dict) else 1
        if isinstance(y, bool) or not isinstance(y, (int, float)) or not 0 <= y <= 2:
            raise SystemExit(f"{i} 的「年景」写了 {y}。年景是成数，平年写 1" + (f"，{y:g} 要写成 {y / 100:g}" if isinstance(y, (int, float)) and y > 2 else "，取 0 至 2"))
        if "出川减" in p and i != CHUAN:
            raise SystemExit(f"「出川减」只写在 {CHUAN} 名下，{i} 少买多少写进它的「少买」")
    p, old = acts.get(CHUAN, {}), s.get("川年") or {}
    old = old if old.get("T") == t else {}
    if old and "年景" in p and abs(p["年景"] - old["年景"]) > 1e-9:
        raise SystemExit(f"白芦川 T{t:+d} 的年景前面已照 {old['年景']:g} 结过，这一季又写 {p['年景']:g}。一年一个年景，要改就从{'春' if old.get('起') == 0 else '夏'}季重结")
    if not q and "年景" not in p:                     # 春天没有收成，先不定
        if "出川减" in p:
            raise SystemExit("「出川减」写在夏季那一结，春天还没有收成")
        return None
    draft = YEARS.get(t)
    if not old and "年景" not in p and not draft:
        raise SystemExit(f"天时.json 没有 T{t:+d} 这一年，白芦川的「年景」要写明")
    base = f"底稿 {draft['白芦川收成_平年为100'] / 100:g}，{draft['白芦川年景']}" if draft else "底稿没有这一年"
    now = old or {"T": t, "起": q, "年景": p.get("年景", draft and draft["白芦川收成_平年为100"] / 100), "来路": f"决定写的，{base}" if "年景" in p else f"没有写，取天时.json 的{base}"}
    s["川年"], y, need, cut = now, now["年景"], must_cut(now["年景"]), p.get("出川减")
    if q != 1:
        if cut is not None:
            raise SystemExit("「出川减」写在夏季那一结，一年一回，管到年底。要改就从夏季重结")
        if q > 1 and need > 1e-6 and "减" not in now:
            raise SystemExit(f"白芦川 T{t:+d} 年景 {y:g}，出川要减 {need:,.0f} 万石，夏季那一结没有写「出川减」。从夏季重结")
        return now
    if need <= 1e-6:
        if cut is not None:
            raise SystemExit(f"白芦川 T{t:+d} 年景 {y:g}（{now['来路']}），酒与饲料担得完，出川不用减，「出川减」撤掉")
        return now
    hint = f"\n照营造钱粮「川里连旱怎样过」的次序，建议写成：\n  \"出川减\": {json.dumps(advise(need), ensure_ascii=False)}\n这是建议。认就抄进 {CHUAN} 名下，填上凭据；有人闭籴、开仓，照事件改"
    head = f"白芦川 T{t:+d} 年景 {y:g}（{now['来路']}），酒与饲料担不完，出川要减 {need:,.0f} 万石。"
    if cut is None:
        raise SystemExit(head + "决定里没有写减谁的，不给结。" + hint)
    tidy(CHUAN, "出川减", cut, ("北运", "出海", "上城", "少买", "凭"))
    few, wrong = cut["少买"], []
    if not isinstance(few, dict) or set(few) != set(BUYS):
        raise SystemExit(f"「出川减」的「少买」要写齐五国：{'、'.join(BUYS)}，不少买的写 0" + hint)
    nums = [cut["北运"], cut["出海"], cut["上城"], *few.values()]
    if any(isinstance(n, bool) or not isinstance(n, (int, float)) or n < 0 for n in nums):
        raise SystemExit(f"「出川减」各数要写不小于零的数：{cut}")
    if not PROOF.search(str(cut["凭"])):
        raise SystemExit("「出川减」没有凭据。「凭」写定这件事的事件号")
    total, four = cut["北运"] + cut["出海"] + cut["上城"], sum(few[i] for i in NORTH4)
    own, port = FLOW["北运中原"] - FLOW["北运替出转卖四国_万石"], FLOW["出海"] - FLOW["其中溟国"]
    if abs(total - need) > .5:
        wrong.append(f"北运、出海、上城合计 {total:g}，该减 {need:,.1f}")
    for k, most in (("北运", FLOW["北运中原"]), ("出海", FLOW["出海"]), ("上城", FLOW["上城"])):
        if cut[k] > most + 1e-6:
            wrong.append(f"{k}平年只有 {most:g}，减不了 {cut[k]:g}")
    for i in NORTH4:
        if few[i] > BUYS[i] + 1e-6:
            wrong.append(f"{i} 平年只买 {BUYS[i]:g}，少买不了 {few[i]:g}")
    if not -1e-6 <= cut["北运"] - four <= own + 1e-6:
        wrong.append(f"四国少买 {four:g}，北运减 {cut['北运']:g}。四国的算在北运里，余下归中原自己担，至多 {own:g}")
    if few[SEA] > FLOW["其中溟国"] + 1e-6 or not -1e-6 <= cut["出海"] - few[SEA] <= port + 1e-6:
        wrong.append(f"溟国少买 {few[SEA]:g}，出海减 {cut['出海']:g}。溟国的川米平年 {FLOW['其中溟国']:g}，算在出海里，余下归沿海各港与私粮，至多 {port:g}")
    if wrong:
        raise SystemExit(head + "「出川减」对不上：\n  " + "\n  ".join(wrong) + hint)
    now["减"] = cut | {"中原自担": round(cut["北运"] - four, 6), "沿海自担": round(cut["出海"] - few[SEA], 6)}
    return now


def cargo(s, acts, a, outs=()):
    """跨方的粮只有「粮在途」一张表：补米、买粮、卖粮都从这里走。返回 (粮款, 册外的逐旬进出, 丢了的补米, 当季回买方的款)。
    「粮册」「支册」记一年内的买卖与另支，只为认出同一笔写了两回。"""
    s["粮册"] = [d for d in s.get("粮册", []) if d["日"] > a - 360]
    s["支册"] = [d for d in s.get("支册", []) if d["日"] > a - 360]
    book, spent, back = s["粮册"], s["支册"], {}

    def apart(who, what, g, old, why):
        """像是同一笔的，要有「另一笔」与另一条凭据才放行。"""
        if not (str(g.get("另一笔") or "").strip() and PROOF.search(str(g.get("凭", ""))) and g["凭"] != old.get("凭")):
            raise SystemExit(f"{who} 的{what}「{g['名']}」与{say(old['日'])} 的「{old['名']}」{why}，像是同一笔写了两回。真是两笔，写「另一笔」一句缘故，「凭」用另一条事件；是同一笔就撤掉")

    def enter(who, what, g, frm, to, day):
        """一笔买卖入粮册，先同一年内的比。册外的只比在册的。"""
        for d in book:
            same = d["从"] == frm and d["到"] == to and frm != AWAY != to or (AWAY in (d["从"], d["到"])) != (AWAY in (frm, to)) and (d["从"] == frm != AWAY or d["到"] == to != AWAY)
            if same and abs(d["万石"] - g["万石"]) < 1e-6 and abs(d["日"] - day) < 360:
                apart(who, what, g, d, f"粮数都是 {g['万石']:g} 万石")
        for d in spent:
            if not d.get("退") and (d["从"], d["到"]) == (to, frm) and g["万两"] and abs(d["万两"] - g["万两"]) < 1e-6 and abs(d["日"] - day) < 360:
                apart(who, what, g, d, f"（另支）银数都是 {g['万两']:g} 万两")
        book.append({"名": g["名"], "从": frm, "到": to, "万石": g["万石"], "万两": g["万两"], "日": day, "凭": g.get("凭")})
    road, keep = s.setdefault("粮在途", []), s.setdefault("留米", {"万石": 0.0, "欠_万两": 0.0})
    pays, flat, lost, pairs = [], {}, [], {}
    for i, p in acts.items():
        for g in p.get("粮处置", []):
            tidy(i, "粮处置", g, ("名", "对方", "处置", "凭"), ("到日", "款", "另一笔"))
            if g["处置"] not in ("改期", "退回", "丢失") or not PROOF.search(str(g["凭"])) or (g["处置"] == "改期") != ("到日" in g):
                raise SystemExit(f"{i} 的粮处置写得不对：{g}")
            fit = [y for y in road if (y["从"], y["到"], y["名"]) == (i, owner(g["对方"]), g["名"])]
            if len(fit) != 1:
                raise SystemExit(f"{i} 的粮处置「{g['名']}」在途上对到 {len(fit)} 笔。这一季才起运的，直接改那一笔")
            y = fit[0]
            if g["处置"] == "改期":
                if num(g["到日"]) < max(a, y["到日"]):
                    raise SystemExit(f"{i} 的「{g['名']}」改期不能早于原来的到日或本季")
                if "款" in g:
                    raise SystemExit(f"{i} 的「{g['名']}」只是改期，款照付，不写「款」")
                y["到日"] = num(g["到日"])
                continue
            due_ = y.get("粮款")
            if due_:
                cut = {"退款": 1.0, "照付": 0.0}.get(g["款"], g["款"]) if isinstance(g.get("款"), (str, int, float)) and not isinstance(g.get("款"), bool) else None
                if not isinstance(cut, (int, float)) or not 0 <= cut <= 1:
                    raise SystemExit(f"{i} 的粮处置「{g['名']}」{g['处置']}，粮款 {due_['万两']:g} 万两怎么办没有写明，不给结。「款」写 退款、照付，或扣几成（0.3 是扣三成）")
                n = due_["万两"] * cut
                row = next((x for x in s["银在途"] if (x["从"], x["到"], x["名"], x["起运"]) == (y["到"], i, due_["名"], y["起运"])), None)
                if n and due_.get("丢"):
                    raise SystemExit(f"{i} 的粮处置「{g['名']}」：粮款已在路上丢了或退了，没有款可退，「款」写照付")
                if n:                                  # 实退的数记进支册，免得又写一笔另支
                    for d in spent:
                        if not d.get("退") and (d["从"], d["到"]) == (i, y["到"]) and abs(d["万两"] - n) < 1e-6 and d["日"] >= y["起运"]:
                            apart(i, "粮处置", g, d, f"（另支）退的都是 {n:g} 万两")
                    spent.append({"名": f"退粮款·{g['名']}", "从": i, "到": y["到"], "万两": n, "日": a, "凭": g["凭"], "退": True})
                if n and row:                          # 款还在路上，扣下的回买方
                    back[y["到"]] = back.get(y["到"], 0) + n
                    row["万两"] -= n
                    if row["万两"] < 1e-9:
                        s["银在途"].remove(row)
                elif n:                                # 款已到卖方，由卖方起运退还
                    pays.append((i, {"名": f"退粮款·{g['名']}", "万两": n, "起运": date(a), "走": y["走"]}, y["到"]))
            elif "款" in g:
                raise SystemExit(f"{i} 的粮处置「{g['名']}」没有粮款，不写「款」")
            road.remove(y)
            if g["处置"] == "退回":
                s["粮册"] = book = [d for d in book if (d["名"], d["从"], d["到"], d["日"]) != (y["名"], i, y["到"], y["起运"])]
                s["各方"][i]["粮_万石"] += y["万石"]
                if "销欠" in y:
                    keep["万石"], keep["欠_万两"] = keep["万石"] + y["万石"], keep["欠_万两"] + y["销欠"]
            elif "销欠" in y:
                lost.append(y | {"到日": a})

    def ship(who, what, g, frm, to, n, more=None):
        go = num(g["起运"]) if "起运" in g else a
        if not a <= go < a + 90:
            raise SystemExit(f"{who} 的{what}「{g['名']}」不在这一季起运")
        if any((y["从"], y["到"], y["名"]) == (frm, to, g["名"]) for y in road):
            raise SystemExit(f"{who} 的{what}「{g['名']}」写了两遍，或同名的一批还在路上。真是两批就起两个名")
        for side, i in (("自", frm), ("至", to)):
            if side in g and owner(g[side]) != i:
                raise SystemExit(f"{who} 的{what}「{g['名']}」的「{side}」{g[side]} 不归 {i}")
        way = g.get("走", WAYS["粮缺省"])
        road.append({"名": g["名"], "从": frm, "到": to, "万石": n, "起运": go, "到日": timed(g, "粮", g.get("自") or F[frm]["都城"], g.get("至") or F[to]["都城"], go), "走": way} | (more or {}))
        return go, way

    now_spent = [(i, g) for i, p in acts.items() for g in p.get("另支", [])] + [(WALL, g) for g in outs if not str(g.get("名", "")).startswith("粮款·")]
    for i, p in acts.items():
        if "补米" in p and i != CHUAN:
            raise SystemExit(f"「补米」只写在 {CHUAN} 名下，补的是从前少解、留在川仓的米")
        for g in p.get("补米", []):
            tidy(i, "补米", g, ("名", "石", "凭"), ("起运", "到日", "走"))
            n = g["石"] / 1e4
            if not PROOF.search(str(g["凭"])) or n <= 0:
                raise SystemExit(f"{i} 的补米要有事件号，石数为正：{g}")
            if n > keep["万石"] + 1e-9:
                raise SystemExit(f"{i} 的补米「{g['名']}」{g['石']:,.0f} 石，少解留在川仓的只有 {keep['万石'] * 1e4:,.0f} 石")
            debt = keep["欠_万两"] * n / keep["万石"]
            ship(i, "补米", g, i, WALL, n, {"销欠": debt})
            keep["万石"], keep["欠_万两"] = max(0.0, keep["万石"] - n), max(0.0, keep["欠_万两"] - debt)
        for what in ("买粮", "卖粮"):
            for g in p.get(what, []):
                if isinstance(g, dict) and g.get("对方") == AWAY:
                    tidy(i, what, g, ("名", "对方", "说明", "万石", "万两"), ("凭", "另一笔"))
                else:
                    tidy(i, what, g, ("名", "对方", "万石", "万两", "凭"), ("起运", "到日", "走", "自", "至", "另一笔"))
                if g["万石"] <= 0 or g["万两"] < 0 or "凭" in g and not PROOF.search(str(g["凭"])):
                    raise SystemExit(f"{i} 的{what}写得不对，万石要为正，万两不为负，凭写事件号：{g}")
                way = 1 if what == "买粮" else -1
                if g["对方"] == AWAY:
                    enter(i, what, g, AWAY if way > 0 else i, i if way > 0 else AWAY, a)
                    x = flat.setdefault(i, {"买粮": 0.0, "卖粮": 0.0, "万两": 0.0, "话": []})
                    x[what] += g["万石"]
                    x["万两"] -= way * g["万两"]
                    x["话"].append(f"册外：{what}「{g['名']}」{g['万石']:g} 万石，{'付' if way > 0 else '收'} {g['万两']:g} 万两，对方是{g['说明']}，没有互核")
                    continue
                other = payee(g["对方"])
                if other == i or other not in IDS and other != WALL:
                    raise SystemExit(f"{i} 的{what}「{g['名']}」，对方 {other} " + ("是自己" if other == i else f"没有粮账。写 \"对方\": \"{AWAY}\"，「说明」里写明是谁"))
                if other == WALL and way > 0:
                    raise SystemExit(f"{i} 向长城买粮：长城的米不外卖，季账没有这一项")
                if pairs.setdefault(frozenset((i, other)), (i, what))[0] != i:
                    raise SystemExit(f"{i} 与 {other} 的粮两头都写了。同一笔只在一头写，另一头由脚本得出")
                frm, to = (other, i) if way > 0 else (i, other)
                enter(i, what, g, frm, to, num(g["起运"]) if "起运" in g else a)
                go, by = ship(i, what, g, frm, to, g["万石"], {"粮款": {"名": f"粮款·{g['名']}", "万两": g["万两"]}} if g["万两"] else None)
                if g["万两"] and to != WALL:           # 长城付的粮款由 join 写进它的另支
                    pays.append((to, {"名": f"粮款·{g['名']}", "万两": g["万两"], "起运": date(go), "走": by}, frm))
    for i, g in now_spent:                             # 另支与一年内的粮款同方同额
        tidy(i, "另支", g, ("名", "对方", "万两"), ("到日", "起运", "走", "另一笔", "凭"))
        if str(g["名"]).startswith(("粮款·", "退粮款·")):
            raise SystemExit(f"{i} 的另支「{g['名']}」：「粮款·」开头的名留给脚本。粮款由「买粮」「卖粮」得出，不在另支里写")
        day, other = num(g["起运"]) if "起运" in g else a, payee(g["对方"])
        for d in book:
            if (d["到"], d["从"]) == (i, other) and d["万两"] and abs(d["万两"] - g["万两"]) < 1e-6 and abs(d["日"] - day) < 360:
                mate = next((x for k in ("买粮", "卖粮") for z in acts.values() for x in z.get(k, []) if x["名"] == d["名"] and x.get("凭") == d["凭"]), {})
                if not (str(mate.get("另一笔") or "").strip() and mate["凭"] != g.get("凭")):      # 同季两处，哪一处写明都行
                    apart(i, "另支", g, d, f"的粮款都是 {g['万两']:g} 万两")
        for d in spent:
            if d.get("退") and (d["从"], d["到"]) == (i, other) and abs(d["万两"] - g["万两"]) < 1e-6 and abs(d["日"] - day) < 360:
                apart(i, "另支", g, d, f"都是 {g['万两']:g} 万两，退款已由「款」得出")
        spent.append({"名": g["名"], "从": i, "到": other, "万两": g["万两"], "日": day, "凭": g.get("凭")})
    return pays, flat, lost, back


def wall_less(crop, q):
    """上城少的米，按长城秋冬两季进米的多少分。"""
    n = ((crop or {}).get("减") or {}).get("上城", 0)
    return n * RICE[q]["进"] / sum(r["进"] for r in RICE[2:]) if q > 1 else 0.0


def settle(state, plan=None, dues=(), outs=(), wall=None):
    """走一季。返回 (季末状态, 各方的单子)。不改传进来的状态。dues、outs 是长城那头的应付与付出，wall 是长城那份决定（取「米到」），由 join 传进来。"""
    import season
    s, plan = copy.deepcopy(state), copy.deepcopy(plan or {})
    if set(plan) - {"来去", "各方"}:
        raise SystemExit(f"决定里有不认得的栏：{sorted(set(plan) - {'来去', '各方'})}")
    acts = plan.get("各方", {})
    s.setdefault("银在途", [])
    s.setdefault("账外_口", outer())
    if any(z.pop("银路", None) for z in s["各方"].values()):
        raise SystemExit("状态是旧写法，押解的银没有进在途表。从元日的状态起重结各季")
    for i, p in acts.items():
        if i == WALL and set(p) <= {"银处置"} or i in F and i not in IDS and i != WALL and set(p) <= {"另收", "另支", "银处置"}:
            continue
        if i not in IDS:
            raise SystemExit(f"{i} 不归这个脚本。长城名下只收「银处置」，别的写在决定顶层；沿河诸城看天时.json 人口账")
        if set(p) - FIELDS:
            raise SystemExit(f"{i} 有不认得的栏：{sorted(set(p) - FIELDS)}")
    t, q = s["T"], SEASON.index(s["季"])
    a, P = t * 360 + q * 90, s["各方"]
    crop_year = harvest(s, acts, t, q)
    spare = (crop_year or {}).get("减") or {}
    short = {i: n for i, n in spare.get("少买", {}).items() if n}
    for i in short:
        if acts.get(i, {}).get("买粮_万石", 0) < 0:
            raise SystemExit(f"{i} 今年少买的 {short[i]:g} 万石已记在白芦川的「出川减」，「买粮_万石」不要再写负数")
    bill = {i: {"季初": {k: P[i][k] for k in ("人口_万", "粮_万石", "银_万两", "欠解_万两")}, "来": 0.0, "去": 0.0, "落户": 0.0, "饿死": 0.0, "病死": 0.0, "本国饿死_万": 0.0,
                "收成": 0.0, "买入": 0.0, "卖出": 0.0, "口粮": 0.0, "拨粮_石": 0.0, "报": [], "提醒": [], "掷": []} for i in IDS}
    pays, flat, lost_rice, back = cargo(s, acts, a, outs)
    to_wall = [{"名": y["名"], "从": y["从"], "万石": 0.0, "抵饷_万两": 0.0, "销欠_万两": y["销欠"], "到日": say(y["到日"])} for y in lost_rice]
    for i, x in flat.items():
        bill[i]["提醒"] += x["话"]
    for i, p in acts.items():
        for k in ("买粮_万石", "卖粮_万石"):
            if i in bill and p.get(k):
                bill[i]["提醒"].append(f"{k} {p[k]:g} 没有写对方，只记了自己一头，没有互核。改写「{k[:2]}」一栏，写明对方或册外")
                twin = next((d["名"] for d in s["粮册"] if d["到" if k[0] == "买" else "从"] == i and abs(d["万石"] - p[k]) < 1e-6), None)
                if twin:
                    bill[i]["提醒"].append(f"{k} {p[k]:g} 与「{twin}」同数，多半是同一笔又写了一回，核一下")
    start = heads(s)
    road = {k: {"季初在途": sum(y["口"] for y in s["路上"] if k == "合计" or y["到"] == WALL), "走": 0, "路上死": 0, "到": 0} for k in ("合计", "往长城")}
    seen, twins = {}, []
    left = fled = 0                                   # 这一季从长城走的，其中逃卒

    def tally(y, what, n):
        for k in ("合计", "往长城"):
            road[k][what] += n if k == "合计" or y["到"] == WALL else 0


    # 来去。动身那天减，到日那天加
    deaths = [x for x in plan.get("来去", []) if "路上死" in x]
    for x in map(placed, [x for x in plan.get("来去", []) if "路上死" not in x]):
        tidy("决定", "来去", x, ("名", "从", "到", "口", "凭"), ("动身", "到日", "走", "自", "至", "身", "注"))
        if "注" in x:                                 # 元日已在那里的人，没有路可走
            if x["注"] != THERE or (t, q) != (-30, 0) or "动身" in x or num(x.get("到日", date(a))) != a:
                raise SystemExit(f"「{x['名']}」的「注」只认「{THERE}」，只写在 T-30 春，不写动身，到日是 T-30.1.1")
            x["到日"] = date(a)
            x.setdefault("走", R["走法"]["人缺省"])
        if x["口"] <= 0 or x["从"] == x["到"]:
            raise SystemExit(f"来去写得不对：{x}")
        if not x.get("走"):
            raise SystemExit(f"「{x['名']}」没有写走法。「走」必填，人只认：{'、'.join(R['走法']['人'])}")
        if (x["从"] == WALL) != ("身" in x) or x.get("身", "城民") not in ("城民", "逃卒"):
            raise SystemExit(f"「{x['名']}」" + ("从长城出去，要写「身」：城民 或 逃卒。逃卒算在「逃亡」的全数里，不另扣" if x["从"] == WALL else "不从长城出去，不写「身」"))
        go, at = arrive(x)
        if go is None and (t, q) != (-30, 0):
            raise SystemExit(f"「{x['名']}」没有写动身。只有启动以前就在路上的，可以在头一季省去")
        if not PROOF.search(str(x.get("凭", ""))):
            raise SystemExit(f"「{x['名']}」没有凭据。「凭」写那条事件的号")
        who = (seat(x, "自", "从"), seat(x, "至", "到"), at if go is None else go, x["口"], x["凭"])
        if who in seen:
            raise SystemExit(f"「{x['名']}」与「{seen[who]}」是同一批人：出发地、到达地、起运日、口数、凭据都一样")
        if who[:4] in {k[:4] for k in seen}:
            twins.append(f"「{x['名']}」与另一批只差凭据，核一下是不是同一批人")
        seen[who] = x["名"]
        if x["名"] in {y["名"] for y in s["路上"]} | {b["名"] for i in IDS for b in P[i]["来人"]}:
            raise SystemExit(f"「{x['名']}」这个名已经用过，一批一个名")
        when = at if go is None else go
        if not a <= when < a + 90 or (go is not None and at < go):
            raise SystemExit(f"{x['名']} 不在这一季动身，或到日早于动身")
        if x["从"] in P:
            if x["口"] / 1e4 > P[x["从"]]["人口_万"]:
                raise SystemExit(f"{x['从']} 没有这么多人")
            P[x["从"]]["人口_万"] -= x["口"] / 1e4
            bill[x["从"]]["去"] += x["口"]
        elif x["从"] in s["账外_口"]:
            if x["口"] > s["账外_口"][x["从"]]:
                raise SystemExit(f"{x['从']} 没有这么多人")
            s["账外_口"][x["从"]] -= x["口"]
        s["路上"].append({"名": x["名"], "从": x["从"], "到": x["到"], "口": x["口"], "到日": at, "动身": go, "走": x.get("走", R["走法"]["人缺省"]), "凭": x["凭"]})
        tally(x, "走", x["口"])
        left += x["口"] if x["从"] == WALL else 0
        fled += x["口"] if x.get("身") == "逃卒" else 0
    for x in deaths:
        tidy("来去", "路上死", x, ("名", "路上死", "日", "凭"))
        if not PROOF.search(str(x["凭"])):
            raise SystemExit(f"「{x['名']}」路上死没有凭据。「凭」写那条事件的号")
    once("来去", "路上死", deaths, lambda x: (x["名"], num(x["日"]), x["路上死"]), lambda x: x["名"])
    for x in deaths:
        y = next((y for y in s["路上"] if y["名"] == x["名"]), None)
        if not y or not 0 < x["路上死"] <= y["口"] or not max(a, a if y.get("动身") is None else y["动身"]) <= num(x["日"]) < min(a + 90, y["到日"] + 1):
            raise SystemExit(f"路上死写得不对：{x}。要在途的名、口数、动身到到达之间的日子")
        y["口"] -= x["路上死"]
        tally(y, "路上死", x["路上死"])
    s["路上"] = [y for y in s["路上"] if y["口"] > 0]

    for i in IDS:                                     # 拨粮、安置与落户先核名字
        names = {b["名"] for b in P[i]["来人"]} | {y["名"] for y in s["路上"] if y["到"] == i and y["到日"] < a + 90}
        p = acts.get(i, {})
        when = lambda g, k="起": num(g[k]) if k in g else a
        for g in p.get("拨粮", []):
            tidy(i, "拨粮", g, ("给", "石"), ("起", "每口月_石"))
            if not a <= when(g) < a + 90:
                raise SystemExit(f"{i} 给「{g['给']}」拨粮的日子 {say(when(g))} 不在这一季")
        for g in p.get("落户", []):
            tidy(i, "落户", g, ("名", "日"), ("口", "安置_每口两"))
        for g in p.get("自收", []):
            tidy(i, "自收", g, ("名", "起"), ("石",))
        once(i, "拨粮", p.get("拨粮", []), lambda g: (g["给"], g["石"], when(g)), lambda g: f"给「{g['给']}」{g['石']:g} 石，{say(when(g))} 起")
        once(i, "落户", p.get("落户", []), lambda g: (g["名"], when(g, "日"), g.get("口")), lambda g: f"「{g['名']}」{say(num(g['日']))}")
        once(i, "自收", p.get("自收", []), lambda g: g["名"], lambda g: f"「{g['名']}」一季只收一回")
        for k in [g["给"] for g in p.get("拨粮", [])] + list(p.get("安置", {})) + [g["名"] for g in p.get("落户", []) + p.get("自收", [])]:
            if k not in names:
                raise SystemExit(f"{i} 这一季没有「{k}」这批人")
        for g in p.get("落户", []):
            if not a <= num(g["日"]) < a + 90:
                raise SystemExit(f"{g['名']} 的落户日不在这一季")
        for g in p.get("自收", []):
            if not a <= num(g["起"]) < a + 90 or g.get("石", 0) < 0:
                raise SystemExit(f"{g['名']} 的自收日不在这一季，或石数为负")

    skies = {z: C.sky(_ROWS, _SIDE, z, t)[0] for z in {"北方", *ZONE.values()}}
    for k in range(9):
        n = a + k * 10
        m = n % 360 // 30 + 1
        for y in [y for y in s["路上"] if y["到日"] < n + 10]:
            s["路上"].remove(y)
            tally(y, "到", y["口"])
            if y["到"] in s["账外_口"]:
                s["账外_口"][y["到"]] += y["口"]
            if y["到"] in P:
                P[y["到"]]["来人"].append({"名": y["名"], "从": y["从"], "口": float(y["口"]), "来时_口": y["口"], "到日": y["到日"], "仓_石": 0.0, "自粮_石": 0.0, "每口月_石": R["流民"]["每口每月_石"], "在": "乡", "井": 1,
                                         "饿旬": 0, "断旬": 0, "死": 0.0, "病过": 0.0, "病中": {}, "掷": []})
                bill[y["到"]]["来"] += y["口"]
        for y in list(s["粮在途"]):                     # 粮：起运那旬出仓，到日那旬入仓
            if y["起运"] < n + 10 and not y.get("出仓"):
                if P[y["从"]]["粮_万石"] < y["万石"] - 1e-9:
                    raise SystemExit(f"{y['从']} 仓里只有 {P[y['从']]['粮_万石']:,.1f} 万石，发不出「{y['名']}」{y['万石']:g} 万石")
                P[y["从"]]["粮_万石"] -= y["万石"]
                bill[y["从"]]["补米_万石" if "销欠" in y else "卖出"] = bill[y["从"]].get("补米_万石" if "销欠" in y else "卖出", 0) + y["万石"]
                y["出仓"] = True
            if y.get("出仓") and y["到日"] < n + 10:
                s["粮在途"].remove(y)
                if y["到"] == WALL:
                    to_wall.append({"名": y["名"], "从": y["从"], "万石": y["万石"], "抵饷_万两": y.get("销欠", 0.0), "销欠_万两": y.get("销欠", 0.0), "到日": say(max(a, y["到日"]))})
                else:
                    P[y["到"]]["粮_万石"] += y["万石"]
                    bill[y["到"]]["买入"] += y["万石"]
        for i in IDS:
            z, p, b = P[i], acts.get(i, {}), bill[i]
            sky = skies[ZONE.get(i, "北方")]
            j = q * 9 + k
            wet, cold = any(c in "雨汛" for c in sky[max(0, j - 1):j + 1]), sky[j] == "寒"
            # 来人
            for x in z["来人"]:
                here = max(0, min(10, n + 10 - x["到日"])) / 30           # 这一旬在这里吃几个月的饭
                if not here:
                    continue
                x.update({c: v for c, v in p.get("安置", {}).get(x["名"], {}).items()})
                big = x.get("食量倍", 1)                                   # 没了牲口的角族，一口照三口吃
                if isinstance(big, bool) or not isinstance(big, (int, float)) or not 1 <= big <= 3:
                    raise SystemExit(f"{i} 的「{x['名']}」食量倍只能是一到三的数，写的是 {big!r}")
                for g in p.get("拨粮", []):
                    if g["给"] == x["名"] and not g.get("_发") and num(g.get("起", date(a))) < n + 10:
                        if g["石"] < 0 or g["石"] / 1e4 > z["粮_万石"]:
                            raise SystemExit(f"{i} 拨不出这么多粮：{g['石']} 石")
                        g["_发"] = True
                        z["粮_万石"] -= g["石"] / 1e4
                        x["仓_石"] += g["石"]
                        x["每口月_石"] = g.get("每口月_石", R["流民"]["每口每月_石"] * big)
                        b["拨粮_石"] += g["石"]
                for g in p.get("自收", []):
                    if g["名"] == x["名"] and not g.get("_收") and num(g["起"]) < n + 10:
                        own = R["流民"]["自收"]
                        if x["在"] != "乡" or num(g["起"]) - x["到日"] < own["到地满几日才有收"]:
                            raise SystemExit(f"{x['名']} 不在乡里，或到地不满 {own['到地满几日才有收']} 日，没有自收")
                        if num(g["起"]) - x.get("收于", -10**9) < own["到地满几日才有收"]:
                            raise SystemExit(f"{i} 的「{x['名']}」{say(x['收于'])} 已经收过一回，{say(num(g['起']))} 又收，隔不满 {own['到地满几日才有收']} 日，是同一茬")
                        x["收于"] = num(g["起"])
                        g["_收"] = True
                        got = g.get("石", x["口"] / R["流民"]["每户_口"] * own["每户头年一季_石"])
                        x["自粮_石"], x["收过"] = x.get("自粮_石", 0) + got, True
                        b["自收_石"] = b.get("自收_石", 0) + got
                eat = min(x["仓_石"], x["口"] * x["每口月_石"] * here)
                x["仓_石"] -= eat
                own = min(x.get("自粮_石", 0), max(0.0, x["口"] * MONTHLY * big * here - eat))      # 官粮不够，吃自己收的
                x["自粮_石"] = x.get("自粮_石", 0) - own
                eat += own
                # 到地头不满一旬的，路上带的干粮先算够
                full = 1.0 if here < 1 / 3 - 1e-9 and not eat else eat / (x["口"] * MONTHLY * big * here) + R["流民"]["自谋成数"][x["在"]] if x["口"] > 0 else 1.0
                rate, x["饿旬"], x["断旬"] = starve(full, x["饿旬"], x["断旬"])
                if x["饿旬"] and x["名"] not in b.setdefault("_缺批", []):
                    b["_缺批"].append(x["名"])
                if x["饿旬"] == 1 or x["断旬"] == 1:
                    way = R["各方"][i]["逐级报"]
                    b["报"].append({"批": x["名"], "日": say(max(n, x["到日"])), "吃到几成": round(full, 2), "该报的": way[0], "报给": way[1:], "报不报由": R["各方"][i]["报不报由"]})
                    if x["在"] == "乡" and not x.get("收过") and n - x["到日"] >= R["流民"]["自收"]["到地满几日才有收"]:
                        b["提醒"].append(f"「{x['名']}」到地满九十日，没有填过自收。有收成就先补「自收」，这次断粮未必是真")
                gone = x["口"] * rate
                ill = min(x["口"] - gone, illness(x, i, n, wet, cold))
                x["口"] -= gone + ill
                x["死"] += gone + ill
                b["饿死"], b["病死"] = b["饿死"] + gone, b["病死"] + ill
                b["掷"] += [[x["名"], *r] for r in x["掷"]]
                x["掷"] = []
            for g in p.get("落户", []):
                x = next((x for x in z["来人"] if x["名"] == g["名"]), None)
                if x and n <= num(g["日"]) < n + 10 and num(g["日"]) >= x["到日"]:
                    g["_落"] = True
                    c = min(g.get("口", x["口"]), x["口"])
                    part = c / x["口"] if x["口"] else 0
                    z["粮_万石"] += (x["仓_石"] + x.get("自粮_石", 0)) * part / 1e4     # 剩的粮跟着人并进全国存粮
                    x["仓_石"], x["自粮_石"] = x["仓_石"] * (1 - part), x.get("自粮_石", 0) * (1 - part)
                    x["口"] -= c
                    z["人口_万"] += c / 1e4
                    b["落户"] += c
                    if x.get("食量倍", 1) > 1:
                        b["提醒"].append(f"「{x['名']}」吃 {x['食量倍']:g} 口的粮，落户以后只照一口记账。先核他们有没有牲口或别的乳肉来路")
                    each, terms = g.get("安置_每口两", 0), R["流民"]["安置付几季"]
                    if each:
                        z.setdefault("安置", []).append({"每季_万两": c * each / terms / 1e4, "余季": terms})
                    if "安置_每口两" not in g:
                        b["提醒"].append(f"「{x['名']}」落户 {c:,.0f} 口，安置银没有填，没有扣。照表每口 {R['流民']['每口安置_两']} 两，合 {c * R['流民']['每口安置_两']:,.0f} 两")
            # 本国的粮。收成在那个月的三旬匀进
            crop = sum(r["净进_万石"] for r in CROP[i] if r["月"] == m and r["类"] == "收成") / 3
            bought = sum(r["净进_万石"] for r in CROP[i] if r["月"] == m and r["类"] == "买入") / 3 * (1 - short.get(i, 0) / BUYS.get(i, 1)) + (p.get("买粮_万石", 0) + flat.get(i, {}).get("买粮", 0)) / 9
            if i == CHUAN:               # 收成日历只记留川吃的那一份。年景高过口粮占净收的成数，口粮不短；丰年多的归酒、饲料与出川，不进存粮
                crop *= min(1, (crop_year or {"年景": 1})["年景"] * LEAN["川里净收"] / LEAN["川里口粮"])
            else:
                crop *= p.get("年景", 1)
            sold = (p.get("卖粮_万石", 0) + flat.get(i, {}).get("卖粮", 0)) / 9
            z["粮_万石"] += crop + bought - sold
            if z["粮_万石"] < 0:
                raise SystemExit(f"{i} 卖得比仓里的还多")
            need = z["人口_万"] * MONTHLY / 3
            eat = min(need, z["粮_万石"])
            z["粮_万石"] -= eat
            rate, z["饿旬"], z["断旬"] = starve(eat / need, z["饿旬"], z["断旬"])
            b["_缺"] = b.get("_缺", False) or z["饿旬"] > 0
            lost = z["人口_万"] * rate
            z["人口_万"] -= lost
            for c, v in (("收成", crop), ("买入", bought), ("卖出", sold), ("口粮", eat), ("本国饿死_万", lost)):
                b[c] += v

    idle = [f"{i} 的{k}「{g.get('名') or g.get('给')}」" for i, p in acts.items() for k, mark in (("拨粮", "_发"), ("自收", "_收"), ("落户", "_落")) for g in p.get(k, []) if mark not in g]
    if idle:
        raise SystemExit(f"写了而没有办成：{'、'.join(idle)}。那一日这批人还没有到，或已经不在")
    for i, b in bill.items():
        if b["买入"] < -1e-6:
            raise SystemExit(f"{i} 这一季买粮合计成了负数，「买粮_万石」少写一点。往外卖的写「卖粮_万石」")
    if short and q == 1:
        for i, n in short.items():
            bill[i]["提醒"].append(f"川粮歉，今年少买 {n:g} 万石，平年买 {BUYS[i]:g}")
    if spare and q == 1:
        bill[CHUAN]["提醒"].append(f"出川减 {spare['北运'] + spare['出海'] + spare['上城']:g} 万石：北运 {spare['北运']:g}，其中中原的酒与饲料自担 {spare['中原自担']:g}；出海 {spare['出海']:g}，其中沿海各港自担 {spare['沿海自担']:g}；上城 {spare['上城']:g}")
        if spare["上城"] and (spare["北运"] < FLOW["北运中原"] or spare["出海"] < FLOW["出海"]) or spare["出海"] and spare["北运"] < FLOW["北运中原"]:
            bill[CHUAN]["提醒"].append("减法与平常的次序不同（北运先，出海后，上城最后），核一下凭的事件说明了缘故")
    if q in (1, 2) and crop_year["年景"] < LEAN["口粮见底的年景"] / 100:
        bill[CHUAN]["提醒"].append(f"年景 {crop_year['年景']:g}，出川的全断，川里口粮也短了")
    pay = silver(s, acts, a, q, dues, outs, pays, back)
    for i, x in flat.items():
        pay["净"][i] = pay["净"].get(i, 0) + x["万两"]
    flow, due_lines = pay["净"], pay["线"]
    if abs(heads(s) - start - (left - road["往长城"]["到"] - road["合计"]["路上死"] - sum(b["饿死"] + b["病死"] + b["本国饿死_万"] * 1e4 for b in bill.values()))) > 1:
        raise SystemExit("[对账] 人口来去两头对不上，没有存")
    got, want = {}, {}
    grain = season.rice_in(wall or {}, q, wall_less(crop_year, q))
    for i in IDS:                                     # 银与赋
        z, p, b = P[i], acts.get(i, {}), bill[i]
        b["_走"] = [x for x in z["来人"] if x["口"] <= 1e-6]
        z["来人"] = [x for x in z["来人"] if x["口"] > 1e-6]
        net = (-B["朝廷财政"]["岁亏"] if t <= -28 else 100) / 4 if i == "yan-chao" else R["银"]["各方平年净余_万两"] / 4
        home = 0.0
        for h in z.get("安置", []):
            if h["余季"]:
                home, h["余季"] = home + h["每季_万两"], h["余季"] - 1
        plain, paid, now_paid, kind = pay["赋"][i]
        extra = sum(g["万两"] for g in p.get("解赋", []))
        landed = sum(y["万两"] for y in pay["到"] if y["从"] == i and "赋" in y)
        # 平年净余已扣过该交的赋。晚到的在 flow 里记过出门，这里不重扣
        z["银_万两"] += net + flow.get(i, 0) + p.get("另收_万两", 0) - p.get("另支_万两", 0) - home + (plain - paid) + (paid - now_paid)
        for k in ("另收_万两", "另支_万两"):
            if p.get(k):
                b["提醒"].append(f"{k} {p[k]:g} 没写对方，只当国内收支，没有互核")
        rule = R["收外来户"]
        fresh = [x for x in z["来人"] + b.pop("_走") if a <= x["到日"] < a + 90]
        if b["来"] >= rule["一季满_口"] or any(x["来时_口"] >= rule["一批满_口"] for x in fresh):
            where = next(k for k, v in rule["报给"].items() if i in v)
            b["提醒"].append(f"新收 {b['来']:,.0f} 口，到日起 {rule['几日内发信']} 日内须报{where}。没有发信的，由{name(R['各方'][i]['逐级报'][-1])}担责")
        if z["银_万两"] < 0:
            b["报"].append({"批": "国库", "日": say(a + 89), "差_万两": round(-z["银_万两"], 1)})
        z["年内解"] += now_paid + landed
        if i == CHUAN:                                 # 抵赋的米少发的记欠解，没出川的留在仓里。数与 season.py 同出一处
            z["年内解"] -= grain["抵赋欠_万两"]
            z["粮_万石"] += grain["少解"]
            z["年内解"] += sum(y["销欠_万两"] for y in to_wall)
            keep, worth = s["留米"], RICE[q]["其中抵赋"] * B["守城赋"]["官折米价"] / RICE[q]["进"]
            keep["万石"], keep["欠_万两"] = keep["万石"] + grain["少解"], keep["欠_万两"] + grain["少解"] * worth
            if grain["少解"]:
                b["提醒"].append(f"上城的米少解 {grain['少解']:.1f} 万石，留在仓里；抵赋的那份记欠 {grain['抵赋欠_万两'] - grain['减'] / RICE[q]['进'] * RICE[q]['其中抵赋'] * B['守城赋']['官折米价']:.1f} 万两")
        if tax(i):
            k = tax(i)[2]
            got[k], want[k] = got.get(k, 0) + now_paid - kind, want.get(k, 0) + plain - kind
        if q == 3 and tax(i):
            old = z["年初欠解"]
            z["欠解_万两"] = z["年初欠解"] = old + tax(i)[0] - z["年内解"] - old * B["守城赋"]["旧欠年核销率"]
            z["年内解"] = 0.0
        lines = ["抗派线"] if tax(i) and z["欠解_万两"] > 3 * tax(i)[0] else []
        lines += ["国库见底"] if z["银_万两"] < 0 else []
        lines += ["本国缺粮"] if b.pop("_缺", False) else []
        lines += [f"来人缺粮·{x}" for x in b.pop("_缺批", [])]
        lines += due_lines.get(i, [])
        b |= {"安置银_万两": home, "另押_万两": extra, "押银到_万两": landed, "赋到_万两": now_paid + landed, "银路上_万两": sum(y["万两"] for y in s["银在途"] if y["从"] == i and "赋" in y),
              "季末": {k: z[k] for k in ("人口_万", "粮_万石", "银_万两", "债_万两", "欠解_万两")}, "够吃几月": z["粮_万石"] / (z["人口_万"] * MONTHLY),
              "来人在册_口": sum(x["口"] for x in z["来人"]), "线": lines, "触线": lines}
    s["T"], s["季"] = t + (q == 3), SEASON[(q + 1) % 4]
    for k in road.values():
        k["季末在途"] = k["季初在途"] + k["走"] - k["路上死"] - k["到"]
    return s, {"T": t, "季": SEASON[q], "触线": {F[i]["名"]: b["线"] for i, b in bill.items() if b["线"]} | {F[i]["名"]: v for i, v in due_lines.items() if i not in bill}, "各方": bill, "收到比": {k: round(got[k] / want[k], 9) if want[k] else None for k in want}, "给长城": pay["到长城"], "朝廷已付": pay["朝廷已付"],
               "路上_口": sum(y["口"] for y in s["路上"]), "别方触线": {i: v for i, v in due_lines.items() if i not in bill}, "在途的人": [dict(y, 到日=say(y["到日"]), 动身=y.get("动身") is not None and say(y["动身"]) or "启动以前") for y in s["路上"]], "来去账": road,
               "在途的银": [dict(y, 到日=say(y["到日"]), 起运=say(y["起运"])) for y in s["银在途"]], "提醒": twins,
               "长城": {"来": road["往长城"]["到"], "去": left - fled, "逃亡": fled}, "上城少_万石": wall_less(crop_year, q), "上城米": grain, "到米": to_wall, "留米": dict(s["留米"]), "在途的粮": [dict({k: v for k, v in y.items() if k not in ("出仓", "粮款")}, 起运=say(y["起运"]), 到日=say(y["到日"])) for y in s["粮在途"]],
               "年景": f"白芦川 T{t:+d} 年景 {crop_year['年景']:g}（{crop_year['来路']}）" if crop_year else "还没有收成"}


def tidy(who, what, x, must, may=()):
    """一行该有的栏齐不齐，有没有不认得的。"""
    lack = [k for k in must if x.get(k) in (None, "")] if isinstance(x, dict) else list(must)
    odd = sorted(set(x) - set(must) - set(may)) if isinstance(x, dict) else []
    if lack or odd:
        raise SystemExit(f"{who} 的{what}写得不对，缺 {'、'.join(lack) or '无'}，不认得 {'、'.join(odd) or '无'}：{x}")


def once(who, what, rows, key, tell):
    """同一季里身份一样的两行，退出。"""
    seen = set()
    for x in rows:
        k = key(x)
        if k in seen:
            raise SystemExit(f"{who} 的{what}写了两遍：{tell(x)}。真是两回，并成一行写总数")
        seen.add(k)


def silver(s, acts, a, q, dues, outs, pays=(), back=None):
    """跨方的银只有「银在途」这一张表：另支、解赋、朝廷大修银、长城付出，都从这里走，到日由脚本给收方入账。
    dues 是 season.grants 给的晏朝应付与更正差额，outs 是长城的「另支」。"""
    net, hot, court, tax_now, road = {}, {}, [], {}, s["银在途"]

    def move(i, n):
        net[i] = net.get(i, 0) + n

    def send(i, g, other, use=None, go=None, at=None):
        go = go if go is not None else num(g["起运"]) if "起运" in g else a
        if not a <= go < a + 90 and not (use and "大修" in use and go < a):
            raise SystemExit(f"{i} 的「{g['名']}」不在这一季起运")
        row = {"名": g["名"], "从": i, "到": other, "万两": g["万两"], "起运": go, "到日": at if at is not None else timed(g, "银", F[i]["都城"], F[other]["都城"], go), "走": g.get("走", R["走法"]["银缺省"])} | (use or {})
        if any(all(y[k] == row[k] for k in ("名", "从", "到", "起运")) for y in road):
            raise SystemExit(f"{i} 付给 {other} 的「{g['名']}」同一天起运写了两遍。真是两笔，就起两个名")
        road.append(row)
        move(i, -g["万两"])
        if i == "yan-chao" and other == WALL and "赋" not in row:
            court.append({"名": row["名"], "万两": row["万两"], "起运": say(go), "到": say(row["到日"])})

    # 一、朝廷准的大修银。准了就出账，更正了改在途那一笔
    for x in dues:
        if "改" not in x:
            i = x["势力"]
            send(i, x, x.get("对方", WALL), {"大修": {"段": x["段"], "期": x["期"]}} if i == "yan-chao" else None, num(x["起运"]), num(x["到"]) if "到" in x else None)
            continue
        y = next((y for y in road if y.get("大修") == {"段": x["段"], "期": x["期"]} and y["名"] == x["改"]), None)
        if not y:                                     # 前一笔退回或丢了，更正后重发整笔
            if x["万两"]:
                send("yan-chao", {"名": x["改"], "万两": x["万两"]}, WALL, {"大修": {"段": x["段"], "期": x["期"]}}, num(x["起运"]), num(x["到"]))
            continue
        move("yan-chao", y["万两"] - x["万两"])
        if not x["万两"]:
            road.remove(y)
            continue
        y["万两"] = x["万两"]
        if x["到"] != x["原到"]:
            y["起运"], y["到日"] = num(x["起运"]), num(x["到"])
    named = [x for x in dues if x.get("势力") == "yan-chao"]
    # 二、各方与长城付出的
    for x in outs:
        send(WALL, x, payee(x["对方"]))
    for i, n in (back or {}).items():                  # 粮出了事，扣下的款回买方
        move(i, n)
    for i, g, other in pays:                           # 买粮的粮款
        send(i, g, other)
    for i, p in acts.items():
        for g in p.get("另支", []):
            tidy(i, "另支", g, ("名", "对方", "万两"), ("到日", "起运", "走", "另一笔", "凭"))
            other = payee(g["对方"])
            if other == i or g["万两"] <= 0:
                raise SystemExit(f"{i} 的另支，对方是自己，或数不为正：{g}")
            if i == "yan-chao" and other == WALL and g["名"].endswith("大修银"):
                got = next((x for x in named if x["名"] == g["名"]), None)
                if not got:
                    raise SystemExit(f"晏朝的另支「{g['名']}」{g['万两']:g} 万两，这一季没有哪条「朝廷准」准过这一笔。大修银写在「朝廷准」，出账由脚本记")
                if abs(got["万两"] - g["万两"]) > 1e-6 or "到日" in g and num(g["到日"]) != num(got["到"]):
                    raise SystemExit(f"「{g['名']}」手填 {g['万两']:g} 万两{'、' + say(num(g['到日'])) + ' 到' if '到日' in g else ''}，照「朝廷准」是 {got['万两']:g} 万两、{got['到']} 到")
                continue
            send(i, g, other)
    for i in IDS:                                     # 赋银。解赋成是平年该交的，解赋是另押的
        z, p = s["各方"][i], acts.get(i, {})
        plain = due(i, z["年初欠解"], q)
        kind = RICE_TAX * plain / due(i, z["年初欠解"], None) if i == CHUAN and plain else 0.0      # 白芦川这一季里以米抵的，不随「解赋成」走，少解写「米到」
        paid = kind + (plain - kind) * p.get("解赋成", 1)
        if not 0 <= p.get("解赋成", 1) <= 1:
            raise SystemExit(f"{i} 的「解赋成」取 0 至 1。多交的写「解赋」")
        extra = p.get("解赋", [])
        if (extra or "解赋到日" in p) and not tax(i):
            raise SystemExit(f"{i} 没有守城赋，不写「解赋」。给长城的银写「另支」")
        if len(extra) > 1 and any(not g.get("名") for g in extra):
            raise SystemExit(f"{i} 这一季押了 {len(extra)} 笔补银，每笔都要写「名」，没有名分不清哪一笔")
        for g in extra:
            g.setdefault("名", f"{F[i]['名']}补银")
            tidy(i, "解赋", g, ("名", "万两"), ("起运", "走", "到日"))
            if g["万两"] <= 0:
                raise SystemExit(f"{i} 的解赋写得不对：{g}")
            send(i, g, WALL, {"赋": tax(i)[2]})
        late = "解赋到日" in p and paid > kind
        if late:                                      # 本季该交的晚到，整笔上路
            if num(p["解赋到日"]) < a + 90:
                raise SystemExit(f"{i} 的「解赋到日」{say(num(p['解赋到日']))} 就在本季，不用写")
            send(i, {"名": f"{F[i]['名']}T{a // 360:+d}{SEASON[q]}季赋银", "万两": paid - kind, "到日": p["解赋到日"]}, WALL, {"赋": tax(i)[2]})
        tax_now[i] = (plain, paid, kind if late else paid, kind)

    # 三、出了岔子的，付方写处置，只改这一张表
    for i, p in acts.items():
        for g in p.get("银处置", []):
            tidy(i, "银处置", g, ("名", "对方", "处置", "凭"), ("起运", "到日"))
            if g["处置"] not in ("催收", "收下", "改期", "退回", "丢失") or not PROOF.search(str(g["凭"])) or (g["处置"] == "改期") != ("到日" in g):
                raise SystemExit(f"{i} 的银处置写得不对：{g}")
            fit = [y for y in road if y["从"] == i and y["到"] == payee(g["对方"]) and y["名"] == g["名"] and ("起运" not in g or y["起运"] == num(g["起运"]))]
            if len(fit) != 1:
                if str(g["名"]).startswith(("粮款·", "退粮款·")) and any(d.get("退") and d["名"].endswith("·" + g["名"].split("·", 1)[1]) and {d["从"], d["到"]} == {i, payee(g["对方"])} for d in s.get("支册", [])):
                    raise SystemExit(f"{i} 的银处置「{g['名']}」在途上对到 {len(fit)} 笔。退款已由「款」得出，不必另写")
                raise SystemExit(f"{i} 的银处置「{g['名']}」在途上对到 {len(fit)} 笔。" + ("写明起运日" if fit else "已经到了的不能再处置，要付回去另写一笔「另支」"))
            y = fit[0]
            if g["处置"] == "改期":
                if num(g["到日"]) < max(a, y["到日"]):
                    raise SystemExit(f"{i} 的「{g['名']}」改期不能早于原来的到日或本季")
                y["到日"] = num(g["到日"])
                y.pop("催", None)
            elif g["处置"] == "催收":
                if not a <= y["到日"] < a + 90:
                    raise SystemExit(f"{F[i]['名']} 付的「{g['名']}」应 {say(y['到日'])} 到，" + ("逾期已过一季，不给结。收下、改期、退回、丢失，选一样" if y["到日"] < a else "还没有到日子，不用催"))
                y["催"] = a
            elif g["处置"] == "收下":
                if "催" not in y:
                    raise SystemExit(f"{i} 的「{g['名']}」没有催过。照日子到的由脚本入账，不用写收下")
                y.pop("催")
            else:
                if y["名"].startswith("粮款·"):
                    if g["处置"] == "退回":
                        raise SystemExit(f"{i} 的「{y['名']}」是粮款，退不退写在卖方「粮处置」的「款」里，不在「银处置」另写")
                    for x in s["粮在途"]:              # 款丢了，往后那批粮出事就没有款可退
                        if x.get("粮款", {}).get("名") == y["名"] and (x["到"], x["从"], x["起运"]) == (i, y["到"], y["起运"]):
                            x["粮款"]["丢"] = True
                road.remove(y)
                if g["处置"] == "退回":
                    move(i, y["万两"])

    # 四、到了日子的，给收方入账
    told = []
    for i, p in acts.items():
        for g in p.get("另收", []):
            tidy(i, "另收", g, ("名", "对方", "万两"), ("起运", "到日", "走"))
            told.append((i, payee(g["对方"]), g["名"], num(g["起运"]) if "起运" in g else None, g["万两"]))
    for y in road:
        if "催" in y and y["催"] < a:
            if not any(t[:3] == (y["到"], y["从"], y["名"]) for t in told):
                raise SystemExit(f"{F[y['从']]['名']}付{F[y['到']]['名']}的「{y['名']}」{y['万两']:g} 万两，应 {say(y['到日'])} 到，催过一季了，不给结。在 {y['从']} 名下写「银处置」：收下、改期、退回、丢失，选一样")
            y.pop("催")
    held = [y for y in road if "催" in y]
    for y in held:
        hot.setdefault(y["从"], []).append(f"银逾期·{F[y['从']]['名']}付{F[y['到']]['名']}「{y['名']}」{y['万两']:g} 万两，应 {say(y['到日'])} 到")
    come = [y for y in road if y["到日"] < a + 90 and "催" not in y]
    s["银在途"] = [y for y in road if y not in come]
    for y in come:
        if y["到"] != WALL:
            move(y["到"], y["万两"])
    keys = {t[:4] for t in told}
    for key in keys:                                  # 「另收」可以不写。写了就要与在途表相同
        n = sum(t[4] for t in told if t[:4] == key)
        have = sum(y["万两"] for y in come if (y["到"], y["从"], y["名"]) == key[:3] and (y["起运"] == key[3] if key[3] is not None else (*key[:3], y["起运"]) not in keys))
        if abs(n - have) > 1e-6:
            raise SystemExit(f"{key[0]} 的另收「{key[2]}」手填 {n:g} 万两，在途表这季由 {key[1]} 到的是 {have:g} 万两")
    to_wall = [{"名": y["名"], "从": y["从"], "万两": y["万两"], "到日": say(max(a, y["到日"]))} | {k: y[k] for k in ("大修", "赋") if k in y} for y in come if y["到"] == WALL]
    if net.get(WALL, 0) > 0 or (back or {}).get(WALL) or any(g["处置"] == "退回" for g in acts.get(WALL, {}).get("银处置", [])):
        back = net.get(WALL, 0) + sum(x["万两"] for x in outs) + sum(x["万两"] for x in dues if x.get("势力") == WALL)
        to_wall.append({"名": "退回的银", "从": WALL, "万两": back, "到日": say(a)})
    return {"净": net, "到长城": to_wall, "朝廷已付": court, "线": hot, "赋": tax_now, "到": come}


def join(rs, ws, plan, book=None):
    """两边一起结一季。人与银只在动身那头写，到的那头由脚本得出。返回 (各方季末, 各方单子, 长城季末, 长城单子, 接过去的)。"""
    import season
    wall = {k: v for k, v in plan.items() if k not in ("来去", "各方")}
    sides = copy.deepcopy(plan.get("各方") or {})
    crown = sides.get("yan-chao") or {}
    late = [x for x in crown.get("银处置", []) if isinstance(x, dict) and x.get("处置") in ("追还", "留用待补准")]
    for x in late:                                    # 已到城的大修银，批文后来撤了。银袋在长城，交给 season.py 办
        tidy("yan-chao", "银处置", x, ("名", "对方", "处置", "凭"))
        if not PROOF.search(str(x["凭"])) or x["对方"] != WALL:
            raise SystemExit(f"yan-chao 的银处置写得不对：{x}")
    if late:
        crown["银处置"] = [x for x in crown["银处置"] if x not in late]
        wall["大修处置"] = late
    if "到米" in wall:
        raise SystemExit("[对账] 「到米」不用手填，由白芦川的「补米」与各方的「卖粮」得出")
    if any(isinstance(x, dict) and str(x.get("名", "")).startswith("粮款·") for x in wall.get("另支", [])):
        raise SystemExit("长城的另支：「粮款·」开头的名留给脚本。卖给长城的粮写在卖方「卖粮」，粮款由脚本补进另支")
    for i, p in sides.items():                         # 卖给长城的粮，粮款由长城出，记进它的另支
        for g in p.get("卖粮", []) if isinstance(p, dict) else ():
            if isinstance(g, dict) and g.get("对方") not in (None, AWAY) and payee(g["对方"]) == WALL and g.get("万两"):
                wall["另支"] = list(wall.get("另支", [])) + [{"名": f"粮款·{g.get('名')}", "对方": i, "万两": g["万两"], "走": g.get("走", WAYS["粮缺省"])} | ({"起运": g["起运"]} if "起运" in g else {})]
                if "另支_万两" in wall:
                    wall["另支_万两"] += g["万两"]
    dues = season.grants(ws, wall, book)
    outs = [x for x in wall.get("另支", []) if not isinstance(x, dict) or x.get("对方") != WALL]
    for x in outs:
        tidy("长城", "另支", x, ("名", "对方", "万两"), ("起运", "到日", "走", "另一笔", "凭"))
    rs2, rb = settle(rs, {"来去": plan.get("来去") or [], "各方": sides}, dues, outs, wall)
    take = {"名册": rb["长城"], "收到": {k: v for k, v in rb["收到比"].items() if v is not None}, "到银": rb["给长城"]}
    take |= {"上城少_万石": rb["上城少_万石"]} if rb["上城少_万石"] else {}
    take |= {"到米": rb["到米"]} if rb["到米"] else {}
    hand = wall.get("收到")
    if hand is not None:
        if not isinstance(hand, dict):
            raise SystemExit(f"[对账] 「收到」要写成 来处: 成数，写的是 {hand}")
        off = [f"{k} 手填 {v}，各方实解 {take['收到'].get(k, 1.0):g}" for k, v in hand.items() if abs(v - take["收到"].get(k, 1.0)) > 1e-3]
        off += [f"{k} 没有填，各方实解 {v:g}" for k, v in take["收到"].items() if k not in hand and v < 1 - 1e-3]
        if off:
            raise SystemExit("[对账] 「收到」不用手填，由各方的「解赋成」得出。写了而对不上：\n  " + "\n  ".join(off))
    for k in ("名册", "到银", "上城少_万石"):
        if k in wall and wall[k] != take.get(k, 0):
            raise SystemExit(f"[对账] 「{k}」不用手填。手填 {wall[k]}，脚本得出 {take.get(k, 0)}")
    ws2, wb = season.settle(ws, wall | take, book)
    return rs2, rb, ws2, wb, take | {"朝廷出账": [x for x in dues if "改" in x or x.get("势力") == "yan-chao"]}


def show(bill, only=None):
    print("触线：" + ("；".join(f"{k} {'、'.join(v)}" for k, v in bill["触线"].items()) or "没有"))
    print(f"T{bill['T']:+d} {bill['季']}　　人口万　　　来　　去　落户　来人在册　饿死　病死　　　粮万石（月）　银万两　　债　欠解　赋到")
    print(bill["年景"])
    for i, b in bill["各方"].items():
        if only and i not in only:
            continue
        e = b["季末"]
        print(f"{F[i]['名'][:5]:　<6}{e['人口_万']:9.2f} {b['来']:7,.0f} {b['去']:6,.0f} {b['落户']:6,.0f} {b['来人在册_口']:7,.0f} {b['饿死'] + b['本国饿死_万'] * 1e4:7,.0f} {b['病死']:6,.0f} "
              f"{e['粮_万石']:10,.1f}（{b['够吃几月']:.1f}）{e['银_万两']:8,.1f} {e['债_万两']:6,.1f} {e['欠解_万两']:6,.1f} {b['赋到_万两']:6,.1f}　{'，'.join(b['线'])}")
        for r in b["报"]:
            print("    " + (f"{r['日']}「{r['批']}」只吃到 {r['吃到几成']:.0%}。该由{r['该报的']}报给{'、'.join(name(x) for x in r['报给'])}" if "该报的" in r else f"{r['日']} 可动银见底，差 {r['差_万两']} 万两"))
        for r in b["提醒"]:
            print("    提醒：" + r)
    for y in bill["在途的人"]:
        print(f"    在途：「{y['名']}」{y['口']:,.0f} 口，{F[y['从']]['名']}往{F[y['到']]['名']}，{y['到日']} 到")
    for y in bill["在途的银"]:
        print(f"    在途银：{F[y['从']]['名']}付{F[y['到']]['名']}「{y['名']}」{y['万两']:g} 万两，应 {y['到日']} 到")
    for y in bill["在途的粮"]:
        print(f"    在途粮：{F[y['从']]['名']}往{F[y['到']]['名']}「{y['名']}」{y['万石']:g} 万石，应 {y['到日']} 到")
    if bill["留米"]["万石"]:
        print(f"    川仓里留着少解的米 {bill['留米']['万石']:.1f} 万石，其中抵赋的值 {bill['留米']['欠_万两']:.1f} 万两")
    for r in bill["提醒"]:
        print("    提醒：" + r)
    c = bill["长城"]
    print(f"    路上 {bill['路上_口']:,.0f} 口。到长城的：人 {c['来']:,.0f}，银 {sum(x['万两'] for x in bill['给长城']):g} 万两，赋银实解 {json.dumps(bill['收到比'], ensure_ascii=False)}。平年散客之外，从长城走 {c['去']:,.0f} 口、逃卒 {c['逃亡']:,.0f}")


NAMES = {h["id"]: h["名"] for h in W["首领"]} | {p["id"]: p["姓名"] for p in load("人物")["人物"]}
name = lambda i: NAMES.get(i, i)


def heads(s):
    """各方在籍、来人、账外与路上，合计多少口。"""
    return sum(s["账外_口"].values()) + sum(z["人口_万"] * 1e4 + sum(x["口"] for x in z["来人"]) for z in s["各方"].values()) + sum(y["口"] for y in s["路上"])


def run(plans, s=None):
    s, out = s or opening(), []
    for p in plans:
        s, b = settle(s, p)
        out.append(b)
    return s, out


def check():
    bad = []

    def ok(label, cond, note=""):
        print(f"[{'通过' if cond else '不符'}] {label}{'：' + str(note) if note != '' else ''}")
        if not cond:
            bad.append(label)

    import season
    first = opening()
    ok("十三方加长城正是收成日历的十四方", len(IDS) == 13 and set(R["各方"]) == set(IDS))
    ok("安置规矩里写 id 的都有其人", all(x in NAMES for g in R["各方"].values() for x in g["逐级报"] if re.fullmatch(r"[a-z-]+", x)))
    s, year = run([None] * 4)
    for i in IDS:
        a, z = first["各方"][i], s["各方"][i]
        quiet = all(not b["各方"][i]["报"] and not b["各方"][i]["线"] and not b["各方"][i]["饿死"] + b["各方"][i]["病死"] + b["各方"][i]["本国饿死_万"] for b in year)
        ok(f"平年{F[i]['名']}四季不出事", quiet and abs(z["粮_万石"] - a["粮_万石"]) < 1 and z["人口_万"] == a["人口_万"] and z["银_万两"] >= 0,
           f"最紧够吃 {min(b['各方'][i]['够吃几月'] for b in year):.1f} 个月，欠解 {a['欠解_万两']:.0f} 到 {z['欠解_万两']:.0f}")
    w, lines = season.run([None] * 4)
    ok("平年无门长城四季不出事，照 season.py", not any(b["触线"] for b in lines))
    ok("平年的收到比都是一", all(v in (None, 1.0) for b in year for v in b["收到比"].values()))
    north = sum(s["各方"][i]["欠解_万两"] for i in CAL["归并"]["北方诸国"])
    ok("五国年底欠解与 season.py 的北方诸国相合", abs(north - w["银_万两"]["各国旧欠"]["北方诸国"]) < 1.5, f"{north:.1f}，season.py {w['银_万两']['各国旧欠']['北方诸国']:.1f}")

    d = lambda m, x, t=-30: {"T": t, "月": m, "日": x}
    come = {"名": "甲", "从": "san-cha-cheng", "到": "qu-guo", "口": 90, "凭": "自检-T-30-0001", "动身": d(1, 1), "走": "商旅", "到日": d(4, 1)}
    trip = {"来去": [come]}
    fed = lambda n: {"各方": {"qu-guo": {"拨粮": [{"给": "甲", "石": n}]}}}
    _, b = run([trip, fed(90 * MONTHLY * 3)])
    ok("粮发足的一季没有人死", b[1]["各方"]["qu-guo"]["饿死"] + b[1]["各方"]["qu-guo"]["病死"] == 0)
    horned = lambda n, k=3: {"各方": {"qu-guo": {"拨粮": [{"给": "甲", "石": n}], "安置": {"甲": {"食量倍": k}}}}}
    _, b1 = run([trip, horned(90 * MONTHLY * 9)])
    _, b3 = run([trip, horned(90 * MONTHLY * 3)])
    ok("没了牲口的角族，发三份够吃，只发一份就断粮", b1[1]["各方"]["qu-guo"]["饿死"] == 0 and not b1[1]["各方"]["qu-guo"]["报"] and b3[1]["各方"]["qu-guo"]["饿死"] > 0)
    s2, b = run([trip, fed(90 * MONTHLY), None])
    q = b[1]["各方"]["qu-guo"]
    ok("粮断了有人该报，断在五月", q["报"] and q["报"][0]["日"].startswith("T-30.5") and q["报"][0]["该报的"] == "乡老", q["报"][0]["日"] if q["报"] else "")
    dead = sum(x["各方"]["qu-guo"]["饿死"] + x["各方"]["qu-guo"]["病死"] for x in b)
    ok("九十口散在乡里断官粮五个月，死的不多也不是零", .2 < dead < 15, f"{dead:.1f} 口")
    camp = {"各方": {"qu-guo": {"安置": {"乙": {"在": "营"}}}}}
    _, b = run([{"来去": [come | {"名": "乙"}]}, camp])
    ok("聚在营里一粒不发，第三旬起死人", b[1]["各方"]["qu-guo"]["饿死"] > 20, f"一季饿死 {b[1]['各方']['qu-guo']['饿死']:.0f} 口")

    lost = lambda b: sum(x["饿死"] + x["病死"] + x["本国饿死_万"] * 1e4 for x in b["各方"].values())
    move = {"来去": [{"名": "丙", "从": "huan-guo", "到": "chang-cheng", "口": 500, "凭": "自检-T-30-0001", "走": "商旅", "到日": d(2, 5)}, {"名": "丁", "从": "bailu-chuan", "到": "qu-guo", "口": 300, "凭": "自检-T-30-0001", "动身": d(3, 1), "走": "商旅", "到日": d(5, 1)}, {"名": "戊", "从": WALL, "到": "yan-chao", "口": 40, "身": "城民", "凭": "自检-T-30-0001", "动身": d(2, 1), "走": "良马", "到日": d(3, 1)}]}
    s3, b = settle(first, move)
    ok("去长城的 500 口、自长城来的 40 口两边对得上", b["长城"] == {"来": 500, "去": 40, "逃亡": 0} and abs(heads(s3) - heads(first) + 500 - 40 + lost(b)) < 1e-3)
    s4, b4 = settle(s3)
    ok("路上的人过季才到，一口不少", b["路上_口"] == 300 and b4["各方"]["qu-guo"]["来"] == 300 and abs(heads(s4) - heads(s3) + lost(b4)) < 1e-3)
    s5, _ = run([None, None, None, {"各方": {"huan-guo": {"解赋": [{"万两": 11.6, "到日": d(8, 3, -29)}]}}}, None, None, None, None])
    s5a, b8 = run([None, None, None, {"各方": {"huan-guo": {"解赋": [{"万两": 11.6, "到日": d(8, 3, -29)}]}}}])
    ok("押解的银照在途表交给长城，不混进收到比", s5a["银在途"][0]["到日"] == num("T-29.8.3") and s5a["银在途"][0]["赋"] == "北方诸国" and b8[3]["收到比"]["北方诸国"] in (None, 1.0))
    base, _ = run([None] * 8)
    ok("押在路上的银，出门减银，次年到了才销欠", abs(base["各方"]["huan-guo"]["欠解_万两"] - s5["各方"]["huan-guo"]["欠解_万两"] - 11.6) < 1e-6 and abs(base["各方"]["huan-guo"]["银_万两"] - s5["各方"]["huan-guo"]["银_万两"] - 11.6) < 1e-6)
    home = fed(300)
    home["各方"]["qu-guo"]["落户"] = [{"名": "甲", "日": d(6, 1)}]
    s6, _ = run([trip, home])
    ok("落户以后并入人口，不留在来人里", abs(s6["各方"]["qu-guo"]["人口_万"] - first["各方"]["qu-guo"]["人口_万"] - .009) < 1e-9 and not s6["各方"]["qu-guo"]["来人"])
    def stops(f, *w):
        try:
            f()
        except SystemExit as e:
            return all(x in str(e) for x in w)
        return False

    # 验收那一年的五处原错，各复现一遍
    old = {"来去": [{"名": "旧帐", "从": "san-cha-cheng", "到": "qu-guo", "口": 315, "凭": "自检-T-30-0001", "走": "商旅", "到日": d(1, 1)}, {"名": "十一户", "从": "san-cha", "到": "qu-guo", "口": 52, "凭": "自检-T-30-0001", "走": "商旅", "到日": d(1, 30)}],
           "各方": {"qu-guo": {"拨粮": [{"给": "旧帐", "石": 762, "每口月_石": .3}, {"给": "十一户", "石": 124, "起": d(1, 30), "每口月_石": .3}]}}}
    crop = {"各方": {"qu-guo": {"自收": [{"名": x, "起": d(9, 20)} for x in ("旧帐", "十一户")]}}}
    _, no = run([old, None, None, None])
    s7, yes = run([old, None, crop, None])
    no, yes = no[3]["各方"]["qu-guo"], yes[3]["各方"]["qu-guo"]
    ok("食量倍写错就退出", stops(lambda: run([trip, horned(900, 4)]), "食量倍"))
    ok("自收：没填时冬天印断粮并提醒先核，填了就不印假上报", no["报"] and any("自收" in x for x in no["提醒"]) and not yes["报"] and not yes["饿死"], f"到腊月底还有自粮 {sum(x['自粮_石'] for x in s7['各方']['qu-guo']['来人']):.0f} 石")
    ok("自收：到地不满九十日的报错", stops(lambda: run([{"来去": [come | {"到日": d(8, 1)}]}, None, {"各方": {"qu-guo": {"自收": [{"名": "甲", "起": d(9, 20)}]}}}]), "没有自收"))
    s8, _ = run([old])
    ok("来源：三汊来的 367 口，渠加了三汊就减，写地点与写势力一样", s8["账外_口"]["san-cha-cheng"] == first["账外_口"]["san-cha-cheng"] - 367 and s8["各方"]["bailu-chuan"]["人口_万"] == first["各方"]["bailu-chuan"]["人口_万"])
    s9, _ = run([{"来去": [{"名": "川里人", "从": "liang-he-kou", "到": "qu-guo", "口": 367, "凭": "自检-T-30-0001", "走": "商旅", "到日": d(1, 5)}]}])
    ok("来源：写两河口就从白芦川扣 367 口", abs(first["各方"]["bailu-chuan"]["人口_万"] - s9["各方"]["bailu-chuan"]["人口_万"] - .0367) < 1e-9)
    ok("来源：认不出的、两家相争的，都退出", all(stops(lambda: settle(first, {"来去": [come | {"从": x, "到日": d(1, 5)}]}), "认不出") for x in ("san-cha-xx", "cha-he-kou")))
    pay = {"名": "借银", "对方": "qu-guo", "万两": 5}
    take = pay | {"对方": "li-guo"}
    both = lambda p, q: {"各方": {"li-guo": {"另支": p}, "qu-guo": {"另收": q}}}
    ok("另收：不写照在途表入账，写对了一样，写多写少退出并印两个数", settle(first, both([pay], []))[0]["各方"]["qu-guo"]["银_万两"] == settle(first, both([pay], [take]))[0]["各方"]["qu-guo"]["银_万两"] == 425 and stops(lambda: settle(first, both([], [take])), "手填 5", "到的是 0") and stops(lambda: settle(first, both([pay], [take | {"万两": 4}])), "手填 4", "到的是 5"))
    late = both([pay | {"到日": d(4, 9)}], [])
    s11, _ = run([late])
    s10, _ = run([None], s11)
    ok("另收：过季才到的算在途，到了那季自动入账", len(s11["银在途"]) == 1 and not s10["银在途"] and s10["各方"]["qu-guo"]["银_万两"] == 425 and s10["各方"]["li-guo"]["银_万两"] == 85)
    s12, b12 = run([trip, home])
    paid_home = copy.deepcopy(home)
    paid_home["各方"]["qu-guo"]["落户"][0]["安置_每口两"] = 20
    s13, _ = run([trip, paid_home])
    ok("落户：不填安置银就不扣，印出提醒；填了才扣", s12["各方"]["qu-guo"]["银_万两"] == 420 and any("没有扣" in x for x in b12[1]["各方"]["qu-guo"]["提醒"]) and abs(420 - s13["各方"]["qu-guo"]["银_万两"] - 90 * 20 / 12 / 1e4) < 1e-9)
    ask = {"朝廷准": [{"项": "大修", "段": "leng-quan-gu", "万两": 5, "日": "T-30.3.8", "起运": "T-30.2.21", "银到": "T-30.5.24", "凭": "自检-T-30-0001"}],
           "城议准": [{"项": "大修", "段": "leng-quan-gu", "块": 8920, "份额": 1, "日": "T-30.2.1", "凭": "自检-T-30-0002"}]}
    W0, vote = season.opening(), {"城议准": ask["城议准"]}
    silver_of, had = lambda r: r["各方"]["yan-chao"]["银_万两"], lambda w: w["大修"]["余银_万两"].get("leng-quan-gu", 0)

    def year2(plans, r=None, w=None, books=None):
        r, w, out = r or first, w or W0, []
        for k, p in enumerate(plans):
            r, rb, w, wb, _ = join(r, w, p or {}, books[k] if books else None)
            out.append((r, w, rb, wb))
        return out

    flat = year2([None] * 3)
    g5 = year2([ask, None, None])
    ok("大修银：准了就由脚本出晏朝的账，夏季进冷泉谷那一袋", silver_of(flat[0][0]) - silver_of(g5[0][0]) == 5 and had(g5[0][1]) == 0 and had(g5[1][1]) == 5 and not g5[1][0]["银在途"])
    ok("大修银：晏朝另支手填同数放行，差一万退出并印两个数，没准过的退出", all(f(n) for f, n in ((lambda n: join(first, W0, ask | {"各方": {"yan-chao": {"另支": [{"名": "冷泉谷大修银", "对方": WALL, "万两": n}]}}}), 5),)) and stops(lambda: join(first, W0, ask | {"各方": {"yan-chao": {"另支": [{"名": "冷泉谷大修银", "对方": WALL, "万两": 4}]}}}), "手填 4", "是 5") and stops(lambda: join(first, W0, {"各方": {"yan-chao": {"另支": [{"名": "冷泉谷大修银", "对方": WALL, "万两": 5}]}}}), "没有哪条"))
    do = lambda who, nm, how, to=WALL, **k: {"各方": {who: {"银处置": [{"名": nm, "对方": to, "处置": how, "凭": "自检-T-30-0003"} | k]}}}
    crown = lambda how, **k: do("yan-chao", "冷泉谷大修银", how, **k)
    bk, ls, mv8 = (year2([ask, crown(*x[0], **x[1]), None]) for x in ((("退回",), {}), (("丢失",), {}), (("改期",), {"到日": d(8, 1)})))
    ok("大修银处置：退回的回晏朝，丢失的不回，长城那一袋都是空的", had(bk[2][1]) == had(ls[2][1]) == 0 and silver_of(bk[2][0]) == silver_of(flat[2][0]) and silver_of(flat[2][0]) - silver_of(ls[2][0]) == 5)
    ok("大修银处置：改到八月，夏季袋里没有，秋季才有", had(mv8[1][1]) == 0 and mv8[1][2]["在途的银"][0]["到日"] == "T-30.8.1" and had(mv8[2][1]) == 5)
    import season as S9
    nay = {"谁准": "chao-ting", "项": "大修", "段": "leng-quan-gu", "万两": 5, "起运": "T-30.2.21", "银到": "T-30.5.24"}
    old9 = {"id": "自检-T-30-0001", "时": "T-30.2.21", "类": "批文", "在场": ["wen-yan"], "准": [nay | {"过": True}]}
    vote9 = {"id": "自检-T-30-0002", "时": "T-30.2.1", "类": "表决", "准": [{"谁准": "cheng-yi", "项": "大修", "段": "leng-quan-gu", "块": 8920, "份额": 1, "票": {"到会": 16, "赞成": 13}, "过": True}]}
    off9 = S9.Book({"自检-T-30-0002": vote9, "自检-T-30-0003": old9 | {"id": "自检-T-30-0003", "更正": "自检-T-30-0001", "准": [nay | {"过": False}]}})
    off9.fix, off9.old = {"自检-T-30-0001": "自检-T-30-0003"}, {"自检-T-30-0001": old9} | off9
    back9 = join(g5[1][0], g5[1][1], do("yan-chao", "冷泉谷大修银", "追还"), off9)
    end9 = join(back9[0], back9[2], {}, off9)
    ok("大修银到城后撤准：不写处置不给结；追还的五万走在途表回晏朝，两头相抵", stops(lambda: join(g5[1][0], g5[1][1], {}, off9), "留用待补准") and [(y["名"], y["万两"]) for y in back9[0]["银在途"]] == [("冷泉谷大修银追还", 5)] and had(back9[2]) == 0 and silver_of(end9[0]) == silver_of(year2([None] * 4)[3][0]))
    cash = lambda w: w["银_万两"]["现银"] - w["银_万两"]["债"]
    aid3 = {"各方": {"huan-guo": {"另支": [{"名": "助饷", "对方": WALL, "万两": 3, "起运": d(3, 1), "走": "良马"}]}}}
    a3, a0, a9 = year2([aid3, None]), year2([aid3, do("huan-guo", "助饷", "退回")]), year2([aid3, do("huan-guo", "助饷", "改期", 到日=d(7, 9)), None])
    ok("别的银处置走同一条路：桓助饷三万自动入长城现银；退回则桓得回、长城没有；改期则下季才有", abs(cash(a3[1][1]) - cash(flat[1][1]) - 3) < 1e-6 and a0[1][0]["各方"]["huan-guo"]["银_万两"] == flat[1][0]["各方"]["huan-guo"]["银_万两"] and abs(cash(a0[1][1]) - cash(flat[1][1])) < 1e-6 and abs(cash(a9[1][1]) - cash(flat[1][1])) < 1e-6 and abs(cash(a9[2][1]) - cash(flat[2][1]) - 3) < 1e-6)
    med = {"另支": [{"名": "买药", "对方": "qu-guo", "万两": 2, "起运": d(3, 1), "到日": d(4, 20), "走": "商旅"}]}
    m2, m0 = year2([med, None]), year2([med, do(WALL, "买药", "退回", "qu-guo")])
    qu = lambda r: r["各方"]["qu-guo"]["银_万两"]
    ok("长城付出跨季：春季只算在途，夏季自动进渠国，收方不必记", m2[0][2]["在途的银"][0]["到"] == "qu-guo" and qu(m2[0][0]) == qu(flat[0][0]) and abs(qu(m2[1][0]) - qu(flat[1][0]) - 2) < 1e-9 and abs(cash(flat[0][1]) - cash(m2[0][1]) - 2) < 1e-6)
    ok("长城付出退回：两万回到城上，渠国没有", abs(cash(m0[1][1]) - cash(flat[1][1])) < 1e-6 and qu(m0[1][0]) == qu(flat[1][0]))
    five = CAL["归并"]["北方诸国"]
    refuse = {"各方": {i: {"解赋成": 0} for i in five}}
    r5 = year2([None, None, refuse])
    ok("收到：五国拒解，长城秋季自动少收，不用填", r5[2][2]["收到比"]["北方诸国"] == 0 and r5[2][3]["银"]["收细目"].get("北方诸国", 0) == 0 and flat[2][3]["银"]["收细目"]["北方诸国"] > 0)
    at_q3 = lambda p: join(flat[1][0], flat[1][1], p)
    ok("收到：手填与各方实解不同，退出并印两个数，填一半漏一半也算", stops(lambda: at_q3({"收到": {"北方诸国": .5}}), "手填 0.5", "实解 1") and stops(lambda: at_q3(refuse | {"收到": {"北方诸国": 1}}), "手填 1", "实解 0") and stops(lambda: at_q3(refuse | {"收到": {"中原": 1}}), "北方诸国 没有填", "实解 0") and at_q3(refuse | {"收到": {"北方诸国": 0}}))
    slow3 = year2([{"各方": {"yan-chao": {"解赋到日": d(7, 9)}}}, None, None, None])
    flat4 = year2([None] * 4)
    ok("解赋到日：中原春银整笔晚到，春季没有，秋季入账，年底欠解两头都与平年一样", slow3[0][2]["收到比"]["中原"] == 0 and slow3[2][3]["银"]["收细目"].get("补到·晏朝T-30春季赋银".replace("晏朝", F["yan-chao"]["名"]), 0) > 100 and all(abs(slow3[3][0]["各方"][i]["欠解_万两"] - flat4[3][0]["各方"][i]["欠解_万两"]) < 1e-6 for i in IDS) and abs(silver_of(slow3[3][0]) - silver_of(flat4[3][0])) < 1e-6 and abs(sum(slow3[3][1]["银_万两"]["各国旧欠"].values()) - sum(flat4[3][1]["银_万两"]["各国旧欠"].values())) < 1e-6)
    ok("押补银：桓押三万跨季到长城，现银加三、旧欠减三，两头同数", (lambda y: abs(y[3][1]["银_万两"]["各国旧欠"]["北方诸国"] - flat4[3][1]["银_万两"]["各国旧欠"]["北方诸国"] + 3) < 1e-6 and abs(y[3][0]["各方"]["huan-guo"]["欠解_万两"] - flat4[3][0]["各方"]["huan-guo"]["欠解_万两"] + 3) < 1e-6)(year2([{"各方": {"huan-guo": {"解赋": [{"万两": 3, "起运": d(3, 1), "走": "良马"}]}}}, None, None, None])))
    ok("人口：别国去了长城 500 口，长城自动加；手填来不合就退出", join(first, W0, move)[3]["人"]["出入"]["来"] == season.Q["人账"]["平年_每年"]["来"] / 4 + 500 and stops(lambda: join(first, W0, move | {"来": 1000}), "手填「来」1,000"))
    ok("收外来户满三百口，提醒报下津，写明谁担责", any("下津" in x and "芷塘照" in x for x in settle(first, old)[1]["各方"]["qu-guo"]["提醒"]))
    # 手册主笔复跑仍放过的三处
    pv = {"凭": "自检-T-30-0003"}
    give = {"各方": {"huan-guo": {"另支": [{"名": "桓国助大修银", "对方": WALL, "万两": 3}]}}}
    act = lambda how, **k: {"各方": {"huan-guo": {"银处置": [{"名": "桓国助大修银", "对方": WALL, "处置": how} | pv | k]}}}
    y3, z3 = run([give, None, None])
    ok("逾期：桓国三万两没到日子以前，季季印在在途银里", all(b["在途的银"][0]["到日"] == "T-30.11.4" and not b["触线"] for b in z3))
    y4, z4 = settle(y3)
    ok("到了日子没有写处置，照日子入长城的账", not y4["银在途"] and z4["给长城"] == [{"名": "桓国助大修银", "从": "huan-guo", "万两": 3, "到日": "T-30.11.4"}])
    y5, z5 = settle(y3, act("催收"))
    ok("逾期：写了催收，触线报付款方、名、应到日，长城没有这笔", all(x in z5["触线"]["桓"][0] for x in ("桓付", "桓国助大修银", "T-30.11.4")) and not z5["给长城"] and len(y5["银在途"]) == 1)
    ok("逾期：过了一季再催，不给结；一字不写也不给结；没有凭据的处置退出", stops(lambda: settle(y5, act("催收")), "逾期已过一季") and stops(lambda: settle(y5), "催过一季了", "桓国助大修银") and stops(lambda: settle(y3, act("催收", 凭="")), "写得不对"))
    plain5, back5, lost5 = (settle(y5, p)[0] for p in (act("收下"), act("退回"), act("丢失")))
    ok("逾期：退回的银回到桓国，丢失的不回，改期的重等", abs(back5["各方"]["huan-guo"]["银_万两"] - plain5["各方"]["huan-guo"]["银_万两"] - 3) < 1e-9 and abs(lost5["各方"]["huan-guo"]["银_万两"] - plain5["各方"]["huan-guo"]["银_万两"]) < 1e-9 and settle(y5, act("改期", 到日="T-29.5.1"))[0]["银在途"][0]["到日"] == num("T-29.5.1"))
    ok("已经到了的银不能再处置", stops(lambda: settle(y4, act("退回")), "已经到了的不能再处置"))
    owe5 = settle(first, {"各方": {"li-guo": {"另支": [pay | {"到日": d(4, 9)}]}}})[0]
    chase = {"各方": {"li-guo": {"银处置": [{"名": "借银", "对方": "qu-guo", "处置": "催收"} | pv]}}}
    got_it = {"各方": {"qu-guo": {"另收": [take]}}}
    ok("逾期：别国之间也一样，催过一季不写就退出，收方写了另收就算收下", settle(owe5, chase)[1]["触线"]["栎"] and stops(lambda: run([chase, None], owe5), "催过一季了") and run([chase, got_it], owe5)[0]["各方"]["qu-guo"]["银_万两"] == 425)
    ok("人批：同一批换名重来，退出", stops(lambda: settle(first, {"来去": [come, come | {"名": "甲甲"}]}), "同一批人"))
    ok("人批：没有凭据的退出；只差凭据的放行并提醒", stops(lambda: settle(first, {"来去": [{k: v for k, v in come.items() if k != "凭"}]}), "缺 凭") and stops(lambda: settle(first, {"来去": [come | {"凭": "有人说"}]}), "没有凭据") and settle(first, {"来去": [come, come | {"名": "甲甲", "凭": "自检-T-30-0009"}]})[1]["提醒"])

    # 复验人拆台的几处，各复现一遍
    kin = {"来去": [{"名": "投亲", "从": "qu-guo", "到": WALL, "口": 900, "凭": "自检-T-30-0001", "动身": d(3, 1), "走": "商旅", "到日": d(4, 20)}]}
    hurt = {"来去": [{"名": "投亲", "路上死": 7, "日": d(4, 2), "凭": "自检-T-30-0004"}]}
    u1, k1 = settle(first, kin)
    u2, k2 = settle(u1, hurt)
    ok("人在途：春天走 900 口，夏天到长城 893 口，路上死 7 口，都有着落", k1["在途的人"][0]["口"] == 900 and k1["长城"]["来"] == 0 and k2["长城"]["来"] == 893 and not u2["路上"])
    ok("路上死要写凭，写两遍退出", stops(lambda: settle(u1, {"来去": [{"名": "投亲", "路上死": 7, "日": d(4, 2)}]}), "缺 凭") and stops(lambda: settle(u1, {"来去": hurt["来去"] * 2}), "写了两遍"))
    ok("人在途：到的那季又列一遍，退出", stops(lambda: settle(u1, kin), "不在这一季动身") or stops(lambda: settle(u1, kin), "已经用过"))
    run_off = {"名": "逃卒", "从": WALL, "到": "qu-guo", "口": 100, "身": "逃卒", "动身": d(1, 5), "走": "独行", "凭": "自检-T-30-0001"}
    f1 = join(first, W0, {"逃亡": 160, "来去": [run_off]})
    f0 = join(first, W0, {"逃亡": 160})
    ok("逃卒：逃亡 160 里有 100 个去了渠国，长城只扣一回", f1[3]["人"]["出入"]["逃亡"] == 160 and f1[3]["人"]["季末"] == f0[3]["人"]["季末"] and f1[1]["各方"]["qu-guo"]["来"] == 100)
    ok("逃卒：逃亡少于去向里的数，退出；从长城走不写身，退出", stops(lambda: join(first, W0, {"逃亡": 60, "来去": [run_off]}), "手填「逃亡」60") and stops(lambda: settle(first, {"来去": [{k: v for k, v in run_off.items() if k != "身"}]}), "要写「身」"))
    ok("走法：人不写走，退出", stops(lambda: settle(first, {"来去": [{k: v for k, v in come.items() if k != "走"}]}), "没有写走法"))
    grain = {"给": "旧帐", "石": 60}
    down = {"名": "旧帐", "口": 40, "日": d(3, 1)}
    twice = lambda k, x: {"来去": old["来去"], "各方": {"qu-guo": {k: [x, dict(x)]}}}
    ok("重复行：拨粮、落户两行一样的退出，日子写成两种样子也认得", stops(lambda: settle(first, twice("拨粮", grain)), "写了两遍") and stops(lambda: settle(first, {"来去": old["来去"], "各方": {"qu-guo": {"拨粮": [grain, grain | {"起": "T-30.1.1"}]}}}), "写了两遍") and stops(lambda: settle(first, twice("落户", down)), "写了两遍") and settle(first, {"来去": old["来去"], "各方": {"qu-guo": {"拨粮": [grain, grain | {"起": d(2, 1)}]}}}))
    reap = {"各方": {"qu-guo": {"自收": [{"名": "旧帐", "起": d(9, 1)}, {"名": "旧帐", "起": d(9, 5)}]}}}
    ok("自收：同一季同一批写两行，退出", stops(lambda: run([old, None, reap]), "一季只收一回"))
    ok("写了而没有办成的退出：落户日早于到日", stops(lambda: settle(first, {"来去": [come | {"到日": d(3, 28)}], "各方": {"qu-guo": {"落户": [{"名": "甲", "日": d(2, 1)}]}}}), "没有办成"))
    ok("自收：隔季十一日又写一遍，退出；隔满九十日是另一茬", stops(lambda: run([old, None, {"各方": {"qu-guo": {"自收": [{"名": "旧帐", "起": d(9, 20)}]}}}, {"各方": {"qu-guo": {"自收": [{"名": "旧帐", "起": d(10, 1)}]}}}]), "同一茬") and run([old, {"各方": {"qu-guo": {"自收": [{"名": "旧帐", "起": d(6, 1)}]}}}, {"各方": {"qu-guo": {"自收": [{"名": "旧帐", "起": d(9, 1)}]}}}]))
    here = {"名": "旧帐", "从": "san-cha-cheng", "到": "qu-guo", "口": 315, "凭": "自检-T-30-0001", "注": THERE}
    ok("元日前已在的人：不写走法也收，注写错或写了动身就退出", settle(first, {"来去": [here]})[1]["各方"]["qu-guo"]["来"] == 315 and all(stops(lambda: settle(first, {"来去": [here | k]}), "只认") for k in ({"注": "早就在"}, {"动身": d(1, 1)}, {"到日": d(1, 9)})))
    two = [{"万两": 3, "起运": d(1, 1), "走": "良马"}, {"万两": 2, "起运": d(3, 1), "走": "良马"}]
    ok("解赋：两笔不写名，一句话说明；写了名就放行；缺对方也不报乱码", stops(lambda: settle(first, {"各方": {"huan-guo": {"解赋": two}}}), "都要写「名」") and settle(first, {"各方": {"huan-guo": {"解赋": [x | {"名": str(k)} for k, x in enumerate(two)]}}}) and stops(lambda: settle(first, {"各方": {"li-guo": {"另支": [{"名": "借银", "万两": 5}]}}}), "缺 对方"))
    aid = {"各方": {"huan-guo": {"另支": [{"名": "冷泉谷大修银", "对方": WALL, "万两": 3, "起运": d(1, 1), "走": "良马"}]}}}
    ok("银子身份：桓国付的银也叫大修银，进城上现银，不进那一袋", (lambda y: had(y[1][1]) == 0 and abs(cash(y[1][1]) - cash(flat[1][1]) - 3) < 1e-6)(year2([aid, None])))
    ok("银子身份：同名同日起运写两遍，退出；换个起运日是两笔", stops(lambda: settle(first, both([pay, pay], [take])), "写了两遍") and settle(first, both([pay, pay | {"起运": d(1, 9)}], [take, take | {"起运": d(1, 9)}])))
    ok("银子身份：解赋同一笔写两遍，退出", stops(lambda: settle(first, {"各方": {"huan-guo": {"解赋": [{"名": "补", "万两": 3, "到日": d(12, 30)}] * 2}}}), "写了两遍"))
    ok("走法：表里的名 geo.py 都认得", all(m in geo.MODES for k in ("人", "银") for m in R["走法"][k]) and all(R["走法"][k + "缺省"] in R["走法"][k] for k in ("人", "银")))
    ok("走法：不在表里的退出", stops(lambda: settle(first, both([pay | {"走": "车队"}], [])), "不在表里") and stops(lambda: settle(first, {"来去": [come | {"走": "商队"}]}), "不在表里"))
    ok("走法：到日早于路程的退出，人与银一样", stops(lambda: settle(first, {"来去": [come | {"到日": d(1, 2)}]}), "早于路程") and stops(lambda: settle(first, both([pay | {"到日": d(1, 2)}], [take])), "早于路程") and stops(lambda: settle(first, {"各方": {"huan-guo": {"解赋": [{"万两": 3, "到日": d(3, 1)}]}}}), "早于路程"))
    _, shut = run([{"各方": {i: {"解赋成": 0} for i in five}}] * 8)
    ok("触线：五国全抗派，单子顶上五国都有", set(shut[-1]["触线"]) == {F[i]["名"] for i in five} and all("抗派线" in shut[-1]["各方"][i]["触线"] for i in five))
    _, cut = run([trip, fed(90 * MONTHLY)])
    ok("触线：渠国断官粮，单子顶上有渠", cut[1]["触线"] == {"渠": ["来人缺粮·甲"]})
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        show(cut[1])
    ok("触线：印出来在第一行", "来人缺粮·甲" in out.getvalue().splitlines()[0])
    d1, d2 = news_day("song-gang", -30, True), news_day("song-gang", -30)
    ok("白芦川年景到松冈要走路，官路早于商旅", d1 and d2 and (-30, 10, 2) < d1 < d2, f"官路 {d1}，商旅 {d2}")
    ok("同样的决定重跑，结果相同", run([trip, fed(20), None])[1] == run([trip, fed(20), None])[1])
    near_ = lambda m, n: abs(m - n) < 1e-6
    chuan, flat, net, eat = CHUAN, s["各方"][CHUAN]["粮_万石"], LEAN["川里净收"], LEAN["川里口粮"]
    proof = {"凭": "自检-T-30-0001"}

    def lean(y=None, cut="照建议", T=-30, more=None):
        """夏季写年景与出川减，结四季。cut 给 None 就不写。"""
        n = must_cut(YEARS[T]["白芦川收成_平年为100"] / 100 if y is None else y)
        cut = (advise(n) | proof if n else None) if cut == "照建议" else cut
        p = ({} if y is None else {"年景": y}) | ({} if cut is None else {"出川减": cut})
        z, out = run([None, {"各方": {chuan: p} | (more or {})}, None, None], opening() | {"T": T})
        rows = [b["各方"] for b in out]
        return z, out, sum(r[chuan]["收成"] for r in rows), {i: sum(r[i]["买入"] for r in rows) for i in BUYS}, any(r[chuan]["线"] or r[chuan]["本国饿死_万"] for r in rows)
    z82, o82, c82, b82, bad82 = lean(0.82)
    g82 = z82["各方"][chuan]["粮_万石"]
    ok("白芦川年景八成二，口粮不短，存粮同平年", abs(g82 - flat) < 1 and abs(c82 - eat) < 1 and not bad82, f"年底存粮 {g82:.0f}，平年 {flat:.0f}")
    z40, o40, c40, b40, _ = lean(0.40)
    g40 = z40["各方"][chuan]["粮_万石"]
    ok("白芦川年景四成，净进是平年的 0.40 × 净收 ÷ 口粮，存粮往下掉", abs(c40 - 0.40 * net) < 1 and abs(g40 - (flat - eat + 0.40 * net)) < 1, f"净进 {c40:.0f}，年底存粮 {g40:.0f}")
    ok("白芦川丰年不白长存粮", abs(lean(1.05)[0]["各方"][chuan]["粮_万石"] - flat) < 1)
    ok("年景不填，取天时.json 当年的，单子上印出来", "T-25 年景 0.82（没有写，取天时.json 的底稿 0.82，旱" in lean(T=-25)[1][1]["年景"] and "T-30 年景 1.03" in year[1]["年景"], year[1]["年景"])
    ok("年景写成 82，退出并提示 0.82；写负数也退出", stops(lambda: lean(82, None), "要写成 0.82") and stops(lambda: lean(-.5, None), "取 0 至 2") and stops(lambda: run([None, {"各方": {"jun-guo": {"年景": 90}}}]), "要写成 0.9"))
    ok("一年一个年景：秋季改口，退出", stops(lambda: run([None, {"各方": {chuan: {"年景": 1}}}, {"各方": {chuan: {"年景": .9}}}]), "从夏季重结"))
    ok("该减 592 万石：八成二不写出川减，不给结，印建议；八成七与平年不用减，写了反而退出", stops(lambda: lean(0.82, None), "592 万石") and stops(lambda: lean(T=-25, cut=None), "建议写成") and lean(0.87)[3]["jun-guo"] == 190 and stops(lambda: lean(0.87, advise(592) | proof), "撤掉"))
    ok("照建议减 592：全在北运，四国 450 全断，中原自担 142，溟国照买", b82 == {"jun-guo": 0, "shuo-guo": 0, "huan-guo": 0, "cheng-guo": 0, "ming-guo": 240} and any("自担 142" in x for x in o82[1]["各方"][chuan]["提醒"]), b82)
    hand = {"北运": 400, "出海": 100, "上城": 92, "少买": {"jun-guo": 60, "shuo-guo": 40, "huan-guo": 0, "cheng-guo": 0, "ming-guo": 50}} | proof
    z, out, _, b, _ = lean(0.82, hand)
    ok("自定减法：各国少买落到各国，次序不同的提醒", [BUYS[i] - round(b[i], 6) for i in ("jun-guo", "shuo-guo", "huan-guo", "cheng-guo", "ming-guo")] == [60, 40, 0, 0, 50] and all(abs(first["各方"][i]["粮_万石"] - z["各方"][i]["粮_万石"] - hand["少买"][i]) < 1e-6 for i in BUYS) and any("次序不同" in x for x in out[1]["各方"][chuan]["提醒"]))
    ok("中原不另扣：晏朝存粮同平年", abs(z["各方"]["yan-chao"]["粮_万石"] - s["各方"]["yan-chao"]["粮_万石"]) < 1e-6)
    off = lambda **k: lambda: lean(0.82, hand | k)
    ok("对不上的退出：合计不等，四国少买多过北运，溟国多过海上，减得比平年还多，少写一国，没有凭", stops(off(上城=90), "合计 590") and stops(off(少买=hand["少买"] | {"huan-guo": 80, "cheng-guo": 80, "jun-guo": 190, "shuo-guo": 100}), "算在北运里") and stops(off(少买=hand["少买"] | {"ming-guo": 101}), "算在出海里")
       and stops(off(上城=170, 北运=322), "只有 164.5") and stops(off(少买={"jun-guo": 60}), "写齐五国") and stops(off(凭=""), "缺 凭"))
    ok("一笔只记一处：已写少买的国再写负的买粮，退出；写在秋季也退出", stops(lambda: lean(0.82, hand, more={"jun-guo": {"买粮_万石": -60}}), "不要再写负数") and stops(lambda: run([None, None, {"各方": {chuan: {"出川减": hand}}}]), "写在夏季"))
    rs, ws, flat_ws, into = opening(), season.opening(), season.opening(), []
    for p in (None, {"各方": {chuan: {"年景": .82, "出川减": hand}}}, None, None):
        rs, _, ws, wb, _ = join(rs, ws, p or {})
        flat_ws, fb = season.settle(flat_ws, None)
        into.append(fb["粮"]["进"] - wb["粮"]["进"])
    owe = ws["银_万两"]["各国旧欠"]["白芦川"] - flat_ws["银_万两"]["各国旧欠"]["白芦川"], rs["各方"][chuan]["欠解_万两"] - s["各方"][chuan]["欠解_万两"]
    ok("上城少 92，长城秋冬两季少进 92；抵赋的米跟着少，两边的欠解一样多", abs(sum(into) - 92) < 1e-6 and into[:2] == [0, 0] and owe[0] > 1 and abs(owe[0] - owe[1]) < 1e-6, f"少进 {[round(x, 1) for x in into]}，欠解多 {owe[0]:.1f} 万两")
    # 手算一例。上城减 82.25，正好是秋冬进米 164.5 的一半：秋扣 38 余 38，冬扣 44.25 余 44.25
    # 秋又「米到」五成，少解：再少 19，留川仓，到 19。抵赋平年 16 万石值 40 万两，到四分之一，欠 30
    # 冬又「米到」八成，路损：再少 8.85，谁也不欠，到 35.4。抵赋平年值 61.25 万两，只欠出川减的一半，30.625
    # 全年两头各多欠 60.625；川仓多 19；城上另付银 30 与 61.25×0.6＝36.75
    half = advise(592) | {"北运": 509.75, "上城": 82.25} | proof
    def walk(*steps):
        r, w, rows = opening(), season.opening(), []
        for p in steps:
            r, rb, w, wb, _ = join(r, w, p or {})
            rows.append((r, w, wb, rb))
        return rows
    owes = lambda x: (x[0]["各方"][chuan]["欠解_万两"], x[1]["银_万两"]["各国旧欠"]["白芦川"])
    calm = walk(None, None, None, None)
    more = lambda x: tuple(round(m - n, 6) for m, n in zip(owes(x[-1]), owes(calm[-1])))
    stock = lambda x: round(x[-1][0]["各方"][chuan]["粮_万石"] - calm[-1][0]["各方"][chuan]["粮_万石"], 6)
    dry = {"各方": {chuan: {"年景": .82, "出川减": half}}}
    both_ = walk(None, dry, {"米到": .5, "米到缘故": "少解"}, {"米到": .8, "米到缘故": "路损"})
    ok("手算米到叠出川减：秋到 19、冬到 35.4，两头各多欠 60.625，川仓多 19，城上补付银 30 与 36.75", [round(x[2]["粮"]["进"], 6) for x in both_[2:]] == [19, 35.4] and more(both_) == (60.625, 60.625) and stock(both_) == 19
       and [round(x[2]["银"]["支细目"].get("补米银", 0), 6) for x in both_[2:]] == [30, 36.75], (more(both_), stock(both_)))
    ok("平年秋冬各到五成：少解，两头各多欠 50.625，川仓多 82.25；路损，两头都不多欠，川仓不动", (lambda a, b: more(a) == (50.625, 50.625) and stock(a) == 82.25 and more(b) == (0, 0) and stock(b) == 0 and near_(a[-1][1]["粮_万石"], b[-1][1]["粮_万石"]))(
        *[walk(None, None, *[{"米到": .5, "米到缘故": k}] * 2) for k in ("少解", "路损")]))
    ok("两样都有，写各占几成；不写缘故、成数不合、米到是一却写缘故，都退出", more(walk(None, None, {"米到": .5, "米到缘故": {"少解": .3, "路损": .2}}, None)) == (12, 12) and all(stops(lambda p=p: walk(p), w) for p, w in (({"米到": .5}, "没有写「米到缘故」"), ({"米到": .5, "米到缘故": {"少解": .3}}, "要等于一"), ({"米到": .5, "米到缘故": "天灾"}, "只认"), ({"米到缘故": "少解"}, "不写"))))
    for label, p, gap in (("只交五成", {"解赋成": .5}, 1), ("冬季赋银晚到来年", {"解赋到日": "T-29.2.20"}, 1)):
        x = walk(None, None, None, {"各方": {chuan: p}})
        ok(f"白芦川的赋银{label}：抵赋的米不在内，两头欠解一样多", near_(*more(x)) and more(x)[0] > gap, more(x))
    ok("晚到的赋银来年到了，两头又回到平年", (lambda x, y: all(near_(m, n) for m, n in zip(owes(x[-1]), owes(y[-1]))) or [owes(x[-1]), owes(y[-1])])(walk(None, None, {"各方": {chuan: {"解赋到日": "T-30.10.20"}}}, None), calm) is True)
    # 手算补运。秋季平年进 76 万石，「米到」五成，少解 38 留川仓，内抵赋 8 万石值 20 万两，年底两头多欠 20
    # 来年正月起运一半 19：当季进城，销欠 10，抵饷 10。年底多欠 20×(1－补解 0.108－核销 0.063)－10＝6.58
    # 腊月廿八再起运 19：跨年在途，川仓先减，年底还欠着；再下一春到城，留存归零。那年底 6.58×0.829－10＝－4.54518
    calm12, act = walk(*[None] * 12), lambda **k: {"各方": {chuan: k}}
    sack = lambda name, go, n=190000, **k: {"名": name, "石": n, "起运": go} | proof | k
    back = walk(None, None, {"米到": .5, "米到缘故": "少解"}, None, act(补米=[sack("补一", "T-29.1.5")]), None, None, act(补米=[sack("补二", "T-29.12.28")]), None, None, None, None)
    gap2 = lambda x, k: tuple(round(m - n, 5) for m, n in zip(owes(x[k]), owes(calm12[k])))
    barn = lambda x, k: round(x[k][0]["各方"][chuan]["粮_万石"] - calm12[k][0]["各方"][chuan]["粮_万石"], 6)
    ok("手算补运：两头欠解 20、6.58、－4.54518；川仓多 38、19、0；城春季各多进 19", [gap2(back, k) for k in (3, 7, 11)] == [(20, 20), (6.58, 6.58), (-4.54518, -4.54518)] and [barn(back, k) for k in (3, 4, 7)] == [38, 19, 0]
       and [round(back[k][2]["粮"]["进"] - calm12[k][2]["粮"]["进"], 6) for k in (4, 7, 8)] == [19, 0, 19] and near_(back[4][2]["银"]["收细目"]["补米抵饷·补一"], 10) and [x["名"] for x in back[7][0]["粮在途"]] == ["补二"] and back[8][0]["留米"]["万石"] == 0, [gap2(back, k) for k in (3, 7, 11)])
    held = (None, None, {"米到": .5, "米到缘故": "少解"}, None)
    ok("补米多过留存、没有留存、路损的米去补，都退出", stops(lambda: walk(*held, act(补米=[sack("补", "T-29.1.5", 380001)])), "只有 380,000 石") and stops(lambda: walk(act(补米=[sack("补", "T-30.1.5")])), "只有 0 石") and stops(lambda: walk(None, None, {"米到": .5, "米到缘故": "路损"}, act(补米=[sack("补", "T-30.10.5")])), "只有 0 石"))
    ok("同一批写两遍、没有凭、到日早于路程、手填到米，都退出", stops(lambda: walk(*held, act(补米=[sack("补", "T-29.1.5")] * 2)), "写了两遍") and stops(lambda: walk(*held, act(补米=[sack("补", "T-29.1.5", 凭="")])), "缺 凭") and stops(lambda: walk(*held, act(补米=[sack("补", "T-29.1.5", 到日="T-29.1.6")])), "早于路程") and stops(lambda: walk({"到米": []}), "不用手填"))
    fate = lambda how: walk(*held, act(补米=[sack("补", "T-29.3.28", 380000)]), act(粮处置=[{"名": "补", "对方": WALL, "处置": how} | proof | ({"到日": "T-29.8.1"} if how == "改期" else {})]), None, None)
    home, sunk, slow = fate("退回"), fate("丢失"), fate("改期")
    ok("补米在路上出事：退回，米归川仓、欠照旧；丢了，米没了、欠销掉、城不进米；改期，秋天才到", barn(home, 7) == 38 and home[7][0]["留米"] == {"万石": 38, "欠_万两": 20} and barn(sunk, 7) == 0 and gap2(sunk, 7) == (-3.42, -3.42) and gap2(home, 7) == (16.58, 16.58)
       and near_(sunk[5][2]["粮"]["进"], calm12[5][2]["粮"]["进"]) and near_(slow[6][2]["粮"]["进"] - calm12[6][2]["粮"]["进"], 38) and gap2(slow, 7) == (-3.42, -3.42), (gap2(home, 7), gap2(sunk, 7), gap2(slow, 7)))
    # 手算买卖。黎国向渠国买 20 万石，付 50 万两，二月十五起运，路上两个来月，夏季才到
    # 春：渠仓少 20，黎银少 50，两样都在路上。夏：黎仓多 20，渠银多 50。写在渠国的「卖粮」里，结果一样
    deal = {"名": "春籴", "对方": "qu-guo", "万石": 20, "万两": 50, "起运": "T-30.2.15"} | proof
    bought_ = walk({"各方": {"li-guo": {"买粮": [deal]}}}, None, None, None)
    sold_ = walk({"各方": {"qu-guo": {"卖粮": [deal | {"对方": "li-guo"}]}}}, None, None, None)
    delta = lambda x, k, i: tuple(round(x[k][0]["各方"][i][c] - calm12[k][0]["各方"][i][c], 6) for c in ("粮_万石", "银_万两"))
    two = lambda k: [delta(bought_, k, i) for i in ("qu-guo", "li-guo")]
    ok("手算买粮：春渠少二十万石、黎少五十万两；夏黎多二十万石、渠多五十万两；写在哪一头都一样", two(0) == [(-20, 0), (0, -50)] and two(1) == two(3) == [(-20, 50), (20, -50)] and all(delta(bought_, k, i) == delta(sold_, k, i) for k in range(4) for i in IDS), (two(0), two(1)))
    # 白芦川卖给长城 10 万石，25 万两：川仓少 10、川银多 25，城进米多 10、净债多 25
    town = walk({"各方": {chuan: {"卖粮": [{"名": "春粜", "对方": WALL, "万石": 10, "万两": 25} | proof]}}}, None, None, None)
    ok("手算卖给长城：川仓少十万石、银多二十五万两，城多进十万石、净债多二十五万两", delta(town, 3, chuan) == (-10, 25) and near_(town[0][2]["粮"]["进"] - calm12[0][2]["粮"]["进"], 10) and near_(town[3][2]["银"]["净债"] - calm12[3][2]["银"]["净债"], 25) and near_(town[3][2]["银"]["净债"], town[3][2]["银"]["权责净债"]) and more(town) == (0, 0))
    abroad = walk({"各方": {"qu-guo": {"卖粮": [{"名": "海粜", "对方": AWAY, "说明": "无灯湾散商", "万石": 3, "万两": 6}]}}})
    ok("册外：粮少三万石、银多六万两，单子印册外", delta(abroad, 0, "qu-guo") == (-3, 6) and any(x.startswith("册外") and "无灯湾散商" in x for x in abroad[0][3]["各方"]["qu-guo"]["提醒"]))
    trade = lambda i, what, g: lambda: settle(first, {"各方": {i: {what: [g]}}})
    ok("两头都写、没写说明、对方没有粮账、向长城买、仓里不够，都退出", stops(lambda: settle(first, {"各方": {"li-guo": {"买粮": [deal]}, "qu-guo": {"卖粮": [deal | {"对方": "li-guo", "名": "另名"}]}}}), "两头都写了") and stops(trade("qu-guo", "卖粮", {"名": "x", "对方": AWAY, "万石": 3, "万两": 6}), "缺 说明")
       and stops(trade("li-guo", "卖粮", deal | {"对方": "san-cha-cheng"}), "没有粮账") and stops(trade("jun-guo", "买粮", deal | {"对方": WALL}), "不外卖") and stops(trade("li-guo", "卖粮", deal | {"万石": 99999}), "发不出"))
    # 一笔写成两笔
    L_, Q_ = "li-guo", "qu-guo"
    side = lambda i, **k: {"各方": {i: k}}
    other_ = {"凭": "自检-T-30-0002", "另一笔": "夏天又籴了一船"}
    later = lambda **k: deal | {"对方": L_, "名": "夏粜", "起运": "T-30.4.20"} | k
    ok("同两方同数：隔季由另一头换名再写，退出；写「另一笔」用旧凭据，也退出；换一条凭据才放行", all(stops(lambda k=k: walk(side(L_, 买粮=[deal]), side(Q_, 卖粮=[later(**k)])), "同一笔写了两回") for k in ({}, {"另一笔": "又一船"}, {"凭": "自检-T-30-0002"}))
       and delta(walk(side(L_, 买粮=[deal]), side(Q_, 卖粮=[later(**other_)]), None), 2, L_) == (40, -100))
    ok("同季换名两笔同数、又在册外写同数，退出；数不同的放行；隔满一年的放行", stops(lambda: walk(side(L_, 买粮=[deal, deal | {"名": "二籴"}])), "同一笔写了两回") and stops(lambda: walk({"各方": {L_: {"买粮": [deal]}, Q_: {"卖粮": [{"名": "粜", "对方": AWAY, "说明": "黎国粮商", "万石": 20, "万两": 50}]}}}), "同一笔写了两回")
       and bool(walk(side(L_, 买粮=[deal]), side(L_, 买粮=[deal | {"名": "夏籴", "万石": 21, "万两": 51, "起运": "T-30.4.20"}]))) and bool(walk(side(L_, 买粮=[deal]), None, None, None, side(L_, 买粮=[deal | {"起运": "T-29.2.15"}]))))
    pay_ = {"名": "籴粮银", "对方": Q_, "万两": 50, "起运": "T-30.2.15"}
    town_ = side(Q_, 卖粮=[deal | {"对方": WALL}])
    ok("粮款又写进另支，同季、隔季、先付后买都退出；写明另一笔放行；长城的另支一样", stops(lambda: walk({"各方": {L_: {"买粮": [deal], "另支": [pay_]}}}), "同一笔写了两回") and stops(lambda: walk(side(L_, 买粮=[deal]), side(L_, 另支=[pay_ | {"起运": "T-30.4.5"}])), "同一笔写了两回")
       and stops(lambda: walk(side(L_, 另支=[pay_]), side(L_, 买粮=[deal | {"起运": "T-30.4.5"}])), "同一笔写了两回") and delta(walk({"各方": {L_: {"买粮": [deal], "另支": [pay_ | other_]}}}), 0, L_) == (0, -100) and stops(lambda: walk(town_ | {"另支": [pay_ | {"走": "商旅"}]}), "同一笔写了两回") and bool(walk(town_ | {"另支": [pay_ | other_ | {"走": "商旅"}]})))
    ok("「粮款·」开头的另支、粮款的「银处置」退回，都退出；在册买卖没有凭，退出", stops(lambda: walk(side(L_, 另支=[pay_ | {"名": "粮款·春籴"}])), "留给脚本") and stops(lambda: walk(town_ | {"另支": [pay_ | {"名": "粮款·春籴"}]}), "留给脚本") and stops(lambda: walk(side(L_, 买粮=[deal]), side(L_, 银处置=[{"名": "粮款·春籴", "对方": Q_, "处置": "退回"} | proof])), "不在「银处置」另写")
       and stops(lambda: walk(side(L_, 买粮=[{k: v for k, v in deal.items() if k != "凭"}])), "缺 凭"))
    # 手算粮出事。黎买渠 20 万石、50 万两，春季粮款都在路上。夏季渠把粮退回，扣三成：15 当季回黎，35 到渠
    # 渠仓不动，银多 35；黎仓不动，银少 35。款先到、粮后丢，全退：渠起运还 50，两国银都不动，渠仓少 20
    mishap = lambda how, sum_, g=deal, to=L_, buyer=L_: walk(side(buyer, 买粮=[g]) if buyer != WALL else side(Q_, 卖粮=[g]), side(Q_, 粮处置=[{"名": g["名"], "对方": to, "处置": how} | proof | ({} if sum_ is None else {"款": sum_})]), None, None)
    part, early = mishap("退回", .3), mishap("丢失", "退款", deal | {"起运": "T-30.1.5", "到日": "T-30.4.20"})
    kept_ = mishap("丢失", "照付")
    ok("手算粮出事：退回扣三成，黎少三十五万两、渠多三十五万两；款到粮丢全退，两国银不动、渠仓少二十万石；照付，款归渠", [delta(part, 3, i) for i in (Q_, L_)] == [(0, 35), (0, -35)] and delta(early, 0, Q_) == (-20, 50) and [delta(early, 3, i) for i in (Q_, L_)] == [(-20, 0), (0, 0)] and [delta(kept_, 3, i) for i in (Q_, L_)] == [(-20, 50), (0, -50)],
       [delta(x, 3, i) for x in (part, early, kept_) for i in (Q_, L_)])
    lorry = deal | {"对方": WALL, "起运": "T-30.3.20"}
    wreck = mishap("丢失", .4, lorry, WALL, WALL)
    ok("卖给长城的粮丢了，扣四成：城上净多花三十，渠得三十", delta(wreck, 3, Q_) == (-20, 30) and near_(wreck[3][2]["银"]["净债"] - calm12[3][2]["银"]["净债"], 30) and near_(wreck[3][2]["银"]["净债"], wreck[3][2]["银"]["权责净债"]), delta(wreck, 3, Q_))
    ok("粮退回或丢了，没写款怎么办，不给结；款写得不对、改期写了款，退出", all(stops(lambda h=h: mishap(h, None), "怎么办没有写明") for h in ("退回", "丢失")) and stops(lambda: mishap("丢失", 30), "怎么办没有写明") and stops(lambda: walk(side(L_, 买粮=[deal]), side(Q_, 粮处置=[{"名": "春籴", "对方": L_, "处置": "改期", "到日": "T-30.8.1", "款": "照付"} | proof])), "只是改期"))
    robbed = {"各方": {L_: {"银处置": [{"名": "粮款·慢籴", "对方": Q_, "处置": "丢失"} | proof]}}}
    slow_ = deal | {"名": "慢籴", "到日": "T-30.8.1"}
    ok("粮款自己先丢了，粮再出事，没有款可退", stops(lambda: walk(side(L_, 买粮=[slow_]), robbed, side(Q_, 粮处置=[{"名": "慢籴", "对方": L_, "处置": "丢失", "款": "退款"} | proof])), "没有款可退"))
    refund = lambda n, **k: {"名": "退银", "对方": L_, "万两": n} | k
    spoil = lambda sum_, **k: {"粮处置": [{"名": "春籴", "对方": L_, "处置": "退回", "款": sum_} | proof], **k}
    early_ = deal | {"起运": "T-30.1.5", "到日": "T-30.4.20"}
    ok("退了款又写同额另支：款在路上、已到，同季、下季，都退出；扣三成的按实退十五万比；写明另一笔放行", all(stops(lambda g=g, c=c, n=n: walk(side(L_, 买粮=[g]), side(Q_, **spoil(c, 另支=[refund(n)]))), "退款已由「款」得出") and stops(lambda g=g, c=c, n=n: walk(side(L_, 买粮=[g]), side(Q_, **spoil(c)), side(Q_, 另支=[refund(n)])), "退款已由「款」得出") for g in (deal, early_) for c, n in (("退款", 50), (.3, 15)))
       and bool(walk(side(L_, 买粮=[deal]), side(Q_, **spoil(.3, 另支=[refund(50)])))) and bool(walk(side(L_, 买粮=[deal]), side(Q_, **spoil("退款", 另支=[refund(50, **other_)])))))
    longer = deal | {"起运": "T-30.1.5", "到日": "T-30.8.1"}
    ok("先写另支退银，下季又写退款，退出", stops(lambda: walk(side(L_, 买粮=[longer]), side(Q_, 另支=[refund(50)]), side(Q_, **spoil("退款"))), "同一笔写了两回"))
    ok("写了退款，又写粮款的银处置，报错说明已由「款」得出", stops(lambda: walk(side(L_, 买粮=[deal]), {"各方": {Q_: spoil("退款"), L_: {"银处置": [{"名": "粮款·春籴", "对方": Q_, "处置": "丢失"} | proof]}}}), "不必另写"))
    loose = settle(first, {"各方": {"jun-guo": {"买粮_万石": 9}}})[1]["各方"]["jun-guo"]
    ok("旧栏没有对方，照算并提醒", near_(loose["买入"], 9) and any("没有写对方" in x for x in loose["提醒"]))
    ok("上城少的米不许手填", stops(lambda: join(opening(), season.opening(), {"上城少_万石": 1}), "不用手填"))
    ok("年景四成：出川两千零六十四万五千石全断，五国只剩溟国向沿海买的九十", abs(must_cut(.4) - 2064.5) < 1e-6 and sum(b40.values()) == 90 and any("口粮也短了" in x for x in o40[1]["各方"][chuan]["提醒"]))
    ok("见底的年景与两个数相合", abs(LEAN["口粮见底的年景"] / 100 - eat / net) < 0.001)
    print("\n" + ("全部通过" if not bad else f"{len(bad)} 项不符"))
    return not bad


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for flag in ("--新", "--平年", "--自检"):
        ap.add_argument(flag, action="store_true")
    for flag in ("--状态", "--决定", "--存", "--规矩", "--年景"):
        ap.add_argument(flag)
    ap.add_argument("--年", type=int, default=-30)
    o = vars(ap.parse_args())
    if o["自检"]:
        sys.exit(not check())
    if o["规矩"]:
        if o["规矩"] not in R["各方"]:
            raise SystemExit("没有这一方。可用：" + "、".join(R["各方"]))
        g = R["各方"][o["规矩"]]
        print(f"每户每月 {R['流民']['每户每月_石']} 石。" + R["上报"]["规矩"] + "。" + R["上报"]["报不报"])
        for k, v in g.items():
            print(f"{k}：{' → '.join(name(x) for x in v) if isinstance(v, list) else v}")
        rule = R["收外来户"]
        print(f"收外来户：{rule['规矩']}。{rule['担责']}")
        sys.exit(0)
    if o["年景"]:
        for who, x in (("朝廷", True), ("旁人", False)):
            d = news_day(o["年景"], o["年"], x)
            print(f"{who}：" + (f"T{d[0]:+d}.{d[1]}.{d[2]}" if d else "走不通"))
        sys.exit(0)
    if o["平年"]:
        for b in run([None] * 4)[1]:
            show(b)
        sys.exit(0)
    read = lambda f: json.loads(Path(f).read_text(encoding="utf-8"))
    s = read(o["状态"]) if o["状态"] else opening()
    if not o["新"]:
        s, b = settle(s, read(o["决定"]) if o["决定"] else None)
        show(b)
        c = b["长城"]
        if o["存"] and (b["给长城"] or b["到米"] or any(c.values()) or any(v not in (None, 1.0) for v in b["收到比"].values())):
            raise SystemExit("这一季有进出长城的银或人，单跑算不全，没有存。走 brief.py --结季")
    if o["存"]:
        Path(o["存"]).write_text(json.dumps(s, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("已写", o["存"])
