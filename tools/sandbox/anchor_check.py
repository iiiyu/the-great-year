#!/usr/bin/env python3
"""核对 world/沙盘/数据/锚点.json。只用标准库。任何一项不符即以 1 退出。

用法：python3 tools/sandbox/anchor_check.py [锚点.json] [--安静]
取定值与推导值都写在 JSON 里，这里由前者重算后者，再比对。
"""
import json
import sys
from math import acos, asin, cos, erf, exp, log, pi, radians, sin, sqrt
from pathlib import Path

G, ME, RE, VE = 6.674e-11, 5.972e24, 6.371e6, 1.08321e21
AU, RS, YR = 1.496e11, 6.957e8, 365.25 * 86400
MOON, MOON_D = 7.342e22, 3.844e8
args = [a for a in sys.argv[1:] if a != "--安静"]
QUIET = "--安静" in sys.argv
PATH = Path(args[0]) if args else Path(__file__).resolve().parents[2] / "world/沙盘/数据/锚点.json"
D = json.loads(PATH.read_text(encoding="utf-8"))
bad = []


def v(sec, key):
    return D[sec][key]["值"]


def ok(name, cond, note=""):
    if not cond:
        bad.append(name)
    if not cond or not QUIET:
        print(f"[{'通过' if cond else '不符'}] {name}{'：' + note if note else ''}")


def near(name, calc, stated, tol):
    """重算值与 JSON 所写的值相差不超过 tol（相对）。"""
    ok(name, abs(calc - stated) <= tol * abs(stated), f"算得 {calc:,.4g}，写作 {stated:,.4g}")


def between(name, x, lo, hi):
    ok(name, lo <= x <= hi, f"{x:,.4g}，应在 {lo:g} 至 {hi:g}")


# 格式：每个取定值有单位，且落在自己的区间里
n = 0
for sec, items in D.items():
    for key, item in items.items():
        if isinstance(item, dict) and "值" in item:
            n += 1
            if not item.get("单位"):
                ok(f"{sec}/{key} 缺单位", False)
            if "区间" in item and not item["区间"][0] <= item["值"] <= item["区间"][1]:
                ok(f"{sec}/{key} 越出区间", False, str(item["值"]))
print(f"读入 {n} 个取定值")

# 星球
R = RE * v("星球", "体积倍数") ** (1 / 3)
g = v("星球", "重力")
M = g * R * R / G
near("星球半径", R / 1e3, v("星球", "半径"), .002)
near("星球质量", M / ME, v("星球", "质量"), .005)
rho = M / (v("星球", "体积倍数") * VE)
near("平均密度", rho, v("星球", "平均密度"), .005)
near("逃逸速度", sqrt(2 * g * R) / 1e3, v("星球", "逃逸速度"), .005)
shell = 1 - (1 - v("星球", "岩壳厚") * 1e3 / R) ** 3
near("壳下平均密度", (rho - shell * 3300) / (1 - shell), v("星球", "壳下平均密度"), .01)
deg = 2 * pi * R / 360e3
near("一度纬度", deg, v("星球", "一度纬度"), .002)

# 恒星与历法
rs, a, L, T = (v("恒星", k) for k in ("体积倍数", "轨道半长轴", "光度", "有效温度"))
rs = rs ** (1 / 3)
near("恒星半径", rs, v("恒星", "半径"), .002)
near("恒星温度合乎光度与半径", 5772 * (L / rs ** 2) ** .25, T, .005)
between("入射功率（地球为 1）", L / a ** 2, .93, 1.07)
year = sqrt(a ** 3 / v("恒星", "质量"))
near("公转一周即一年", year, v("历法", "一年"), .01)
near("一年日数乘一日", v("历法", "一年日数") * v("历法", "一日") * 3600 / YR, year, .002)
ok("月数乘朔望等于年", v("历法", "一年月数") * v("历法", "朔望月") == v("历法", "一年日数"))
near("大日视直径", 2 * rs * RS / (a * AU) * 180 / pi, v("恒星", "视直径"), .01)


