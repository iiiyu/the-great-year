#!/usr/bin/env python3
"""天镜湖与各地天时的逐月水账。只用标准库，同一种子每次结果相同。

  python3 tools/sandbox/climate.py                      核对并打印无人动工时的逐年表
  python3 tools/sandbox/climate.py --write              同时写回 world/沙盘/数据/天时.json
  python3 tools/sandbox/climate.py --cut=-14:2          T-14 年初把石坎凿低 2 米，看河能流几年
  python3 tools/sandbox/climate.py --cut=-14:2 --cut=-8:1 --json   可多次开凿，输出机读结果
  python3 tools/sandbox/climate.py --cut=5:-0.5         h 取负数，表示筑坝把出口垫高
  python3 tools/sandbox/climate.py --draw=-10:3         T-10 起湖岸每年多引走 3 立方公里
  python3 tools/sandbox/climate.py --draw=-16:-9        T-16 起湖区停掉近百年新添的引水，还回 9 立方公里
  python3 tools/sandbox/climate.py --people --cut=-14:2 逐年看河谷水井、留下的人与离乡的人
  python3 tools/sandbox/climate.py --release=-20:40     T-20 人工给白眼湖放水，减四成蓄水
  python3 tools/sandbox/climate.py --sky=白芦川:-26     看某地某年三十六旬的天气，附每旬的种子串与面
  python3 tools/sandbox/climate.py --odds               一千五百个种子的分布，看底稿有多寻常

沙盘里有人改动出口，就把年份和深度写进 --cut 重算。天气序列不变，湖与河随之改变。
在 Python 里调用 simulate(cuts=[(-14, 2.0)]) 亦可。
"""
import argparse
import json
from hashlib import sha256
from math import cos, exp, log, pi, sqrt
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "world/沙盘/数据/天时.json"
SEED = 687432       # 挑出来的，见 fits。换种子会换掉每年的丰歉
WARM, T0, T1 = -90, -30, 70      # 前七十一年写到 T+40，长篇要用，续到 T+70。各年只随种子往后生成，延长不改前面

AREA = 60000.0      # 湖面在旧坎高程时的面积，km2（锚点）
SHORE = 1900.0      # 水位每降 1 米，湖面缩小的面积，km2。岸长约 970 公里，坡度二千分之一
EVAP = 1.6          # 年蒸发，米。1.6 × 6 万 km2 = 96 km3（锚点）
WIDTH = 384.0       # 出口过水宽，米。水深 1.5 米时每秒 1,200 立方米（锚点旧年出流）
WEIR = 1.7 * WIDTH * 30.44 * 86400 / 1e9    # 宽顶堰，km3/月，乘水深^1.5
CMS = 1e9 / (30.44 * 86400)                 # km3/月 折成 m3/s

# 各月所占份额，正月起。湖区在南纬 10 度，雨在十月至次年二月
RAIN_M = [.20, .15, .05, .01, .005, .005, .005, .01, .04, .13, .18, .215]
FLOW_M = [.17, .17, .13, .08, .05, .04, .03, .025, .025, .05, .09, .14]
EVAP_M = [.076, .074, .078, .078, .076, .076, .080, .090, .098, .098, .092, .084]

# 白眼湖：蓄水过前数，当年又偏暖过后数（标准差），冰坝便漏或崩
SMALL, BIG = (78, .9), (95, 1.5)

# 镜水五段：名、河长 km、启动时人口（万，锚点大河流域 2,500）、靠泉窖旱地放牧的人、靠支流灌田的人（平年过法）
# 后两项是没有镜水时留得住的人，合计 1,000，创作取值
REACH = [("湖口至上津", 640, 220, 30, 0), ("上津至沙枣城", 1050, 380, 40, 0), ("沙枣城至三汊", 1750, 900, 70, 150),
         ("三汊至下津", 1900, 700, 60, 360), ("下津至镜口", 1000, 300, 20, 270)]
FULL, LEAN = 7.5e-3, 3.7e-3     # 一万人一年灌田用水，km3。平年 750 m3/人；只种一季耐旱粟时 370
WELL = 5 * .15 * 15 / 1000      # 每公里河谷井水，km3：沙层均宽 5 km，给水度 .15，手挖井追得到 15 米

# 支流也只种一季粟时能养多少人。赤涧的水本就只在雨季来，全数可用。
# 苇河年均 250 立方米每秒，一季五个月约来全年水的六成五，其中引得上田的六成。两个成数都是粗估
WEI_SEASON = 250 * 31.536e6 / 1e9 * .65 * .6
CHI, WEI = 150 * FULL / LEAN, WEI_SEASON / LEAN
THRIFT = [0, 0, CHI, WEI * 360 / 630, WEI * 270 / 630]

# 沿河损耗，km3/月，含蒸发、下渗与引水；支流为各月补给
LOSS_SHANGJIN, LOSS_SANCHA = .15, .70
CHIJIAN = [.9, .8, .5, .2, .05, 0, 0, 0, 0, .1, .4, .8]     # 赤涧，中段的季节支流


