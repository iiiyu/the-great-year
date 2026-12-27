#!/usr/bin/env python3
"""数据对比图，连同逐图的文字版。只用标准库。

  python3 tools/sandbox/charts.py            重画 world/沙盘/图/ 下的对比图，重写 world/沙盘/图说.md
  python3 tools/sandbox/charts.py 三百里城   只画点到的几幅，图说照样整篇重写
  python3 tools/sandbox/charts.py --查       不写文件，只核图说与图是不是照现在的数生成的

一幅图和它的文字出自同一份数：先从正文的表读出来，再同时交给画笔和图说。
所以图说.md 不要手改。改了正文的表，重跑本脚本。
标「裁定」的几幅用的是角色不知道的数，图上盖红字，图说里单列一部分。
"""
import sys

import plates as P
from plates import INK, SOFT, FAINT, SEAL, WATER, MUTE, KAI, fmt, nums, md_table, tw

S = "world/沙盘/"
DOC = P.ROOT / S / "图说.md"
CHARTS = {}
CNUM = {c: i for i, c in enumerate("零一二三四五六七八九")}


def chart(name, title, part, src):
    def deco(f):
        CHARTS[name] = (f, title, part, src)
        return f
    return deco


def one(s, k=0):
    """格里的第 k 个数，没有就是 None。"""
    n = nums(s)
    return n[k] if len(n) > k else None


def cheng(s):
    """三成四、九分、二成，都化成百分数。"""
    v = 0
    if "成" in s:
        a, b = s.split("成")
        v = CNUM[a] * 10 + (CNUM[b] if b else 0)
    elif "分" in s:
        v = CNUM[s[0]]
    return v


# ---------- 画法 ----------

def matrix(p, y, names, cols, rh=42, x=60, name_w=200, size=21):
    """几栏共用行名的横条。cols: (栏名, 宽, 值列, 字列, 颜色)。每栏各用各的尺。返回末行下沿。"""
    cx = x + name_w
    for head, w, vals, texts, color in cols:
        p.t(cx, y, head, 20, INK if color == MUTE else color, font=KAI)
        cx += w
    y += 14
    p.line(x, y, 1540, y, INK, 1.4)
    for i, n in enumerate(names):
        yy = y + (i + 1) * rh
        p.t(x, yy - 8, n, size + 1, INK, font=KAI)
        p.line(x, yy + 4, 1540, yy + 4, FAINT, .8)
        cx = x + name_w
        for head, w, vals, texts, color in cols:
            room = w - 24 - max(tw(t, 19) for t in texts) - 8
            top = max(v or 0 for v in vals) or 1
            v = vals[i]
            if v:
                bw = max(v / top * room, 2)
                p.hbar(cx, yy - 24, bw, 18, color)
                p.t(cx + bw + 8, yy - 8, texts[i], 19, INK)
            else:
                p.t(cx, yy - 8, texts[i], 19, SOFT)
            cx += w
    return y + len(names) * rh + 10


def heat(p, x, y, title, heads, rows, cw=150, rh=58, lw=190):
    p.heading(x, y, title)
    y += 56
    for j, h in enumerate(heads):
        p.t(x + lw + j * cw + cw / 2, y, h, 19, SOFT, "middle")
    y += 12
    for i, (n, vals) in enumerate(rows):
        yy = y + i * rh
        p.t(x + lw - 14, yy + rh / 2 + 7, n, 20, INK, "end")
        for j, v in enumerate(vals):
            p.rect(x + lw + j * cw + 1, yy + 1, cw - 2, rh - 2, P.PAPER, FAINT, 1)
            if v:
                p.rect(x + lw + j * cw + 1, yy + 1, cw - 2, rh - 2, SEAL, op=round(.12 + .88 * v, 2))
            p.t(x + lw + j * cw + cw / 2, yy + rh / 2 + 7, f"{v * 100:.0f}%" if v else "不会", 20,
                P.PAPER if v > .5 else INK, "middle")
    return y + len(rows) * rh


# ---------- 甲　天下人看得见的 ----------

@chart("天下人口", "天下的人住在哪里", "天下", "锚点参数 第三节；族群与生活 第一节")
def c_people(p, out):
    rows = md_table(S + "锚点参数.md", "| 人族 | 万人 |")
    tot = next(r for r in rows if r[0] == "合计")
    L = [(r[0], one(r[1])) for r in rows if r[0] and r[0] != "合计"]
    R = [(r[2], one(r[3])) for r in rows if r[2] and r[2] != "合计"]
    ta, tb = one(tot[1]), one(tot[3])
    k = 520 / max(v for _, v in L)
    p.t(780, 190, f"人族　{fmt(ta)} 万", 28, INK, "end", KAI)
    p.t(820, 190, f"蛮荒　{fmt(tb)} 万", 28, SEAL, font=KAI)
    y = 215
    for i in range(max(len(L), len(R))):
        yy = y + i * 50
        if i < len(L):
            n, v = L[i]
            p.rect(790 - v * k, yy, v * k, 30, MUTE, rx=3)
            p.t(780 - v * k, yy + 22, f"{n}　{fmt(v)}", 20, INK, "end")
        if i < len(R):
            n, v = R[i]
            p.rect(810, yy, v * k, 30, SEAL, rx=3)
            p.t(820 + v * k, yy + 22, f"{n}　{fmt(v)}", 20, INK)
    p.line(800, 205, 800, y + 250, INK, 1.2)
    zu = md_table(S + "族群与生活.md", "| | 人族 | 泽族")
    zn = ["人族", "泽族", "角族", "羽族", "林族", "鳞族"]
    zr = next(r for r in zu if r[0].startswith("蛮荒人口"))[1:]
    Z = sorted(((n, one(s)) for n, s in zip(zn, zr)), key=lambda r: -r[1])
    un = float(P.md_find(S + "族群与生活.md", r"说不清归哪一支的，约 (\d+) 万").group(1))
    Z.append(("说不清的", un))
    zt = sum(v for _, v in Z)
    if zt != tb:
        raise SystemExit(f"蛮荒各族合 {zt} 万，与 {tb} 万对不上")
    p.heading(60, 540, "蛮荒这边，各族各多少")
    y2 = matrix(p, 590, [n for n, _ in Z], [("万人", 1200, [v for _, v in Z], [f"{fmt(v)}　占 {v / zt * 100:.0f}%" for _, v in Z], SEAL)], x=60, name_w=140)
    out(tables=[("各地人口，万人", ["边", "地方", "万人", "占本边"],
                 [["人族", n, fmt(v), f"{v / ta * 100:.0f}%"] for n, v in L] + [["蛮荒", n, fmt(v), f"{v / tb * 100:.0f}%"] for n, v in R]),
                ("蛮荒各族，万人", ["族", "万人", "占蛮荒"], [[n, fmt(v), f"{v / zt * 100:.0f}%"] for n, v in Z])],
        notes=[f"人族 {fmt(ta)} 万，中原一处就占了 {L[0][1] / ta * 100:.0f}%。蛮荒 {fmt(tb)} 万，散在五片，最多的是大河流域，{fmt(R[0][1])} 万。",
               f"蛮荒那 {fmt(dict(Z)['人族'])} 万人族世居山南。另有约 {fmt(un)} 万人说不清归哪一支，有各处小群，有几代混居的人家，也有不肯报的。"], y=y2, sub="沙盘启动时。上半左右两边同一把尺")