def band(t, weight):
    """黑体按 weight(波长微米) 加权后的能量占比。"""
    c2, d = 14387.8, .001
    s = sum(weight(.38 + i * d) * (.38 + i * d) ** -5 / (exp(c2 / ((.38 + i * d) * t)) - 1) * d for i in range(400))
    return s * 15 * c2 ** 4 / (pi ** 4 * t ** 4)


near("可见光占比", band(T, lambda x: .4 <= x <= .7) * 100, v("恒星", "可见光能量占比"), .03)
eye = lambda x: 1.019 * exp(-285.4 * (x - .559) ** 2)
near("正午照度比", band(T, eye) / band(5772, eye) * L / a ** 2, v("恒星", "正午照度比"), .1)

# 月亮与岁差
nyr = 2 * pi / (year * YR)
day = v("历法", "一日") * 3600
sid = 1 / (1 / (v("历法", "朔望月") * day) + 1 / (year * YR))
dist = (G * M * sid ** 2 / (4 * pi ** 2)) ** (1 / 3)
near("月亮距离", dist / 1e3, v("月亮", "距离"), .01)
dm = dist * radians(v("月亮", "视直径"))
near("月亮直径", dm / 1e3, v("月亮", "直径"), .01)
mm = v("月亮", "密度") * pi / 6 * dm ** 3
near("月亮质量占比", mm / M, v("月亮", "质量占星球"), .02)
near("月潮", mm / M * (R / dist) ** 3 * R / (MOON / ME * (RE / MOON_D) ** 3 * RE), v("月亮", "潮汐比"), .03)
SUN = 1.98847e30
near("日潮", v("恒星", "质量") * SUN / M * (R / (a * AU)) ** 3 * R / (MOON / ME * (RE / MOON_D) ** 3 * RE), v("月亮", "日潮比"), .03)
drift = asin(v("月亮", "潮汐比") / v("月亮", "日潮比")) / (4 * pi) * v("历法", "一日") / (v("历法", "一日") / 12)
between("高潮早晚挪几个时辰", drift, 0, .5)
rate = 1.5 * v("星球", "扁率参数") * cos(radians(v("星球", "轴倾"))) / (2 * pi / day) * (nyr ** 2 + G * mm / dist ** 3) * YR
near("岁差周期", 2 * pi / rate, v("气候", "气候岁差周期"), .02)
e, t0, t1 = (v("气候", k) for k in ("偏心率", "起始角距", "今日角距"))
near("三千年转过的角度", 3000 / v("气候", "气候岁差周期") * 360, t0 - t1, .02)
for name, s in (("南", -1), ("北", 1)):
    r = ((1 + s * e * cos(radians(t1))) / (1 + s * e * cos(radians(t0)))) ** 2 - 1
    near(f"三千年{name}夏至辐射", r * 100, v("气候", f"三千年{name}夏至辐射变化"), .01)

# 地理与天镜湖
lat = lambda k: v("地理", k + "纬度")
near("大陆南北", (lat("北岸") - lat("南岸")) * deg, v("地理", "大陆南北"), .01)
near("大陆面积", (lat("北岸") - lat("南岸")) * deg * v("地理", "大陆东西均宽") / 1e8, v("地理", "大陆面积"), .01)
near("王都至长城", (lat("王都") - lat("长城")) * deg, v("地理", "王都至长城"), .01)
lake_km = (lat("长城") - lat("天镜湖")) * deg
near("长城至天镜湖", lake_km, v("地理", "长城至天镜湖"), .01)
between("南下万里（里）", lake_km * 2, 10000, 15000)
order = [lat(k) for k in ("北岸", "冰原南界", "王都", "白芦川北缘", "长城", "大河中段", "天镜湖", "南岸")]
ok("各地自北向南的次序", order == sorted(order, reverse=True))
width = v("地理", "白芦川面积") / ((lat("白芦川北缘") - lat("长城")) * deg)
between("白芦川东西均宽（km）", width, 200, 400)
near("山口宽等于城长", v("长城", "城长") * v("长城", "里") / 1e3, v("地理", "山口宽"), .01)
k = lambda x: v("天镜湖", x)
out = k("旧年入湖") + k("旧年湖面降雨") - k("蒸发")
near("旧年出流", out * 1e9 / YR, k("旧年出流"), .02)
dry = k("断流时入湖") + k("断流时降雨") - k("蒸发")
between("断流时余水（km3/年）", dry, -6, 0)
near("断流时降雨减少两成", 1 - k("断流时降雨") / k("旧年湖面降雨"), .2, .15)
near("凿低后复流年数", k("面积") * k("首次凿低") / 1e3 / (out - dry), k("复流年数"), .06)
near("开凿年数", k("开凿石方") * 1e4 / (k("开凿民夫") * .25 * 300), k("开凿年数"), .03)

