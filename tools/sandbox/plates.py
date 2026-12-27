#!/usr/bin/env python3
"""沙盘图解：把正文里费力解释的数画成图。只用标准库。

  python3 tools/sandbox/plates.py            重画 world/沙盘/图/ 下全部图解
  python3 tools/sandbox/plates.py 剖面 银路  只画点到的几幅
  python3 tools/sandbox/plates.py --list     列出图名

数字都从 world/沙盘/数据/*.json 和正文的表里读，改了数重跑即可。
带「仅裁定者」的条目、知情只有「裁定者」的栏，读到就报错，不会进图。
各图只画到沙盘启动那天（T-30 正月初一）已经发生的事。
"""
import base64
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "world/沙盘/数据"
OUT = ROOT / "world/沙盘/图"

# 与 geo.py 的舆图同一套纸墨。WATER 比舆图略艳，才过得了色弱检验
INK, SOFT, FAINT, PAPER = "#2f2a24", "#7b7061", "#cdbfa4", "#f1e8d6"
SEAL, WATER, MUTE = "#9c3b2c", "#1b7aa3", "#8d8272"
FONT = "'Songti SC','Noto Serif CJK SC','Source Han Serif SC',SimSun,serif"
KAI = "'Kaiti SC',STKaiti,KaiTi,'Songti SC',serif"
XIAO = "萧凡"
W = 1600


# ---------- 读数 ----------

class Secret(SystemExit):
    pass


_json = {}


def J(name, *path):
    """按路径取数。路上任何一层只供裁定者，立刻停下。"""
    d = _json.get(name)
    if d is None:
        d = _json[name] = json.loads((DATA / f"{name}.json").read_text("utf-8"))
    trail = name
    for k in path:
        if isinstance(d, dict):
            who = d.get("知情")
            if "仅裁定者" in str(k) or (isinstance(who, dict) and who.get(k) == ["裁定者"]):
                raise Secret(f"{trail}/{k} 只供裁定者，不能画进图")
        d = d[k]
        trail += f"/{k}"
        if isinstance(d, dict) and (d.get("仅裁定者") is True or d.get("知情") == ["裁定者"]):
            raise Secret(f"{trail} 只供裁定者，不能画进图")
    return d


def V(name, *path):
    x = J(name, *path)
    return x["值"] if isinstance(x, dict) and "值" in x else x


def md_table(rel, head):
    """正文里表头含 head 的那张表，逐行给出各格。"""
    lines = (ROOT / rel).read_text("utf-8").splitlines()
    for i, l in enumerate(lines):
        if l.startswith("|") and head in l:
            rows = []
            for m in lines[i + 2:]:
                if not m.startswith("|"):
                    break
                rows.append([c.strip().replace("*", "") for c in m.strip().strip("|").split("|")])
            return rows
    raise SystemExit(f"{rel} 里找不到表头含「{head}」的表")


def md_find(rel, pattern):
    m = re.search(pattern, (ROOT / rel).read_text("utf-8"))
    if not m:
        raise SystemExit(f"{rel} 里找不到 {pattern}")
    return m


def nums(s):
    return [float(x.replace(",", "")) for x in re.findall(r"-?\d[\d,]*(?:\.\d+)?", s.replace("−", "-"))]


def fmt(v, nd=0):
    s = f"{v:,.{nd}f}"
    return s.rstrip("0").rstrip(".") if nd and "." in s else s


def cn(n):
    d = "零一二三四五六七八九十"
    return d[n] if n <= 10 else ("十" + d[n - 10] if n < 20 else str(n))


def tname(t):
    return f"T−{abs(int(t))}" if t < 0 else f"T+{int(t)}"


# ---------- 画 ----------

def tw(s, size):
    """粗估字宽：汉字一格，西文与数字约半格。"""
    return sum(size if ord(c) > 0x2E7F else size * (.34 if c in " ,.·:;'|" else .56) for c in str(s))


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Plate:
    def __init__(self, file, title, sub, height):
        self.file, self.title, self.sub, self.H, self.o = file, title, sub, height, []

    def add(self, s):
        self.o.append(s)

    def t(self, x, y, s, size=22, fill=INK, anchor="start", font=FONT, weight=None, extra="", halo=False):
        w = f' font-weight="{weight}"' if weight else ""
        if halo:
            extra += f' stroke="{PAPER}" stroke-width="6" stroke-linejoin="round" paint-order="stroke"'
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-family="{font}"{w} {extra}>{esc(s)}</text>')

    def para(self, x, y, s, size=20, width=600, fill=INK, lh=1.5, font=FONT):
        """按宽度折行，标点不放行首。返回下一行的 y。"""
        line, out = "", []
        for c in s:
            if tw(line + c, size) > width and c not in "，。、；：）」":
                out.append(line)
                line = ""
            line += c
        out.append(line)
        for i, l in enumerate(out):
            self.t(x, y + i * size * lh, l, size, fill, font=font)
        return y + len(out) * size * lh

    def line(self, x1, y1, x2, y2, stroke=INK, w=1.5, dash=None, op=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        o = f' opacity="{op}"' if op else ""
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{w}"{d}{o} stroke-linecap="round"/>')

    def rect(self, x, y, w, h, fill=INK, stroke="none", sw=1, op=None, rx=0):
        o = f' opacity="{op}"' if op else ""
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, 0):.1f}" height="{max(h, 0):.1f}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{o}/>')

    def path(self, d, fill="none", stroke=INK, w=1.5, op=None, extra=""):
        o = f' opacity="{op}"' if op else ""
        self.add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"{o} {extra}/>')

    def poly(self, pts, fill="none", stroke=INK, w=1.5, close=False, op=None):
        self.path("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + ("Z" if close else ""), fill, stroke, w, op)

    def dot(self, x, y, r=5, fill=INK):
        self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="{PAPER}" stroke-width="2"/>')

    def hbar(self, x, y, w, h, fill=INK, op=None):
        """横条：从基线长出去，尽头圆角。"""
        w = max(w, 0)
        r = min(4, w / 2, h / 2)
        o = f' opacity="{op}"' if op else ""
        self.add(f'<path d="M{x:.1f},{y:.1f}h{w - r:.1f}q{r},0 {r},{r}v{h - 2 * r:.1f}q0,{r} -{r},{r}h-{w - r:.1f}z" fill="{fill}"{o}/>')

    def dim(self, x, y1, y2, label, side=-1, size=20, fill=INK):
        """竖向尺寸线。"""
        self.line(x, y1, x, y2, fill, 1.2)
        for y in (y1, y2):
            self.line(x - 6, y, x + 6, y, fill, 1.2)
        self.t(x + side * 12, (y1 + y2) / 2 + size * .35, label, size, fill, "end" if side < 0 else "start")

    def heading(self, x, y, s, size=28):
        self.t(x, y, s, size, INK, font=KAI)
        self.line(x, y + 10, x + tw(s, size), y + 10, SOFT, 1)

    def save(self, source, by="plates.py"):
        H = self.H
        o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
             f'<title>{esc(self.title)}</title>',
             '<defs><filter id="paper" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".035 .05" numOctaves="4" seed="8"/>'
             '<feColorMatrix values="0 0 0 0 .45  0 0 0 0 .36  0 0 0 0 .24  0 0 0 .22 -.06"/></filter>'
             f'<pattern id="rock" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(38)"><line x1="0" y1="0" x2="0" y2="9" stroke="{SOFT}" stroke-width="1.1" opacity=".55"/></pattern>'
             f'<pattern id="mist" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)"><line x1="0" y1="0" x2="0" y2="14" stroke="{SOFT}" stroke-width="1" opacity=".35"/></pattern></defs>',
             f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
             *self.o,
             f'<rect width="{W}" height="{H}" filter="url(#paper)" opacity=".55" style="mix-blend-mode:multiply" pointer-events="none"/>',
             f'<text x="50" y="82" font-size="50" letter-spacing="10" fill="{INK}" font-family="{KAI}">{esc(self.title)}</text>',
             f'<text x="52" y="120" font-size="21" fill="{SOFT}" font-family="{KAI}">{esc(self.sub)}</text>',
             f'<text x="{W - 50}" y="{H - 28}" text-anchor="end" font-size="17" fill="{SOFT}" font-family="{FONT}">{esc(source)}　由 tools/sandbox/{by} 生成</text>',
             '</svg>']
        OUT.mkdir(exist_ok=True)
        p = OUT / self.file
        p.write_text("\n".join(o), "utf-8")
        kb = p.stat().st_size / 1024
        print(f"{p.relative_to(ROOT)}  {kb:.0f} KB" + ("  超过 300 KB" if kb > 300 else ""))


