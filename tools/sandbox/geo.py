#!/usr/bin/env python3
"""查路程、算海运、画舆图。只用标准库。数据在 world/沙盘/数据/地点.json 与 道路.json。

  python3 tools/sandbox/geo.py --from 中城 --to 王都                列出各类走法的里程与日数
  python3 tools/sandbox/geo.py --from 石码头 --to 西码头 --by 砖船   只看一种走法，附沿途
  python3 tools/sandbox/geo.py --from 王都 --to 古渡 --by 商旅 --month 5   五月动身，水陆海都可换
  python3 tools/sandbox/geo.py --from 中城 --to 古渡 --by 商队 --no-wall    假如城墙不挡路
  python3 tools/sandbox/geo.py --from 中城 --to 王都 --by 商旅 --depart T-30.4.24   照沿途旬天气逐日折算，哪天到
  python3 tools/sandbox/geo.py --list 白芦川     按名称、归属或类别查地点
  python3 tools/sandbox/geo.py --sea             一年海运能救多少人、送多少粮
  python3 tools/sandbox/geo.py --check           核对坐标、里程与锚点
  python3 tools/sandbox/geo.py --map             重画 world/沙盘/图/舆图.svg
"""
import argparse
import heapq
import json
import sys
from math import atan2, cos, degrees, hypot, pi, sin
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "world/沙盘/数据"
SVG = ROOT / "world/沙盘/图/舆图.svg"
SPOTS = ROOT / "world/沙盘/图/舆图点.json"  # 网站的地图照它放按钮
DOTS = {}
load = lambda n: json.loads((DATA / f"{n}.json").read_text(encoding="utf-8"))
GEO, WAY, ANCHOR = load("地点"), load("道路"), load("锚点")
P = {p["id"]: p for p in GEO["地点"]}
L = {x["id"]: x for x in GEO["线"]}
SEA = WAY["海运"]
SKY = {}
go = lambda k: ANCHOR["行程"][k]["值"]

# 各种走法在各类路上的日行公里。没写的路走不了
LAND = ("官道", "大路", "牧道")
flat = lambda v, **k: {**{r: v for r in LAND}, **k}
MODES = {
    "急递": {"官道": go("军报急递")},
    "批文": {"官道": go("寻常批文")},
    "良马": flat(go("良马沿城"), 山道=40),
    "商队": flat(go("商队"), 山道=12),
    "军队": flat(go("军队")),
    "牛群": flat(go("牛群单程") / 40),
    "举族迁徙": flat(go("举族迁徙")),
    "独行": flat(30, 山道=20, 小道=15),
    "砖船": {"河": (45, 25), "渠": (45, 25)},
    "剑仙借风": {r: go_ for r, go_ in zip((*LAND, "山道", "小道", "越墙", "河", "渠", "湖"),
                                     [ANCHOR["能量"]["借风一日"]["值"]] * 9)},
}
# 商旅随处换乘。河船顺水 60、逆水 25，海船看风，每换一次车船耽搁两日
MODES["商旅"] = {**MODES["商队"], "河": (60, 25), "渠": (45, 25), "湖": (50, 50), "海": "风"}
NOTE = {"急递": "沿驿路换马", "剑仙借风": "只算好天，坏天不如骑马", "砖船": "空船顺水 45，重船逆水 25", "商旅": "车船海船可换"}
SWAP = 2


def find(name):
    for p in P.values():
        if name in (p["id"], p["名"]) or name in p.get("别称", {}).values():
            return p["id"]
    sys.exit(f"没有这个地方：{name}。可用 --list 查")


def speed(edge, mode, down, month):
    s = MODES[mode].get(edge["方式"])
    if s is None:
        return None
    if mode == "砖船" and edge.get("砖船不通"):
        return None
    if month and "可行月" in edge and month not in edge["可行月"]:
        return None
    if s == "风":
        k = SEA["日行_km"]
        if not month:
            return k["顺风"]
        good, bad = (edge["顺月"], edge["返月"]) if down else (edge["返月"], edge["顺月"])
        return k["顺风"] if month in good else k["逆风"] if month in bad else k["风平"]
    return s[0 if down else 1] if isinstance(s, tuple) else s


def route(a, b, mode, month=None, no_wall=False):
    """最快的一条路。返回 (日数, 公里, [地点 id], [方式])；走不通返回 None。"""
    nbr = {}
    for e in WAY["路"]:
        if no_wall and e["方式"] == "越墙":
            e = e | {"方式": "牧道"}
        for u, v, down in ((e["起"], e["止"], True), (e["止"], e["起"], False)):
            s = speed(e, mode, down, month)
            if s:
                kind = "陆" if e["方式"] in (*LAND, "山道", "小道", "越墙") else e["方式"].replace("渠", "河")
                nbr.setdefault(u, []).append((v, e["公里"] / s, e["公里"], kind, e["方式"]))
    heap, done = [(0, 0, a, "", (a,), ())], set()
    while heap:
        t, km, u, kind, path, ways = heapq.heappop(heap)
        if u == b:
            return t, km, path, ways
        if (u, kind) in done:
            continue
        done.add((u, kind))
        for v, dt, d, k, w in nbr.get(u, []):
            wait = SWAP if mode == "商旅" and kind and k != kind else 0
            heapq.heappush(heap, (t + dt + wait, km + d, v, k, path + (v,), ways + (w,)))