def noise(seed, name, n, rho=0.0):
    """标准正态序列，相邻两年相关系数 rho。各项天时各用一条随机流，互不牵动。"""
    r = Random(f"{seed}/{name}")
    out, prev = [], 0.0
    for _ in range(n):
        z = sqrt(-2 * log(1 - r.random())) * cos(2 * pi * r.random())
        prev = rho * prev + sqrt(1 - rho * rho) * z
        out.append(prev)
    return out


def trend(t):
    """(入湖河水, 湖面降雨) 的多年平均，km3/年。断流前后落到锚点的 46 与 48。

    T-90 至 T-17 入湖少 21：上游新添引水 9，草木退化使雨带内缩 10，岁差 2。
    湖面降雨少 9：草木退化 7，岁差 2。份额是创作取值，引水一项可用 draws 改动。
    """
    pts = [(-90, 67, 57), (-60, 61, 54), (-30, 51, 50), (-17, 46, 48), (10, 44.5, 47), (40, 43, 46), (70, 41.5, 45)]     # T+40 以后照同一斜率
    for (a, r0, p0), (b, r1, p1) in zip(pts, pts[1:]):
        if a <= t <= b:
            k = (t - a) / (b - a)
            return r0 + k * (r1 - r0), p0 + k * (p1 - p0)
    raise ValueError(t)


def simulate(cuts=(), seed=None, width=1.0, draws=()):
    """逐月推算。cuts 为 [(T 年, 凿低米数)]，年初生效。width 为新河相对旧口的宽度倍数。
    draws 为 [(T 年, 每年引走的立方公里)]，自该年起一直引，同年数值相加。"""
    seed = SEED if seed is None else seed
    years = list(range(WARM, T1 + 1))
    zr = noise(seed, "湖区雨季", len(years), .25)
    zf = noise(seed, "入湖河水", len(years), .25)
    sill, level, rows, wide = 0.0, 1.1, [], 1.0
    for i, t in enumerate(years):
        for when, depth in cuts:
            if when == t:
                sill -= depth
                wide = width if depth > 0 else wide
        R, P = trend(t)
        R *= exp(.15 * (.75 * zr[i] + .66 * zf[i]) - .011)
        P *= exp(.09 * zr[i] - .004)
        lv, qs = [], []
        taken = sum(v for when, v in draws if when <= t) / 12
        for m in range(12):
            area = AREA + SHORE * level
            net = R * FLOW_M[m] + P * RAIN_M[m] * area / AREA - EVAP * EVAP_M[m] * area / 1000 - taken
            q = 0.0
            for _ in range(10):     # 一月分十步，出流随水位变
                d = WEIR * wide * max(0.0, level - sill) ** 1.5 / 10
                q += d
                level += (net / 10 - d) * 1000 / (AREA + SHORE * level)
            lv.append(level)
            qs.append(q)
        shang = [max(0.0, q - LOSS_SHANGJIN) for q in qs]
        zhong = [max(0.0, a + c * exp(.3 * zr[i]) - LOSS_SANCHA) for a, c in zip(shang, CHIJIAN)]
        rows.append({"T": t, "雨季": P / 60, "入湖": R, "丰水位": max(lv), "枯水位": min(lv), "坎": sill,
                     "出流": sum(qs), "过坎月数": sum(q > .02 for q in qs),
                     "上津月数": sum(q > .02 for q in shang), "上津": sum(shang) / 12 * CMS,
                     "三汊": sum(zhong) / 12 * CMS, "三汊月数": sum(q > .02 for q in zhong),
                     "湖面": AREA + SHORE * level, "z": zr[i]})
    return rows


def others(seed=None, releases=()):
    """白芦川收成、北境草势、牧民到山口的旬次、冰湖。不受天镜湖出口影响。"""
    seed = SEED if seed is None else seed
    years = list(range(WARM, T1 + 1))
    zn, zw, zg, zi = (noise(seed, k, len(years), r) for k, r in
                      (("白芦川雨", .1), ("浑水汛", .15), ("北境雨", .3), ("冰湖热", .2)))
    zq, ze = noise(seed, "暖水", len(years), .3), noise(seed, "苇河", len(years), .3)
    out, ice = {}, 30.0
    for i, t in enumerate(years):
        crop, why = 100 + 4 * zg[i] * .3 + 3 * zn[i], "平"
        if zw[i] > 1.35:
            crop, why = crop - 9 - 8 * (zw[i] - 1.35), "涝"
        elif zn[i] < -1.3:
            crop, why = crop - 7 - 6 * (-1.3 - zn[i]), "旱"
        elif crop > 103:
            why = "丰"
        grass = 100 - .12 * (t + 30) + 9 * zg[i]    # 腹地夏牧，靠南半球雨季越过赤道的尾巴
        # 第 28 旬为旧日的十月上旬。夏牧草差则来得早，逐年再提前一点
        xun = round(28 - 2.2 - .018 * (t + 30) + .9 * zg[i])
        ice += 1.1 + 1.3 * zi[i] + .012 * (t + 30)
        ice -= sum(v for when, v in releases if when == t)
        event = ""
        if ice > BIG[0] and zi[i] > BIG[1]:
            ice, event = 10.0, "冰坝崩决，大溃"
        elif ice > SMALL[0] and zi[i] > SMALL[1]:
            ice, event = ice - 45, "冰坝漏开，小溃"
        ice = max(5.0, ice)
        out[t] = {"z川": zn[i], "z汛": zw[i], "z草": zg[i], "收成": round(crop), "川况": why, "草势": round(grass), "北境草势": round(100 + 6 * zg[i]), "旬": xun,
                  "暖水": round(2000 * exp(.18 * zq[i]), -1), "苇河": round(250 * exp(.25 * (.6 * zq[i] + .8 * ze[i]))),
                  "冰": round(ice), "冰况": event or ("险" if ice >= 75 else "涨" if ice >= 50 else "平")}
    return out