def stack_labels(items, size, gap=14, xmax=W - 60):
    """给一排从左起笔的标签分层，互不相压。items: [(x, 文字)]，返回 [(x, 文字, 层)]。"""
    levels, out = [], []
    for x, s in sorted(items, key=lambda i: i[0]):
        x0 = min(x, xmax - tw(s, size))
        for n, end in enumerate(levels):
            if x0 >= end + gap:
                levels[n] = x0 + tw(s, size)
                break
        else:
            levels.append(x0 + tw(s, size))
            n = len(levels) - 1
        out.append((x, x0, s, n))
    return out


# ---------- 一　山口与长城的南北剖面 ----------

def figure(p, cx, ground, h, wf=1.0, fill=INK, horns=False, wings=False):
    """一个站着的人。h 为像素身高。"""
    def P(fx, fy):
        return cx + fx * h, ground - fy * h
    if wings:
        for s in (-1, 1):
            p.poly([P(s * .10 * wf, .80), P(s * .36, .62), P(s * .40, .30), P(s * .27, .40), P(s * .13 * wf, .52)], MUTE, "none", 0, True, .7)
    body = [P(-.035, .87), P(-.125 * wf, .82), P(-.10 * wf, .50), P(-.085 * wf, 0), P(-.02, 0), P(0, .46),
            P(.02, 0), P(.085 * wf, 0), P(.10 * wf, .50), P(.125 * wf, .82), P(.035, .87)]
    p.poly(body, fill, "none", 0, True)
    for s in (-1, 1):
        p.poly([P(s * .125 * wf, .82), P(s * (.125 * wf + .045), .80), P(s * (.14 * wf + .05), .47), P(s * (.14 * wf + .01), .47)], fill, "none", 0, True)
    hx, hy = P(0, .93)
    p.add(f'<ellipse cx="{hx:.1f}" cy="{hy:.1f}" rx="{.058 * h:.1f}" ry="{.07 * h:.1f}" fill="{fill}"/>')
    if horns:
        for s in (-1, 1):
            a, b, c = P(s * .04, .98), P(s * .13, 1.02), P(s * .12, 1.10)
            p.path(f"M{a[0]:.1f},{a[1]:.1f}Q{b[0]:.1f},{b[1]:.1f} {c[0]:.1f},{c[1]:.1f}", "none", fill, max(2, .022 * h))


def ox(p, x, ground, k, fill=SOFT):
    """一头牛，头朝右。k 为每米像素。肩高约一米四，是示意，资料里没有牛的尺寸。"""
    L, Hh = 2.3 * k, 1.4 * k
    p.add(f'<rect x="{x:.1f}" y="{ground - Hh:.1f}" width="{L * .8:.1f}" height="{Hh * .55:.1f}" rx="{Hh * .2:.1f}" fill="{fill}"/>')
    for fx in (.06, .2, .58, .72):
        p.rect(x + fx * L, ground - Hh * .55, L * .06, Hh * .55, fill)
    p.add(f'<ellipse cx="{x + L * .9:.1f}" cy="{ground - Hh * .78:.1f}" rx="{L * .12:.1f}" ry="{Hh * .17:.1f}" fill="{fill}"/>')
    hx, hy = x + L * .88, ground - Hh * .93
    p.path(f"M{hx:.1f},{hy:.1f}q{L * .01:.1f},{-Hh * .2:.1f} {L * .09:.1f},{-Hh * .22:.1f}", "none", fill, max(1.5, .03 * k))
    p.path(f"M{x:.1f},{ground - Hh * .9:.1f}q{-L * .06:.1f},{Hh * .2:.1f} {-L * .03:.1f},{Hh * .45:.1f}", "none", fill, max(1.2, .02 * k))