@chart("各族食量", "六族各吃多少", "裁定", "族群与生活 第一节")
def c_eat(p, out):
    rows = [(r[0], one(r[1]), one(r[2])) for r in md_table(S + "族群与生活.md", "| 族 | 食量，人族为 1 |")]
    zu = {z["名"]: sum(z["体重_kg"]) / 2 for z in P.J("族群", "族群")}
    per = rows[0][2]
    for n, k, v in rows:
        want = (zu[n] / zu["人族"]) ** .75
        if abs(want - k) > .011 or abs(k * per - v) > .06:
            raise SystemExit(f"{n}的食量 {k}、{v} 石与体重对不上，照体重是 {want:.2f}")
    rows.sort(key=lambda r: -r[2])
    k, x0, y = 1100 / max(v for *_, v in rows), 220, 215
    for i, (n, m, v) in enumerate(rows):
        yy = y + i * 62
        p.t(60, yy + 26, n, 24, INK, font=KAI)
        p.rect(x0, yy, min(v, per) * k, 36, MUTE, rx=3)
        if v > per:
            p.rect(x0 + per * k + 2, yy, (v - per) * k - 2, 36, SEAL, rx=3)
        p.t(x0 + max(v, per) * k + 12, yy + 26, f"{v:g} 石，人族的 {m:.2f} 倍", 20, INK)
    end = y + len(rows) * 62
    p.line(x0 + per * k, y - 14, x0 + per * k, end, INK, 1.6, "7 5")
    p.t(x0 + per * k + 8, y - 20, f"粮账每人一律记 {per:g} 石谷物", 20, INK)
    p.rect(x0, end + 14, 26, 18, MUTE)
    p.t(x0 + 36, end + 30, "账上的谷物管得住", 19, SOFT)
    p.rect(x0 + 260, end + 14, 26, 18, SEAL)
    p.t(x0 + 296, end + 30, "账外的乳、肉、鱼和山货", 19, SOFT)
    big = next(r for r in rows if r[0] == "角族")
    out(tables=[("成人一年吃多少，折成米", ["族", "食量，人族为 1", "折米，石", "比账上的谷物多出，石"], [[n, f"{m:.2f}", f"{v:g}", f"{v - per:.1f}" if v > per else "不多"] for n, m, v in rows])],
        notes=[f"角族一年折米 {big[2]:g} 石，账上只有 {per:g} 石谷物，余下 {big[2] - per:.1f} 石靠乳和肉。没了牲口，就要照三口发粮。",
               "照体重中数的四分之三次方推。羽族、泽族吃得比账上少。"], y=end + 44, sub="灰条在账上，红条在账外")


@chart("路上几日", "同一段路，各要走几日", "天下", "锚点参数 第二节「谁在走」；山川水文 第三节；诸国诸部 第九节")
def c_days(p, out):
    who = md_table(S + "锚点参数.md", "| 谁在走 |")
    road = one(next(r for r in md_table(S + "山川水文.md", "| 从哪到哪 |") if r[0] == "中城到王都")[1])
    rows = []
    for r in who:
        n = nums(r[1].replace(" 至 ", " "))
        v = P.V("锚点", "行程", "寻常批文") if len(n) > 1 else n[0]
        rows.append((r[0], r[1], road / v))
    rows.sort(key=lambda r: r[2])
    p.heading(60, 185, f"一　中城到王都，{fmt(road)} 公里")
    y = matrix(p, 235, [r[0] for r in rows], [("一日走多少", 260, [None] * len(rows), [r[1] for r in rows], MUTE),
               ("走到要几日", 1000, [r[2] for r in rows], [f"{r[2]:.1f}" if r[2] < 10 else f"{r[2]:.0f}" for r in rows], INK)], name_w=220)
    ms = [(r[0], r[1], one(r[2].replace("约", ""))) for r in md_table(S + "诸国诸部.md", "| 一条消息 |")]
    last = ""
    fixed = []
    for a, b, v in ms:
        a = last if a == "同上" else a
        last = a
        fixed.append((a, b, v))
    p.heading(60, y + 50, "二　一条消息，要几日")
    y = matrix(p, y + 100, [r[0] for r in fixed], [("怎么走", 310, [None] * len(fixed), [r[1] for r in fixed], MUTE),
               ("几日", 780, [r[2] for r in fixed], [fmt(r[2]) for r in fixed], WATER)], name_w=390)
    out(tables=[(f"中城到王都 {fmt(road)} 公里", ["谁在走", "一日", "几日走到"], [[r[0], r[1], f"{r[2]:.1f}" if r[2] < 10 else f"{r[2]:.0f}"] for r in rows]),
                ("一条消息要几日", ["消息", "怎么走", "日数"], [[a, b, fmt(v)] for a, b, v in fixed])],
        notes=["上半是照每日里程除出来的，路程一样，只比快慢，牛群、举族并不真走这条路。批文按一日 120 公里算。",
               "王都问遍五国那一条是约数，议事的日子另算。"], y=y, sub="快的一旬不到，慢的要半年")


@chart("三百里城", "三百里城，兵和砖都压在三处谷里", "长城", "营造钱粮 第一节")
def c_wall(p, out):
    rows = md_table(S + "营造钱粮.md", "| 城段 | 里 |")
    D = []
    for r in rows:
        n, kind = r[0].split("，")
        w = nums(r[5])
        D.append((n, kind, one(r[1]), one(r[2]), one(r[3]), one(r[4]), w, r[6]))
    total = sum(d[2] for d in D)
    x, k, y = 60, 1480 / total, 215
    p.t(60, 188, "由西到东，宽窄就是长短", 19, SOFT)
    for n, kind, li, *_ in D:
        w = li * k
        hv = kind == "重"
        p.rect(x, y + (0 if hv else 44), w - 3, 70 if hv else 26, SEAL if hv else MUTE)
        p.t(x + w / 2 - 1, y + 100, n, 21, INK, "middle", KAI)
        p.t(x + w / 2 - 1, y + 126, f"{fmt(li)} 里", 18, SOFT, "middle")
        x += w
    names = [f"{d[0]}，{d[1]}" for d in D]
    y = matrix(p, 400, names, [("守军，人", 330, [d[3] for d in D], [fmt(d[3]) for d in D], SEAL),
                               ("每里几人", 270, [d[3] / d[2] for d in D], [fmt(d[3] / d[2]) for d in D], MUTE),
                               ("剑仙", 210, [d[4] for d in D], [fmt(d[4]) for d in D], INK),
                               ("存砖，块", 260, [d[5] for d in D], [fmt(d[5]) for d in D], WATER),
                               ("悬石井，能用／全数", 230, [None] * 7, [f"{fmt(d[6][0])} ／ {fmt(d[6][1])}" if d[6] else "无" for d in D], MUTE)], name_w=190)
    hv = [d for d in D if d[1] == "重"]
    hl, hs = sum(d[2] for d in hv), sum(d[3] for d in hv)
    al = sum(d[3] for d in D)
    out(tables=[("七段由西到东", ["城段", "墙", "长，里", "守军", "每里几人", "剑仙", "存砖", "可用井／总数", "上次大修"],
                 [[d[0], d[1], fmt(d[2]), fmt(d[3]), fmt(d[3] / d[2]), fmt(d[4]), fmt(d[5]), f"{fmt(d[6][0])}／{fmt(d[6][1])}" if d[6] else "无", d[7]] for d in D])],
        notes=[f"三处谷段合 {fmt(hl)} 里，占全长 {hl / total * 100:.0f}%，站着段上守军的 {hs / al * 100:.0f}%。",
               "冷泉谷的井坏得最多，存砖却是三谷里最少的，上次大修也最早。后营八千人、机动剑仙三十位、北仓八百块砖不在图里。"], y=y, sub="沙盘启动时各段的守军、剑仙、存砖与悬石井")


@chart("谁在刻砖", "人最少的一拨，刻了一多半的砖", "长城", "锚点参数 第五节「平年与战时」")
def c_carve(p, out):
    D = [(r[0], one(r[1]), one(r[2]), one(r[3])) for r in md_table(S + "锚点参数.md", "| 谁在刻 |")]
    tn, tb = sum(d[1] for d in D), sum(d[3] for d in D)
    colors = [INK, SEAL, MUTE]
    y = 200
    for lab, idx, t, unit in (("剑仙", 1, tn, "位"), ("砖", 3, tb, "块")):
        p.t(60, y + 46, lab, 28, INK, font=KAI)
        p.t(60, y + 74, f"{fmt(t)} {unit}", 19, SOFT)
        x = 200
        for d, c in zip(D, colors):
            w = d[idx] / t * 1330
            p.rect(x, y, w - 3, 80, c)
            p.t(x + 14, y + 34, d[0], 22, P.PAPER, font=KAI)
            p.t(x + 14, y + 62, f"{fmt(d[idx])}，{d[idx] / t * 100:.0f}%", 19, P.PAPER)
            x += w
        y += 120
    y = matrix(p, y + 40, [d[0] for d in D], [("每人每年刻几块", 1200, [d[2] for d in D], [f"{d[2]:g}" for d in D], INK)])
    out(tables=[("平年一年", ["谁在刻", "人数", "占人数", "每人每年，块", "合计，块", "占砖数"],
                 [[d[0], fmt(d[1]), f"{d[1] / tn * 100:.0f}%", f"{d[2]:g}", fmt(d[3]), f"{d[3] / tb * 100:.0f}%"] for d in D])],
        notes=["后方专刻的人不站墙，一年里从容地养、从容地刻。常驻长城的人要归城、要出战，一年刻不满一块。"], y=y, sub="平年。上面一条是人，下面一条是他们刻出来的砖")