def weather(edge, km, mode, day):
    """这一段走到第 km 公里处、day 那天的折数。day 为 (T, 月, 日)。km 从「起」端数。"""
    if not SKY:
        SKY.update(load("天时")["旬天气"])
    zone = edge["天气区"]
    for z, n in edge.get("天气分段", ()):
        zone = z
        if km < n:
            break
        km -= n
    line = SKY["逐年"][zone].get(str(day[0]), "")
    kind = line[(day[1] - 1) * 3 + (day[2] - 1) // 10] if line else "平"
    if kind in edge.get("不计", ()):
        kind = "平"
    k = SKY["天气"][kind]
    if mode in ("羽信", "剑仙借风"):
        return k.get("羽信与借风", 1.0), kind, zone
    if edge["方式"] in ("河", "渠", "湖", "海"):
        return k["水行"]["黑角" if edge.get("绕角") else edge["方式"].replace("渠", "河")], kind, zone
    return k["行军"], kind, zone


def trek(a, b, mode, start, no_wall=False):
    """start 那天动身，照沿途旬天气逐日走。start 为 (T, 月, 日)，动身当天算一个走路的日子。

    返回 (日数, 到达的 (T, 月, 日), 逐旬账)。日数进成整日，到达日为动身日加日数。
    路线按晴天最快的选。一天里跨过两段，余下的时辰在下一段接着走。换车船的两日不折。
    """
    r = route(a, b, "良马" if mode == "羽信" else mode, start[1], no_wall)
    if not r:
        return None
    legs, last = [], ""
    for u, v, w in zip(r[2], r[2][1:], r[3]):
        fit = []
        for e in WAY["路"]:
            if no_wall and e["方式"] == "越墙":     # 与 route 同样改名，才认得出同一段
                e = e | {"方式": "牧道"}
            if e["方式"] != w or {u, v} != {e["起"], e["止"]}:
                continue
            down = e["起"] == u
            s = 200 if mode == "羽信" else speed(e, mode, down, start[1])
            if s:
                fit.append((e["公里"] / s, e, down, s))
        _, e, down, s = min(fit, key=lambda x: x[0])
        kind = "陆" if w in (*LAND, "山道", "小道", "越墙") else w.replace("渠", "河")
        legs.append((e, down, s, SWAP if mode == "商旅" and last and kind != last else 0))
        last = kind
    n0 = start[0] * 360 + (start[1] - 1) * 30 + start[2] - 1
    date = lambda n: (n // 360, n % 360 // 30 + 1, n % 30 + 1)
    n, left, log = n0, 1.0, []          # left 是当天还剩几成
    for e, down, s, wait in legs:
        while wait > 1e-9:
            use = min(wait, left)
            wait, left = wait - use, left - use
            if left < 1e-9:
                n, left = n + 1, 1.0
        edges, acc = [], 0
        for _, k in e.get("天气分段", ())[:-1]:
            acc += k
            edges.append(acc)
        km = 0.0
        while km < e["公里"] - 1e-6:
            at = km + 1e-6 if down else e["公里"] - km - 1e-6
            f, kind, zone = weather(e, at, mode, date(n))
            marks = [m if down else e["公里"] - m for m in edges] + [e["公里"]]
            goal = min(m for m in marks if m > km + 1e-6)       # 到分段处换区再算
            use = min(left, (goal - km) / (s * f)) if f else left
            km, left = km + use * s * f, left - use
            xun = date(n)[:2] + ((date(n)[2] - 1) // 10,)
            if log and log[-1][:3] == [xun, zone, kind]:
                log[-1][3] += use
                log[-1][4] += use * s * f
            else:
                log.append([xun, zone, kind, use, use * s * f])
            if left < 1e-9:
                n, left = n + 1, 1.0
            if n - n0 > 3600:
                return None
    days = n - n0 + (left < 1 - 1e-9)
    return days, date(n0 + days), log


def show(a, b, by, month, no_wall):
    print(f"{P[a]['名']} 到 {P[b]['名']}，直线 {hypot(P[a]['x'] - P[b]['x'], P[a]['y'] - P[b]['y']):,.0f} 公里")
    for m in [by] if by else MODES:
        r = route(a, b, m, month, no_wall)
        if not r:
            print(f"  {m:　<5} 走不通")
            continue
        t, km, path, ways = r
        print(f"  {m:　<5} {km:>6,.0f} 公里 {t:>7.1f} 日  {NOTE.get(m, '')}")
        if by:
            print("  " + P[a]["名"] + "".join(f" —{w}→ {P[i]['名']}" for i, w in zip(path[1:], ways)))


def sea():
    s, y = SEA, SEA["短驳"]
    kinds = sorted(s["船"], key=lambda x: -x["载客_人"])
    ships = {x["等"]: x["人族_艘"] + x["东海商盟_艘"] for x in kinds}
    days, trips = y["好天_日"], y["好天_日"] // y["一个来回_日"]
    seat = sum(ships[x["等"]] * x["载客_人"] for x in kinds)
    passes = s["黑角"]["每潮可过_艘"] * days
    berth, shore = (sum(s[k].values()) * days for k in ("北岸泊位每日卸得下_人", "北岸岸上每日接得住_人"))
    ration = s["新到者头年口粮_kg"] / 1000
    print(f"海船 {ships}，一趟满载 {seat / 1e4:.1f} 万人")
    print(f"短驳一季至多 {trips} 个来回，黑角一季北上可过 {passes:,} 船次，泊位卸得下 {berth / 1e4:.0f} 万人，岸上眼下接得住 {shore / 1e4:.0f} 万人")
    out = {}
    for name, k in s["动员比例"].items():
        left, people, food = passes, 0, 0
        for x in kinds:                 # 潮口有限，先放大船
            n = min(left, ships[x["等"]] * k * trips)
            left, people, food = left - n, people + n * x["载客_人"], food + n * x["载货_吨"]
        far, near = seat * k / 1e4, min(people, berth) / 1e4
        food = min(food, s["北岸每日可发粮_吨"] * days) / 1e4
        out[name] = (far, near, food)
        print(f"  {name}：长线 {far:.1f} 万人；短驳船只与潮口至多 {near:.0f} 万人，现有棚粥只接得住 {min(near, shore / 1e4):.0f} 万人；"
              f"若改运粮 {food:.0f} 万吨，够 {food / ration:.0f} 万人吃一年")
    w = s["运兵"]
    mine = sum(x["东海商盟_艘"] * x["载客_人"] for x in kinds)
    count, per = sum(x["东海商盟_艘"] for x in kinds), s["黑角"]["每潮可过_艘"]
    for name, k in (("商盟肯出的船", w["东海商盟肯出船_成"]), ("商盟全部海船", 1)):
        print(f"  运兵，{name}：{count * k:.0f} 艘，步卒 {mine * k / w['一卒占客位'] / 1e4:.1f} 万，过黑角 {count * k / per:.0f} 日，"
              f"每日到岸约 {mine / count * per / w['一卒占客位']:,.0f} 人")
    print(f"  三十万头牛要 {30 * w['一牛占客位']} 万客位，合全天下海船 {30e4 * w['一牛占客位'] / seat:.0f} 趟")
    return out


def check():
    bad = []

    def ok(name, cond, note=""):
        print(f"[{'通过' if cond else '不符'}] {name}{'：' + note if note else ''}")
        if not cond:
            bad.append(name)
    g = lambda k: ANCHOR["地理"][k]["值"]
    deg = ANCHOR["星球"]["一度纬度"]["值"]
    near = lambda n, a, b, tol=.03: ok(n, abs(a - b) <= tol * abs(b), f"{a:,.0f}，锚点 {b:,.0f}")
    for i, k in (("wang-du", "王都"), ("san-cha", "大河中段")):
        ok(f"{P[i]['名']}纬度", abs(8 + P[i]["y"] / deg - g(k + "纬度")) < .05)
    c, r = L["tian-jing-hu"]["点"][0], L["tian-jing-hu"]["半轴"]
    ok("天镜湖纬度", abs(8 + c[1] / deg - g("天镜湖纬度")) < .05)
    near("湖面", pi * r[0] * r[1], ANCHOR["天镜湖"]["面积"]["值"], .01)
    coast = L["da-lu"]["点"]
    area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(coast, coast[1:] + coast[:1]))) / 2
    near("大陆面积（km2）", area, g("大陆面积") * 1e8, .03)
    inner = [p for p in P.values() if p["类"] not in ("港", "海角", "湾", "奇象")]
    ok("地点都在岸上", all(inside(p["x"], p["y"], coast) for p in inner), "、".join(p["名"] for p in inner if not inside(p["x"], p["y"], coast)))
    off = [e["起"] + "/" + e["止"] for e in WAY["路"] if e["公里"] < .97 * hypot(P[e["起"]]["x"] - P[e["止"]]["x"], P[e["起"]]["y"] - P[e["止"]]["y"])]
    ok("路程不短于直线", not off, "、".join(off))
    ok("路的两端都有其地", all(e["起"] in P and e["止"] in P for e in WAY["路"]))
    wall = L["chang-cheng"]["点"]
    near("山口宽", wall[-1][0] - wall[0][0], g("山口宽"))
    f = lambda a, b, m, i=0, **k: route(find(a), find(b), m, **k)[i]
    near("中城到王都", f("中城", "王都", "商队", 1), g("王都至长城"), .04)
    near("旧商道到天镜湖", f("中城", "古渡", "商队", 1, no_wall=True), g("长城至天镜湖"), .05)
    near("沿城路", f("东岭头", "鹰背崖", "良马", 1), go("沿城路长"), .01)
    near("东岭头到海港", f("东岭头", "东角", "独行", 1), g("东岭至海港"), .05)
    near("牧地到川", f("长草滩", "石板桥", "牛群", 1, no_wall=True), go("牛群单程"), .05)
    near("石场水路到东码头", f("石码头", "东码头", "砖船", 1), 500)
    near("旧县到上篱", f("旧县", "上篱", "独行", 1), 40)
    near("石码头到分船口", f("石码头", "分船口", "砖船", 1), 350)
    near("分船口到东码头", f("分船口", "东码头", "砖船", 1), 150)
    near("分船口到西码头", f("分船口", "西码头", "砖船", 1), 175)
    ok("城墙隔断大队陆路", route(find("中城"), find("谷口城"), "商队") is None)
    seen, todo = set(), ["zhong-cheng"]
    while todo:
        u = todo.pop()
        if u not in seen:
            seen.add(u)
            todo += [e["止"] if e["起"] == u else e["起"] for e in WAY["路"] if u in (e["起"], e["止"])]
    ok("各处都有路可到", seen == set(P), "、".join(P[i]["名"] for i in set(P) - seen))
    ok("每段每处都有天气区", all("天气区" in x for x in (*WAY["路"], *P.values())))
    ok("天气分段合得上里程", all(sum(k for _, k in e["天气分段"]) == e["公里"] for e in WAY["路"] if "天气分段" in e))
    t = trek(find("中城"), find("王都"), "商旅", (-30, 4, 24))
    ok("自检例：四月廿四中城寄王都的信", t[:2] == (88, (-30, 7, 22)), f"{t[0]} 日，T{t[1][0]}.{t[1][1]}.{t[1][2]} 到")
    for name, month, want in (("二月初一，全程足数", 2, (9, (-30, 2, 10))), ("六月初一，头十日连雨", 6, (12, (-30, 6, 13)))):
        t = trek(find("西城"), find("长草滩"), "良马", (-30, month, 1), True)
        ok(f"自检例：西城墙南到长草滩，良马，{name}", t and t[:2] == want, f"{t[0]} 日" if t else "走不通")
    ok("名称不重", len({p["名"] for p in P.values()}) == len(P))
    if bad:
        sys.exit("不符：" + "、".join(bad))


def inside(x, y, poly):
    hit = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


# ---------------------------------------------------------------- 舆图

INK, SOFT, WATER, SEAL, PAPER = "#2f2a24", "#7b7061", "#5f7f86", "#9c3b2c", "#f1e8d6"
FONT = "'Songti SC','Noto Serif CJK SC','Source Han Serif SC',SimSun,serif"
KAI = "'Kaiti SC',STKaiti,KaiTi,'Songti SC',serif"


def smooth(pts, cut=.16):
    """削去折角，首尾不动。"""
    for _ in range(2):
        mid = [(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k) for a, b in zip(pts, pts[1:]) for k in (cut, 1 - cut)]
        pts = [pts[0], *mid[1:-1], pts[-1]]
    return pts


def wobble(pts, amp, seed, closed=False, rounds=4):
    """中点位移，把几个控制点化成自然的岸线与河弯。控制点本身不动。"""
    r = Random(seed)
    pts = [tuple(p) for p in pts] + ([tuple(pts[0])] if closed else [])
    for _ in range(rounds):
        out = [pts[0]]
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            d, k = hypot(x2 - x1, y2 - y1), r.uniform(-amp, amp)
            out += [((x1 + x2) / 2 - (y2 - y1) * k, (y1 + y2) / 2 + (x2 - x1) * k), (x2, y2)]
        pts = out
    return pts


class Panel:
    def __init__(self, pid, x0, y0, w, h, west, north, scale):
        self.id, self.x0, self.y0, self.w, self.h = pid, x0, y0, w, h
        self.west, self.north, self.k = west, north, scale
        self.out, self.busy, self.labels = [], [], []

    def at(self, x, y):
        return self.x0 + (x - self.west) * self.k, self.y0 + (self.north - y) * self.k

    def add(self, s):
        self.out.append(s)

    def line(self, pts, stroke, width, extra="", closed=False, fill="none"):
        d = "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in (self.at(*p) for p in pts)) + ("Z" if closed else "")
        self.add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" '
                 f'stroke-linejoin="round" stroke-linecap="round" {extra}/>')

    def keep(self, pts, r=2.0):
        """把河、墙的走向登记为避让区，地名尽量不压在上面。"""
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            n = max(1, int(hypot(bx - ax, by - ay) * self.k / 5))
            for i in range(n):
                x, y = self.at(ax + (bx - ax) * i / n, ay + (by - ay) * i / n)
                self.labels.append((x - r, y - r, x + r, y + r))

    def peaks(self, pts, size, seed, step):
        """沿山脉画三排山头，后排淡，前排浓。"""
        r, marks = Random(seed), []
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            n = max(1, int(hypot(bx - ax, by - ay) * self.k / step))
            for i in range(n):
                for row in (-1, 0, 1):
                    t = (i + r.random()) / n
                    x, y = self.at(ax + (bx - ax) * t, ay + (by - ay) * t)
                    nx, ny = -(by - ay), -(bx - ax)
                    q = hypot(nx, ny) or 1
                    s = size * (1.25 if row == 0 else .8) * r.uniform(.75, 1.2)
                    marks.append((y + ny / q * row * size * .9 + r.uniform(-2, 2), x + nx / q * row * size * .9, s))
        for y, x, s in sorted(marks):
            a, b, c = x - s * .8, x + s * r.uniform(-.1, .1), x + s * .85
            top = y - s * 1.15
            self.add(f'<path d="M{a:.1f},{y:.1f}Q{x - s * .3:.1f},{y - s * .5:.1f} {b:.1f},{top:.1f}Q{x + s * .35:.1f},{y - s * .6:.1f} {c:.1f},{y:.1f}" '
                     f'fill="{PAPER}" stroke="{INK}" stroke-width=".9" opacity=".85"/>'
                     f'<path d="M{b:.1f},{top:.1f}Q{x + s * .35:.1f},{y - s * .6:.1f} {c:.1f},{y:.1f}L{x + s * .15:.1f},{y:.1f}Z" fill="{INK}" opacity=".16"/>')
            self.busy.append((a, top, c, y))

    def reserve(self, box):
        self.labels.append(box)

    def label(self, x, y, text, size, color=INK, font=FONT, weight=400, gap=5, reach=1, sub=None, prefer=()):
        """在点的四周试放，躲开已有地名、标记，尽量不压山与河。放得远时拉一条细线。"""
        w = max(len(text) * size, len(sub or "") * size * .72)
        h = size * (1.95 if sub else 1.05)
        best = None
        for ring in range(reach):
            g = gap + ring * size * .9
            for i, ang in enumerate((0, 180, 315, 45, 225, 135, 270, 90, 20, 340, 160, 200)):
                a = ang * pi / 180
                cx = x + cos(a) * (g + w / 2)
                cy = y + sin(a) * (g + h / 2)
                box = (cx - w / 2 - 1, cy - h / 2, cx + w / 2 + 1, cy + h / 2)
                if box[0] < self.x0 + 4 or box[2] > self.x0 + self.w - 4 or box[1] < self.y0 + 4 or box[3] > self.y0 + self.h - 4:
                    continue
                hit = lambda b: max(0, min(box[2], b[2]) - max(box[0], b[0])) * max(0, min(box[3], b[3]) - max(box[1], b[1]))
                cost = sum(hit(b) for b in self.labels) * 12 + sum(hit(b) for b in self.busy) * .25
                cost += ring * 26 + i * 1.2 - (30 if ang in prefer else 0)
                if best is None or cost < best[0]:
                    best = (cost, cx, cy, box, ring)
        cost, cx, cy, box, ring = best
        self.labels.append(box)
        halo = f'paint-order="stroke" stroke="{PAPER}" stroke-width="3.2" stroke-linejoin="round"'
        if ring >= 1:
            ex, ey = min(max(x, box[0]), box[2]), min(max(y, box[1]), box[3])
            self.add(f'<path d="M{x:.1f},{y:.1f}L{ex:.1f},{ey:.1f}" stroke="{SOFT}" stroke-width=".7"/>')
        ty = box[1] + size * .9
        self.add(f'<text x="{cx:.1f}" y="{ty:.1f}" font-size="{size}" text-anchor="middle" fill="{color}" font-family="{font}" font-weight="{weight}" {halo}>{text}</text>')
        if sub:
            self.add(f'<text x="{cx:.1f}" y="{ty + size * .88:.1f}" font-size="{size * .72:.1f}" text-anchor="middle" fill="{SOFT}" font-family="{KAI}" {halo}>{sub}</text>')

    def along(self, pts, text, size, color=WATER, t=.5, off=0, spread=1.6):
        """字沿河排开，字头始终朝上。"""
        q = [self.at(*p) for p in pts]
        seg = [hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(q, q[1:])]
        total = sum(seg)

        def pos(s):
            for (a, b), d in zip(zip(q, q[1:]), seg):
                if s <= d or b is q[-1]:
                    u = min(1, s / d) if d else 0
                    return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, b[0] - a[0], b[1] - a[1]
                s -= d
        ends = [pos(max(0, min(total, total * t + s * len(text) * size * spread / 2))) for s in (-1, 1)]
        dx, dy = ends[1][0] - ends[0][0], ends[1][1] - ends[0][1]
        if (dy < 0 if abs(dy) > abs(dx) else dx < 0):   # 竖排自上而下，横排自左而右
            text = text[::-1]
        for i, ch in enumerate(text):
            x, y, dx, dy = pos(max(0, min(total, total * t + (i - (len(text) - 1) / 2) * size * spread)))
            n = hypot(dx, dy) or 1
            x, y = x - dy / n * off, y + dx / n * off
            self.labels.append((x - size / 2, y - size / 2, x + size / 2, y + size / 2))
            self.add(f'<text x="{x:.1f}" y="{y + size * .36:.1f}" font-size="{size}" text-anchor="middle" fill="{color}" font-family="{KAI}" '
                     f'paint-order="stroke" stroke="{PAPER}" stroke-width="3">{ch}</text>')

    def big(self, x, y, text, size, spread=1.5, vertical=False, color=SOFT, opacity=.62):
        cx, cy = self.at(x, y)
        for i, ch in enumerate(text):
            o = (i - (len(text) - 1) / 2) * size * spread
            px, py = (cx, cy + o) if vertical else (cx + o, cy)
            self.labels.append((px - size / 2, py - size / 2, px + size / 2, py + size / 2))
            self.add(f'<text x="{px:.1f}" y="{py + size * .36:.1f}" font-size="{size}" text-anchor="middle" fill="{color}" opacity="{opacity}" font-family="{KAI}">{ch}</text>')

    def dot(self, p, s):
        x, y = self.at(p["x"], p["y"])
        if "id" in p:
            DOTS[p["id"]] = [round(x, 1), round(y, 1)]  # 后画的图更细，盖过前面的
        t = p["类"]
        if t == "都城":
            self.add(f'<rect x="{x - s:.1f}" y="{y - s:.1f}" width="{2 * s}" height="{2 * s}" fill="{PAPER}" stroke="{SEAL}" stroke-width="1.6"/><circle cx="{x:.1f}" cy="{y:.1f}" r="{s * .45:.1f}" fill="{SEAL}"/>')
        elif t == "城":
            self.add(f'<rect x="{x - s * .8:.1f}" y="{y - s * .8:.1f}" width="{1.6 * s:.1f}" height="{1.6 * s:.1f}" fill="{PAPER}" stroke="{INK}" stroke-width="1.5"/>')
        elif t in ("港", "湾", "埠", "渡口", "水口"):
            self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{s * .75:.1f}" fill="{PAPER}" stroke="#3f6a73" stroke-width="1.6"/>')
        elif t == "奇象":
            self.add(f'<path d="M{x:.1f},{y - s:.1f}L{x + s:.1f},{y:.1f}L{x:.1f},{y + s:.1f}L{x - s:.1f},{y:.1f}Z" fill="#a77a35" stroke="{PAPER}" stroke-width=".8"/>')
        elif t in ("遗址", "关隘", "寨"):
            self.add(f'<path d="M{x - s:.1f},{y + s * .7:.1f}L{x:.1f},{y - s * .9:.1f}L{x + s:.1f},{y + s * .7:.1f}Z" fill="{PAPER}" stroke="{INK}" stroke-width="1.3"/>')
        else:
            self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{s * .55:.1f}" fill="{INK}"/>')
        self.labels.append((x - s - 1, y - s - 1, x + s + 1, y + s + 1))

    def svg(self):
        return (f'<clipPath id="c-{self.id}"><rect x="{self.x0}" y="{self.y0}" width="{self.w}" height="{self.h}"/></clipPath>'
                f'<g clip-path="url(#c-{self.id})">' + "\n".join(self.out) + "</g>"
                f'<rect x="{self.x0}" y="{self.y0}" width="{self.w}" height="{self.h}" fill="none" stroke="{INK}" stroke-width="1.2"/>'
                f'<rect x="{self.x0 - 5}" y="{self.y0 - 5}" width="{self.w + 10}" height="{self.h + 10}" fill="none" stroke="{INK}" stroke-width=".5"/>')