def plate_section():
    zhang = V("锚点", "长城", "丈")
    kan, wall, light = (V("锚点", "长城", k) * zhang for k in ("高坎", "重墙高", "轻墙高"))
    base, top = V("锚点", "长城", "重墙底厚"), V("锚点", "长城", "重墙顶厚")
    lane_w, lane_gap = V("锚点", "长城", "砖道宽"), V("锚点", "长城", "砖道间距")
    lanes = sum(s["归城砖道"] for s in J("营造", "城段"))
    bl, bh, bt, bwt = (V("锚点", "长城", k) for k in ("砖长", "砖高", "砖厚", "砖重"))
    man = sum(J("族群", "族群")[0]["身高_m"]) / 2
    cow_day = V("锚点", "行程", "牛群")
    rows = md_table("world/沙盘/山川水文.md", "从南到北")
    crest = next(i for i, r in enumerate(rows) if "坎顶" in r[0])
    pts = []
    for i, r in enumerate(rows):
        d = nums(r[1])
        alt = nums(r[2])
        pts.append((r[0], (-1 if i < crest else 1) * d[0] if d else None, alt))

    p = Plate("剖面.svg", "山口南北剖面", "从谷口城到两河口切一刀。上图纵向夸大，下图照实比例", 1250)
    # 上：长剖面
    x0, x1, kmL, kmR = 110, 1490, -205, 250
    kx = (x1 - x0) / (kmR - kmL)
    ky, sea = .92, 530

    def X(km):
        return x0 + (km - kmL) * kx

    def Y(m):
        return sea - m * ky

    by = {n: (d, a) for n, d, a in pts}
    south = [(d, a[0]) for n, d, a in pts[:crest] if d is not None]
    foot = next(a[0] for n, d, a in pts[:crest] if d is None)
    city = next(a for n, d, a in pts if n.startswith("中城"))
    north = [(d, a[0]) for n, d, a in pts[crest + 1:] if d is not None]
    ridge = pts[crest][2][0]
    prof = [(kmL, south[0][1] - 2)] + south + [(-.4, foot), (0, ridge), (2.5, sum(city) / 2)] + north + [(kmR, north[-1][1] - 1)]
    scr = [(X(a), Y(b)) for a, b in prof]
    p.poly(scr + [(x1, sea + 26), (x0, sea + 26)], "url(#rock)", "none", 0, True)
    p.poly(scr, "none", INK, 2.4)
    p.line(x0, sea, x1, sea, SOFT, 1)
    p.t(x0 + 4, sea - 8, "海面", 18, SOFT, halo=True)
    p.rect(X(0) - 2, Y(ridge + wall), 5, wall * ky, SEAL)
    exag = ky * 1000 / kx
    p.heading(110, 180, "一　一百九十公里长坡，尽头一道坎")
    p.t(1490, 180, f"纵向夸大约 {round(exag, -1):.0f} 倍", 20, SOFT, "end")

    def tag(km, m, name, note, dx, dy, anchor="start"):
        xx, yy = X(km), Y(m)
        p.line(xx, yy, xx + dx, yy + dy, SOFT, 1)
        p.dot(xx, yy, 4.5)
        tx = xx + dx + (6 if anchor == "start" else -6)
        p.t(tx, yy + dy + 2, name, 23, INK, anchor, KAI, halo=True)
        p.t(tx, yy + dy + 27, note, 18, SOFT, anchor, halo=True)

    (n0, d0, a0), (n1, d1, a1) = pts[0], pts[1]
    tag(d0, a0[0], n0, f"墙南 {-d0:.0f} 公里，海拔 {a0[0]:.0f} 米", 0, -70)
    tag(d1, a1[0], n1.split("，")[0] + ("，有井" if "井" in n1 else ""), f"墙南 {-d1:.0f} 公里，海拔 {a1[0]:.0f} 米", 0, -80, "end")
    tag(-.4, foot, "坎脚旧市", f"墙下，海拔 {foot:.0f} 米", -120, 60, "end")
    tag(0, ridge + wall, "坎顶与重墙", f"墙基海拔 {ridge:.0f} 米", -150, -40, "end")
    tag(2.5, sum(city) / 2, "中城、东城、西城", f"墙北缓坡上，海拔 {city[0]:.0f} 至 {city[1]:.0f} 米", 60, -70)
    for (d, a), name in zip(north, [r[0] for r in rows[crest + 2:]]):
        tag(d, a, name, f"墙北 {d:.0f} 公里，海拔 {a:.0f} 米", 70 if d < 100 else 0, -34 if d < 100 else -70, "start" if d < 100 else "end")
    p.t(X(-125), Y(0) - 22, "山口南坡　蛮荒北境", 24, SOFT, "middle", KAI, extra='letter-spacing="6"', halo=True)
    p.t(X(137), Y(0) - 84, "白芦川", 26, SOFT, "middle", KAI, extra='letter-spacing="14"', halo=True)
    ay = sea + 26
    for km in range(-200, 251, 50):
        p.line(X(km), ay, X(km), ay + 8, SOFT, 1)
        p.t(X(km), ay + 30, "墙" if km == 0 else f"{'南' if km < 0 else '北'} {abs(km)}", 18, SOFT, "middle")
    p.t(x1, ay + 56, "公里", 18, SOFT, "end")
    p.t(x0, ay + 56, f"牛群日行 {cow_day:.0f} 公里，从谷口城走到坎下约 {-d0 / cow_day:.0f} 日。坡缓得看不出，直到墙下", 19, SOFT)

    # 下：真比例
    p.heading(110, 680, f"二　坎与墙合高 {fmt((kan + wall) / zhang)} 丈，{kan + wall:.0f} 米，照实比例")
    k, gy, cx = 4.55, 1165, 640
    ty, wy = gy - kan * k, gy - (kan + wall) * k
    rock = [(cx - 16, gy), (cx, ty), (1490, ty + 6), (1490, gy + 22), (110, gy + 22), (110, gy + 2)]
    p.poly(rock, "url(#rock)", "none", 0, True)
    p.poly([(110, gy + 2), (cx - 16, gy), (cx, ty), (cx + 6, ty)], "none", INK, 2.4)
    wx = cx + 6
    p.poly([(wx, ty), (wx + 3, wy), (wx + 3 + top * k, wy), (wx + base * k, ty)], "#d8cbb0", INK, 2, True)
    p.poly([(wx + base * k, ty + .3), (1490, ty + 6)], "none", INK, 2.4)
    p.poly([(cx - 16, gy), (cx, ty), (wx, ty), (wx + 3, wy)], "none", SEAL, 5)
    p.dim(cx - 60, ty, gy, f"高坎 {fmt(kan / zhang)} 丈，约 {kan:.0f} 米")
    p.dim(cx - 60, wy, ty, f"重墙 {fmt(wall / zhang)} 丈，约 {wall:.0f} 米")
    p.t(wx + base * k + 16, wy + 6, f"墙顶厚 {top:.0f} 米，底厚 {base:.0f} 米", 20)
    p.t(wx + base * k + 16, wy + 34, "南面与归城砖道是剑砖，墙心土石，北面毛石", 19, SOFT)
    lx = cx + 40
    p.line(cx - 6, ty + 150, lx + 60, ty + 150, SEAL, 1.2)
    p.t(lx + 68, ty + 146, "归城砖道", 24, SEAL, font=KAI)
    p.para(lx + 68, ty + 176, f"从城头到坎脚嵌一道 {lane_w:.0f} 米宽的剑砖，每隔 {lane_gap:.0f} 米一道，三谷共 {lanes} 道。剑修从城头跃下，贴着它减速，也贴着它回来。", 19, 520, SOFT)
    p.t(lx + 68, ty + 290, "墙无门。高坎是天然岩壁，旧日上坎的盘道筑城时凿断。", 19, SOFT)
    # 轻墙对照
    qx = 1170
    p.rect(qx, ty + 4 - light * k, 1.6 * k, light * k, "#d8cbb0", INK, 1.5)
    p.line(qx + 4, ty - light * k - 4, qx + 40, ty - 60, SOFT, 1)
    p.t(qx + 46, ty - 60, f"轻墙 {fmt(light / zhang)} 丈", 21, INK, font=KAI)
    p.t(qx + 46, ty - 34, f"约 {light:.1f} 米，墙下是更深的崖", 18, SOFT)
    p.t(1490, ty + 44, "往北是缓坡，中、东、西三座城在坡上 →", 19, SOFT, "end")
    # 人与牛
    fx = 470
    figure(p, fx, gy + 1, man * k)
    ox(p, fx + 10, gy + 1, k)
    mk, mcx, mcy, r = 44, 250, 962, 116
    p.add(f'<circle cx="{mcx}" cy="{mcy}" r="{r}" fill="{PAPER}" stroke="{INK}" stroke-width="1.6"/>')
    p.line(mcx + r * .72, mcy + r * .7, fx - 4, gy - 10, SOFT, 1)
    mg = mcy + 70
    p.line(mcx - 92, mg, mcx + 92, mg, INK, 1.6)
    figure(p, mcx - 70, mg, man * mk)
    ox(p, mcx - 46, mg, mk)
    bx = mcx + 60
    p.rect(bx, mg - bh * mk, bt * mk, bh * mk, "#d8cbb0", SEAL, 2)
    p.t(mcx - 70, mg - man * mk - 12, "人", 18, INK, "middle")
    p.t(mcx + 2, mg - 1.4 * mk - 22, "牛", 18, SOFT, "middle")
    p.t(bx + bt * mk / 2, mg - bh * mk - 10, "砖", 18, SEAL, "middle")
    p.t(mcx, mg + 28, "放大十倍", 17, SOFT, "middle")
    p.para(110, 745, f"坎脚站一个人、一头牛，旁边立一块砖。人高约 {man:.1f} 米。砖长 {bl:.0f} 米、高 {bh:.0f} 米、厚 {bt} 米，重 {bwt} 吨，图里是侧面。", 19, 262, SOFT)
    p.save("数据：锚点.json 长城、行程；营造.json 城段；族群.json；山川水文「山口的坡」。牛的身量是示意。")