# 行程：牛群须每年来回，且旧时到在稻收之后，提前则撞上未收的稻
go = lambda x: v("行程", x)
walk = go("牛群单程") / go("牛群")
between("牛群去、留、回合计（日）", 2 * walk + go("牛群停留"), 120, v("历法", "一年日数") * .7)
arrive, harvest = v("历法", "牛群旧日抵达"), v("历法", "晚稻收毕")
between("旧日牛群在稻收后几日到", arrive - harvest, 0, 15)
between("提前后离收毕还差几日", harvest - (arrive - v("历法", "牛群提前")), 25, 50)
between("旧日牛群自北境动身（年内第几日）", arrive - walk, 225, 245)
back = arrive + go("牛群停留") - v("历法", "一年日数")
between("牛群离川在早稻插秧前（次年第几日）", back, 20, 45)
between("军报往返（日）", 2 * v("地理", "王都至长城") / go("军报急递"), 11, 16)
between("寻常批文单程（日）", v("地理", "王都至长城") / go("寻常批文"), 13, 20)
between("城东骑到城西（日）", go("沿城路长") / go("良马沿城"), 2, 3)
ok("沿城路不短于城", go("沿城路长") >= v("地理", "山口宽"))
between("大河中段迁到长城（日）", (lat("长城") - lat("大河中段")) * deg / go("举族迁徙"), 300, 450)

# 人口
p = lambda x: v("人口", x)
ok("人族分项合计", sum(map(p, ("中原", "白芦川", "北方诸国", "人族沿海与山地"))) == p("人族"))
ok("蛮荒分项合计", sum(map(p, ("大河流域", "北境", "腹地其余", "蛮荒沿海", "湖区"))) == p("蛮荒"))
near("大河占蛮荒三分之一", p("大河流域") / p("蛮荒"), 1 / 3, .03)
ok("北境容不下大河来人", p("北境") + p("大河流域") > p("北境承载") > p("北境"))
between("九百年前后的年增（%）", ((p("百年后") / (p("九百年前原住") + p("九百年前流民"))) ** .01 - 1) * 100, .3, 1)
between("百年后为原住的倍数", p("百年后") / p("九百年前原住"), 3, 7)

# 修行者
c = lambda x: v("修行者", x)
levels = [c(x) for x in ("一境", "二境", "三境", "四境", "人族五境")]
ok("相邻两境人数相差三至七倍", all(3 <= x / y <= 7 for x, y in zip(levels, levels[1:])))
between("习练者中入境的比例", sum(levels) / c("人族习练者"), .5, .8)
ok("各境人数不超过习练者", sum(levels) <= c("人族习练者"))
ok("剑仙不多于五境", c("人族剑仙") < c("人族五境"))
ok("剑仙三处合计", c("长城常驻剑仙") + c("后方专刻剑仙") + c("其余剑仙") == c("人族剑仙"))
rate20 = .5 * (1 + erf(log(21 / c("登境年龄中位")) / c("登境年龄对数标准差") / sqrt(2)))
near("二十岁登境几年一遇", c("平均在境") / c("人族剑仙") / rate20, c("二十岁登境间隔"), .05)