@chart("六家份额", "修墙的生意在谁手里", "长城", "营造钱粮 第三节")
def c_six(p, out):
    D = [(r[0], r[1].split("，")[0], cheng(r[2]), r[3]) for r in md_table(S + "营造钱粮.md", "| 家 | 当家 | 份额")]
    rest = 100 - sum(d[2] for d in D)
    D.append(("散商", "", rest, "零散"))
    y = matrix(p, 195, [d[0] for d in D], [("份额，百分之", 760, [d[2] for d in D], [fmt(d[2]) for d in D], SEAL),
               ("当家", 150, [None] * 7, [d[1] or "—" for d in D], MUTE), ("领哪里", 380, [None] * 7, [d[3] for d in D], MUTE)], name_w=150, rh=48)
    out(tables=[("领修份额", ["家", "当家", "份额", "领哪里"], [[d[0], d[1] or "—", f"{fmt(d[2])}%", d[3]] for d in D])],
        notes=[f"萧家一家占 {fmt(D[0][2])}%，将近第二、第三两家合起来那么多。牛铃谷分成两半，东半归萧家，西半归柴家。"], y=y, sub="沙盘启动时六家领修家与散商")


@chart("备战五级", "备战每上一级，银和砖各涨多少", "长城", "营造钱粮 第五节「备战往上走」「中原的百姓到哪一步不交」")
def c_level(p, out):
    A = md_table(S + "营造钱粮.md", "| 级 | 岁费")
    B = {r[0]: r for r in md_table(S + "营造钱粮.md", "| 备战 | 中原一户多出")}
    D = [(r[0], one(r[1]), one(r[2]), one(B[r[0]][2]), B[r[0]][3], r[3]) for r in A]
    y = matrix(p, 195, [d[0] for d in D], [("一年要银，万两", 500, [d[1] for d in D], [fmt(d[1]) for d in D], SEAL),
               ("一年产砖，块", 420, [d[2] for d in D], [fmt(d[2]) for d in D], WATER),
               ("中原一户一年交，两", 400, [d[3] for d in D], [f"{d[3]:.2f}　{d[4]}工钱" for d in D], MUTE)], name_w=130, rh=50)
    a, b = D[0], D[-1]
    out(tables=[("备战五级", ["级", "岁费，万两", "年产砖，块", "中原一户一年，两", "合壮工", "什么事会推上去"],
                 [[d[0], fmt(d[1]), fmt(d[2]), f"{d[3]:.2f}", d[4], d[5]] for d in D])],
        notes=[f"从平年到全面，银要 {b[1] / a[1]:.1f} 倍，砖只到 {b[2] / a[2]:.1f} 倍。银催得动民夫和粮车，催不动人身上长东西。",
               f"摊到中原一户，全年从 {a[3]:.2f} 两涨到 {b[3]:.2f} 两。单这一项逼不反人，怕的是同一年又决口、又歉收。"], y=y, sub="各级是规矩，不是预告。三栏各用各的尺")


@chart("五国旧欠", "北方五国，一年该交与已经欠下的", "银粮", "诸国诸部 第三节「守城赋」")
def c_debt(p, out):
    names = ["钧", "桓", "澄", "朔", "溟"]
    T = md_table(S + "诸国诸部.md", "| | 钧 | 桓 | 澄 |")
    quota, owe, yrs = ([one(c) for c in next(r for r in T if r[0].startswith(h))[1:]] for h in ("额派", "旧欠", "合几年"))
    x0, k, y = 200, 1180 / max(owe), 200
    p.rect(200, y - 22, 22, 16, MUTE)
    p.t(230, y - 7, "一年额派，万两", 19, INK)
    p.rect(400, y - 22, 22, 16, SEAL)
    p.t(430, y - 7, "旧欠，万两", 19, INK)
    p.t(1540, y - 7, "欠了几年的数", 19, SOFT, "end")
    y += 14
    for n, a, b, c in zip(names, quota, owe, yrs):
        p.t(170, y + 42, n, 34, INK, "end", KAI)
        p.hbar(x0, y + 6, a * k, 22, MUTE)
        p.t(x0 + a * k + 8, y + 24, fmt(a), 19)
        p.hbar(x0, y + 32, b * k, 22, SEAL)
        p.t(x0 + b * k + 8, y + 50, fmt(b), 19)
        p.t(1540, y + 42, f"{c:g} 年", 22, INK, "end")
        y += 82
    p.line(x0, 205, x0, y - 10, INK, 1.4)
    out(tables=[("五国守城赋，万两", ["国", "一年额派", "旧欠", "合几年"], [[n, fmt(a), fmt(b), f"{c:g}"] for n, a, b, c in zip(names, quota, owe, yrs)]
                 + [["合计", fmt(sum(quota)), fmt(sum(owe)), f"{sum(owe) / sum(quota):.1f}"]])],
        notes=[f"五国一年额派 {fmt(sum(quota))} 万两，旧欠 {fmt(sum(owe))} 万。欠过三年便当作拒认加派，眼下没有一国越线，最多的是澄，{max(yrs):g} 年。"], y=y, sub="沙盘启动时。两条共用一把尺")


@chart("街上的价", "壮工一日二百文，买得起什么", "银粮", "营造钱粮 第五节「街上的价」")
def c_street(p, out):
    wage = P.V("锚点", "粮钱", "壮工日钱")
    D = sorted(((r["物"], r["两"]) for r in P.J("营造", "物价")), key=lambda r: r[1])
    A, B = [r for r in D if r[1] < 1], [r for r in D if r[1] >= 1]
    money = lambda v: f"{fmt(v * 1000, 1)} 文" if v < 1 else f"{fmt(v, 1)} 两"

    def work(v):
        d = v / wage
        return f"{fmt(d, 1)} 日" if d >= 1 else f"一日挣 {fmt(1 / d, 0 if d <= .1 else 1)} 份"
    p.heading(60, 185, "一　一两以下")
    y = matrix(p, 235, [r[0] for r in A], [("价，文", 700, [r[1] for r in A], [fmt(r[1] * 1000, 1) for r in A], MUTE),
               ("合壮工多少工", 400, [None] * len(A), [work(r[1]) for r in A], MUTE)], name_w=360, rh=40)
    p.heading(60, y + 50, "二　一两以上，换一把尺")
    y = matrix(p, y + 100, [r[0] for r in B], [("合壮工几日", 700, [r[1] / wage for r in B], [fmt(r[1] / wage) for r in B], SEAL),
               ("价，两", 400, [None] * len(B), [fmt(r[1], 1) for r in B], MUTE)], name_w=360, rh=40)
    out(tables=[("价与工", ["东西", "价", "合壮工多少工"], [[n, money(v), work(v)] for n, v in D])],
        notes=[f"一两合一千文。石匠一日三百文。壮工的工按一日 {fmt(wage * 1000)} 文算，不吃不喝。一头耕牛要攒 {fmt(dict(D)['耕牛'] / wage)} 日，四境弟子一年的药食抵壮工 {fmt(dict(D)['四境弟子一年药食'] / wage)} 日。"], y=y, sub="沙盘启动时的市价")