# ---------- 二　一块砖的一百五十天 ----------

def plate_brick():
    cal = J("营造", "一砖日历")
    note = J("营造", "日历说明")
    price = J("锚点", "粮钱", "砖价细目_两")
    leak = J("营造", "漏银_每砖两")
    how = {h["环节"]: h for h in J("营造", "漏银手法")}
    city = J("营造", "全城漏银_万两")
    per_year = V("锚点", "长城", "平年产砖")
    total = sum(price.values())
    days = cal[-1]["止"]

    p = Plate("一砖.svg", "一块砖的一百五十天", f"从取石到上墙。每块 {total} 两，先由领修家垫着", 1385)
    x0, x1 = 110, 1490
    kx = (x1 - x0) / days

    def X(d):
        return x0 + d * kx

    p.heading(110, 180, "一　谁经手，留下什么票")
    by = 356
    months = "二三四五六"
    for i, m in enumerate(months):
        p.line(X(i * 30), by - 122, X(i * 30), by + 50, FAINT, 1)
        p.t(X(i * 30) + 6, by - 128, f"{m}月初一" + ("开工" if i == 0 else ""), 18, SOFT)
    p.line(X(days), by - 122, X(days), by + 50, FAINT, 1)
    p.t(X(days) - 6, by - 128, "六月底", 18, SOFT, "end")
    up, down = [], []
    for i, c in enumerate(cal):
        a, b = X(c["起"] - 1) + 1, X(c["止"]) - 1
        carve = "刻字" in c["事"]
        p.rect(a, by, b - a, 46, SEAL if carve else ("#4b433a" if i % 2 == 0 else "#857a69"))
        p.t((a + b) / 2, by + 32, str(i + 1), 24, PAPER, "middle", KAI)
        name = c["事"].split("，")[0]
        if carve:
            name = c["事"]
        mid, tk = (a + b) / 2, c["票"]
        if tw(name, 22) <= b - a - 6:
            p.t(mid, by - 14, name, 22, INK, "middle")
        else:
            up.append((mid, name))  # 条太窄，字提到上一层
        if tw(tk, 18) <= b - a - 4:
            p.t(mid, by + 72, tk, 18, SOFT, "middle")
        else:
            down.append((mid, tk))
    for n, (cxx, s) in enumerate(up):
        w = tw(s, 22)
        tx = min(cxx - w / 2, x1 - w)
        yy = by - 46 - n * 30
        p.line(cxx, by - 4, cxx, yy + 6, SOFT, 1)
        p.t(tx, yy, s, 22, INK)
    for n, (cxx, s) in enumerate(down):
        w = tw(s, 18)
        tx = min(cxx - w / 2, x1 - w)
        yy = by + 100 + n * 26
        p.line(cxx, by + 50, cxx, yy - 18, SOFT, 1)
        p.t(tx, yy, s, 18, SOFT)
    p.t(x0 - 8, by + 32, "第几步", 18, SOFT, "end")
    p.t(x0 - 8, by + 72, "票", 18, SOFT, "end")

    # 累计垫款
    p.heading(110, 570, "二　垫出去多少银")
    gy, kyv = 890, .56

    def Y(v):
        return gy - v * kyv

    for v in range(0, 451, 100):
        p.line(x0, Y(v), x1, Y(v), FAINT, 1)
        p.t(x0 - 10, Y(v) + 6, f"{v}", 18, SOFT, "end")
    p.t(x0 - 10, Y(450) + 4, "两", 18, SOFT, "end")
    pts, prev = [(X(0), Y(0))], 0
    for c in cal:
        a = X(c["起"] - 1)
        if c["累计付_两"] != prev:
            pts += [(a, Y(prev)), (a, Y(c["累计付_两"]))]
            prev = c["累计付_两"]
    pts.append((X(days), Y(prev)))
    p.poly(pts + [(X(days), Y(0))], INK, "none", 0, True, .1)
    p.poly(pts, "none", INK, 2.4)
    seen = set()
    for c in cal:
        v = c["累计付_两"]
        if v in seen:
            continue
        seen.add(v)
        a = X(c["起"] - 1)
        if "刻字" in c["事"]:
            jump = v - cal[cal.index(c) - 1]["累计付_两"]
            p.dot(a, Y(v), 5.5, SEAL)
            p.t(a + 14, Y(v) - 16, f"{v} 两", 24, INK, font=KAI)
            p.para(a + 14, Y(v) + 34, f"刻字这一步垫出 {jump} 两：药食供养 {price['药食供养']}，剑仙酬劳 {price['剑仙酬劳']}。", 19, 300, SEAL)
        else:
            p.t(a + 8, Y(v) - 10, f"{v}", 20, INK)
    last = cal[-1]["累计付_两"]
    p.line(X(days), Y(last), X(days), Y(total), SEAL, 2.4, "6 4")
    p.dot(X(days), Y(total), 5.5, SEAL)
    p.t(X(days) - 12, Y(total) - 12, f"结算时再认利息与经手 {total - last} 两，合 {total} 两", 20, SEAL, "end")
    p.t(x0, gy + 34, note.split("。")[0] + "。银子比砖晚到半年。", 20, SOFT)

    # 漏
    tl = sum(leak.values())
    p.heading(110, 990, f"三　{total} 两里，每块漏 {tl} 两")
    ry, rh, bx, kb = 1040, 30, 300, 2.3
    p.t(bx + 220 * kb + 86, ry - 8, "价", 18, SOFT, "end")
    p.t(bx + 220 * kb + 146, ry - 8, "漏", 18, SEAL, "end")
    p.t(1000, ry - 8, "怎么贪　／　怎么查", 18, SOFT)
    for i, (k, v) in enumerate(price.items()):
        y = ry + i * rh
        lv = leak[k]
        p.t(bx - 12, y + 20, k, 20, INK, "end")
        p.hbar(bx, y + 4, v * kb, 18, MUTE)
        p.rect(bx, y + 4, lv * kb, 18, SEAL)
        p.rect(bx + lv * kb, y + 4, 2, 18, PAPER)
        p.t(bx + 220 * kb + 86, y + 20, f"{v}", 20, INK, "end")
        p.t(bx + 220 * kb + 146, y + 20, f"{lv}", 20, SEAL, "end")
        h = how.get(k)
        if h:
            p.t(1000, y + 20, h["怎么贪"] + "　／　" + h["怎么查"].split("，")[0], 18, SOFT)
    y = ry + len(price) * rh
    p.line(bx - 190, y + 2, bx + 220 * kb + 150, y + 2, SOFT, 1)
    p.t(bx - 12, y + 26, "合计", 20, INK, "end")
    p.t(bx + 220 * kb + 86, y + 26, f"{total}", 20, INK, "end")
    p.t(bx + 220 * kb + 146, y + 26, f"{tl}", 20, SEAL, "end")
    p.t(1000, y + 26, f"平年 {fmt(per_year)} 块，一年合 {city['剑砖']} 万两", 18, INK)
    rest = city["守军空额"] + city["土石河道"] + city["粮运"]
    p.t(110, y + 66, f"砖上漏的是小头。军饷名册空额 {city['守军空额']} 万两、土石河道 {city['土石河道']} 万两、粮运 {city['粮运']} 万两，这三处一年合 {rest} 万两。", 19, SOFT)
    p.save("数据：营造.json 一砖日历、漏银；锚点.json 粮钱。单位：日、两。")