def base(pan, amp, rounds, water_w, skip=()):
    """海、岸、河、湖。三幅图共用。"""
    sea_fill, land = "#d9dfd6", "#f3ebda"
    pan.add(f'<rect x="{pan.x0}" y="{pan.y0}" width="{pan.w}" height="{pan.h}" fill="{sea_fill}"/>')
    coast = wobble(L["da-lu"]["点"], amp, 7, True, rounds)
    for w, o in ((30, .16), (19, .2), (10, .28)):
        pan.line(coast, "#8fa6a4", w, f'opacity="{o}"', True)
    pan.line(coast, INK, 1.3, "", True, land)
    bends = {}
    for x in GEO["线"]:
        if x["类"] in ("河", "渠", "季节河", "枯河") and x["id"] not in skip:
            pts = bends[x["id"]] = wobble(smooth(x["点"]), .09 if x["类"] != "渠" else .03, x["id"], rounds=2)
            dash = {"季节河": 'stroke-dasharray="7 5"', "枯河": 'stroke-dasharray="2 5"', "渠": 'stroke-dasharray="none"'}.get(x["类"], "")
            col = "#a8906a" if x["类"] == "枯河" else WATER
            pan.line(pts, col, round(x.get("宽", 2) * water_w, 2), dash + ' opacity=".9"')
            pan.keep(pts)
    c, r = L["tian-jing-hu"]["点"][0], L["tian-jing-hu"]["半轴"]
    shore = wobble([(c[0] + r[0] * cos(a * pi / 12), c[1] + r[1] * sin(a * pi / 12)) for a in range(24)], .05, 3, True, 2)
    pan.line(shore, "#3f6a73", 1.2, "", True, "#bcd0ce")
    return bends