# 长城
w = lambda x: v("长城", x)
li, zhang = w("里"), w("丈")
ok("重墙与轻墙合为全长", w("重墙长") + w("轻墙长") == w("城长"))
near("墙与高坎合一百米", (w("重墙高") + w("高坎")) * zhang, 100, .01)
face = w("砖长") * w("砖高")
near("砖重", face * w("砖厚") * w("石密度") / 1e3, w("砖重"), .02)
wall = (w("重墙长") * w("重墙高") + w("轻墙长") * w("轻墙高")) * li * zhang / face
near("墙面砖", wall, w("墙面砖"), .01)
track = w("重墙长") * li / w("砖道间距") * w("砖道宽") * w("高坎") * zhang / face
near("归城砖道", track, w("砖道砖"), .02)
near("在墙砖合计", wall + track, w("在墙砖"), .01)
stock = made = 0
seen = {}
prev = 0
for lo, hi, make, war in D["砌城阶段"]["各段"]:
    ok(f"砌城阶段自第 {lo} 年接上", lo == prev)
    prev = hi
    for y in range(lo, hi):
        stock += make - stock * w("砖自然年损") / 100 - war
        made += make
        seen[y + 1] = stock
ok("砌城阶段排满七百五十年", prev == D["纪年"]["距开篇_年"]["建城"])
near("逐年砌到今日的砖数", stock, w("在墙砖"), .03)
near("累计刻砖", made, w("累计刻砖"), .03)
between("头三十年只封住重墙的一小截（占重墙）", seen[30] * face / (w("重墙长") * li * w("重墙高") * zhang), .03, .12)
line = (w("重墙长") * 2.5 + w("轻墙长") * 1) * li * zhang / face
near("第三百年连成一线（重墙半高、轻墙足高）", seen[300], line, .1)
year_out = sum(c(x) * w(y) for x, y in (("长城常驻剑仙", "长城剑仙年刻"), ("后方专刻剑仙", "后方剑仙年刻"), ("其余剑仙", "其余剑仙年刻")))
near("平年产砖", year_out, w("平年产砖"), .01)
ok("平年补得上自然损耗", year_out > 1.3 * w("在墙砖") * w("砖自然年损") / 100)
ok("各处年刻都在身体长得回的范围内", max(w("长城剑仙年刻"), w("后方剑仙年刻"), w("其余剑仙年刻")) * v("刻砖", "一砖") <= v("刻砖", "寻常壮年年长"))
between("首批砖每家船行出船", w("首批砖") / w("一船砖") / w("船行数"), 8, 20)
between("一船载重（吨）", w("一船砖") * w("砖重"), 30, 60)
between("四十块用几船", 40 / w("一船砖"), 3, 5)

# 刻砖
q = lambda x: v("刻砖", x)
cost, gate, floor = q("一砖"), q("登境门槛"), q("失境门槛")
ok("新晋刻一块仍是五境，却不能连刻", floor < gate - cost < gate)
between("壮年养回一块（月）", cost / q("壮年优养年长") * 12, 2, 4)
between("高龄养回一块（年）", cost / q("百六十后年长"), 2, 4)
between("萧凡七岁至二十岁年长（份）", gate / (v("纪年", "登境") - v("纪年", "学剑")), 5, q("壮年优养年长"))
forty = 40 * cost
ok("四十块恰为新晋一身", forty == gate)
grow, yrs, mom = q("壮年优养年长"), q("母亲刻砖年数"), q("母亲")
low = min(mom - i * cost + grow * yrs * i / 40 for i in range(40))
ok("母亲每次起笔都够门槛", low >= gate, f"最低 {low:.1f} 份")
between("四十块前后占去母亲几年", forty / grow, 9, 11)
between("新晋剑仙若硬接四十块，刻完要几年", 39 * cost / grow, 9, 11)
old = (q("寻常壮年年长") * 30 + q("八十后年长") * 40 + q("百二十后年长") * 40 + q("百六十后年长") * 10 + 50) / cost
between("老剑仙五十岁刻到一百七十岁（块）", old, 200, 260)
heavy = w("在墙砖") * w("大战年损") / 100
margin = c("长城常驻剑仙") * (q("平均剑仙") - gate) / cost
ok("大战一年的损耗，年产、存砖加城上余量仍补不足", heavy > year_out + w("存砖") + margin, f"损 {heavy:,.0f}，补 {year_out + w('存砖') + margin:,.0f}")