# ---------- 六族人像 ----------
# 照《族群与生活》第一节「认得出的样子」与第四节的衣着。单位都是身高的几分之几。

def person(p, cx, ground, h, kind):
    """从《十二人同尺》抠下的成年人像。图高是身高的 1.09 倍，脚在底边正中"""
    raw = (Path(__file__).parent / "人像" / f"{kind}.webp").read_bytes()
    tall = 1.09 * h
    p.add(f'<image x="{cx - tall:.1f}" y="{ground - tall:.1f}" width="{2 * tall:.1f}" height="{tall:.1f}" '
          f'preserveAspectRatio="xMidYMax meet" href="data:image/webp;base64,{base64.b64encode(raw).decode()}"/>')


# ---------- 三　各族身量与寿数 ----------

def plate_bodies():
    zu = [z for z in J("族群", "族群") if not z.get("仅裁定者")]
    top_age = V("锚点", "修行者", "人族最高寿")
    p = Plate("身量寿数.svg", "六族身量与寿数", "常人的身高、体重、成年与寿数。人像取自人物设定图", 1225)
    p.heading(110, 180, "一　站在一起")
    k, gy = 140, 640
    cols = [250, 450, 730, 970, 1165, 1375]  # 角族占得宽
    for m in (0, .5, 1, 1.5, 2, 2.5, 3):
        p.line(150, gy - m * k, 1500, gy - m * k, INK if m == 0 else FAINT, 1.6 if m == 0 else 1)
        if m:
            p.t(140, gy - m * k + 6, f"{m:g} 米", 18, SOFT, "end")
    for cx, z in zip(cols, zu):
        lo, hi = z["身高_m"]
        wlo, whi = z["体重_kg"]
        mid = (lo + hi) / 2
        person(p, cx - 22, gy, mid * k, z["id"])
        bx = cx + (102 if z["id"] == "jiao-zu" else 62)
        p.rect(bx - 5, gy - hi * k, 10, (hi - lo) * k, SEAL, op=.85)
        p.line(bx, gy, bx, gy - lo * k, SOFT, 1)
        p.t(bx + 12, gy - hi * k + 4, f"{hi:.2f}", 18, INK)
        p.t(bx + 12, gy - lo * k + 14, f"{lo:.2f}", 18, INK)
        p.t(cx, gy + 44, z["名"], 32, INK, "middle", KAI)
        p.t(cx, gy + 76, f"{wlo} 至 {whi} 公斤", 19, SOFT, "middle")
        p.t(cx, gy + 102, z["孕育"].split("，")[0], 19, SOFT, "middle")
    p.t(1500, 180, "人像画在各族身高的中数，红条是成人身高的上下限（米）", 19, SOFT, "end")

    p.heading(110, 810, "二　活多久")
    ax0, ax1, amax = 300, 1480, 420
    ka = (ax1 - ax0) / amax
    ry, rh = 850, 40
    for a in range(0, amax + 1, 50):
        xx = ax0 + a * ka
        p.line(xx, ry, xx, ry + rh * len(zu) + 6, FAINT, 1)
        p.t(xx, ry + rh * len(zu) + 30, f"{a}", 18, SOFT, "middle")
    p.t(ax1 + 14, ry + rh * len(zu) + 30, "岁", 18, SOFT)
    for i, z in enumerate(zu):
        y = ry + i * rh + 8
        lo, hi = z["常人寿数"]
        p.t(ax0 - 100, y + 20, z["名"], 24, INK, "end", KAI)
        p.t(ax0 - 14, y + 19, f"{z['成年_岁']} 成年", 17, SOFT, "end")
        p.line(ax0, y + 12, ax0 + lo * ka, y + 12, SOFT, 1.2)
        p.rect(ax0 + lo * ka, y + 2, (hi - lo) * ka, 20, INK, rx=3)
        p.dot(ax0 + z["成年_岁"] * ka, y + 12, 5, SEAL)
        p.t(ax0 + hi * ka + 10, y + 19, f"{lo} 至 {hi} 岁", 19, INK)
        if z["名"] == "人族":
            xx = ax0 + top_age * ka
            p.path(f"M{xx:.1f},{y + 3}l9,9l-9,9l-9,-9z", PAPER, SEAL, 2)
            p.t(xx - 16, y + 19, f"修行者有记载的最高寿，约 {top_age} 岁", 18, SEAL, "end")
    p.t(ax0, ry + rh * len(zu) + 62, "墨条是常人寿数的上下限，红点是成年。修行的人活得长些，各族都如此。", 19, SOFT)
    p.save("数据：族群.json 族群；锚点.json 修行者。单位：米、公斤、岁。")


# ---------- 四　天镜湖水位 ----------