@chart("旱盟", "旱盟三十万人，各家出了多少，死了多少", "往事", "诸国诸部 第七节")
def c_league(p, out):
    names = ["渠", "苍", "汀", "谷口诸部", "长铃盟", "沿河饥民营", "澜裔与义勇"]
    T = md_table(S + "诸国诸部.md", "| 旱盟出兵，万 |")
    a, d = [one(c) for c in T[0][1:]], [one(c) for c in T[1][1:]]
    D = sorted(zip(names, a, d), key=lambda r: -r[1])
    y = matrix(p, 195, [r[0] for r in D], [("出兵，万人", 560, [r[1] for r in D], [f"{r[1]:g}" for r in D], MUTE),
               ("死，万人", 380, [r[2] for r in D], [f"{r[2]:g}" for r in D], SEAL),
               ("每百人死几个", 360, [r[2] / r[1] * 100 for r in D], [f"{r[2] / r[1] * 100:.0f}" for r in D], INK)], name_w=180, rh=46)
    h = next(r for r in D if r[0] == "沿河饥民营")
    out(tables=[("T-38 旱盟", ["谁", "出兵，万人", "死，万人", "每百人死几个"], [[r[0], f"{r[1]:g}", f"{r[2]:g}", f"{r[2] / r[1] * 100:.0f}"] for r in D]
                 + [["合计", fmt(sum(a), 1), fmt(sum(d), 1), f"{sum(d) / sum(a) * 100:.0f}"]])],
        notes=[f"长铃盟人出得最多。死得最重的是沿河饥民营，{h[1]:g} 万人里没了 {h[2]:g} 万，他们是为口粮从军的。栎国没有参加。"], y=y, sub="T-38，两帅各管一谷")


@chart("宗门", "二百一十位在山剑仙，分在几家", "天下", "诸国诸部 第十三节")
def c_sect(p, out):
    D = []
    for r in md_table(S + "诸国诸部.md", "| 宗门（拟） |"):
        if r[0] == "合计":
            tot = one(r[2])
            continue
        m = [w for w in ("九位", "七位", "两位", "四位", "一位") if "城上" in r[4] and w in r[4]]
        up = {"九位": 9, "七位": 7, "两位": 2, "四位": 4, "一位": 1}[m[0]] if m else None
        D.append((r[0], r[1].split("，")[0], one(r[2]), up))
    y = matrix(p, 195, [d[0] for d in D], [("在山剑仙", 600, [d[2] for d in D], [fmt(d[2]) for d in D], INK),
               ("眼下在城上", 320, [d[3] for d in D], [fmt(d[3]) if d[3] else "多数不问" for d in D], SEAL),
               ("山门", 380, [None] * len(D), [d[1] for d in D], MUTE)], name_w=170, rh=48)
    out(tables=[("五家宗门与小宗", ["宗门（拟）", "山门", "在山剑仙", "眼下在城上"], [[d[0], d[1], fmt(d[2]), fmt(d[3]) if d[3] else "多数不问"] for d in D])],
        notes=[f"合计在山 {fmt(tot)} 位，城上 {fmt(sum(d[3] or 0 for d in D))} 位另算。柳门人最多，论自家在山的人数，最肯上城的是散寮。宗门的名字都是拟的。"], y=y, sub="沙盘启动时。两栏各用各的尺")


# ---------- 乙　裁定用的数 ----------

@chart("境界", "一境到绝顶，差在哪里", "裁定", "锚点参数 第四节、第六节")
def c_realm(p, out):
    T = md_table(S + "锚点参数.md", "| 境界 | 份数 |")
    ppl = {r[0]: r[1] for r in md_table(S + "锚点参数.md", "| 人族 | 在世人数 |")}

    def kj(s):
        return one(s) * (1000 if "MJ" in s or "km" in s else 1)
    D = []
    for r in T:
        D.append([r[0]] + r[1:] + [ppl.get(r[0], "")])
    names = [d[0] for d in D]
    col = lambda i, conv: [conv(d[i]) if nums(d[i]) else None for d in D]
    y = matrix(p, 195, names, [("份数", 170, col(1, one), [d[1] for d in D], MUTE), ("能用的储能", 290, col(2, kj), [d[2] for d in D], SEAL),
               ("爆发功率", 230, col(3, one), [d[3] for d in D], INK), ("近身一击", 230, col(4, kj), [d[4] for d in D], INK),
               ("感知熟剑", 200, col(5, kj), [d[5] for d in D], WATER), ("隔空御物", 210, col(6, one), [d[6] for d in D], WATER)], name_w=150, rh=48)
    P5 = [(k, v) for k, v in ppl.items()]
    p.heading(60, y + 50, "人族各境在世的人")
    conv = lambda s: one(s) * (10000 if "万" in s else 1)
    y = matrix(p, y + 100, [k for k, _ in P5], [("人", 1300, [conv(v) for _, v in P5], [v for _, v in P5], MUTE)], name_w=150, rh=40)
    out(tables=[("各境身上的力", ["境界", "份数", "能用的储能", "爆发功率", "近身一击", "感知熟剑", "隔空御物"], [d[:7] for d in D]),
                ("人族各境在世人数", ["境界", "在世人数"], [[k, v] for k, v in P5])],
        notes=["份数从一境到绝顶涨一百多倍，能用的储能涨六千倍。低境的人身上有细丝，大半还使不动。",
               "条是照原数画的，没有取对数，所以低处的几条短得几乎看不见。那正是差距的样子。"], y=y, sub="每栏各用各的尺，同一栏里可以比")