def people(rows, thrift=False):
    """河谷水井与沿河人口。按上游先用水、水不够便掘井、井也不够便有人离乡来算。

    这是没有人组织迁徙、赈济或调水时的底稿。离乡的快慢是对人心的假设：
    三年内还见过水，缺水的人每年走一成；三年不见水，每年走两成半。另有百分之二熬不过去。
    养得住的人里，靠河水井水的在缺水年按每人 370 立方米算，只够半饱。靠支流的按平年 750 算。
    thrift=True 时支流两岸缺水年也只种一季粟，是留得住的上限。
    """
    cap = [k * WELL for _, k, *_ in REACH]
    well = cap[:]
    pop = [p / 1.003 ** (T0 + 60) for _, _, p, _, _ in REACH]
    out = {}
    for r in rows:
        t, q = r["T"], r["出流"]
        if t < -60:
            continue
        hope = any(x["出流"] > .3 for x in rows if t - 2 <= x["T"] <= t)
        now, fed, gone, dead = [round(p) for p in pop], [], 0.0, 0.0
        for i, (_, _, _, dry, trib) in enumerate(REACH):
            soak = min(q * .1, cap[i] - well[i])
            q, well[i] = q - soak, well[i] + soak
            river = min(q, max(0.0, pop[i] - dry - trib) * FULL)
            local = dry + (THRIFT[i] if thrift else trib)
            q -= river
            pump = min(max(0.0, max(0.0, pop[i] - local) * LEAN - river), well[i] * .25)     # 井越深出水越慢
            well[i] -= pump
            can = local + (river + pump) / LEAN
            fed.append(round(min(can, pop[i])))
            short = max(0.0, pop[i] - can)
            gone += short * (.10 if hope else .25)
            dead += short * .02
            pop[i] = (pop[i] - short * ((.10 if hope else .25) + .02)) * 1.003
        out[t] = {"年初人口_万": sum(now), "各段人口_万": now, "当年养得住_万": sum(fed), "各段养得住_万": fed,
                  "当年离乡_万": round(gone), "当年多死_万": round(dead, 1),
                  "井深_m": [round(3 + 15 * (1 - w / c)) for w, c in zip(well, cap)], "井水_km3": round(sum(well), 1)}
    return out


# ---------- 旬天气 ----------
# 各月每旬的机率，正月起，创作取值。没列的归「平」：晴，或有雨也不误事
SKY = {
    "山南草原": {"雨": [0, .05, .15, .2, .25, .3, .3, .2, .1, .05, 0, 0], "汛": [0, 0, 0, .05, .05, .1, .1, .05, 0, 0, 0, 0],
             "风": [.15, .1, .05, 0, 0, 0, 0, 0, .05, .1, .15, .15]},
    "湖区": {"雨": [.5, .4, .15, 0, 0, 0, 0, 0, .1, .35, .45, .5], "汛": [.1, .1, .05, 0, 0, 0, 0, 0, 0, 0, .05, .1],
           "风": [0, 0, 0, .05, .1, .1, .1, .1, .05, 0, 0, 0]},
    "山口": {"雨": [.05, .1, .15, .2, .25, .3, .3, .25, .15, .05, .05, .05], "汛": [0, 0, 0, .05, .05, .1, .1, .1, .05, 0, 0, 0],
           "雾": [.15, .15, .1, .05, 0, 0, 0, .05, .1, .15, .2, .2], "风": [.05, .05, 0, 0, 0, 0, 0, 0, 0, 0, .05, .05]},
    "白芦川": {"雨": [0, .1, .2, .25, .25, .25, .25, .25, .15, 0, 0, 0], "汛": [0, 0, 0, .05, .05, .1, .15, .15, .1, 0, 0, 0],
            "雾": [.1, .05, 0, 0, 0, 0, 0, 0, .05, .1, .1, .1]},
    "北方": {"雨": [0, .05, .15, .2, .25, .25, .25, .15, .1, .05, 0, 0], "汛": [0, 0, .05, .05, .1, .1, .1, .05, 0, 0, 0, 0],
           "风": [.1, .15, .15, .1, 0, 0, 0, 0, .05, .1, .1, .1], "寒": [.5, .25, .05, 0, 0, 0, 0, 0, .05, .15, .4, .55]},
    "东海": {"雨": [0, .05, .1, .1, .15, .15, .15, .15, .1, .05, 0, 0], "飓": [0, 0, 0, 0, 0, 0, .1, .15, .1, 0, 0, 0],
           "雾": [.05, .1, .1, .1, .05, 0, 0, 0, 0, 0, 0, .05], "风": [.25, .1, .05, .05, .05, .1, .1, .1, .15, .25, .25, .3]}}