def plate_lake():
    start = V("锚点", "纪年", "启动")
    dec = J("天时", "启动前三十年")
    yrs = [r for r in J("天时", "启动前五年", "逐年") if r["T"] < start]
    swing = J("族群", "泽族育儿滩", "湖水季节涨落_m")
    retreat = J("族群", "泽族育儿滩", "湖面每降一米水线退_km")
    p = Plate("湖水位.svg", "天镜湖水尺", "古渡尺人每年三月刻一道。只画到沙盘启动那天已经刻下的", 1190)
    x0, x1, t0, t1 = 150, 1470, dec[0]["起"], start + 6
    kx = (x1 - x0) / (t1 - t0)

    def X(t):
        return x0 + (t - t0) * kx

    def frame(ytop, ybot, title, n):
        p.heading(110, ytop - 50, title)
        xs = X(start)
        p.rect(xs, ytop, x1 - xs, ybot - ytop, "url(#mist)")
        p.line(xs, ytop - 14, xs, ybot, INK, 1.6, "7 5")
        for d in dec:
            p.line(X(d["起"]), ytop, X(d["起"]), ybot, FAINT, 1)
        return xs

    # 上：丰水位
    ya, yb, lo, hi = 230, 600, -.3, 1.6
    ky = (yb - ya) / (hi - lo)

    def Y(v):
        return yb - (v - lo) * ky

    xs = frame(ya, yb, "一　每年最高水位，比旧坎坎顶高多少", 1)
    for v in (.5, 1, 1.5):
        p.line(x0, Y(v), x1, Y(v), FAINT, 1)
        p.t(x0 - 12, Y(v) + 6, f"+{v:g} 米", 18, SOFT, "end")
    p.rect(x0, Y(0), x1 - x0, yb - Y(0), "url(#rock)")
    p.line(x0, Y(0), x1, Y(0), INK, 2.6)
    p.t(x0 - 12, Y(0) + 6, "坎顶", 20, INK, "end", KAI)
    p.t(x0 + 14, Y(0) + 34, "旧出口的石坎。湖面高过它，水才流进镜水", 19, INK)
    for d in dec:
        a, b, v = X(d["起"]), X(d["止"] + 1), d["丰水位_平均_m"]
        p.line(a + 4, Y(v), b - 4, Y(v), WATER, 9, op=.3)
        p.t(a + 12, Y(v) - 14, f"十年平均 +{v:.2f} 米", 19, INK)
    line = [(X(r["T"] + .2), Y(r["天镜湖丰水位_相对旧坎_m"])) for r in yrs]
    p.poly(line, "none", WATER, 2.4)
    for (xx, yy), r in zip(line, yrs):
        p.dot(xx, yy, 5, WATER)
    peak = max(yrs, key=lambda r: r["天镜湖丰水位_相对旧坎_m"])
    lastr = yrs[-1]
    px, py = X(peak["T"] + .2), Y(peak["天镜湖丰水位_相对旧坎_m"])
    p.t(px, py - 16, f"{tname(peak['T'])}　+{peak['天镜湖丰水位_相对旧坎_m']:.2f}", 20, INK, "middle", halo=True)
    lx, ly = X(lastr["T"] + .2), Y(lastr["天镜湖丰水位_相对旧坎_m"])
    p.t(lx + 4, ly + 62, f"{tname(lastr['T'])}　+{lastr['天镜湖丰水位_相对旧坎_m']:.2f}", 20, INK, "end", halo=True)
    fx, fy = X(yrs[0]["T"] + .2), Y(yrs[0]["天镜湖丰水位_相对旧坎_m"])
    p.t(fx - 12, fy + 26, f"{tname(yrs[0]['T'])}　+{yrs[0]['天镜湖丰水位_相对旧坎_m']:.2f}", 20, INK, "end", halo=True)
    drop = -lastr["比上年_m"] * 100
    nb = xs + 16
    p.t(nb, ya + 34, "沙盘启动", 26, INK, font=KAI)
    p.t(nb, ya + 62, f"{tname(start)} 正月初一", 19, SOFT)
    p.para(nb, ya + 108, f"最后一道刻在头年三月，连涨之后头一回落，比上年低 {drop:.0f} 厘米。今年的要到三月才刻。", 19, x1 - nb - 14, INK)
    p.para(nb, ya + 248, "往后哪年水够不到坎顶，走到了才知道。", 21, x1 - nb - 14, SEAL, font=KAI)
    bx = lx + 15
    p.line(bx, ly, bx, Y(lastr["天镜湖丰水位_相对旧坎_m"] - swing), SOFT, 1.2)
    for yy in (ly, Y(lastr["天镜湖丰水位_相对旧坎_m"] - swing)):
        p.line(bx - 5, yy, bx + 5, yy, SOFT, 1.2)
    p.t(bx - 8, Y(lastr["天镜湖丰水位_相对旧坎_m"] - swing) + 26, f"一年里涨落约 {swing} 米", 18, SOFT, "end")

    # 下：出湖水量
    yc, yd, vmax = 740, 1000, 24
    kv = (yd - yc) / vmax

    def Yv(v):
        return yd - v * kv

    frame(yc, yd, "二　一年流出湖口多少水", 2)
    for v in (0, 10, 20):
        p.line(x0, Yv(v), x1, Yv(v), INK if v == 0 else FAINT, 1.6 if v == 0 else 1)
        p.t(x0 - 12, Yv(v) + 6, f"{v}", 18, SOFT, "end")
    p.t(x0 - 12, yc + 4, "立方公里", 18, SOFT, "end")
    words = {0: "上津四季有水"}
    for d in dec:
        a, b, v = X(d["起"]), X(d["止"] + 1), d["出湖_平均_km3"]
        p.line(a + 4, Yv(v), b - 4, Yv(v), WATER, 9, op=.3)
        n = d["上津不足四季的年数"]
        p.t(a + 12, Yv(v) - 14, f"十年平均 {v:g}", 19, INK)
        p.t(a + 12, yd + 58, words.get(n, f"十年里有 {n} 年，上津不是四季有水"), 19, INK)
    bw = kx * .56
    for r in yrs:
        v = r["出湖水量_km3"]
        xx = X(r["T"] + .5) - bw / 2
        p.add(f'<path d="M{xx:.1f},{Yv(0):.1f}v{-(v * kv - 4):.1f}q0,-4 4,-4h{bw - 8:.1f}q4,0 4,4v{v * kv - 4:.1f}z" fill="{WATER}"/>')
        if r in (yrs[0], peak, lastr):
            p.t(xx + bw / 2, Yv(v) - 8, f"{v:g}", 18, INK, "middle")
    for d in dec:
        p.t(X(d["起"]), yb + 28, tname(d["起"]), 18, SOFT, "middle")
        p.t(X(d["起"]), yd + 28, tname(d["起"]), 18, SOFT, "middle")
    p.t(X(start), yb + 28, tname(start), 18, INK, "middle")
    p.t(X(start), yd + 28, tname(start), 18, INK, "middle")
    p.t(x0 - 12, yd + 58, "下游", 19, SOFT, "end")
    p.t(x0, yd + 100, f"逐年读数只有近五年，更早的按十年平均。湖岸极缓，最高水位每低一米，水线退约 {retreat:g} 公里。斜纹处尚未发生。", 19, SOFT)
    p.save("数据：天时.json 启动前三十年、启动前五年；族群.json 泽族育儿滩。单位：米、立方公里每年。")


# ---------- 五　三千年长轴 ----------