# 能量
f = lambda x: v("能量", x)
per = f("一份细丝") / 1e3 * f("细丝储能") * 1e3  # kJ/份
near("成熟剑仙满蓄", q("成熟剑仙") * per / 1e3, f("成熟满蓄"), .01)
near("新晋满蓄", gate * per / 1e3, f("新晋满蓄"), .01)
near("一块砖瞬时容能", cost * per, f("砖瞬时容能"), .02)
climb = 80 * g * (w("重墙高") + w("高坎")) * zhang / 1e3
near("归城付出", climb / f("归城效率") * 100, f("归城付出"), .01)
near("一日归城", f("成熟满蓄") * 1e3 / f("归城付出"), f("一日归城"), .02)
between("成熟剑仙蓄满（时）", f("成熟满蓄") * 1e6 / f("净存入") / 3600, 15, 24)
near("蓄满一次多吃", f("成熟满蓄") * 1e6 / f("饭转蓄效率") * 100 / 4184, f("多吃"), .01)
heat = f("成熟满蓄") * 1e6 * f("留在体内的热") / 100 / (80 * 3500)
between("一口气倾尽的体温升幅（K）", heat, 2, 4)
near("平地一程", f("成熟满蓄") * 1e6 * f("归城效率") / 100 * .8 * 8 / (80 * g) / 1e3, f("平地一程"), .02)
push = sum(min(4000, f("十米推力") * (10 / (5 + i * .1)) ** 2) * .1 for i in range(950))
near("寻常飞剑速度", sqrt(2 * push / f("飞剑质量")), f("寻常飞剑"), .03)
ok("飞剑上限不低于寻常飞剑", f("飞剑上限") > f("寻常飞剑"))
between("飞剑至上限时人的反冲（m/s）", f("飞剑质量") * f("飞剑上限") / 80, 0, 5)
ok("百米外仍托得住剑", f("十米推力") / 100 >= f("飞剑质量") * g)
top = f("绝顶满蓄") * 1e6
ok("离星远超绝顶一身", 80 * g * R > 1000 * top)
ok("借势上限远不足以抬起一立方公里山石百米", 2.7e12 * g * 100 > 1e4 * f("借势上限") * 1e9)

z = D["分境"]
rows = ("份数", "可调动比例", "可用储能_kJ", "爆发功率_kW", "近身一击_kJ", "感知_m", "御物_m")
ok("分境表各列等长", all(len(z[r]) == len(z["各境"]) for r in rows))
ok("分境表逐境不减", all(x <= y for r in rows for x, y in zip(z[r], z[r][1:])))
for name, share, frac, use in zip(z["各境"], z["份数"], z["可调动比例"], z["可用储能_kJ"]):
    near(f"{name}可用储能", share * frac * per, use, .05)
ok("一击不超过可用储能", all(x <= y for x, y in zip(z["近身一击_kJ"], z["可用储能_kJ"])))
ok("照爆发功率放，储能至少撑一息半", all(x * 10 <= y * 6 for x, y in zip(z["爆发功率_kW"], z["可用储能_kJ"])))
four = z["各境"].index("四境")
climb_kw = climb / 8 / f("归城效率") * 100
ok("四境能自力归城", z["御物_m"][four] > 0 and z["爆发功率_kW"][four] >= climb_kw and z["可用储能_kJ"][four] >= f("归城付出"))
ok("三境不能隔空借墙", z["御物_m"][four - 1] == 0)
ok("五境数值与门槛一致", z["份数"][4] == gate and z["份数"][5] == q("成熟剑仙"))
near("绝顶满蓄与分境表一致", z["可用储能_kJ"][-1], f("绝顶满蓄") * 1e3, .02)