# 当年雨旬、汛旬随哪条年序列增减：(序列, 倍率)，乘 exp(倍率 × 标准差)
FOLLOW = {"山南草原": {"雨": ("z草", .3), "汛": ("z草", .3)}, "湖区": {"雨": ("z湖", .3), "汛": ("z湖", .3)},
          "山口": {"雨": ("z川", .3), "汛": ("z川", .3)}, "白芦川": {"雨": ("z川", .3), "汛": ("z汛", .6)},
          "北方": {"雨": ("z汛", .3), "汛": ("z汛", .3)}, "东海": {"雨": ("z川", .3)}}


def face(s):
    """与 brief.py 的骰同一算法：sha256 前 8 字节除以 2^64。"""
    return int.from_bytes(sha256(s.encode("utf-8")).digest()[:8], "big") / 2 ** 64


def sky(rows, side, region, t):
    """某地某年三十六旬各是什么天气。返回 (三十六字, 各类旬数)。

    先由年序列定下这类天气当年共几旬，零头用一面补齐；再按各旬机率争先占位。
    所以旱年雨旬必少，涝年汛旬必多，总数不靠运气。
    """
    z = {k: side[t][k] for k in ("z川", "z汛", "z草")} | {"z湖": next(r["z"] for r in rows if r["T"] == t)}
    out, count = ["平"] * 36, {}
    for kind in ("飓", "汛", "寒", "雨", "风", "雾"):
        rate = SKY[region].get(kind)
        if not rate:
            continue
        name, k = FOLLOW[region].get(kind, ("z川", 0))
        seed = f"天气/{SEED}/{region}/T{t}/{kind}"
        n = int(3 * sum(rate) * exp(k * z[name] - k * k / 2) + face(seed + "/总数"))
        keys = {i: face(f"{seed}/旬{i + 1}") ** (1 / rate[i // 3]) for i in range(36) if rate[i // 3] and out[i] == "平"}
        for i in sorted(keys, key=keys.get, reverse=True)[:n]:
            out[i] = kind
        count[kind] = out.count(kind)
    return "".join(out), count


def sky_check(rows, side):
    """旬数与年序列对得上，长年平均与机率表对得上。"""
    span = range(T0, T1 + 1)
    all_ = {g: {t: sky(rows, side, g, t) for t in span} for g in SKY}
    mean = lambda ts, g, k: sum(all_[g][t][1][k] for t in ts) / len(ts)
    chuan = {w: [t for t in span if side[t]["川况"] == w] for w in "旱涝平丰"}
    wet = sorted(span, key=lambda t: next(r["z"] for r in rows if r["T"] == t))
    grass = sorted(span, key=lambda t: side[t]["z草"])
    off = max(abs(mean(span, g, k) - 3 * sum(v)) for g in SKY for k, v in SKY[g].items())
    out = [("白芦川旱年雨旬少于其余各年", mean(chuan["旱"], "白芦川", "雨"), mean([t for t in span if t not in chuan["旱"]], "白芦川", "雨")),
           ("白芦川其余各年汛旬少于涝年", mean([t for t in span if t not in chuan["涝"]], "白芦川", "汛"), mean(chuan["涝"], "白芦川", "汛")),
           ("湖区最干二十年雨旬少于最湿二十年", mean(wet[:20], "湖区", "雨"), mean(wet[-20:], "湖区", "雨")),
           ("北境草差二十年雨旬少于草好二十年", mean(grass[:20], "山南草原", "雨"), mean(grass[-20:], "山南草原", "雨")),
           ("各类天气长年平均与机率表相差不到一旬", off, 1.0)]
    for name, a, b in out:
        print(f"[{'通过' if a < b else '不符'}] {name}：{a:.1f} 对 {b:.1f}")
    return all(a < b for _, a, b in out)


def sky_table(rows, side):
    seasons = {"正至三月": (0, 3), "四至六月": (3, 6), "七至九月": (6, 9), "十至腊月": (9, 12)}
    rate = {g: {s: {k: round(sum(v[a:b]) / 3, 2) for k, v in m.items() if sum(v[a:b])} for s, (a, b) in seasons.items()} for g, m in SKY.items()}
    return {
        "身份": "创作取值。机率与后果没有文献依据，量级参照裁定手册的起手值：白芦川雨季坏旬合约三成，旱季约一成",
        "知情": {"当旬与已过": ["公开"], "往后各旬": ["裁定者"]},
        "知情说明": "当旬与已过的天气，在场的人都看得见。黑角船家、尺人、牧人只会说「像是要变」",
        "怎么用": "「逐年」里一年三十六字，正月上旬起，一字一旬，查表即可，不必再掷。各分支同用一份，人物的决定不改天气。那一旬不分日，要到日再另掷",
        "怎么抽": "种子串「天气/种子/地区/T年/类/旬几」，面的算法同 brief.py。当年共几旬由逐年降水定，再按各旬机率争先。逐旬细目用 climate.py --sky=白芦川:-26",
        "降水随谁": "湖区随南方雨季的年际起伏。山南草原随北境草势。白芦川的雨随旱年一项，汛随浑水涝年一项。山口、东海随白芦川的雨，北方随浑水。雾、风、寒、飓与年景无关",
        "行程怎么折": "每段路属哪一区，看道路.json 的「天气区」，每旬只取一区一样天气，不取平均。陆路乘「行军」，河与渠乘「水行／河」，湖海同理，绕黑角两段乘「水行／黑角」，羽信与剑仙借风乘「羽信与借风」。水行是把停船日摊进一旬的平均，创作取值。逐日算法见 geo.py trek()",
        "地区": {"山南草原": "合山以南到长草滩一带，北纬五至七度。腹地夏牧地没有另列", "湖区": "天镜湖四岸，雨季十月至次年二月",
               "山口": "三谷、中城东城西城与南坡。高脊与猴儿道夜里常年可冻，不在此表", "白芦川": "两河口、十二村、分船口到芦口",
               "北方": "北方诸国与浑水上游。王都以南的中原借白芦川，王都到河头借北方而寒旬按平", "东海": "芦口、东角、黑角到岬南的海面"},
        "天气": {
            "平": {"样子": "晴，或阵雨过后就干", "路面": "干", "行军": 1.0, "水行": {"河": 1.0, "湖": 1.0, "海": 1.0, "黑角": 1.0}, "船期": "照常", "刻砖": "照常", "草场": "照常"},
            "雨": {"样子": "连阴雨，三五日不见日头", "路面": "泥深", "行军": 0.7, "羽信与借风": 0.5, "水行": {"河": 1.0, "湖": 0.9, "海": 0.9, "黑角": 0.9}, "船期": "河船照走，装卸慢两成",
                  "刻砖": "棚里照刻。石料下坡停三至五日，敲验读数低一成", "草场": "草长，牛蹄易烂，久停一处要换场"},
            "汛": {"样子": "暴雨，山溪与大河齐涨", "路面": "低处过水", "行军": 0.5, "羽信与借风": 0.5, "水行": {"河": 0.75, "湖": 0.7, "海": 0.9, "黑角": 0.9}, "船期": "渡口停一至四日，砖船靠岸",
                  "刻砖": "石场停工，灰缝不能灌，敲验读数低一成。迎潮谷东头墙基要派人看", "草场": "河滩淹没，牛群上高处"},
            "雾": {"样子": "早雾到晌午，有时整日", "路面": "湿", "行军": 1.0, "羽信与借风": 0.7, "水行": {"河": 0.9, "湖": 0.8, "海": 0.9, "黑角": 0.65}, "船期": "黑角停二至五日，河船夜里不走",
                  "刻砖": "照刻，敲验读数低一成。墙上望不出半里", "草场": "照常"},
            "风": {"样子": "山南是干风带沙，海上是连日大风", "路面": "干", "行军": 0.9, "羽信与借风": 0.5, "水行": {"河": 0.9, "湖": 0.6, "海": 0.7, "黑角": 0.55}, "船期": "黑角停三至六日，逆风船泊岸",
                  "刻砖": "照刻。投石机偏得多，城外不宜立高架", "草场": "草尖枯，人畜用水多两成"},
            "寒": {"样子": "霜雪，河边结冰", "路面": "冻硬或积雪", "行军": 0.8, "羽信与借风": 0.7, "水行": {"河": 0, "湖": 0.5, "海": 0.8, "黑角": 0.8}, "船期": "冻口封港，浑水上游停船",
                  "刻砖": "敲验读数高半成。灰浆冻住，不能砌", "草场": "靠存草。冻伤见疫病"},
            "飓": {"样子": "飓风过境，前后七八日", "路面": "海边断路", "行军": 0.5, "羽信与借风": 0, "水行": {"河": 0.5, "湖": 0, "海": 0, "黑角": 0}, "船期": "全旬停。正在海上的船，每艘 0.05 沉没",
                  "刻砖": "东城停工，敲验读数低一成", "草场": "照常"}},
        "免得重算": ["道路.json 的「六月至九月泥深，日行减三成」说的就是雨旬。用了旬表，平旬按足数走，两样不叠",
                  "海路短驳二十四日一趟已含候潮候风，算全季总运量不再扣。只有追一条船、一支船队哪天到，才查旬表",
                  "收成、草势、水位的年值已含全年天气，不因某一旬再加减",
                  "修行细则的潮湿低一成、天冷高半成，与上表是同一件事"],
        "季节机率_每旬": rate,
        "逐年": {g: {str(t): sky(rows, side, g, t)[0] for t in range(T0, T1 + 1)} for g in SKY}}


# ---------- 疫病 ----------
SICK = {
    "身份": "创作取值，没有文献依据。量级按裁定手册营中疫的起手值细分：每旬病一成至两成，壮年死半成，老幼两成，半饱加倍",
    "知情": {"有人倒下": ["公开"], "病名与防法": ["yi-jia", "dai-tan-ren"], "率": ["裁定者"]},
    "知情说明": "病名与「水要烧开」「棚要隔开」是医家与带滩人的经验，各地信得不一样",
    "怎么用": ["先看条件占几项，每旬掷一次起疫", "起了，在区间里取发病率：条件刚够取低，占全取高", "死亡率乘在新发病的人身上，不乘总人数",
             "同时起两样，每旬合计发病不过两成。一场疫累计病倒不过六成，病过的人三个月内不再计", "条件除掉以后，每旬有一半机会止住。没除掉，每旬有两成机会自己歇"],
    "病": {
        "痢疾": {"起疫条件": ["人数过了当地接得住的数", "水源只一处，或营地在畜群下游", "半饱过一季"], "每旬起疫_每占一项": 0.15,
               "季节": "雨旬、汛旬与其后一旬，起疫率加 0.05", "起疫后每旬发病率": [0.05, 0.15],
               "病者死亡率_壮年": [0.03, 0.07], "病者死亡率_老幼": [0.12, 0.25], "拖累": "病者十日不能走远路", "怎么止": "烧水，分开取水与便溺，挪营三里"},
        "水乡热": {"俗名": "打摆子", "起疫条件": ["在白芦川、湖区或镜水下游水边过夜", "雨季中，或雨季过后两个月内", "外来不满一年的人过半"], "每旬起疫_每占一项": 0.05,
                "季节": "只在上述月份", "起疫后每旬发病率": [0.03, 0.10], "病者死亡率_壮年": [0.01, 0.04], "病者死亡率_老幼": [0.05, 0.12],
                "拖累": "时好时坏，病者一月里半数日子起不来", "怎么止": "挪上高处，避开死水。旱季自歇"},
        "棚热": {"俗名": "发斑热", "起疫条件": ["围城或同棚过一月，每人铺位不足一席", "无处洗换衣被", "半饱过一季"], "每旬起疫_每占一项": 0.10,
               "季节": "寒旬多，挤着取暖，起疫率加 0.05", "起疫后每旬发病率": [0.04, 0.12],
               "病者死亡率_壮年": [0.06, 0.12], "病者死亡率_老幼": [0.10, 0.22], "拖累": "病者两旬不能上城", "怎么止": "隔棚，煮衣，减铺"},
        "冻伤": {"起疫条件": ["北方寒旬露营", "高脊与猴儿道夜宿", "缺棉衣或柴"], "每旬起疫_每占一项": None,
               "说明": "不传人，不掷起疫。占前两项之一便按下率发，缺衣柴取高", "起疫后每旬发病率": [0.02, 0.08],
               "病者死亡率_壮年": [0.01, 0.03], "病者死亡率_老幼": [0.05, 0.10], "拖累": "一成至两成的病者掉指头或脚趾，握不住工具"}},
    "修正": {"半饱过一季": "死亡率加倍，壮年老幼都算。冻伤不加倍", "人族": "换水土，水乡热的起疫率减半", "修士": "不免病，率与常人相同。骨伤好得快三成，不管疫",
           "泽族幼儿": "离水过二日是另一回事，照族群.json，不算疫"},
    "人口密度": {"接得住的数_每日": {"东角": 600, "芦口": 1500}, "营地": "一处水井供两千人为限，过了便算水源不够"},
    "例": "一处一万人的流民棚，痢疾三项占全，按 0.45 掷。起了，每旬病一成半，四旬到六成封顶。三分之二是壮年，半饱加倍，取中间值，死约一千一百人",
    "已经算过的死": {
        "大河人口账「当年多死」": "住在镜水五段、当年吃不够的人，每年百分之二，饥饿与病合计。常年的老死夭折已含在年增千分之三里",
        "没有算过的": ["离了河的人。账里只记他们走，路上、营地、船上、北岸棚里的死都没有算", "长城、白芦川、北境与诸国的人", "攻守两边的营地与围城"],
        "怎么避免重复": ["镜水五段城里起疫，先从该年「当年多死」里扣。那一年全河合计几万到十几万，按该段缺粮人数分摊。扣完仍有余，才另记新增",
                    "离乡的人从离开那一旬起用本表，不再摊「当年多死」", "人已在路上病死的，不要又算进北岸接得住的数",
                    "往事里的战损、驱逐途中死十五万，是已经结清的旧账，不拿本表回算", "重跑 --cut、--draw 后，「当年多死」会变，以重跑的那份为准"]}}


def fits(rows):
    """作者节点：T-17 丰水位首次低于石坎，此后不恢复，只容个别湿年短暂过水。"""
    r = {x["T"]: x for x in rows}
    first = next((t for t in sorted(r) if r[t]["丰水位"] < 0), None)
    after = [t for t in range(-16, T1 + 1) if r[t]["丰水位"] >= 0]
    return first == -17 and len(after) <= 3 and all(r[t]["过坎月数"] <= 4 for t in after) \
        and not any(t + 1 in after for t in after)


def xun_name(n):
    m, k = divmod(n - 1, 3)
    return "正二三四五六七八九十冬腊"[m] + "月" + "上中下"[k] + "旬"


def table(rows, side):
    out = []
    for r in rows:
        t = r["T"]
        if t < T0:
            continue
        s, h = side[t], r["丰水位"] - r["坎"]
        state = "四季有水" if r["上津月数"] == 12 else f"来水{r['上津月数']}个月" if r["上津月数"] else "无水"
        out.append({
            "T": t,
            "天镜湖丰水位_相对旧坎_m": round(r["丰水位"], 2), "丰水位_相对现坎_m": round(h, 2),
            "湖面_km2": round(r["湖面"], -2), "南方雨季_旧年为100": round(100 * r["雨季"]),
            "出湖水量_km3": round(r["出流"], 1), "过坎月数": r["过坎月数"],
            "大河上津_年均m3每秒": round(r["上津"]), "上津": state,
            "大河三汊_年均m3每秒": round(r["三汊"]), "三汊有水月数": r["三汊月数"],
            "暖水_年均m3每秒": s["暖水"], "苇河_年均m3每秒": s["苇河"],
            "白芦川收成_平年为100": s["收成"], "白芦川年景": s["川况"], "腹地夏牧草势_启动时为100": s["草势"], "北境草势_平年为100": s["北境草势"],
            "牧民到山口南坡": xun_name(s["旬"]), "牧民旬次": s["旬"],
            "冰湖蓄水_满为100": s["冰"], "冰湖险情": s["冰况"]})
    return out


def odds():
    """换掉种子，看断流早晚与凿低两米后的常流年数怎样散开。"""
    first, keep = [], []
    for s in range(1, 1501):
        r = {x["T"]: x for x in simulate(seed=s)}
        first.append(next((t for t in sorted(r) if r[t]["丰水位"] < 0), T1 + 1))
        k = {x["T"]: x for x in simulate([(-14, 2)], seed=s)}
        keep.append(next((i for i in range(T1 + 15) if k[i - 14]["上津月数"] < 12), T1 + 15))
    q = lambda a: [sorted(a)[int(len(a) * p)] for p in (.05, .25, .5, .75, .95)]
    return q(first), q(keep)


def example(cuts):
    rows = {r["T"]: r for r in simulate(cuts)}
    span = range(cuts[0][0], cuts[0][0] + 14)
    base = {r["T"]: r for r in simulate()}
    return {"凿": [{"年初": t, "凿低_m": h} for t, h in cuts],
            "上津有水月数": {str(t): rows[t]["上津月数"] for t in span},
            "上津年均_m3每秒": {str(t): round(rows[t]["上津"]) for t in span},
            "出湖_km3": {str(t): round(rows[t]["出流"], 1) for t in span},
            "比不凿多降_m": {str(t): round(base[t]["丰水位"] - rows[t]["丰水位"], 2) for t in span},
            "湖面丰水位_相对旧坎_m": {str(t): round(rows[t]["丰水位"], 2) for t in span}}


def head():
    past = [r for r in simulate() if -60 <= r["T"] < T0]
    decade = lambda a: [r for r in past if a <= r["T"] < a + 10]
    mean = lambda rs, k, n=0: round(sum(r[k] for r in rs) / len(rs), n)
    return {
        "说明": {
            "身份": "沙盘定案。由 tools/sandbox/climate.py 生成，不要手改",
            "种子": SEED,
            "挑种子的办法": "作者节点要求 T-17 首次低于石坎，此后不恢复。只留合乎此条的种子，再取启动时四季有水、凿低两米能常流三年的一枚",
            "底稿的前提": "从头到尾无人改动出湖口。人物一旦开凿、筑坝或大举引水，以 --cut、--draw 重算，天气序列不变",
            "年的算法": "T 年指当年正月到腊月。湖区雨季在十月至次年二月，丰水位在三月前后",
            "零点": "古渡西边旧出口的石坎坎顶",
            "三汊": "只计镜水与赤涧，未计农家井窖",
            "人口账": "没有人组织迁徙、赈济时的底稿。养得住含半饱的人：河水井水缺水年按每人 370 立方米算，支流按平年 750 算。「支流也种一季粟」是另一端。见 climate.py people()。离乡快慢是假设，戊组定了各部举动后以势力推演为准。各段次序：" + "、".join(x[0] for x in REACH),
            "草势": "腹地夏牧在长草滩以南七八百公里，决定牛群早晚。北境草势只随当地雨水",
            "暖水苇河": "年均。枯季约为四分之一与三分之一",
            "牧民": "栏名沿用旧称。记的是照旧日脚程折算的进川旬：前锋过谷口的日子加半个月。旧日在十月上旬。牧民旬次以正月上旬为 1",
            "冰湖": "白眼湖蓄水，满为 100。七十五以上称险。蓄水过七十八而当年偏暖，冰坝漏开，淹霜河沿岸。过九十五又逢大暖，整坝崩决，水头经岔河口南灌浑水。底稿没有崩决，人为堵漏或冰坝加高便可能推到那一步"},
        "知情": {
            "丰水位": ["jiukan-liangsheng", "shouhu-shuyuan"], "收成与年景": ["公开"],
            "旬次与草势": ["jiao-zu", "shou-jun"], "冰湖": ["kan-hu-ren", "yu-zu-xin-ke", "fen-shui-ba-guanli"],
            "大河流量": ["yan-he-chi-ren"], "人口账": ["shang-jin-cheng", "sha-zao-cheng", "san-cha-cheng", "xia-jin-cheng", "jing-kou-cheng"],
            "往后各年、趋势与种子": ["裁定者"]},
        "知多少": {
            "丰水位": "古渡尺人与守湖书院知道当年与往年，别人听说有迟早", "旬次与草势": "角族诸部与山口守军各知一部分",
            "冰湖": "霜河沿岸看湖人、羽族信客，岔河口两岸争分水坝的官吏", "大河流量": "沿河诸城各有水尺，只知本处涨落",
            "人口账": "各城只知本城井深与走了多少户"},
        "启动前五年": {
            "说明": "同一模型往回算。T-35 起水尺连涨四年，T-31 三月头一回落，比 T-32 低八厘米，约一掌。T-30 三月再落七厘米，T-29 只落一厘米",
            "知情": ["jiukan-liangsheng", "shouhu-shuyuan", "dai-tan-ren"],
            "知情说明": "古渡尺人、守湖书院与带滩人知道 T-31 落了一掌，没有外传。下游只看见这几年四季有水",
            "逐年": [{"T": r["T"], "天镜湖丰水位_相对旧坎_m": round(r["丰水位"], 2), "比上年_m": round(r["丰水位"] - q["丰水位"], 2),
                    "出湖水量_km3": round(r["出流"], 1), "大河上津_年均m3每秒": round(r["上津"]), "上津有水月数": r["上津月数"]}
                   for q, r in zip(past[-6:], past[-5:])]},
        "启动前三十年": [{"起": a, "止": a + 9, "丰水位_平均_m": mean(decade(a), "丰水位", 2),
                      "出湖_平均_km3": mean(decade(a), "出流", 1), "上津不足四季的年数": sum(r["上津月数"] < 12 for r in decade(a))}
                     for a in (-60, -50, -40)],
        "反事实示例": [example([(-14, 1.0)]), example([(-14, 2.0)]), example([(-14, 4.0)]), example([(-14, 2.0), (-9, 1.0)])]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cut", action="append", default=[], metavar="年:米")
    ap.add_argument("--width", type=float, default=1.0, help="新河宽度，旧口为 1")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--draw", action="append", default=[], metavar="年:立方公里")
    ap.add_argument("--release", action="append", default=[], metavar="年:成数")
    ap.add_argument("--people", action="store_true")
    ap.add_argument("--thrift", action="store_true", help="同 --people 用：支流两岸缺水年也只种一季粟")
    ap.add_argument("--sky", metavar="地区:年")
    ap.add_argument("--odds", action="store_true")
    a = ap.parse_args()
    if a.odds:
        for name, q in zip(("首次断流的 T 年", "T-14 凿低两米后四季有水的年数"), odds()):
            print(f"{name}：第 5、25、50、75、95 百分位为 {q}")
        return
    if a.sky:
        g, t = a.sky.split(":")
        if g not in SKY or not T0 <= int(t) <= T1:
            raise SystemExit(f"地区取 {'、'.join(SKY)}，年取 {T0} 至 {T1}")
        line, count = sky(simulate(), others(), g, int(t))
        print(f"{g} T{t}：{count}")
        for i, c in enumerate(line):
            rate = SKY[g].get(c, [0] * 12)[i // 3]
            seed = f"天气/{SEED}/{g}/T{t}/{c}/旬{i + 1}"
            print(f"  {xun_name(i + 1)}　{c}" + (f"　机率 {rate:.2f}　{seed}　面 {face(seed):.3f}" if c != "平" else ""))
        return
    pairs = lambda xs: [(int(x.split(":")[0]), float(x.split(":")[1])) for x in xs]
    cuts, draws, releases = pairs(a.cut), pairs(a.draw), pairs(a.release)
    rows = simulate(cuts, width=a.width, draws=draws)
    data = table(rows, others(releases=releases))
    folk, most = people(rows, a.thrift), people(rows, True)
    for d in data:
        d["大河人口账"] = folk[d["T"]] | {"支流也种一季粟": {k: most[d["T"]][k] for k in ("年初人口_万", "当年养得住_万", "当年离乡_万")}}
    if a.people:
        print("   T  出湖km3  年初人口  养得住  离乡  多死  五段井深（米）      五段人口（万）")
        for t, f in folk.items():
            if t >= T0:
                q = next(r["出流"] for r in rows if r["T"] == t)
                print(f"{t:>4} {q:>8.1f} {f['年初人口_万']:>8} {f['当年养得住_万']:>7} {f['当年离乡_万']:>5} {f['当年多死_万']:>5}  {f['井深_m']}  {f['各段人口_万']}")
        return
    if a.json:
        print(json.dumps(data, ensure_ascii=False, indent=1))
    else:
        print("   T 丰水位  现坎差  雨季 出湖km3  上津m3/s        三汊 收成    牧民到   冰湖")
        for d in data:
            print(f"{d['T']:>4} {d['天镜湖丰水位_相对旧坎_m']:>6.2f} {d['丰水位_相对现坎_m']:>6.2f} {d['南方雨季_旧年为100']:>5}"
                  f" {d['出湖水量_km3']:>6} {d['大河上津_年均m3每秒']:>6} {d['上津']:　<6} {d['大河三汊_年均m3每秒']:>5}"
                  f" {d['白芦川收成_平年为100']:>4}{d['白芦川年景']} {d['牧民到山口南坡']} {d['冰湖蓄水_满为100']:>3} {d['冰湖险情']}")
    touched = cuts or draws or releases
    if not touched and not fits(rows):
        raise SystemExit("不符：T-17 未成为首次断流，或其后恢复过常流")
    if not touched and not a.json and not sky_check(rows, others()):
        raise SystemExit("不符：旬天气与逐年降水对不上")
    if a.write:
        if touched:
            raise SystemExit("--write 只写无人动工的底稿，反事实结果请用 --json 另存")
        OUT.write_text(json.dumps(head() | {"旬天气": sky_table(rows, others()), "疫病": SICK, "逐年": data}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("已写入", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