def plate_timeline():
    start = V("锚点", "纪年", "启动")
    opening = V("锚点", "纪年", "开篇")
    ago = J("锚点", "纪年", "距开篇_年")
    past = {e["id"]: e for e in J("往事", "往事")}
    wars = J("往事", "战史")
    dyn = {d["名"]: d for d in J("往事", "王朝")}
    cheng_yue = next(r["元年_T"] for r in J("族群", "纪年称呼_拟", "规则") if r["名"] == "城约")
    yan = -nums(md_find("world/沙盘/诸国诸部.md", r"立国约 T-(\d+)").group(1))[0]
    truce = next(r for r in md_table("world/文明年表.md", "距开篇约数") if "休战" in r[1])
    tr = [opening - v for v in nums(truce[0])]

    def T(e):
        return e if isinstance(e, (int, float)) else e[0]

    p = Plate("年表.svg", "三千年长轴", f"T 以{XIAO}出生为零，沙盘启动在 {tname(start)}。旧事都是约数，只画到启动那天", 1110)

    def axis(y, t0, t1, step, x0=110, x1=1490):
        k = (x1 - x0) / (t1 - t0)
        p.line(x0, y, x1, y, INK, 2.4)

        def ticks():
            t = math.ceil(t0 / step) * step
            while t <= t1:
                xx = x0 + (t - t0) * k
                p.line(xx, y, xx, y + 9, INK, 1.4)
                p.t(xx, y + 30, tname(t), 17, SOFT, "middle", halo=True)
                t += step
        return (lambda tt: x0 + (tt - t0) * k), ticks

    def flags(X, y, items, size=20, up=True, color=INK, base=46, gap=30):
        placed = stack_labels([(X(t), s) for t, s in items], size)
        for x, xt, s, n in placed:
            yy = y - base - n * gap if up else y + base + n * gap
            p.line(x, y, x, yy + (6 if up else -size + 2), SOFT, 1)
            p.dot(x, y, 4.5, color)
        for x, xt, s, n in placed:
            yy = y - base - n * gap if up else y + base + n * gap
            p.t(xt + (4 if xt == x else 0), yy, s, size, color, halo=True)

    # 上轴：全程
    p.heading(110, 180, "一　从找到山口算起")
    ya = 330
    X, ticks = axis(ya, -3450, start, 500)
    lan = past["lan-chao-bengjie"]["T"]
    p.rect(X(lan[0]), ya - 9, X(lan[1]) - X(lan[0]), 18, SEAL, op=.75)
    zao = past["yi-zao"]["三次"]
    upper = [(T(past["shankou-chuyu"]["T"]), "找到山口"), (T(past["hu-xue"]["T"]), "湖学最盛"),
             (opening - ago["湖岸退水"], "湖岸退水渐成常态"), (lan[0], "澜朝崩解"), (opening - ago["农牧互利"], "白芦川农牧互利"),
             (T(past["bailu-zhi-yue"]["T"]), "《白芦之约》")]
    lower = [(T(past["zushi-zhi-zheng"]["T"]), "剑道祖师（约）"), (opening - ago["星象记录"], "星象与雨季的变化见于记录")] + [(z["T"], f"议凿湖口：{z['结果'].split('，')[0]}") for z in zao[:2]]
    flags(X, ya, upper)
    flags(X, ya, lower, up=False, base=66)
    ticks()
    p.t(X(start) + 8, ya - 14, "启动", 19, SEAL)
    p.dot(X(start), ya, 5.5, SEAL)

    # 下轴：近九百年
    zt0 = -900
    yb = 680
    p.path(f"M{X(zt0):.1f},{ya + 44}v10H{X(start):.1f}v-10", "none", SOFT, 1.2)
    p.t((X(zt0) + X(start)) / 2, ya + 82, "下图放大这一段", 19, SOFT, "middle")
    p.heading(110, 500, f"二　近九百年：约、墙与{cn(len(wars))}场仗")
    X2, ticks2 = axis(yb, zt0, start, 100)
    war = past["bailu-zhanzheng"]["T"]
    san = past["san-cheng"]["T"]
    zh = dyn["昭"]
    for (a, b), c in (((war[0], war[1]), SEAL), ((san[0], san[1]), WATER), ((zh["起"], zh["止"]), INK), ((tr[0], tr[1]), MUTE)):
        p.rect(X2(a), yb - 9, X2(b) - X2(a), 18, c, op=.75)
    p.t((X2(tr[0]) + X2(tr[1])) / 2, yb - 18, "长期休战", 19, SOFT, "middle")
    up = [(T(past["bailu-zhi-yue"]["T"]), "《白芦之约》"), (T(past["shier-cun"]["T"]), "十二村"),
          (opening - ago["建城"], "长城开工"), (cheng_yue, "《城约》，守城赋由此起"), (opening - ago["萧家入行"], "萧家入行"),
          (zh["起"], f"昭朝统一蛮荒诸部，至 {tname(zh['止'])}"), (yan, "晏朝立国"),
          (san[0], "三城共治"), (san[1], "三城清查"), (zao[2]["T"], "末次议凿，湖支拒绝")]
    flags(X2, yb, up, base=40)
    ticks2()
    p.t(X2(start) + 8, yb - 14, "启动", 19, SEAL)
    p.dot(X2(start), yb, 5.5, SEAL)
    # 战史：向下的红条，长短是攻方人数
    kw = 4.2
    wb = yb + 44
    items = []
    for w_ in wars:
        t = T(w_["T"])
        xx = X2(t)
        h = w_["攻_万"] * kw
        p.rect(xx - 4, wb, 8, h, SEAL, rx=3)
        items.append((t, f"{w_['名'].split('（')[0]} {fmt(w_['攻_万'], 1)}"))
    items.sort()
    for v in (10, 20, 30):
        p.line(104, wb + v * kw, 1490, wb + v * kw, FAINT, 1)
        p.t(98, wb + v * kw + 6, f"{v}", 17, SOFT, "end")
    for x, xt, s, n in stack_labels([(X2(t), s) for t, s in items], 19):
        yy = wb + 30 * kw + 34 + n * 28
        p.line(x, wb + 30 * kw + 4, x, yy - 18, SOFT, 1, "2 4")
    for x, xt, s, n in stack_labels([(X2(t), s) for t, s in items], 19):
        p.t(xt, wb + 30 * kw + 34 + n * 28, s, 19, INK, halo=True)
    p.t(110, wb + 30 * kw + 34 + 3 * 28 + 26, "红条向下，长短是那一仗攻方的人数，名字后面的数单位是万人。轴上色带依次是白芦战争、长期休战、昭朝、三城共治。启动以后的事留给推演。", 19, SOFT)
    p.save("数据：往事.json 往事、战史、王朝；锚点.json 纪年；文明年表「历代战与和」；诸国诸部。单位：年、万人。")


# ---------- 六　诸国诸部的兵、粮、收人 ----------

def plate_factions():
    per = J("营造", "存粮", "人均年_石")
    fs = J("势力", "势力")
    for f in fs:
        if f.get("仅裁定者"):
            raise Secret(f["名"])
    p = Plate("兵粮收人.svg", "各家的底", f"沙盘启动时。人口、常备兵、剑仙、存粮够吃几个月、三年肯收多少外来的人", 0)
    cols = {"人口": (330, 190, 7000), "兵": (640, 170, 30), "粮": (1090, 150, 8), "收": (1330, 150, 125)}
    y = 190
    hd = [(330, "人口，万人", INK), (640, "常备兵，万人", SEAL), (880, "剑仙", INK), (1090, "存粮够吃，月", INK), (1330, "三年肯收，万人", WATER)]
    for x, s, c in hd:
        p.t(x, y, s, 20, c, font=KAI)
    p.t(880, y + 22, "蛮荒：／大修士", 15, SOFT)
    y += 34
    rh = 33
    for side in ("人族", "蛮荒"):
        y += 14
        p.line(60, y, 1540, y, INK, 1.4)
        p.t(60, y + 30, side, 26, INK, font=KAI)
        y += 14
        for f in (f for f in fs if f["边"] == side):
            y += rh
            pop, arm, gr = f["人口_万"], f["军力"], f["钱粮"]["存粮_万石"]
            take = f["难民"]["三年肯收_万"]
            p.t(170, y, f["名"], 22, INK)
            if 170 + tw(f["名"], 22) + 10 + tw(f["类"], 16) <= 318:
                p.t(170 + tw(f["名"], 22) + 10, y, f["类"], 16, SOFT)
            by = y - 16

            def bar(key, v, color, nd=0):
                x, wmax, vmax = cols[key]
                p.hbar(x, by, v / vmax * wmax, 16, color)
                p.t(x + v / vmax * wmax + 8, y, fmt(v, nd), 19, INK)
            if pop:
                bar("人口", pop, MUTE)
            else:
                p.t(330, y, f.get("人口说明", "—"), 17, SOFT)
            if arm["常备_万"]:
                bar("兵", arm["常备_万"], SEAL, 1)
            else:
                p.t(640, y, "无", 19, SOFT)
            big = arm.get("大修士_含剑仙")
            p.t(880, y, f"{arm['剑仙']}" + (f" ／ {big}" if big else ""), 19, INK)
            if pop and gr:
                bar("粮", gr / (pop * per) * 12, MUTE, 1)
            else:
                p.t(1090, y, "—", 19, SOFT)
            if take and not f["难民"].get("眼下肯收_万", 1):
                p.t(1330, y, f"付钱后 {fmt(take)}", 19, SOFT)
            elif take:
                bar("收", take, WATER)
            else:
                p.t(1330, y, "不收" if pop else "—", 19, SOFT)
    y += 30
    p.line(60, y, 1540, y, INK, 1.4)
    p.t(60, y + 34, f"存粮取往年五月青黄不接时的数，够吃几个月按每人每年 {per} 石折算。长铃盟粮少，靠牲畜。白芦川不缺粮，公开一个不收。", 19, SOFT)
    p.t(60, y + 62, "肯收的数是各家眼下自己愿意的，没有谈过。北方五国要晏朝先付钱，眼下是零。同一栏的条共用一把尺，栏与栏之间不能比长短。", 19, SOFT)
    p.H = int(y + 120)
    p.save("数据：势力.json 势力；营造.json 存粮口粮数。单位见各栏。")