# 粮钱
m = lambda x: v("粮钱", x)
crop = m("白芦川耕地") * m("亩年产净米") / 1e3  # 万吨
eat = p("白芦川") * m("人均年米") / 1e3
near("白芦川余粮", crop * (1 - m("种损") / 100) - eat, m("余粮"), .03)
between("白芦川耕地占地（%）", m("白芦川耕地") * 1e4 * 666.7 / 1e6 / v("地理", "白芦川面积") * 100, 30, 55)
near("砖价细目合计", sum(m_ for m_ in D["粮钱"]["砖价细目_两"].values()), m("砖价"), .005)
levy = D["粮钱"]["守城赋细目_万两"]
near("守城赋细目合计", sum(levy.values()), m("守城赋"), .02)
near("赋中剑砖一项", year_out * m("砖价") / 1e4, levy["剑砖"], .02)
between("守军每人岁费（两）", levy["守军"] / p("守军"), 55, 90)
between("平年守城赋占岁入（%）", m("守城赋") / m("岁入") * 100, 8, 12)
between("备战守城赋占岁入（%）", m("备战守城赋") / m("岁入") * 100, 25, 33)
between("五口之家口粮占壮工年入（%）", 5 * m("人均年米") / m("一石") * m("米价") / (300 * m("壮工日钱")) * 100, 45, 65)
between("三两赏银合石匠几日", 3 / m("石匠日钱"), 8, 12)

# 纪年
j = D["纪年"]
ok("学剑、夺魁、登境的次序", v("纪年", "学剑") < v("纪年", "夺魁") < v("纪年", "登境"))
ok("断流距出生十七年", v("纪年", "断流") == -17)
ok("启动后十三年断流", v("纪年", "断流") - v("纪年", "启动") == 13)
for key, x in j["启动时已过去_年"].items():
    ok(f"启动时距{key}", x == v("纪年", "启动") - (v("纪年", "开篇") - j["距开篇_年"][key]), f"{x} 年")

# 正文与数据同步：只在核对仓库里的原表时查，正文须出现这些写法
DOC = PATH.parent.parent / "锚点参数.md"
if not args and DOC.exists():
    text = DOC.read_text(encoding="utf-8")
    want = {
        "在墙砖": f"{w('在墙砖') / 1e4:g} 万", "平年产砖": f"{w('平年产砖'):,} 块", "砖价": f"**{m('砖价')}**",
        "长城至天镜湖": f"{v('地理', '长城至天镜湖'):,} km", "岁差周期": f"{v('气候', '气候岁差周期'):,} 年",
        "偏心率": f"偏心率 {e}", "恒星温度": f"{T:,} K", "人族人口": f"**{p('人族'):,}**", "蛮荒人口": f"**{p('蛮荒'):,}**",
        "一砖": f"{cost} 份", "登境门槛": f"{gate} 份", "失境门槛": f"{floor} 至 {gate} 份", "母亲": f"取 {mom} 份",
        "归城付出": f"{f('归城付出')} 千焦", "一日归城": f"{f('一日归城')} 趟", "平地一程": f"{f('平地一程')} 公里",
        "人族剑仙": f"剑仙 {c('人族剑仙'):,}", "常驻剑仙": f"{c('长城常驻剑仙')} 位", "守城赋": f"{m('守城赋'):,} 万两",
        "米价": f"每石 {m('米价')} 两", "牛群单程": f"{go('牛群单程')} km", "月亮视直径": f"{v('月亮', '视直径'):.2f}°",
    }
    for name, s_ in want.items():
        ok(f"正文写有{name}", s_ in text, f"应见「{s_}」")

print(f"\n{'全部通过' if not bad else '不符 ' + str(len(bad)) + ' 项：' + '；'.join(bad)}")
sys.exit(1 if bad else 0)