def scale_bar(pan, x, y, km, step):
    k = pan.k
    s = f'<g font-family="{FONT}" font-size="13" fill="{INK}">'
    for i in range(0, km, step):
        fill = INK if i // step % 2 == 0 else PAPER
        s += f'<rect x="{x + i * k:.1f}" y="{y}" width="{step * k:.1f}" height="5" fill="{fill}" stroke="{INK}" stroke-width=".8"/>'
    for i in range(0, km + 1, step):
        s += f'<text x="{x + i * k:.1f}" y="{y + 20}" text-anchor="middle">{i:,}</text>'
    return s + f'<text x="{x + km * k + 34:.1f}" y="{y + 20}" text-anchor="middle">公里</text></g>'


def draw():
    W, H = 2060, 2180
    A = Panel("a", 50, 130, 560, 1930, -5000, 12500, 1930 / 24300)
    B = Panel("b", 660, 130, 1350, 1300, -330, 497, 1350 / 803)
    C = Panel("c", 660, 1500, 760, 290, -735, -6705, 1.14)
    D = Panel("d", 1480, 1500, 530, 560, -48, 194, 3.55)

    # 甲图：孤洲
    base(A, .13, 5, .62, ("jiu-lu-xi", "xin-lu-xi", "dong-qu", "xi-qu", "ku-he"))
    for x in GEO["线"]:
        if x["类"] == "山":
            A.peaks(x["点"], 11 if x["id"] != "dong-ling" else 7, x["id"], 15 if x["id"] == "heng-shan-xi" else 19)
    A.line(L["chang-cheng"]["点"], SEAL, 4)
    for t, y in (("极 北 冰 原", 11350), ("北 方 诸 国", 5650), ("中  原", 2750), ("蛮 荒 北 境", -1250), ("蛮 荒 腹 地", -4700), ("南 方 大 荒", -9900)):
        A.big(-1950 if y > 9000 else -1650 if y < -9000 else -2350, y, t.replace(" ", ""), 23, 1.7)
    A.big(2300, -1000, "东海", 30, 2.4, True, "#6d8583")
    A.big(-4640, -3000, "西海", 26, 2.4, True, "#6d8583")
    trail = [P[i] for i in ("jiu-du", "shang-jin", "sha-zao", "san-cha", "xia-jin", "chang-cao-tan", "gu-kou", "zhong-cheng")]
    A.line([(p["x"], p["y"]) for p in trail], SEAL, 1.3, 'stroke-dasharray="6 4" opacity=".7"')
    A.along(L["hun-shui"]["点"][4:8], "浑水", 14, t=.42, off=13)
    A.along(L["shuang-he"]["点"][3:], "霜河", 13, t=.6, off=-12)
    A.along(L["jing-shui"]["点"][4:9], "镜水", 15, t=.42, off=14)
    A.along(L["chi-jian"]["点"], "赤涧", 12, t=.35, off=-11)
    A.along(L["wei-he"]["点"], "苇河", 12, t=.35, off=-11)
    A.big(-2350, 420, "合山", 15, 2.2, color=INK, opacity=.8)
    A.big(-2150, 9830, "北雪山", 14, 1.8, color=INK, opacity=.8)
    A.big(560, -7050, "东雨岭", 12, 1.15, True, color=INK, opacity=.8)
    show_a = [p for p in P.values() if p.get("图") in ("两", "陆", "两湖", "两川") and p["id"] not in ("jiu-du", "jing-du", "ban-po", "lu-kou", "dong-jiao", "hei-jiao", "liang-he-kou", "bei-kou-zhen", "gu-kou", "jia-nan", "fen-chuan-kou", "shi-shan", "dong-cheng", "xi-cheng")]
    for p in show_a:
        A.dot(p, 4.6 if p["类"] in ("都城", "城") else 4)
    for p in sorted(show_a, key=lambda p: -(p["人口_万"])):
        x, y = A.at(p["x"], p["y"])
        name = {"zhong-cheng": "无门长城", "bai-yan-hu": "白眼湖"}.get(p["id"], p["名"])
        A.label(x, y, name, 14.5 if p["类"] == "都城" or p["id"] == "zhong-cheng" else 13, SEAL if p["id"] == "zhong-cheng" else INK, reach=6, gap=7, weight=600 if p["类"] == "都城" else 400)
    ax, ay = A.at(-90, 250)
    A.label(ax, ay, "白芦川", 15, "#4d6b3c", KAI, reach=5)
    c = L["tian-jing-hu"]["点"][0]
    hx, hy = A.at(*c)
    A.add(f'<ellipse cx="{hx:.1f}" cy="{hy:.1f}" rx="{205 * A.k + 2:.1f}" ry="{93 * A.k + 2:.1f}" fill="#5f98a4" stroke="#23505a" stroke-width="1.8"/>')
    A.add(f'<path d="M{hx - 20:.1f},{hy + 4:.1f}L{hx - 62:.1f},{hy + 26:.1f}" stroke="#23505a" stroke-width="1.2"/>')
    A.reserve((hx - 146, hy + 12, hx - 62, hy + 44))
    A.add(f'<text x="{hx - 104:.1f}" y="{hy + 36:.1f}" font-size="26" text-anchor="middle" fill="#23505a" font-family="{KAI}">天镜湖</text>')
    for q in (B, C):
        x1, y1 = A.at(q.west, q.north)
        A.add(f'<rect x="{x1:.1f}" y="{y1:.1f}" width="{q.w / q.k * A.k:.1f}" height="{q.h / q.k * A.k:.1f}" fill="none" stroke="{SEAL}" stroke-width="1.1" stroke-dasharray="4 3"/>')
    for lat in (40, 30, 20, 10, 0, -10, -20):
        _, y = A.at(0, (lat - 8) * 380.3)
        A.add(f'<path d="M{A.x0},{y:.1f}h9M{A.x0 + A.w},{y:.1f}h-9" stroke="{INK}" stroke-width="1"/>')
        A.add(f'<text x="{A.x0 + 13}" y="{y + 4:.1f}" font-size="11" fill="{SOFT}" font-family="{FONT}">{"北纬 " if lat > 0 else "南纬 " if lat < 0 else "赤道"}{abs(lat) or ""}{"°" if lat else ""}</text>')

    # 乙图：山口与白芦川
    bends = base(B, .1, 4, 1.7, ("dong-lai-he", "nan-lai-he"))
    r = Random(11)
    for _ in range(420):        # 田畴
        x, y = r.uniform(-150, 200), r.uniform(45, 480)
        if inside(x, y, L["da-lu"]["点"]) and hypot(x - 176, y - 345) > 45:
            px, py = B.at(x, y)
            B.add(f'<path d="M{px:.1f},{py:.1f}h{r.uniform(5, 13):.1f}m-9,4h{r.uniform(5, 11):.1f}" stroke="#8c9a63" stroke-width=".8" opacity=".5"/>')
    for ps, s, seed in (([(-345, -22), (-190, -34), (-84, -16)], 19, 1), ([(-345, -78), (-200, -86), (-104, -72)], 22, 7), ([(-345, -138), (-200, -146), (-110, -134)], 16, 2),
                        ([(86, -20), (190, -26), (245, -44), (322, -84)], 13, 3), ([(104, -72), (200, -78), (268, -96)], 15, 8), ([(120, -128), (240, -132)], 11, 5),
                        ([(-290, 330), (-250, 440), (-205, 520)], 11, 6), ([(150, 346), (182, 334), (206, 352)], 9, 4)):
        B.peaks(ps, s, seed, s * 1.25)
    wall = L["chang-cheng"]
    B.line(wall["点"], INK, 3)
    for a, b in wall["重墙"]:
        B.line([(a, 0), (b, 0)], SEAL, 7)
    B.keep(wall["点"], 5)
    old = [(0, -5), (4, -72), (10, -190), (-30, -285)]
    B.line(wobble(old, .05, 9), SEAL, 1.6, 'stroke-dasharray="9 5" opacity=".75"')
    B.keep(old)
    seen = set()
    for e in WAY["路"]:         # 陆路与短驳
        a, b = P[e["起"]], P[e["止"]]
        if e["方式"] in ("官道", "大路", "山道") and (inB(B, a) or inB(B, b)) and a["y"] > -260 and b["y"] > -260 and "蛮荒" not in a["归属"]:
            B.line([(a["x"], a["y"]), *e.get("经", []), (b["x"], b["y"])], "#8a6f4d", 1.5 if e["方式"] == "官道" else 1, ('stroke-dasharray="none"' if e["方式"] == "官道" else 'stroke-dasharray="4 3"') + ' opacity=".6"')
    ferry = [(300, -260), (385, -170), (392, -75), (300, 28), (195, 20)]
    B.line(ferry, "#3f6a73", 1.4, 'stroke-dasharray="2 5"')
    B.line([(300, 28), (292, 260), (235, 330)], "#3f6a73", 1.4, 'stroke-dasharray="2 5"')
    names = (("hun-shui", "浑水", 16, .85, 15), ("qing-shui", "青水", 16, .86, -15), ("lu-jiang", "芦江", 16, .12, -14), ("xin-lu-xi", "新芦溪", 13, .9, -13), ("jiu-lu-xi", "旧芦溪", 13, .8, -14), ("dong-qu", "东渠", 14, .15, -14), ("xi-qu", "西渠", 14, .4, -15))
    for i, t, s, at, off in names:
        B.along(bends[i], t, s, t=at, off=off, spread=1.45)
    B.big(-95, 345, "白芦川", 40, 1.7, color="#5d6f45", opacity=.55)
    B.big(-205, -112, "合山", 26, 1.8, color=INK, opacity=.75)
    B.big(180, -104, "东岭", 22, 1.7, color=INK, opacity=.75)
    B.big(5, -245, "蛮荒北境", 27, 1.6)
    B.big(360, 420, "东海", 40, 1.9, True, "#6d8583")
    B.big(-37, -26, "无门长城", 21, 1.35, color=SEAL, opacity=.95)
    dx, dy = B.at(D.west, D.north)
    B.add(f'<rect x="{dx:.1f}" y="{dy:.1f}" width="{D.w / D.k * B.k:.1f}" height="{D.h / D.k * B.k:.1f}" fill="none" stroke="{SEAL}" stroke-width="1.1" stroke-dasharray="5 4"/>')
    show_b = [p for p in P.values() if p.get("图") in ("川", "村", "两", "两川", "陆") and inB(B, p)]
    for p in show_b:
        B.dot(p, 3.4 if p["类"] == "村" else 6 if p["人口_万"] >= 10 else 5)
    order = lambda p: (p["类"] == "村", -p["人口_万"])
    for p in sorted(show_b, key=order):
        x, y = B.at(p["x"], p["y"])
        village = p["类"] == "村"
        if p["id"] in ("jiu-xian", "yue-du", "gai-kou") or village and p["id"] not in ("niu-lan-kou", "du-tou"):
            continue
        alias = next(iter(p.get("别称", {}).values()), None) if not village else None
        B.label(x, y, p["名"], 12.5 if village else 18 if p["人口_万"] >= 10 else 15.5, reach=7, gap=6 if village else 8,
                sub=alias, weight=600 if p["人口_万"] >= 10 else 400)

    # 丙图：天镜湖北岸
    base(C, .06, 4, 1.8)
    ps = [p for p in P.values() if p.get("图") in ("湖", "两湖")]
    for p in ps:
        C.dot(p, 5)
    C.big(-395, -6868, "天镜湖", 34, 2.1, color="#2f5a63", opacity=.6)
    C.along([(-385, -6757), (-405, -6712)], "镜水", 13, t=.45, off=16, spread=1.2)
    C.along(L["dong-lai-he"]["点"][2:], "东来河", 13, t=.2, off=-12)
    for p in sorted(ps, key=lambda p: -p["人口_万"]):
        x, y = C.at(p["x"], p["y"])
        C.label(x, y, p["名"], 15, reach=6, gap=8)

    # 丁图：十二村
    near = base(D, .06, 4, 2.6)
    for e in WAY["路"]:
        a, b = P[e["起"]], P[e["止"]]
        if e["方式"] in ("官道", "大路") and (inB(D, a) or inB(D, b)):
            D.line([(a["x"], a["y"]), *e.get("经", []), (b["x"], b["y"])], "#8a6f4d", 1.8 if e["方式"] == "官道" else 1.2, ('stroke-dasharray="none"' if e["方式"] == "官道" else 'stroke-dasharray="5 4"') + ' opacity=".6"')
    for i, s, at, off in (("jiu-lu-xi", 18, .57, 20), ("xin-lu-xi", 18, .66, -26), ("dong-qu", 16, .2, -17)):
        D.along(near[i], {"jiu-lu-xi": "旧芦溪", "xin-lu-xi": "新芦溪", "dong-qu": "东渠"}[i], s, t=at, off=off, spread=1.3)
    ps = [p for p in P.values() if p.get("图") in ("川", "村", "两川") and inB(D, p)]
    for p in ps:
        D.dot(p, 5.5)
    for p in sorted(ps, key=lambda p: p["类"] != "村"):
        D.label(*D.at(p["x"], p["y"]), p["名"], 17, reach=6, gap=9, sub=next(iter(p.get("别称", {}).values()), None))

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
         '<title>山口两边舆图</title>',
         f'<defs><filter id="paper" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".035 .05" numOctaves="4" seed="8"/><feColorMatrix values="0 0 0 0 .45  0 0 0 0 .36  0 0 0 0 .24  0 0 0 .22 -.06"/></filter></defs>',
         f'<rect width="{W}" height="{H}" fill="{PAPER}"/>', A.svg(), B.svg(), C.svg(), D.svg(),
         f'<rect width="{W}" height="{H}" filter="url(#paper)" opacity=".55" style="mix-blend-mode:multiply"/>',
         f'<g fill="{INK}" font-family="{KAI}"><text x="50" y="82" font-size="50" letter-spacing="10">山口两边舆图</text>'
         f'<g font-size="19" fill="{SOFT}"><text x="50" y="115">孤洲全图，示意，北在上</text><text x="660" y="115">山口与白芦川</text>'
         f'<text x="660" y="1485">天镜湖</text><text x="1480" y="1485">十二村</text></g></g>',
         scale_bar(A, 70, 2085, 4000, 1000), scale_bar(B, 1080, 1449, 150, 50), scale_bar(C, 1200, 1809, 150, 50), scale_bar(D, 1500, 2085, 100, 50), legend(680, 1835),
         f'<text x="{W - 50}" y="{H - 28}" text-anchor="end" font-size="14" fill="{SOFT}" font-family="{FONT}">沙盘启动那一年。由 tools/sandbox/geo.py 按坐标绘出，岸线与河弯为示意</text>', '</svg>']
    SVG.parent.mkdir(exist_ok=True)
    SVG.write_text("\n".join(o) + "\n", encoding="utf-8")
    SPOTS.write_text(json.dumps({"宽": W, "高": H, "点": DOTS}, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print("已画出", SVG.relative_to(ROOT))


def inB(pan, p):
    x, y = pan.at(p["x"], p["y"])
    return pan.x0 < x < pan.x0 + pan.w and pan.y0 < y < pan.y0 + pan.h


def legend(x, y):
    pan = Panel("k", x, y, 540, 260, 0, 0, 1)
    items = [("都城", "都城"), ("城", "城镇"), ("埠", "港埠与渡口"), ("村", "村落与其他"), ("遗址", "关隘与遗址"), ("奇象", "奇石奇水")]
    for i, (t, name) in enumerate(items):
        px, py = x + 24 + (i // 3) * 190, y + 34 + (i % 3) * 36
        pan.dot({"类": t, "x": px - x, "y": y - py}, 6)
        pan.add(f'<text x="{px + 20}" y="{py + 6}" font-size="17" fill="{INK}" font-family="{FONT}">{name}</text>')
    rows = [(SEAL, 7, "", "重墙"), (INK, 3, "", "轻墙"), (SEAL, 1.6, "9 5", "旧商道，墙下已断"), ("#8a6f4d", 1.8, "", "官道，细虚线为大路"), ("#3f6a73", 1.6, "2 5", "绕角短驳")]
    for i, (c, w, d, name) in enumerate(rows):
        px, py = x + 24 + (i // 3) * 190, y + 154 + (i % 3) * 34
        pan.add(f'<path d="M{px - 8},{py}h40" stroke="{c}" stroke-width="{w}" stroke-dasharray="{d or "none"}"/>'
                f'<text x="{px + 44}" y="{py + 6}" font-size="17" fill="{INK}" font-family="{FONT}">{name}</text>')
    return "\n".join(pan.out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from", dest="a")
    ap.add_argument("--to", dest="b")
    ap.add_argument("--by", choices=[*MODES, "羽信"])
    ap.add_argument("--month", type=int, choices=range(1, 13), metavar="月")
    ap.add_argument("--depart", metavar="T-30.4.24")
    ap.add_argument("--no-wall", action="store_true")
    ap.add_argument("--list", metavar="词")
    for x in ("--sea", "--check", "--map"):
        ap.add_argument(x, action="store_true")
    a = ap.parse_args()
    if a.a and a.b and a.depart:
        start = tuple(int(x) for x in a.depart.lstrip("T").split("."))
        r = trek(find(a.a), find(a.b), a.by or "商旅", start, a.no_wall)
        if not r:
            sys.exit("走不通")
        for (t, m, x), zone, kind, d, km in r[2]:
            print(f"  T{t}.{m} {'上中下'[x]}旬　{zone}　{kind}　走 {d:.2f} 日，{km:.1f} 公里")
        print(f"共 {r[0]} 日，T{r[1][0]}.{r[1][1]}.{r[1][2]} 到")
    elif a.a and a.b:
        show(find(a.a), find(a.b), a.by, a.month, a.no_wall)
    elif a.list:
        for p in P.values():
            if a.list in p["名"] + p["归属"] + p["类"] + "".join(p.get("别称", {}).values()):
                print(f"{p['名']}（{p['x']}, {p['y']}）{p['归属']} {p['类']} {p['人口_万']} 万。{p['说明']}")
    elif a.sea:
        sea()
    elif a.check:
        check()
    elif a.map:
        draw()
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