# ---------- 七　守城赋的来路与去路 ----------

def plate_silver():
    tax = J("营造", "守城赋")
    quota, rate = tax["额派_万两"], tax["当年实收率"]
    use = J("锚点", "粮钱", "守城赋细目_万两")
    leak = J("营造", "全城漏银_万两")
    debt = J("营造", "营造司债")
    owe = tax["旧欠分国_万两"]
    got = {k: quota[k] * rate[k] for k in quota}
    back = tax["旧欠_万两"] * tax["旧欠年补解率"]
    own = tax["长城自有收入"]
    need = sum(use.values())
    borrow = need - sum(got.values()) - back - own
    p = Plate("银路.svg", "守城赋的来路与去路", f"平年一年约 {fmt(need)} 万两。左边谁出、到了多少，右边花在哪里、哪里在漏", 1230)
    k, xl, xm, xr, bw = .64, 330, 780, 1190, 30
    y0 = 215
    src = [(n, quota[n], got[n]) for n in quota] + [("补解旧欠", back, back), ("城内税租", own, own), ("当年新借", borrow, borrow)]
    ym = y0 + 60
    p.rect(xm, ym, bw, need * k, INK)
    p.t(xm + bw / 2, ym - 40, "城上一年", 26, INK, "middle", KAI)
    p.t(xm + bw / 2, ym - 14, f"{fmt(need)} 万两", 20, SOFT, "middle")

    def ribbon(xa, ya, xb, yb, h, color=INK, op=.16):
        c = (xa + xb) / 2
        p.add(f'<path d="M{xa:.1f},{ya:.1f}C{c:.1f},{ya:.1f} {c:.1f},{yb:.1f} {xb:.1f},{yb:.1f}v{h:.1f}C{c:.1f},{yb + h:.1f} {c:.1f},{ya + h:.1f} {xa:.1f},{ya + h:.1f}z" fill="{color}" opacity="{op}"/>')

    y, mcur = y0, ym
    for n, q, g in src:
        hq, hg = q * k, g * k
        p.rect(xl, y, bw, hg, INK)
        if q - g > .5:
            p.rect(xl, y + hg + 2, bw, hq - hg - 2, "url(#mist)", SEAL, 1.5)
        ribbon(xl + bw, y, xm, mcur, hg)
        mcur += hg
        mid = y + max(hq, 20) / 2
        p.t(xl - 14, mid + 2, n, 24, INK, "end", KAI)
        if n in quota:
            p.t(xl - 14, mid + 26, f"额派 {fmt(q)}，到了 {fmt(g)}", 18, SOFT, "end")
            if q - g > .5:
                p.t(xl - 14, mid + 48, f"当年欠 {fmt(q - g)}，旧欠 {fmt(owe[n])}", 18, SEAL, "end")
        else:
            p.t(xl - 14, mid + 26, f"{fmt(g)}", 18, SOFT, "end")
        y += max(hq, 20) + (66 if n in quota else 44)
    yl_end = y

    order = sorted(use.items(), key=lambda kv: -kv[1])
    lk = {"守军": leak["守军空额"], "土石河道": leak["土石河道"], "粮运": leak["粮运"], "剑砖": leak["剑砖"]}
    lname = {"守军": "名册空额"}
    y, mcur = y0, ym
    for n, v in order:
        h = v * k
        p.rect(xr, y, bw, h, INK)
        ribbon(xm + bw, mcur, xr, y, h)
        mcur += h
        l = lk.get(n, 0)
        if l:
            p.rect(xr, y + h - l * k, bw, l * k, SEAL)
            p.rect(xr, y + h - l * k - 2, bw, 2, PAPER)
        mid = y + max(h, 20) / 2
        p.t(xr + bw + 14, mid + 2, n, 24, INK, font=KAI)
        p.t(xr + bw + 14 + tw(n, 24) + 12, mid + 2, f"{fmt(v)}", 20, INK)
        if l:
            p.t(xr + bw + 14, mid + 26, f"其中{lname.get(n, '漏')} {fmt(l, 1)}", 18, SEAL)
        y += max(h, 20) + 52
    p.t(xl + bw / 2, y0 - 40, "谁出", 26, INK, "middle", KAI)
    p.t(xr + bw / 2, y0 - 40, "花在哪里", 26, INK, "middle", KAI)
    p.t(xl + bw / 2, y0 - 14, "万两", 18, SOFT, "middle")
    p.t(xr + bw / 2, y0 - 14, "万两", 18, SOFT, "middle")
    yn = max(yl_end, y) + 10
    p.line(60, yn, 1540, yn, SOFT, 1)
    tl = sum(lk.values())
    north = "北方诸国"
    p.para(60, yn + 38, f"斜纹框是当年没解到的。红块是漏掉的，四项合约 {fmt(tl, 1)} 万两，不到守城赋一成，最大一处在军饷名册。剑砖只占 {fmt(use['剑砖'])} 万两，漏 {fmt(lk['剑砖'], 1)} 万。"
           f"诸国旧欠共 {fmt(tax['旧欠_万两'])} 万两，{north}占 {fmt(owe[north])}。营造司另欠领修家与钱庄 {fmt(debt['总额_万两'])} 万两，其中萧家经手 {fmt(debt['欠谁']['萧家经手'])}。"
           f"白芦川那一份里有 {fmt(tax['白芦川以米抵'])} 万两可用米抵。", 20, 1480, SOFT)
    p.H = int(yn + 160)
    p.save("数据：营造.json 守城赋、全城漏银、营造司债；锚点.json 守城赋细目。单位：万两。")


PLATES = {"剖面": plate_section, "一砖": plate_brick, "身量寿数": plate_bodies, "湖水位": plate_lake,
          "年表": plate_timeline, "兵粮收人": plate_factions, "银路": plate_silver}


def main():
    args = sys.argv[1:]
    if "--list" in args:
        print("　".join(PLATES))
        return
    for a in args:
        if a not in PLATES:
            raise SystemExit(f"没有「{a}」这幅图。可选：" + "　".join(PLATES))
    for name in args or PLATES:
        PLATES[name]()


if __name__ == "__main__":
    main()