@chart("一趟的力", "成熟剑仙的一天，力花在哪里", "裁定", "修行细则 第九节；锚点参数 第六节")
def c_energy(p, out):
    full = next(one(r[2]) * 1000 for r in md_table(S + "锚点参数.md", "| 境界 | 份数 |") if r[0] == "五境成熟")
    D = []
    for r in md_table(S + "修行细则.md", "| 动作 | 付出 |"):
        v = one(r[1])
        if v is None or r[1].startswith(("收回", "付出照旧")):
            continue
        D.append((r[0], v))
    D.sort(key=lambda r: -r[1])
    y = matrix(p, 195, [d[0] for d in D], [("一次付出，千焦", 760, [d[1] for d in D], [f"{d[1]:g}" for d in D], SEAL),
               ("养足一日够几次", 320, [None] * len(D), [fmt(full // d[1]) for d in D], MUTE)], name_w=400, rh=44)
    out(tables=[("一次付出", ["动作", "千焦", f"{fmt(full)} 千焦够几次"], [[d[0], f"{d[1]:g}", fmt(full // d[1])] for d in D])],
        notes=[f"成熟剑仙养足了是 {fmt(full)} 千焦。次数是整除出来的，只做这一件事才有这么多。一口气倾尽，体温要升三度多，已到伤身的边缘。跃下贴墙减速另能收回 56 千焦。",
               "拨一支箭几乎不费力，拨一枚百公斤的石弹抵得上一百支箭，所以石弹来了是躲。"], y=y, sub="都以脚下有墙或地承力为准")


@chart("年纪与砖", "人越老，一块砖养得越久", "裁定", "锚点参数 第五节「刻一块砖」")
def c_age(p, out):
    T = md_table(S + "锚点参数.md", "| 身体与供养 |")
    brick = P.md_find(S + "修行细则.md", r"新砖付 ([\d.]+) 份")
    b = float(brick.group(1))
    D = [(r[0], one(r[1]), r[2]) for r in T]
    y = matrix(p, 195, [d[0] for d in D], [("一年长回几份", 460, [d[1] for d in D], [f"{d[1]:g}" for d in D], MUTE),
               ("一块砖要养，月", 640, [b / d[1] * 12 for d in D], [d[2] for d in D], SEAL)], name_w=330, rh=50)
    out(tables=[("刻一块砖，身体要养多久", ["身体与供养", "一年长回，份", "一块砖要养"], [[d[0], f"{d[1]:g}", d[2]] for d in D])],
        notes=[f"一块新砖付出 {b:g} 份，除以一年长回的份数就是要养的日子。壮年药食充足的人三个月补回来，过了一百六十岁要两年半。图上照二百份以下算。身上过了二百份，要养的日子加倍，过了三百份再加倍。",
               "流落在外、缺药少食的壮年人，长得比八十岁的人还慢。"], y=y, sub="同一块砖，换不同的人来刻")


@chart("川米去处", "川里八千万石余粮，平年去了哪里", "裁定", "营造钱粮 第五节「川里的米往哪里去」")
def c_rice(p, out):
    D = []
    for r in md_table(S + "营造钱粮.md", "| 去处 | 万石 | 走哪条路"):
        if r[0] == "合计":
            continue
        D.append((r[0], one(r[1]), not r[0].startswith(("北运", "出海", "上城"))))
    inn, outt = sum(d[1] for d in D if d[2]), sum(d[1] for d in D if not d[2])
    t = inn + outt
    y = 195
    x = 60
    for lab, v, c in (("留在川里", inn, MUTE), ("出川", outt, SEAL)):
        w = v / t * 1480
        p.rect(x, y, w - 3, 74, c)
        p.t(x + 16, y + 46, f"{lab}　{fmt(v)} 万石，{v / t * 100:.0f}%", 24, P.PAPER, font=KAI)
        x += w
    y += 130
    vm = max(d[1] for d in D)
    for n, v, i in D:
        p.t(560, y + 20, n, 20, INK, "end")
        p.hbar(576, y + 2, v / vm * 820, 24, MUTE if i else SEAL)
        p.t(576 + v / vm * 820 + 10, y + 21, fmt(v), 20)
        y += 44
    p.line(576, 312, 576, y - 6, INK, 1.4)
    out(tables=[("平年余粮的去处，万石", ["去处", "万石", "占余粮", "出不出川"], [[n, fmt(v), f"{v / t * 100:.0f}%", "不出川" if i else "出川"] for n, v, i in D]
                 + [["合计", fmt(t), "100%", ""]])],
        notes=["川里自己吃掉的口粮不在内。余下的四分之三没有出川，变成了肉、酒和陈谷。上城的只占百分之二。"], y=y, sub="扣去种子、损耗与川里口粮以后")


@chart("米价年景", "川里歉一成，王都的米贵多少", "裁定", "营造钱粮 第五节「运脚与王都米价」")
def c_price(p, out):
    heads = ["丰年", "平年", "九成", "八成七", "八成二"]
    D = [(r[0], [one(c) for c in r[1:]]) for r in md_table(S + "营造钱粮.md", "| 一石 | 丰年 |")]
    x0, x1, y0, y1, hi = 130, 1290, 700, 200, 6
    X = lambda i: x0 + i * (x1 - x0) / 4
    Y = lambda v: y0 - v / hi * (y0 - y1)
    for v in range(0, hi + 1):
        p.line(x0, Y(v), x1, Y(v), INK if v == 0 else FAINT, 1.5 if v == 0 else 1)
        p.t(x0 - 12, Y(v) + 6, str(v), 18, SOFT, "end")
    p.t(x0 - 12, y1 - 18, "两一石", 18, SOFT, "end")
    for i, h in enumerate(heads):
        p.t(X(i), y0 + 32, h if i < 2 else "川里年景" + h, 19, INK, "middle")
    style = {"两河口川米": (SEAL, "9 7"), "王都川米": (SEAL, None), "王都麦": (WATER, None), "王都粟": (INK, None)}
    for n, vs in D:
        c, dash = style[n]
        pts = [(X(i), Y(v)) for i, v in enumerate(vs)]
        for a, b in zip(pts, pts[1:]):
            p.line(*a, *b, c, 3, dash)
        for a in pts:
            p.dot(*a, 5.5, c)
        p.t(x1 + 20, pts[-1][1] + 7, f"{n}　{vs[-1]:g}", 21, INK, font=KAI)
    up = lambda n: next(v[4] / v[1] for k, v in D if k == n)
    out(tables=[("一石的价，两", ["米粮"] + heads, [[n] + [f"{v:.1f}" for v in vs] for n, vs in D])],
        notes=[f"川里只收到八成二的那一年，王都川米是平年的 {up('王都川米'):.1f} 倍，麦和粟各约 {up('王都麦'):.1f} 倍和 {up('王都粟'):.1f} 倍。",
               "两河口与王都之间差的是运脚、过闸、折耗和米行的利，平年一两一钱。中原自己歉收另算。"], y=y0 + 50, sub="横着看是川里的年景，从丰年到八成二")


@chart("收人", "容得下、肯收、养得住，是三个数", "裁定", "诸国诸部 第十一节")
def c_take(p, out):
    D, raw = [], {}
    for r in md_table(S + "诸国诸部.md", "| 地方 | 容得下，万 |"):
        D.append((r[0], r[1], one(r[2]), r[3], r[5]))
        raw[r[0]] = r[2]
    k = 1000 / 240
    x0, y = 250, 200
    for lab, c, xx in (("容得下", FAINT, 250), ("三年肯收", WATER, 390), ("自家粮养得住", SEAL, 560)):
        p.rect(xx, y - 22, 22, 16, c)
        p.t(xx + 30, y - 7, lab, 19)
    p.t(1540, y - 7, "万人　容得下 ／ 肯收 ／ 养得住", 18, SOFT, "end")
    y += 10
    for n, a, b, c, why in D:
        plain = a.isdigit()
        p.t(x0 - 16, y + 32, n, 23, INK, "end", KAI)
        if plain:
            p.hbar(x0, y + 4, int(a) * k, 40, FAINT)
        if b:
            p.hbar(x0, y + 8, b * k, 15, WATER)
        cv = one(c)
        if cv:
            p.hbar(x0, y + 26, cv * k, 15, SEAL)
        if not b:
            p.t(x0 + 10, y + 31, "一个不收" if "，" not in raw[n] else "眼下 " + raw[n], 19, SOFT)
        p.t(1540, y + 32, f"{a} ／ {fmt(b)} ／ {c}", 20, INK, "end")
        y += 54
    p.line(x0, 208, x0, y, INK, 1.4)
    out(tables=[("各处收人，万人", ["地方", "容得下", "三年肯收", "自家粮养得住", "为什么不多收"], [[n, a, raw[n], c, w] for n, a, b, c, w in D])],
        notes=[f"十处合起来，眼下三年肯收 {fmt(sum(d[2] for d in D))} 万。渠国地方最大，肯收一半，粮只养得住四成。白芦川粮最多，公开一个不收。北方五国要晏朝先立册付钱，眼下是零，付了钱三年收 45 万。下津肯收四十万、镜口十五万，都在大河流域以内，收的是上游来的人，不算走出去的去处，不列。",
               "容得下一栏有几处没核过，或只按年、按季算，图上不画底条，数照原文写在右边。"], y=y + 6, sub="沙盘启动时各家自己的打算，没有谈过")


@chart("海船", "全天下的船都来，一年能运多少", "裁定", "山川水文 第六节")
def c_sea(p, out):
    D = []
    for r in md_table(S + "山川水文.md", "| 一年能做多少 |"):
        n = nums(r[3])
        D.append((r[0].split("，")[0], r[0].split("，")[1], one(r[1]), one(r[2]), n[0], n[1]))
    y = matrix(p, 195, [d[0] for d in D], [("长线运人，万人", 330, [d[2] for d in D], [f"{d[2]:g}" for d in D], WATER),
               ("短驳运人，万人", 330, [d[3] for d in D], [f"{d[3]:g}" for d in D], WATER),
               ("或短驳全运粮，万吨", 330, [d[4] for d in D], [f"{d[4]:g}" for d in D], MUTE),
               ("这些粮够多少万人吃一年", 310, [d[5] for d in D], [f"{d[5]:g}" for d in D], SEAL)], name_w=180, rh=56)
    y += 40
    ships = md_table(S + "山川水文.md", "| 海船 | 人族 |")
    p.heading(60, y, "船有多少")
    y = matrix(p, y + 50, [r[0] for r in ships], [("人族，艘", 520, [one(r[1]) for r in ships], [r[1] for r in ships], INK),
               ("东海商盟，艘", 480, [one(r[2]) for r in ships], [r[2] for r in ships], MUTE),
               ("一艘载", 300, [None] * 2, [f"{r[3]}或 {r[4]}" for r in ships], MUTE)], name_w=180, rh=48)
    out(tables=[("一年能做多少", ["动用", "怎样", "长线运人，万", "短驳运人，万", "或短驳全运粮，万吨", "够多少万人吃一年"],
                 [[a, b] + [f"{v:g}" for v in r] for a, b, *r in D]),
                ("海船", ["船", "人族，艘", "东海商盟，艘", "载货", "或载客"], [r[:5] for r in ships])],
        notes=["几栏用的是同一批船，只能选一样，不能相加。岸上若不添棚，短驳一季最多接住 25 万人。",
               "同样的船，运粮比运人多养活几倍。粮却难进内陆，出港六百公里，拉车的牛和赶车的人就把它吃完了。"], y=y, sub="看船和潮口，还没算岸上接不接得住")


@chart("湖水去哪了", "七十来年里，湖少收了多少水", "裁定", "山川水文 第四节「近百年为什么陡」")
def c_water(p, out):
    m = P.md_find(S + "山川水文.md", r"入湖河水从每年 (\d+) 立方公里落到 (\d+)，湖面降雨从 (\d+) 落到 (\d+)")
    r0, r1, a0, a1 = (int(v) for v in m.groups())
    short = ["日照慢慢减弱", "湖东草木退化，雨往海边缩", "上游新垦田引水"]
    D = []
    for s, r in zip(short, md_table(S + "山川水文.md", "| 来由 | 入湖河水少了 |")):
        D.append((s, one(r[1]) or 0, one(r[2]) or 0, r[3]))
    if (sum(d[1] for d in D), sum(d[2] for d in D)) != (r0 - r1, a0 - a1):
        raise SystemExit("湖水三项来由与总数对不上")
    k, y0 = 3.2, 660
    colors = [MUTE, INK, SEAL]
    top = r0 + a0
    xs, bw = 130, 170
    p.rect(xs, y0 - top * k, bw, top * k, WATER)
    p.t(xs + bw / 2, y0 - top * k - 14, f"{top}", 26, INK, "middle", KAI)
    p.t(xs + bw / 2, y0 + 32, "从前一年进湖", 20, INK, "middle")
    x = xs + 290
    lev = top
    for (n, a, b, can), c in zip(D, colors):
        v = a + b
        p.line(x - 120, y0 - lev * k, x + bw, y0 - lev * k, SOFT, 1, "4 5")
        p.rect(x, y0 - lev * k, bw, v * k, c)
        lev -= v
        p.t(x + bw / 2, y0 - lev * k + 32, f"−{fmt(v)}", 26, INK, "middle", KAI)
        p.t(x + bw / 2, y0 + 32, n if tw(n, 20) < 270 else n.split("，")[0], 20, INK, "middle")
        p.t(x + bw / 2, y0 + 60, f"人能改吗：{can}", 18, SEAL if can == "能" else SOFT, "middle")
        x += 290
    p.line(x - 120, y0 - lev * k, x + 100, y0 - lev * k, SOFT, 1, "4 5")
    p.rect(x, y0 - lev * k, bw, lev * k, WATER)
    p.t(x + bw / 2, y0 - lev * k - 14, f"{fmt(lev)}", 26, INK, "middle", KAI)
    p.t(x + bw / 2, y0 + 32, "如今一年进湖", 20, INK, "middle")
    p.line(60, y0, 1540, y0, INK, 1.6)
    out(tables=[("一年进湖的水，立方公里", ["来由", "入湖河水少了", "湖面雨少了", "合计", "人能不能改"],
                 [[n, fmt(a) if a else "0", fmt(b) if b else "0", fmt(a + b), c] for n, a, b, c in D]
                 + [["合计", str(r0 - r1), str(a0 - a1), str(r0 + a0 - r1 - a1), ""]]),
                ("前后", ["", "从前", "如今"], [["入湖河水", str(r0), str(r1)], ["湖面降雨", str(a0), str(a1)], ["合计", str(r0 + a0), str(r1 + a1)]])],
        notes=["河水和落在湖面上的雨加在一起算。三项里只有新垦田引水是人眼下改得动的，那些田也救过许多逃荒的人。份额是创作取值。"], y=y0 + 70, sub="入湖河水加湖面降雨，立方公里每年")


@chart("谁说谁的话", "谁能说谁的话", "天下", "语言与交流 第二节")
def c_speech(p, out):
    rows = md_table(S + "语言与交流.md", "| 谁学 ＼ 哪种话 |")
    heads = ["北语", "泽语", "牧语", "崖语", "林语", "海语"]
    LV = {"本族": (1, "本族"), "说": (.72, "说"), "样": (.4, "走样"), "听": (.15, "只听懂"), "缺": (0, "听不全")}
    x0, y, cw, rh = 300, 236, 200, 82
    for i, h in enumerate(heads):
        p.t(x0 + i * cw + cw / 2, y - 16, h, 26, INK, "middle", KAI)
    cells = []
    for r, row in enumerate(rows):
        yy = y + r * rh
        p.t(x0 - 24, yy + rh / 2 + 8, row[0], 27, INK, "end", KAI)
        for i, c in enumerate(row[1:7]):
            key = "本族" if c.startswith("本族") else c[0]
            o, word = LV[key]
            more = c[len(key):].lstrip("，")
            p.rect(x0 + i * cw + 2, yy + 2, cw - 4, rh - 4, "none" if not o else (SEAL if key == "本族" else INK), None if o else FAINT, 1, op=o or None)
            col = P.PAPER if o > .5 else INK
            p.t(x0 + i * cw + cw / 2, yy + (38 if more else 49), word, 24, col, "middle", KAI)
            if more:
                p.t(x0 + i * cw + cw / 2, yy + 62, more, 15, col, "middle")
        cells.append([row[0]] + row[1:7])
    out(tables=[("学满十年的大人，学到头是什么样", ["谁学"] + heads, cells)],
        notes=["说，外乡口音而已。走样，听得懂，一开口就知道是哪族。只听懂，自己开口不成话。听不全，听也听不全。",
               "角族同林族两边都低、都慢，学得最像。羽族的话又尖又快，角族听不全，林族只听个大概。所以山南的常礼是各说各的，互相听得懂，数目和约定改说渡口话。"],
        y=y + rh * len(rows), sub="横着看一族能学到哪里，竖着看一门话谁学得了")


@chart("渡口话", "渡口话一页通", "天下", "语言与交流 第三节")
def c_pidgin(p, out):
    src = S + "语言与交流.md"
    sounds = P.md_find(src, r"> (啊依呜[^\n]+)").group(1).split("　")
    row = md_table(src, "| 一 | 二 | 三 |")[0]
    words = dict((r[0], r[1]) for r in md_table(src, "| 渡口话 | 意思 | 来处 |"))
    pick = ["啊", "呣", "噜噜", "依啊", "嗒依", "呜嗒", "咕嗒", "嗒拉", "啊拉", "嘎哩", "嘟咕", "咕噜", "哈哩", "依嘀", "嗒嗒", "哈呜", "嘟嘟", "呼依"]
    W = [(k, words[k].split("。")[0]) for k in pick if k in words]
    p.t(60, 176, "十五个字音", 26, SEAL, font=KAI)
    for r, g in enumerate(sounds):
        for i, ch in enumerate(g):
            x, y = 60 + i * 92, 196 + r * 92
            p.rect(x, y, 86, 86, "none", SOFT, 1.2)
            p.t(x + 43, y + 59, ch, 46, INK, "middle", KAI)
    p.t(400, 176, "一到十", 26, SEAL, font=KAI)
    for i, ch in enumerate(row):
        x = 400 + i * 114
        p.rect(x, 196, 106, 118, INK, op=.9)
        p.t(x + 53, 256, ch, 46, P.PAPER, "middle", KAI)
        p.t(x + 53, 296, "一二三四五六七八九十"[i], 20, P.PAPER, "middle")
    p.t(400, 366, "先会这十八个词", 26, SEAL, font=KAI)
    for i, (k, v) in enumerate(W):
        x, y = 400 + i % 3 * 380, 412 + i // 3 * 44
        p.t(x, y, k, 28, INK, font=KAI)
        p.t(x + 82, y, v, 20, SOFT)
    out(tables=[("十五个字音", ["啊", "依", "呜"], [list(g) for g in sounds]), ("一到十", list("一二三四五六七八九十"), [row]), ("先会这十八个词", ["渡口话", "意思"], [list(w) for w in W])],
        notes=["没有唇音，没有齿音，没有声调，拖长也算同一个音，所以六张嘴大致都说得来。第三个韵不必撮嘴。例外是一个「呣」，乳，鳞族说成「唔」。",
               "嘴上的数靠不住，四会听成一，隔远了六会听成二。光说不算数，要伸手比，要打绳结。成交说「呣 哈哩」，乳和米。"],
        y=690, sub="六族买卖赶路用的通商话")


@chart("伤亡分档", "中了以后落在哪一档", "裁定", "修行细则 附「伤亡结算」")
def c_wound(p, out):
    heads = ["当场死", "危伤", "重伤", "轻伤"]
    D = [(r[0], [one(c) for c in r[1:]]) for r in md_table(S + "修行细则.md", "| | 当场死 | 危伤 |")]
    ops = [1, .68, .4, .17]
    x0, wd, y = 330, 1200, 200
    x = x0
    for h, o in zip(heads, ops):
        p.rect(x, y - 22, 22, 16, SEAL, op=o)
        p.t(x + 30, y - 7, h, 19)
        x += 130
    y += 14
    for n, vs in D:
        p.t(x0 - 18, y + 38, n, 23, INK, "end", KAI)
        x = x0
        for v, o in zip(vs, ops):
            w = v / 100 * wd
            p.rect(x, y, w - 2, 58, SEAL, op=o)
            p.t(x + w / 2 - 1, y + 37, fmt(v), 21, P.PAPER if o > .5 else INK, "middle")
            x += w
        y += 78
    out(tables=[("每百个中了的人", ["谁"] + heads, [[n] + [fmt(v) for v in vs] for n, vs in D])],
        notes=["说的是已经中了的人，不是上阵的人。危伤一个时辰内没人救必死。披甲把士卒当场死的减了一半，减下来的都落在轻伤里。"], y=y, sub="每百个中了的人里，各档几个")


@chart("哨上听望", "一个哨兵，多远能觉出人来", "裁定", "修行细则 附「伤亡结算」第六条")
def c_watch(p, out):
    A = [(r[0], [one(c) for c in r[1:]]) for r in md_table(S + "修行细则.md", "| 被望见，距哨 |")]
    B = [(r[0], [one(c) for c in r[1:]]) for r in md_table(S + "修行细则.md", "| 被听见，距哨 |")]
    ha, hb = ["白昼", "有月", "无月或阴"], ["潜行", "行军、攀爬", "打桩、凿石"]
    y = heat(p, 60, 190, "被望见", ha, A, cw=170)
    heat(p, 830, 190, "被听见", hb, B, cw=170)
    pc = lambda v: f"{v * 100:.0f}%" if v else "不会"
    out(tables=[("被望见", ["离哨"] + ha, [[n] + [pc(v) for v in vs] for n, vs in A]), ("被听见", ["离哨"] + hb, [[n] + [pc(v) for v in vs] for n, vs in B])],
        notes=["按十来个人、不点火算，每个时辰或每挪一段路掷一回，望与听各掷。没有月亮的夜里，过了五十米几乎望不见，打桩凿石的动静，三百米到一公里还有两成听得见。",
               "哨困了、欠着饷或正换班，减半。报过警的一夜，乘一倍半。"], y=y, sub="颜色越深，越容易被发觉")


# ---------- 早先七幅图解的文字版 ----------

def old_plates():
    V, J = P.V, P.J
    z = V("锚点", "长城", "丈")
    prof = md_table(S + "山川水文.md", "从南到北")
    cal, leak = J("营造", "一砖日历"), J("营造", "漏银_每砖两")
    price = J("锚点", "粮钱", "砖价细目_两")
    zu = [r for r in J("族群", "族群") if not r.get("仅裁定者")]
    dec, yrs = J("天时", "启动前三十年"), [r for r in J("天时", "启动前五年", "逐年") if r["T"] < V("锚点", "纪年", "启动")]
    lake = "天镜湖丰水位_相对旧坎_m"
    wars = sorted(J("往事", "战史"), key=lambda w: w["T"] if isinstance(w["T"], (int, float)) else w["T"][0])
    per, fs = J("营造", "存粮", "人均年_石"), J("势力", "势力")
    tax, use, lk = J("营造", "守城赋"), J("锚点", "粮钱", "守城赋细目_万两"), J("营造", "全城漏银_万两")
    q, rt = tax["额派_万两"], tax["当年实收率"]
    got = sum(q[k] * rt[k] for k in q)
    back = tax["旧欠_万两"] * tax["旧欠年补解率"]
    borrow = sum(use.values()) - got - back - tax["长城自有收入"]
    y4 = lambda t: P.tname(t if isinstance(t, (int, float)) else t[0]) + ("" if isinstance(t, (int, float)) or t[0] == t[-1] else f" 至 {P.tname(t[-1])}")
    past = {e["id"]: e for e in J("往事", "往事")}
    dyn = {d["名"]: d for d in J("往事", "王朝")}
    op, ago = V("锚点", "纪年", "开篇"), J("锚点", "纪年", "距开篇_年")
    truce = next(r for r in md_table("world/文明年表.md", "距开篇约数") if "休战" in r[1])
    tr = [op - v for v in nums(truce[0])]
    yan = -nums(P.md_find(S + "诸国诸部.md", r"立国约 T-(\d+)").group(1))[0]
    cy = next(r["元年_T"] for r in J("族群", "纪年称呼_拟", "规则") if r["名"] == "城约")
    T0 = lambda t: t if isinstance(t, (int, float)) else t[0]
    ev = [(past["shankou-chuyu"]["T"], "找到山口"), (past["zushi-zhi-zheng"]["T"], "剑道祖师（约）"), (op - ago["星象记录"], "星象与雨季的变化见于记录"),
          (past["hu-xue"]["T"], "湖学最盛"), (op - ago["湖岸退水"], "湖岸退水渐成常态"), (past["lan-chao-bengjie"]["T"], "澜朝崩解"),
          (op - ago["农牧互利"], "白芦川农牧互利"), (past["bailu-zhi-yue"]["T"], "《白芦之约》"), (past["shier-cun"]["T"], "十二村"),
          (past["bailu-zhanzheng"]["T"], "白芦战争"), (op - ago["建城"], "长城开工"), (cy, "《城约》，守城赋由此起"), (op - ago["萧家入行"], "萧家入行"),
          (tr, "长期休战"), ([dyn["昭"]["起"], dyn["昭"]["止"]], "昭朝统一蛮荒诸部"), (yan, "晏朝立国"), (past["san-cheng"]["T"], "三城共治，末年清查")]
    ev += [(e["T"], f"议凿湖口：{e['结果'].split('，')[0]}") for e in past["yi-zao"]["三次"]]
    ev.sort(key=lambda e: T0(e[0]))
    facts = [["重墙", f"高 {fmt(V('锚点', '长城', '重墙高'))} 丈，约 {V('锚点', '长城', '重墙高') * z:.0f} 米，顶厚 {V('锚点', '长城', '重墙顶厚'):g} 米，底厚 {V('锚点', '长城', '重墙底厚'):g} 米"],
             ["墙下高坎", f"{fmt(V('锚点', '长城', '高坎'))} 丈，约 {V('锚点', '长城', '高坎') * z:.0f} 米，天然岩壁"],
             ["轻墙", f"{fmt(V('锚点', '长城', '轻墙高'))} 丈，约 {V('锚点', '长城', '轻墙高') * z:.1f} 米，墙下是更深的崖"],
             ["归城砖道", f"宽 {V('锚点', '长城', '砖道宽'):g} 米，每隔 {V('锚点', '长城', '砖道间距'):g} 米一道，三谷共 {sum(s['归城砖道'] for s in J('营造', '城段'))} 道"],
             ["一块剑砖", f"长 {V('锚点', '长城', '砖长'):g} 米，高 {V('锚点', '长城', '砖高'):g} 米，厚 {V('锚点', '长城', '砖厚'):g} 米，重 {V('锚点', '长城', '砖重'):g} {J('锚点', '长城', '砖重')['单位']}"]]
    grain = lambda f: fmt(f["钱粮"]["存粮_万石"] / (f["人口_万"] * per) * 12, 1) if f["人口_万"] and f["钱粮"]["存粮_万石"] else "—"
    return [
        ("剖面", "山口与长城的剖面", "山川水文 第一节", [("由南到北，山口的坡", ["地方", "离墙", "海拔"], [r[:3] for r in prof]), ("墙与坎", ["部位", "尺寸"], facts)],
         ["坡缓得走着看不出，直到墙下才陡起三十丈。南面与归城砖道是剑砖，墙心是土石，北面是毛石。墙没有门，旧日上坎的盘道筑城时凿断了。"]),
        ("一砖", "一块砖的一百五十天", "营造钱粮 第四节", [("谁经手，留下什么票", ["第几日", "做什么", "留下的票", "累计垫出，两"], [[f"{c['起']} 至 {c['止']}", c["事"], c["票"], str(c["累计付_两"])] for c in cal]),
            ("价里漏掉多少，两", ["项", "价", "漏"], [[k, fmt(v), fmt(leak[k])] for k, v in price.items()] + [["合计", fmt(sum(price.values())), fmt(sum(leak.values()))]])],
         [f"银子大半压在刻字那三日，漏得最多的也是药食供养。结算时再认利息与经手 {fmt(sum(price.values()) - cal[-1]['累计付_两'])} 两。银子比砖晚到半年。"]),
        ("身量寿数", "六族身量与寿数", "族群与生活 第一节", [("常人", ["族", "身高，米", "体重，公斤", "成年", "寿数", "孕育"],
            [[r["名"], "{:.2f} 至 {:.2f}".format(*r["身高_m"]), "{} 至 {}".format(*r["体重_kg"]), f"{r['成年_岁']} 岁", "{} 至 {}".format(*r["常人寿数"]), r["孕育"].split("，")[0]] for r in zu])],
         [f"人族成人 1.6 至 1.9 米。角族最高，到得了 3 米，羽族最矮。林族四十岁才成年，寿数也最长。修行的人活得长些，人族有记载的最高寿约 {fmt(V('锚点', '修行者', '人族最高寿'))} 岁。"]),
        ("湖水位", "天镜湖水尺", "山川水文 第四节", [("十年平均", ["年段", "最高水位，比旧坎高", "一年出湖，立方公里", "上津不是四季有水的年数"],
            [[f"{P.tname(d['起'])} 至 {P.tname(d['止'])}", f"+{d['丰水位_平均_m']:.2f} 米", f"{d['出湖_平均_km3']:g}", str(d["上津不足四季的年数"])] for d in dec]),
            ("近五年", ["年", "最高水位，比旧坎高", "一年出湖，立方公里"], [[P.tname(r["T"]), f"+{r[lake]:.2f} 米", f"{r['出湖水量_km3']:g}"] for r in yrs])],
         [f"连涨几年后头一回落，比上年低 {-yrs[-1]['比上年_m'] * 100:.0f} 厘米。只记到沙盘启动那天已经刻下的，往后哪年水够不到坎顶，走到了才知道。"]),
        ("年表", "三千年长轴", "文明年表；往事补证", [("大事", ["年", "事"], [[y4(t), n] for t, n in ev]),
            ("历次大战，攻方人数", ["年", "仗", "攻方，万人"], [[y4(w["T"]), w["名"].split("（")[0], fmt(w["攻_万"], 1)] for w in wars])],
         [f"T 以{P.XIAO}出生为零，旧事都是约数。启动以后的事留给推演。"]),
        ("兵粮收人", "各家的底", "诸国诸部 第一节", [("沙盘启动时", ["边", "谁", "人口，万", "常备兵，万", "剑仙", "大修士", "存粮够吃，月", "三年肯收，万"],
            [[f["边"], f["名"], fmt(f["人口_万"]) if f["人口_万"] else f.get("人口说明", "—"), fmt(f["军力"]["常备_万"], 1) if f["军力"]["常备_万"] else "无", str(f["军力"]["剑仙"]),
              str(f["军力"].get("大修士_含剑仙") or "—"), grain(f), (fmt(f["难民"]["三年肯收_万"]) if f["难民"].get("眼下肯收_万", 1) else f"付钱后 {fmt(f['难民']['三年肯收_万'])}") if f["难民"]["三年肯收_万"] else ("不收" if f["人口_万"] else "—")]
             for side in ("人族", "蛮荒") for f in fs if f["边"] == side])],
         [f"存粮取往年五月青黄不接时的数，按每人每年 {per} 石折。长铃盟粮少，靠牲畜。肯收的数是各家眼下自己愿意的，没有谈过。北方五国要晏朝先付钱，眼下一个也没有。大修士一栏把剑仙也算在内。"]),
        ("银路", "守城赋的来路与去路", "营造钱粮 第五节", [("谁出，万两", ["来路", "额派", "当年到了", "当年欠", "旧欠"],
            [[k, fmt(q[k]), fmt(q[k] * rt[k]), fmt(q[k] - q[k] * rt[k]), fmt(tax["旧欠分国_万两"][k])] for k in q]
            + [["补解旧欠", "", fmt(back), "", ""], ["城内税租", "", fmt(tax["长城自有收入"]), "", ""], ["当年新借", "", fmt(borrow), "", ""]]),
            ("花在哪里，万两", ["去路", "一年", "其中漏掉"], [[k, fmt(v), {"守军": f"名册空额 {fmt(lk['守军空额'], 1)}"}.get(k, fmt(lk[k], 1) if isinstance(lk.get(k), (int, float)) else "—")]
             for k, v in sorted(use.items(), key=lambda kv: -kv[1])])],
         [f"平年一年约 {fmt(sum(use.values()))} 万两。剑砖只占 {fmt(use['剑砖'])} 万，漏得最多的是军饷名册。"]),
    ]


# ---------- 写 ----------

def md_t(caption, head, rows):
    body = [f"**{caption}**", "", "| " + " | ".join(head) + " |", "|" + " --- |" * len(head)]
    return body + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows] + [""]


def link(src):
    out = []
    for s in src.split("；"):
        n, _, rest = s.strip().partition(" ")
        path = f"../{n}.md" if n == "文明年表" else f"{n}.md"
        out.append(f"[{n}]({path})" + (f"　{rest}" if rest else ""))
    return "；".join(out)


def build(draw):
    """画点到的图，返回整篇图说。"""
    art = {}
    for name, (f, title, part, src) in CHARTS.items():
        p = P.Plate(name + ".svg", title, "", 0)
        got = {}
        f(p, lambda **k: got.update(k))
        p.sub = got["sub"]
        y = got["y"] + 44
        p.line(60, y - 26, 1540, y - 26, SOFT, 1)
        for n in got["notes"]:
            y = p.para(60, y + 6, n, 20, 1460, SOFT)
        if part == "裁定":
            p.t(1540, 82, "裁定用，角色至多知道一部分", 20, SEAL, "end", KAI)
        p.H = int(y + 56)
        if name in draw:
            p.save("出处：" + src.replace("；", "、"), "charts.py")
        art[name] = (title, got["sub"], got["tables"], got["notes"], src, part)
    order = [("早先七幅图解", [(n, t, "", tb, no, s) for n, t, s, tb, no in old_plates()])]
    for key, h in (("天下", "天下"), ("长城", "长城与砖"), ("银粮", "银两与物价"), ("往事", "往事"), ("裁定", "裁定用的数")):
        order.append((h, [(n, a[0], a[1], a[2], a[3], a[4]) for n, a in art.items() if a[5] == key]))
    total = sum(len(v) for _, v in order)
    o = ["# 图说", "", "[沙盘资料](README.md)", "",
         f"沙盘的 {total} 幅数据图，每幅底下都有同样内容的文字：图里的数列成表，图里的话照写。看不到图，读字也够。", "",
         "全篇由 `tools/sandbox/charts.py` 生成，数取自各篇正文与 `数据/`，不要手改。数的身份（已定方向、沙盘定案、工作稿）以出处那一篇为准。", ""]
    k = 0
    for h, items in order:
        o += [f"- **{h}**　" + "；".join(t for _, t, *_ in items)]
    o.append("")
    for h, items in order:
        o += [f"## {h}", ""]
        if h == "裁定用的数":
            o += ["这几幅用的数，沙盘里的人不知道，或只知道一部分。推演时不要交给角色。", ""]
        for n, t, sub, tables, notes, src in items:
            k += 1
            o += [f"### {k}　{t}", "", f"![{t}](图/{n}.svg)", ""]
            if sub:
                o += [sub + "。", ""]
            for tb in tables:
                o += md_t(*tb)
            for s in notes:
                o += [s, ""]
            o += [f"出处：{link(src)}", ""]
    return "\n".join(o).rstrip() + "\n"


def main():
    args = sys.argv[1:]
    if "--查" in args:
        text = build(set())
        bad = [n for n in CHARTS if not (P.OUT / f"{n}.svg").exists()]
        old = DOC.read_text("utf-8") if DOC.exists() else ""
        if text != old or bad:
            raise SystemExit("图说与现在的数不一致，重跑 charts.py" + (f"。缺图：{'、'.join(bad)}" if bad else ""))
        print(f"图说与数一致，对比图 {len(CHARTS)} 幅齐")
        return
    for a in args:
        if a not in CHARTS:
            raise SystemExit(f"没有「{a}」。可选：" + "　".join(CHARTS))
    DOC.write_text(build(set(args or CHARTS)), "utf-8")
    print(DOC.relative_to(P.ROOT))


if __name__ == "__main__":
    main()
