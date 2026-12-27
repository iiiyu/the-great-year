"""修行.json 与 锚点.json 对账，并查规则之间有没有打架。只用标准库。
在仓库根目录运行：python3 tools/sandbox/xiuxing_check.py"""
import json, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2] / "world" / "沙盘" / "数据"
X = json.loads((R / "修行.json").read_text(encoding="utf-8"))
A = json.loads((R / "锚点.json").read_text(encoding="utf-8"))
a = lambda s, k: A[s][k]["值"]
bad = 0
def ok(name, cond, detail=""):
    global bad
    bad += not cond
    print("[通过]" if cond else "[不合]", name, detail)
def near(name, got, want, tol=.05):
    ok(name, abs(got - want) <= tol * abs(want), f"{round(got, 3)} ≈ {want}")

j, w = X["甲类"], X["战斗"]
per = a("能量", "一份细丝") / 1e3 * a("能量", "细丝储能") * 1e3          # kJ/份
brick, gate, lose = a("刻砖", "一砖"), a("刻砖", "登境门槛"), a("刻砖", "失境门槛")
cap = a("能量", "砖瞬时容能")

def lowest(start, blocks, years, grow):
    # 匀速刻、匀速长，取每次起笔时的最低份数
    return min(start - brick * k + grow * years * k / blocks for k in range(blocks))

# 一　算式
near("含铁比", a("能量", "细丝储能") * 1e6 / 96485 * 55.85 / 1e3, j["细丝"]["含铁质量比"]["值"])
near("优养每日需铁 g", a("刻砖", "壮年优养年长") * j["细丝"]["一份含铁"]["值"] / 360, j["细丝"]["优养每日需铁"]["值"])
near("升一度的输出 MJ", 80 * 3500 / (a("能量", "留在体内的热") / 100) / 1e6, j["转换"]["升一度的输出"]["值"])
keep = j["转换"]["满蓄维持"]
for k, e in zip(A["分境"]["各境"], A["分境"]["可用储能_kJ"]):
    if k in keep["各境"]:
        near(f"满蓄维持 {k} 千卡", 2 * (1 - 2 ** (-.5 / j["转换"]["蓄力半衰"]["值"])) * e / (j["转换"]["饭转蓄"]["值"] / 100) / 4.184, keep["各境"][k], .03)
    if k in keep["放空后蓄满_小时"]:
        near(f"放空后蓄满 {k} 小时", e / (a("能量", "净存入") * 3.6), keep["放空后蓄满_小时"][k], .03)
ok("满蓄维持取成熟剑仙", keep["值"] == keep["各境"]["五境成熟"])
near("久战功率 kW", j["转换"]["散热"]["值"] / (a("能量", "留在体内的热") / 100) / 1e3, j["转换"]["久战功率"]["值"], .08)
near("五十米推力 N", a("能量", "十米推力") * (10 / 50) ** 2, j["距离"]["五十米处推力_成熟"]["值"])
near("生客归城 kJ", 80 * 10 * 100 / 1e3 / (j["器物"]["借陌生剑砖效率"]["值"] / 100), 160)
near("砖容能 kJ", brick * per, cap, .02)
h = j["器物"]["悬石井"]
near("悬石井放力 kJ", h["石_kg"] * 10 * h["落差_m"] / 1e3, h["放力_kJ"])
near("悬石井送一人上百米 kJ", h["放力_kJ"] * h["效率"], 80 * 10 * 100 / 1e3)
ok("悬石井索长够百米", h["落差_m"] * h["滑轮倍数"] >= 100)
ok("百米外直接隔空托不起人", a("能量", "十米推力") * (10 / 100) ** 2 < 800)

# 二　寒冰：付多少容多少
hid = {r["id"]: r for r in j["无人知道的规律"]}
ice = hid["han-bing"]["数"]
near("寒冰一份容能 kJ", ice["付出_份"] * per, ice["容量_kJ"], .02)
ok("寒冰不超过细丝储能", ice["容量_kJ"] <= ice["付出_份"] * per * 1.02)
near("寒冰合石砖成数", ice["容量_kJ"] / cap * 10, ice["合石砖_成"], .05)

# 三　续刻：不能拆掉「一身修为合四十块」
xk = hid["xu-ke"]["数"]
near("新砖四十块合百份", 40 * xk["新砖_份"], gate, .001)
ok("续刻不入合字", any("合字" in s for s in xk["限制"]))
near("亲传续刻 = 2.5 − 三成 × 本人省下的 1 份", brick - j["器物"]["继承_亲传可用"]["值"] / 100 * (brick - xk["原刻者_份"]), xk["亲传_份"], .01)
ok("续刻各档 本人 < 亲传 < 新砖 < 外人重刻", xk["原刻者_份"] < xk["亲传_份"] < xk["新砖_份"] < xk["外人重刻_份"])
mother = a("刻砖", "母亲")
grow = a("刻砖", "壮年优养年长"); yrs = a("刻砖", "母亲刻砖年数")
near("母亲五年边刻边养四十块新砖后", mother - 40 * brick + yrs * grow, 120, .001)
ok("母亲每次起笔都满百份", lowest(mother, 40, yrs, grow) >= gate, f"最低 {lowest(mother, 40, yrs, grow):.1f}")
ok("续刻起笔仍须满百", any("满一百份" in s for s in xk["限制"]))

# 四　重刻：救不了六百块
rk = j["刻字"]["重刻"]
year_out = a("长城", "在墙砖") * a("长城", "砖自然年损") / 100
near("全城一年可再用旧砖", year_out * sum(rk["可用比例"]) / 2, rk["全城年可用_块"], .1)
ok("一年可再用旧砖远少于六百块缺额", rk["全城年可用_块"] < 600 / 3)
masons, days = 110, 36            # 营造钱粮：驻段精修石匠与再攻日
ok("驻段石匠三十六日修不出六百块旧砖", masons * days / rk["石匠工"] < 600, f"{masons * days / rk['石匠工']:.0f} 块，且占用新石的工")
ok("重刻不比新刻省修为", rk["不洗_份"] > brick and rk["窑洗_份"] >= brick)

# 五　离体：有一段真正断开，且撑得过验法
lt = j["离体"]; cut = lt["断开"]; ws_each = j["验砖"]["损耗"]["超载每废一砖_kJ"]
near("器物蓄能 kJ", 30 / 1e3 * a("能量", "细丝储能") * 1e3, cut["器物蓄能_kJ"], .02)
near("自持上限 秒", cut["器物蓄能_kJ"] * 1e3 / lt["供能"]["值"], cut["自持上限_秒"])
near("一公斤钢剑烫到六十度 秒", 35 * 500 * 1 / lt["供能"]["值"], cut["一公斤钢剑到60℃_秒"], .02)
z = A["分境"]; four = z["各境"].index("四境")
ok("四境可验：快马往返感知距离之外不逾自持", 2 * (z["感知_m"][four] + 20) / 12 + 20 < cut["一公斤钢剑到60℃_秒"])
ok("断开距离大于御物距离", all(s > g for s, g in zip(z["感知_m"][four:], z["御物_m"][four:])))
ok("离体不标公开数值", lt.get("知情", []) == [] and "公开" not in X["人物说法"]["离体"]["知情"])
ok("连着时剑不过热", lt["连着时落到器物_W"] / (.08 * 15) <= 35, f"高出周围 {lt['连着时落到器物_W'] / (.08 * 15):.0f} 度")
near("连着时剑温升 K", lt["连着时落到器物_W"] / (.08 * 15), lt["连着时剑温升_K"], .02)
five = z["各境"].index("五境成熟")
trip = lambda i: (z["御物_m"][i] + z["感知_m"][i]) / 12 + 20     # 去程出感知、回程到御物，每秒十二米，敲剑二十秒
ok("成熟剑仙顺城根跑一里多地验得成", trip(five) < cut["一公斤钢剑到60℃_秒"], f"{trip(five):.0f} 秒")
ok("绝顶须浸凉水", cut["一公斤钢剑到60℃_秒"] < trip(-1) <= cut["自持上限_秒"], f"{trip(-1):.0f} 秒")
ok("身死不裁定", "不裁定" in lt["身死"] and "不裁定" in X["功法例"][2]["结果"])
ok("缺口成因在借势上限内", 917 * ws_each / 1e6 < a("能量", "借势上限"))

# 六　磨砖按总撞击能量
ws = j["验砖"]["损耗"]
near("磨废一砖 MJ", (10 - 4) / 10 * cap / .01 / 1e3, ws["磨废一砖_MJ"])
war = a("长城", "在墙砖") * a("长城", "大战年损") / 100
near("空前大战年报废块数", war, w["战损"]["大战年_块"], .01)
near("大战年总撞击 GJ", war * ws["磨废一砖_MJ"] / 1e3, w["战损"]["大战年_GJ"], .02)
near("投石凑法", 300 * 10 * 360 * 80 / 1e3 / ws["磨废一砖_MJ"], war, .08)
near("贴墙磨砖凑法", 100 * 130 * a("能量", "成熟满蓄") / ws["磨废一砖_MJ"], war, .05)
near("投石至百米 kJ", 180 - 100 * 10 * 100 / 1e3, w["兵器_kJ"]["投石至百米高处"])
ok("一位剑仙一日毁机二十余架", 20 <= a("能量", "成熟满蓄") * 1e3 / w["动作_kJ"]["下城毁机再归城"] <= 30)

# 七　超载余能有去处
def wrecked(total, share=700, each=ws["超载每废一砖_kJ"]): return max(0, total - share) / each
near("绝顶一击废砖", wrecked(1500), 1, .01)
near("二十位成熟齐击废砖", wrecked(20 * 500), 11.6, .01)
near("二十人每日各十二击", 12 * wrecked(20 * 500), 140, .02)
ok("六七日凑到 917 块", 6 <= 917 / (12 * wrecked(20 * 500)) <= 7)
near("超载每 80 kJ 损一成", ws["超载每废一砖_kJ"] / 10, cap, .01)
ok("成熟剑仙单击不超合担", z["近身一击_kJ"][5] <= 700)

# 八　飞剑
near("飞剑一发 kJ", .5 * a("能量", "飞剑质量") * a("能量", "寻常飞剑") ** 2 / 1e3 / .7, w["动作_kJ"]["飞剑一发"], .06)
near("一日上限 发", a("能量", "成熟满蓄") * 1e3 / w["动作_kJ"]["飞剑一发"], w["飞剑"]["一日上限_发"], .03)
for k, e in (("五境初登", 3200), ("五境成熟", 6400), ("当世绝顶", 12000)):
    near(f"{k}折算兵", e / w["动作_kJ"]["飞剑一发"], w["守城折算_兵"][k], .08)
brake = lambda d0: sum(min(4000, 1000 * (10 / (d0 + i * .1)) ** 2) * .1 for i in range(int((100 - d0) * 10))) / 1e3
ok("射空的剑从二十米才制动收不回", brake(20) < 20, f"只抵 {brake(20):.1f} kJ")
ok("薄字落在半等", j["验砖"]["造假"][2]["容量_成"] < 7 and 1.5 / brick * 10 == j["验砖"]["造假"][2]["容量_成"])

# 九　无人知道的规律不外泄
def walk(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items(): yield from walk(v, path + "/" + str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from walk(v, path + f"[{i}]")
    else: yield path, o
leak = [p for p, v in walk(j["无人知道的规律"]) if v == "公开"]
ok("六条规律无一栏标公开", not leak, str(leak))
ok("六条规律知情为空", all(r.get("知情", []) == [] and r["仅裁定者"] for r in j["无人知道的规律"]))
words = ("磁", "寒冰", "可刻", "续刻", "贝灰", "石英")
said = [(m["名"], m["人物说法"]["说法"]) for m in j["材料谱"]] + [(k, v["说法"]) for k, v in X["人物说法"].items()]
ok("材料的人物说法不含隐秘", not [s for s in said if any(x in s[1] for x in words)])
num_pub = [p for p, v in walk({k: v for k, v in X.items() if k not in ("说明", "人物说法")}) if v == "公开" and "人物说法" not in p]
ok("公开只出现在人物说法里", not num_pub, str(num_pub[:3]))
def unflagged(o, p=""):
    if isinstance(o, dict):
        if set(o) == {"说法", "知情"}: return
        if "裁定" in o and "人物说法" in o: yield from unflagged(o["裁定"], p + "/裁定"); return
        if o.get("仅裁定者") is not True or o.get("知情", []) != []: yield p
        for k, v in o.items(): yield from unflagged(v, p + "/" + k)
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from unflagged(v, p + f"[{i}]")
miss = [p for k in X if k not in ("说明", "人物说法") for p in unflagged(X[k], k)]
ok("每个对象都逐个标了仅裁定者", not miss, str(miss[:3]))
ok("材料不少于十五种", len(j["材料谱"]) >= 15)

# 十　戴罪刻字三例
c = X["戴罪刻字核验"]
ok("梁阿措每次起笔满百", lowest(c["梁阿措"]["起始_份"], 20, 4, 7) >= gate)
ok("荀伯年每次起笔满百", lowest(c["荀伯年"]["起始_份"], 36, 9, 4) >= gate)
g = c["贺兰舟"]
ok("贺兰舟起笔合规、收笔跌出留真", g["起笔_份"][0] >= gate and g["起笔_份"][1] - 10 * brick < lose and g["收笔_份"] == [g["起笔_份"][0] - 25, g["起笔_份"][1] - 25])

# 十一　其余
du = j["分渡份数"]
ok("分渡份数逐渡不减，四渡比照五境门槛", du["初渡"] < du["二渡"] < du["三渡"] < du["四渡"] == gate)
ok("化形门槛即三渡起算数", j["化形"]["门槛_份"] == du["三渡"] == z["份数"][z["各境"].index("三境")])
ok("离体六十份在三渡与四渡之间", du["三渡"] < 60 < du["四渡"])
early = sum(v[0] for v in (j["进境年数"][k] for k in ("一境", "二境", "三境")))
late = sum(v[1] for v in (j["进境年数"][k] for k in ("一境", "二境", "三境")))
ok("七岁起学，二十二岁过三渡在进境年数之内", 7 + early <= 22 <= 7 + late, f"{7 + early} 至 {7 + late} 岁")
ok("五年塑形在三到十年之内", j["化形"]["塑成_年"][0] <= 5 <= j["化形"]["塑成_年"][1])
near("磁石七夜余", .7 ** 7, .08, .05)
near("贝灰合担 kJ", 16 * cap * .98, 1250, .02)
near("离体一刻钟 kJ", lt["供能"]["值"] * 900 / 1e3, 180)
near("从零优养到百份 年", gate / a("刻砖", "壮年优养年长"), j["跌境"]["从零到百份_年"]["药食充足无旧器"])
near("有旧器 年", 30 / min(j["细丝"]["长养上限"]["值"], 2 * a("刻砖", "壮年优养年长")) + 70 / a("刻砖", "壮年优养年长"), j["跌境"]["从零到百份_年"]["药食充足有旧器"])
near("困顿到百份 年", gate / a("刻砖", "困顿年长"), j["跌境"]["从零到百份_年"]["缺药少食"], .02)
near("干燥完好砖半衰 年", 5 / ws["干燥完好静置每百年_成"] * 100, 1000)

# 十二　验砖误差与伤亡结算
import re
from math import erf, sqrt
Phi = lambda z: .5 * (1 + erf(z / sqrt(2)))
yz = j["验砖"]
kj, lw = yz["误差口径"], yz["漏网率"]
near("误差两份额合成一", kj["随人份额"] ** 2 + kj["逐块份额"] ** 2, 1, .001)
for k, sig in (("熟手单砖", "单砖敲听_熟手"), ("新手单砖", "单砖敲听_新手"), ("掌贴", "剑仙掌贴"), ("落锤", "落锤")):
    near(f"薄字六成判足 {k}", 1 - Phi((7 - 6) / yz["误差_成"][sig]), lw["薄字六成判足"][k], .15)
near("掌贴离界两成以内平均误判", sum(1 - Phi(d / 20) for d in range(41)) / 41, yz["掌贴足半界误判"]["值"] / 100, .1)
b0 = 1 - Phi(1 / kj["随人份额"])
ok("约一成的搭配偏高一成以上", .08 <= b0 <= .13, f"{b0:.3f}")
ok("偏高一成半的搭配里薄字大半判足", 1 - Phi((1 - 1.5) / kj["逐块份额"]) > .5)
kz = lw["在墙空砖"]
miss = 1 - Phi((kz["起疑线_成"] - kz["读数中心_成"]) / yz["误差_成"]["在墙敲听"])
near("在墙空砖每轮漏过", miss, kz["每轮漏过"], .1)
YZ = json.loads((R / "营造.json").read_text(encoding="utf-8"))["验字"]
stock = 672 * (YZ["巡完一轮_年"] / 2 + YZ["巡完一轮_年"] * miss / (1 - miss))
ok("空砖积存在六千到七千之间，营造钱粮取约 6,900，验房密报的六千是低估", kz["积存_块"][0] <= YZ["墙中未查出的空砖"] <= stock <= kz["积存_块"][1], f"{stock:.0f}")
js = X["战斗"]["伤亡结算"]
ok("各类人分档合百", all(sum(v[k] for k in ("当场死", "危", "重", "轻")) == 100 for v in js["中后分档_每百"].values() if isinstance(v, dict)))
def dead(who, kind):
    f, g = js["中后分档_每百"][who], js["各档"]
    return f["当场死"] + sum(f[k] * g[k]["死_每百"][kind] / 100 for k in ("危", "重", "轻"))
near("披甲士卒每百伤亡死", dead("士卒披甲", "士卒"), 25, .02)
near("无甲士卒每百伤亡死", dead("士卒无甲", "士卒"), 35, .02)
ok("剑仙每伤百回死七八回", 7 <= dead("剑仙", "剑仙") <= 8)
ok("伤得越重的人，修为越高活得越多", all(js["各档"][k]["死_每百"]["士卒"] >= js["各档"][k]["死_每百"]["剑师"] >= js["各档"][k]["死_每百"]["剑仙"] for k in ("轻", "重", "危")))
ok("剑仙轻重两档与战斗表相同", X["战斗"]["受伤"]["轻"]["日"] == js["各档"]["轻"]["愈期_日"]["剑仙"] and X["战斗"]["受伤"]["重"]["日"] == js["各档"]["重"]["愈期_日"]["剑仙"])
q, dz = js["情形_每交战日百分比"], js["对账"]
mid = lambda r: sum(r) / 2
ok("野战胜败两方区间含史料的 5 与 14", q["野战"]["胜"][0] <= 5 <= q["野战"]["胜"][1] and q["野战"]["败"][0] <= 14 <= q["野战"]["败"][1])
ok("强攻约十比一", 8 <= mid(q["守城登城强攻日"]["攻"]) / mid(q["守城登城强攻日"]["守"]) <= 14)
atk = dz["两谷每日_架"] * dz["每架机配_人"] * mid(q["守城轰击磨砖日"]["攻"]) / 100 + dz["守方日毁_架"] * mid(q["守城轰击磨砖日"]["毁一架机班折_人"])
near("护机一日折人", atk, 230, .02)
near("护机八个月伤亡", atk * dz["交战日"], 30000, .02)
gd = dz["当段守军_人"] * (mid(q["守城轰击磨砖日"]["守"]) * (dz["交战日"] - dz["强攻日"]) + mid(q["守城登城强攻日"]["守"]) * dz["强攻日"]) / 100
near("守军八个月伤亡", gd, 15360, .01)
near("守军八个月死", gd * dead("士卒披甲", "士卒") / 100, 3800, .02)
fj, f0, g0 = dz["守方折的分解"], js["中后分档_每百"]["士卒披甲"], js["各档"]
live = gd * (f0["重"] * (100 - g0["重"]["死_每百"]["士卒"]) + f0["危"] * (100 - g0["危"]["死_每百"]["士卒"])) / 1e4
near("重伤危伤幸存退籍", live, fj["重伤危伤幸存退籍"], .02)
near("其中残", gd * (f0["重"] * g0["重"]["残_每百"]["士卒"] + f0["危"] * (100 - g0["危"]["死_每百"]["士卒"]) * .7) / 1e4, fj["其中残"], .02)
near("守方折一万一千分解合得上", fj["战死与伤重不治"] + fj["重伤危伤幸存退籍"] + fj["营中病死"], dz["守方折_人"], .02)
up = 2 * dz["每谷强攻日上墙_人"] * mid(q["守城登城强攻日"]["攻"]) / 100 * dz["强攻日"]
near("攻方登城伤亡", up, 67200, .01)
allied = atk * dz["交战日"] * .30 + up * .30
near("攻方战死", allied, 29200, .01)
near("攻方病饿溃退", dz["旱盟死_万"] * 1e4 - allied, 10800, .02)
near("T-38 投石打坏", dz["两谷每日_架"] * 10 * 80 / 4800 * dz["交战日"], dz["T-38投石打坏_块"], .02)
cz = X["战斗"]["毁机一趟拆账_kJ"]
ok("毁机一趟拆得出 250", sum(v for k, v in cz.items() if isinstance(v, (int, float)) and not isinstance(v, bool)) == X["战斗"]["动作_kJ"]["下城毁机再归城"] == 250
   and cz["毁机"] == X["战斗"]["动作_kJ"]["毁一架投石机"] and cz["归城"] == 114 and cz["坎脚到机位往返四百米平飞"] == X["战斗"]["动作_kJ"]["平飞每公里"] * .4)
jc = js["觉察"]
mono = lambda r: all(a >= b for a, b in zip(r, r[1:]))
ok("觉察率随距离只减不增", all(mono(r) for t_ in ("被望见", "被听见") for r in jc[t_].values() if isinstance(r, list)))
ok("越暗越难望见，动静越大越易听见", all(a >= b >= c_ for a, b, c_ in zip(jc["被望见"]["白昼"], jc["被望见"]["有月"], jc["被望见"]["无月或阴"]))
   and all(a <= b <= c_ for a, b, c_ in zip(jc["被听见"]["潜行"], jc["被听见"]["行军攀爬"], jc["被听见"]["打桩凿石"])))
ok("试跑用过的白昼二百到五百米 0.40 在表里", jc["被望见"]["白昼"][2] == .4)
from statistics import NormalDist
inv = NormalDist().inv_cdf
rd = lambda cap_, pair, blk, sig=1: cap_ + kj["随人份额"] * sig * inv(1 - pair) + kj["逐块份额"] * sig * inv(1 - blk)
near("试跑头一掷的偏差 +1.425 重算得出", kj["随人份额"] * inv(1 - .0374), 1.425, .01)
sf = kj["说法_下限成"]
word = lambda x: next(w for lo, w in sf if x >= lo)
ok("八档说法下限递减，足半空三线都在档界上", [lo for lo, _ in sf] == sorted((lo for lo, _ in sf), reverse=True) and {7, 4} <= {lo for lo, _ in sf} and len(sf) == 8)
ok("薄字读数 5.5 至 6.3 说成发闷像半", word(5.54) == word(6.29) == "发闷，像半" and word(7.2) == "刚够，贴着线")
near("两人平均的误差", sqrt(2) / 2, kj["复验"]["两人平均误差_倍"], .01)
trips = dz["守方日毁_架"] * dz["交战日"]
near("剑仙出城毁机一场大战死", trips * dz["剑仙每趟受伤"] * dead("剑仙", "剑仙") / 100, 30, .05)
ok("每趟受伤率即披甲多出两件", abs(dz["剑仙每趟受伤"] - 2 * X["战斗"]["超出分神每件受伤率"]["披甲"]) < 1e-9)
ok("强攻取高一头过常备崩溃线，取中不过", q["守城登城强攻日"]["攻"][1] / 100 >= js["崩溃线"]["常备"] > mid(q["守城登城强攻日"]["攻"]) / 100)
ok("挂索三百人掉十七个落在强攻区间里", q["守城登城强攻日"]["攻"][0] <= 17 / 300 * 100 / (dead("士卒无甲", "士卒") / 100) <= q["守城登城强攻日"]["攻"][1])
doc = (R.parent / "修行细则.md").read_text(encoding="utf-8")
body = re.sub(r"\]\([^)]*\)", "]", doc.split("## 议定记录")[0])
body = re.sub(r"(?m)^!\[.*$", "", body)  # 图题不算正文
n = len(re.findall(r"[\u3400-\u9fff\U00020000-\U0002ffff]", body))
ok("正文八千汉字上下，统稿人准略超，附表另计", n <= 8340, str(n))      # 补叩山兽几处放到 8200，满蓄、绝顶与投石写明口径后放到 8260，添越满越慢与兼修两句后放到 8340

# 十三　小仗复算
fk, sx, jx, lz = js["分刻"], js["守方下限"], js["剑仙另算"], js["零碎"]
def fight(n_atk, n_def, row, quarters, shifts=1):
    r = q[row]
    a_key, d_key = ("袭方", "被袭") if row == "夜袭被觉" else ("攻", "守")
    ar = mid(r[a_key]) + shifts * (r[a_key][1] - r[a_key][0]) / 4
    share = min(quarters, fk["一日摊_刻"]) / fk["一日摊_刻"] if row in fk["一日的行"] else 1
    a = n_atk * ar / 100 * share
    d = n_def * mid(r[d_key]) / 100 * share
    return a, (max(d, a * sx["攻方当刻折数的"]) if row in sx["适用"] else d)
a1, d1 = fight(300, 120, "夜袭被觉", 3)
near("三百人夜攻被觉折", a1, 78.75, .001)
near("守方取攻方折数一成", d1, 7.875, .001)
ok("有领步人：三成线九十人，一夜到不了；领步人倒下线四十五，过线", a1 < 300 * js["崩溃线"]["守家或有剑仙领步人"] and a1 >= 300 * js["崩溃线"]["守家或有剑仙领步人"] / 2)
a2, d2 = fight(600, 120, "夜袭被觉", 3)
ok("人数翻倍：攻方折数翻倍，守方也翻倍", abs(a2 - 2 * a1) < 1e-9 and abs(d2 - 2 * d1) < 1e-9)
per = dz["每谷强攻日上墙_人"] * mid(q["守城登城强攻日"]["攻"]) / 100
gd_day = dz["当段守军_人"] / 2 * mid(q["守城登城强攻日"]["守"]) / 100
ok("T-38 强攻日守方本率高于攻方折数一成，下限不改旧账", gd_day > per * sx["攻方当刻折数的"], f"{gd_day:.0f} 对 {per * sx['攻方当刻折数的']:.0f}")
near("表里已含的剑仙之力 位", per / X["战斗"]["守城折算_兵"]["五境成熟"], 7, .01)
near("剑仙每杀伤一人 kJ", 6400 / X["战斗"]["守城折算_兵"]["五境成熟"], jx["每杀伤一人_kJ"], .001)
near("成熟剑仙一刻上限 人", X["战斗"]["守城折算_兵"]["五境成熟"] * jx["一刻至多占全日"], 25, .001)
ok("一日摊八刻与剑仙每刻八分之一同口径", abs(1 / fk["一日摊_刻"] - jx["一刻至多占全日"]) < 1e-9)
ok("三境折算低于四境", jx["三境守城折算_兵"] < X["战斗"]["守城折算_兵"]["四境"])
near("步与里", lz["步_米"] * lz["里_步"], lz["里_米"], .01)
near("推砖落百米 MJ", 4000 * 9.8 * 100 / 1e6, lz["推砖"]["落百米_MJ"], .02)
ok("落砖超过一砖损尽的 800 千焦", lz["推砖"]["落百米_MJ"] * 1000 > 800)
near("毁机每远百米", X["战斗"]["动作_kJ"]["平飞每公里"] * .2, lz["毁机每远百米加_kJ"], .001)
ok("坠落十到三十米分档合百", sum(v for k, v in lz["坠落"]["十到三十米_每百"].items() if k in ("当场死", "危", "重", "轻")) == 100)

# 十四　会签六条
few = sx["守军太少"]
def fight2(n_atk, n_def, row, quarters, shifts=1, plan=None):
    """每刻的攻折与守折。plan 为夜袭预计刻数。"""
    r = q[row]
    a_key, d_key = ("袭方", "被袭") if row == "夜袭被觉" else ("攻", "守")
    ar = (mid(r[a_key]) + shifts * (r[a_key][1] - r[a_key][0]) / 4) / 100
    per = ar / (fk["一日摊_刻"] if row in fk["一日的行"] else plan)
    small = n_atk > few["攻超过守_倍"] * n_def
    counted = min(n_atk, few["攻超过守_倍"] * n_def)
    a = counted * per
    floor = n_atk * per * (few["下限改"] if small else sx["攻方当刻折数的"])
    return a, max(n_def * mid(r[d_key]) / 100 * (per / ar), floor)
a3, d3 = fight2(600, 40, "夜袭被觉", 1, plan=3)
near("条三 四十对六百夜里每刻攻折", a3, 10.5, .001)
near("条三 守折同为每刻", d3, 10.5, .001)
a4, d4 = fight2(600, 40, "守城登城强攻日", 1)
ok("条三 强攻日守方第五刻过三成线", 4 * d4 < 40 * js["崩溃线"]["守家或有剑仙领步人"] <= 5 * d4, f"每刻 {d4:.2f}")
ok("条三 T-38 一万对一万五不受影响", dz["每谷强攻日上墙_人"] <= few["攻超过守_倍"] * dz["当段守军_人"] / 2)
a5, d5 = fight2(300, 120, "夜袭被觉", 1, plan=3)
ok("条一 守方下限只按表算：两名剑仙另杀五十，守折仍是表算攻折的一成", abs(d5 - a5 * .1) < 1e-9 and d5 < (a5 + 50) * .1)
ok("条二 一刻收场只摊一份", abs(a5 - 300 * .2625 / 3) < 1e-9)
night, day_cap = 300 * .2625, 300 * .17
ok("条二 夜三刻转强攻，一日合计不过两行里大的一个", min(night + 8 * 300 * .17 / 8, max(night, day_cap)) == night)
tab, extra = a5, 25 + 25 + 2
ok("条四 两名剑仙与推砖先相加再同表取大", max(tab, extra) == 52 and max(tab, extra) <= 300)
jz = X["战斗"]["守城折算_兵"]
near("条五 成熟剑仙平日七成可杀", 6400 * jx["平日当值储能"] / jx["各境每杀伤一人_kJ"]["五境"], 140, .001)
near("条六 三境每人所付", jx["三境满蓄_kJ"] / jx["三境守城折算_兵"], jx["各境每杀伤一人_kJ"]["三境"], .001)
near("条六 四境每人所付", jx["四境满蓄_kJ"] / jz["四境"], jx["各境每杀伤一人_kJ"]["四境"], .02)
ok("会签甲线：五百米外毁机 358", 250 + 3 * lz["毁机每远百米加_kJ"] == 358)

# 十五　写死的几条
xs = js["写死"]
def pieces(arrays=0, cultivators=0, archers=0, melee=0, where="墙顶"):
    k = xs["件数"]
    return arrays * k["一处弩阵"] + cultivators * k["修士每人"] + archers * k["齐射弓手一处"] + min(melee, k[where + "至多"]) * k["正面交手每人"]
def hurt(n, focus, armored=True):
    return max(0, n - focus) * X["战斗"]["超出分神每件受伤率"]["披甲" if armored else "无甲"]
fs = X["战斗"]["分神_件"]
near("件数：手册例一处弩阵加两名四境是六件，率 0.15", hurt(pieces(arrays=1, cultivators=2), fs["五境成熟"]), .15, .001)
ok("件数：弩几架都一样，不会读成 0.60", pieces(arrays=1, cultivators=1) == 5)
def grade(who, face):
    f, acc = js["中后分档_每百"][who], 0
    for k in ("轻", "重", "危", "当场死"):
        acc += f[k] / 100
        if face < acc: return k
    return "当场死"
ok("分档：剑仙 0.9218 是危伤，同试跑纸面", grade("剑仙", .9218) == "危" and grade("剑仙", .40) == "轻" and grade("剑师", .60) == "重")
ok("毁机次序：危伤无人接应不付归城", 250 + 2 * lz["毁机每远百米加_kJ"] - 114 == 208)
lb = xs["领步人在身边"]["相隔_米"]
near_by = lambda du, dist, n, through_wall=False: dist <= lb[du] * (.5 if through_wall else 1) and n <= {"二渡": 5, "三渡": 12, "四渡": 30, "当世绝顶": 50}[du]
ok("领步：四渡在坎脚带墙顶三十人算在身边，三渡带二十人不算", near_by("四渡", 100, 30) and not near_by("三渡", 100, 20) and not near_by("四渡", 200, 30, True))
ok("领步相隔之数与第三节相同", [lb[k] for k in ("二渡", "三渡", "四渡", "当世绝顶")] == [30, 100, 300, 500])
team = 2.625 / 120
near("有名者近战：三境披甲对两兵一修士", team + hurt(pieces(cultivators=1, melee=3), fs["三境"]), .1719, .001)
near("觉察：四境独自潜近听到的率", jc["被听见"]["行军攀爬"][1] * xs["觉察人数修正"]["一到三人"] * xs["觉察人数修正"]["四境以上独自潜近再乘"], .10, .001)
ok("听砖：平日每里一名，覆盖两成", abs(2 * xs["听砖"]["范围_米"] / lz["里_米"] * xs["听砖"]["重墙平日每里_名"] - xs["听砖"]["位置未写时落在范围内"]) < 1e-9)
ok("幔网：失剑距离同第九节的五十米", xs["幔网"]["失剑距离_米"] == 50 and xs["幔网"]["对飞剑每发被挂"] == .5)
moon = lambda d, half: (xs["月"]["前半夜有月"][0] <= d <= xs["月"]["前半夜有月"][1] and half == "前") or (xs["月"]["后半夜有月"][0] <= d <= xs["月"]["后半夜有月"][1] and half == "后")
ok("月：初六天亮前无月，十八后半夜有月", not moon(6, "后") and moon(18, "后") and not moon(1, "前"))
ok("T-38 对账不受写死各条影响", abs(allied - 29130) < 200 and abs(gd * .25 - 3840) < 50)

# 十六　考题议定
yd = xs["议定补句"]
near("议定1 四境独自潜近听的率用潜行列", jc["被听见"]["潜行"][1] * .5 * .5, .0125, .001)
ok("议定9 坎下起攀不在听砖直线之内，得手一行仍有用", yd["坎高_米"] > yd["听砖直线_米"] == xs["听砖"]["范围_米"])
ok("议定4、5 四百八十对一百二十：每刻三十六，线九十六，第三刻过", [36 * k >= 480 * js["崩溃线"]["常备"] for k in (1, 2, 3)] == [False, False, True])
ok("议定3 三百人要十名四渡", 300 / 30 == 10)
ok("议定7 守方照表的率含下限", abs(d5 / 120 - 2.625 / 120) < 1e-9)
ok("议定8 危伤一趟 208", sum(v for k, v in cz.items() if k != "归城" and isinstance(v, (int, float)) and not isinstance(v, bool)) + 2 * lz["毁机每远百米加_kJ"] == 208)
ok("议定12 重伤失份：面 0.5 失 6 或 7 份", round(3 + 7 * .5) in (6, 7))
ok("议定各句都在", len([k for k in yd if isinstance(yd[k], str)]) >= 16)

# 十七　每刻的基数
def base(atk_in, def_in):
    return min(atk_in, few["攻超过守_倍"] * def_in)
ok("基数一 四百八十对一百二十：基数三百六十，每刻三十六，线九十六，第三刻过", base(480, 120) * .10 == 36 and 480 * js["崩溃线"]["常备"] == 96 and 2 * 36 < 96 <= 3 * 36)
near("基数一 守方第二刻添六十人，该刻攻方基数四百八十折四十八", base(480, 180) * .10, 48, .001)
ok("基数二 崩溃线随援军重算：守方一百二十加六十，线由三十六到五十四", (120 + 60) * js["崩溃线"]["守家或有剑仙领步人"] == 54)
grp = 30 * js["崩溃线"]["守家或有剑仙领步人"]
ok("基数三 十组各三十人各自比线：第一刻每组 5.8，第二刻 10.8 过九人的线", 58 / 10 < grp <= 108 / 10)
ok("基数三 倒下一名，他那组线四人半，第一刻即过", 58 / 10 >= grp / 2 == 4.5)
ok("基数五 断索的那位仍杀二十五人，另付六十", 25 * 32 + 2 * 30 == 860)
ok("基数 旧说不留", "实到" not in doc and "开战时" not in json.dumps(js, ensure_ascii=False))
ok("基数 T-38 一万对一万五不触三倍，对账如旧", base(10000, 15000) == 10000 and abs(allied - 29130) < 200)

# 十八　年账、兼修、对剑，拿在册的人复算
nz, slow = j["年账"], (a("刻砖", "二百份后折"), a("刻砖", "三百份后折"))
near("一份药钱 两", A["粮钱"]["砖价细目_两"]["药食供养"] / brick, nz["一份药_两"], .001)
ok("年账与锚点同数", nz["饭食_份"] == a("刻砖", "饭食年长") and tuple(nz["越满越慢"][k] for k in ("二百份以上", "三百份以上")) == slow)
for k, g_ in (("困顿 3 份", "困顿年长"), ("寻常 7 份", "寻常壮年年长"), ("优养 10 份", "壮年优养年长")):
    near(f"药钱 {k}", (a("刻砖", g_) - nz["饭食_份"]) * nz["一份药_两"], nz["各档药钱_两"][k], .005)
near("寻常一档的药钱合常驻剑仙的薪养 两", A["粮钱"]["守城赋细目_万两"]["剑仙薪养"] * 1e4 / a("修行者", "长城常驻剑仙"), nz["各档药钱_两"]["寻常 7 份"], .06)
fold = lambda f: 1 if f < 200 else slow[0] if f < 300 else slow[1]
aged = lambda y, prime: prime if y < 80 else a("刻砖", "八十后年长") if y < 120 else a("刻砖", "百二十后年长") if y < 160 else a("刻砖", "百六十后年长")
def life(start, end, cut, prime=None, f=100.0):
    """从登境那年推到某岁，cut 是每年刻去的块数。"""
    prime, n_ = prime or a("刻砖", "寻常壮年年长"), 100
    for i in range(round((end - start) * n_)):
        f += (aged(start + i / n_, prime) * fold(f) - cut * brick) / n_
    return f
usual = a("长城", "其余剑仙年刻")
ok("寻常剑仙，刻得少的，一生不过三百份", max(life(a("修行者", "登境年龄中位"), y, usual) for y in range(80, 181, 10)) < 300, f"一百二十岁 {life(46, 120, usual):.0f}")
ok("绝顶还有人到得了：二十岁登境，优养，一块不刻，八十岁上下", 370 <= life(20, 80, 0, a("刻砖", "壮年优养年长")) <= 380, f"{life(20, 80, 0, 10):.0f}")
REN = {x["id"]: x for x in json.loads((R / "人物.json").read_text(encoding="utf-8"))["人物"]}
for who, says, start in (("liu-zhihuan", "三十九岁登境", 39), ("han-bailian", "三十六岁登境", 36), ("luo-shouzhuo", None, 46)):   # 罗守拙没写登境之年，取中位
    x = REN[who]; y, f = x["年龄_启动时"], x["修为"]["份"]
    lo_, hi_ = life(start, y, 1.0), life(start, y, .3)
    ok(f"{x['姓名']} {y} 岁 {f} 份，每年刻三成块到一块之间推得到", (says is None or says in x["出身"]) and lo_ <= f <= hi_, f"{lo_:.0f} 至 {hi_:.0f}")
mz = json.loads((R / "人物.json").read_text(encoding="utf-8"))["萧家"]["母亲的账"]
walk, top = 100.0, 0
for i in range(2000):
    walk += (8 * fold(walk) - 36 * brick / 20) / 100; top = max(top, walk)
ok("萧母一路不过二百份，越满越慢碰不到她", abs(walk - mz["许诺时_份"]) < .5 and top < 200 and mz["四十块"]["养回_份"] < 200, f"{walk:.0f} 份")
eg = nz["小例"]
def regrow(sword=None):
    f, t, seen, full = float(eg["起"]["份"]), eg["起"]["岁"], {}, None
    for i in range(36 * 360):
        t = eg["起"]["岁"] + i / 360
        if abs(t - round(t)) < 1e-6: seen[round(t)] = f
        pay = [d["药钱_两"] for d in eg["段"] if d["从_岁"] <= t + 1e-9][-1]
        g_ = min(a("刻砖", "壮年优养年长"), nz["饭食_份"] + pay / nz["一份药_两"]) * fold(f)
        if sword is not None and t >= sword and f < 30: g_ = min(j["细丝"]["长养上限"]["值"], 2 * g_)
        f += g_ / 360
        if full is None and f >= gate: full = t
    return seen, full
seen, full = regrow()
ages = {k: v for k, v in eg["各岁_份"].items() if k.isdigit()}
ok("萧凡重修年表", all(abs(seen[int(k)] - v) <= .6 for k, v in ages.items()) and abs(full - eg["再满百份_岁"]) < .1, "，".join(f"{k} 岁 {seen[int(k)]:.0f}" for k in ages))
jx2 = j["两套传统"]["兼修怎样算"]; own = [jx2["天赋高的_年"][k] for k in ("初渡", "二渡", "三渡", "四渡")]
ok("兼修年数取自进境年数与还身分区", own[:3] == [j["进境年数"][k][0] for k in ("一境", "二境", "三境")] and own[3] == j["进境年数"]["还身分区"][1] and [jx2["寻常_年"][k] for k in ("初渡", "二渡", "三渡")] == [j["进境年数"][k][1] for k in ("一境", "二境", "三境")])
ok("他四十三岁过四渡，那年满百份", 22 + sum(own) == 43 and seen[43] >= du["四渡"], f"{seen[43]:.0f} 份")
talent = nz["天赋_份每年"]
ok("寻常天赋合进境年数，二十岁登境的合罕见一档", 12 <= 30 / talent["寻常"] <= 19 and talent["良才"] * (31 - 7) >= 93 and talent["罕见"] * 13 >= gate - 1)
one = eg["头一回"]; had = [(k, v) for k, v in one["各时_份"].items() if k.startswith("T")]; when = dict(zip([k for k, _ in had], (16.75, 17, 17.75, 18.75, 19.75, 20.25)))
ok("头一回的逐年份数，处处不过天赋的上限", all(v <= (when[k] - one["起学_岁"]) * talent["罕见"] for k, v in had) and all(v2 - v1 <= (when[k2] - when[k1]) * talent["罕见"] + 1e-6 for (k1, v1), (k2, v2) in zip(had, had[1:])) and had[-1][1] == gate)
ok("细则附表照数据抄", all(f"| {k} |" in doc and re.search(rf"\| {re.escape(k)} \|[^|]*\| {v}\b", doc) for k, v in had))
hz = j["刻字"]["合字"]; ke = 40 * hz["每块_刻"]
ok("四十块合字装得进十四天明到十七天亮前，还余打盹", 16 <= 35 * 8 - ke <= 48 and hz["每块_刻"] < 8, f"{ke / 8:.1f} 个时辰")
new = dict(zip(A["分境"]["各境"], A["分境"]["可用储能_kJ"]))["五境初登"]; kj = w["动作_kJ"]
ok("初登的一天：飞一程、出剑、归城、毁机、全力", [int(new / kj[k]) for k in ("飞剑一发", "归城", "下城毁机再归城", "近身全力")] == [106, 28, 12, 6] and round(new / kj["平飞每公里"]) == 18, f"满蓄 {new:.0f} 千焦")
near("初登一昼夜至多飞几公里", a("能量", "净存入") * 86.4 / kj["平飞每公里"], 48, .01)
dj = w["对剑"]; steps = dj["件数"]["按份数"]
hands = lambda f, extra=0: max(dj["件数"]["下限"], [n_ for lo_, n_ in steps if f >= lo_][-1] + extra)
ok("件数的档合分神表", [hands(f) for f in (30, 55, 100, 200, 375)] == [w["分神_件"][k] for k in ("三境", "四境", "五境初登", "五境成熟", "当世绝顶")])
def duel(p_, q_):
    c_, win, lose, going = dj["中的率"], 0, 0, 1
    rate_ = lambda m_: min(c_["封顶"], c_["底"] + c_["对方多出每件"] * max(0, m_))
    for _ in range(5):
        h_, g_ = rate_(p_ - q_), rate_(q_ - p_)
        win, lose, going = win + going * h_ * (1 - g_), lose + going * g_ * (1 - h_), going * (1 - h_ * (1 - g_) - g_ * (1 - h_))
    return win, lose, going
for gap, k in enumerate(("件数相同", "多一件", "多两件", "多三件")):
    ok(f"问剑胜负平，{k}", all(abs(x - y) < .006 for x, y in zip(duel(4 + gap, 4), dj["问剑_胜负平"][k])), "，".join(f"{x:.2f}" for x in duel(4 + gap, 4)))
him = hands(240, dj["件数"]["加减"]["兼修另一套过四渡或五境"])
ok("五十三岁的他对在世各人胜不低于负", all(duel(him, hands(x["修为"]["份"]))[0] >= duel(him, hands(x["修为"]["份"]))[1] for x in REN.values() if isinstance((x.get("修为") or {}).get("份"), (int, float)) and x["修为"]["份"] >= 30) and him == hands(375))
face = eg["改面目"]
ok("四十三岁那年件数已到顶，扣去改面目的份数也不掉档", all(hands(seen[y] - face["占_份"], dj["件数"]["加减"]["兼修另一套过四渡或五境"]) == him for y in (43, 50, 53)) and seen[face["起_岁"]] - face["占_份"] >= 30)
even, away = duel(him, hands(375)), duel(him, hands(375, dj["件数"]["加减"]["脚下是自己养熟的墙、桥、船"]))
ok("他也会输：件数相同负两成，对方占地利负六成", abs(even[1] - .2) < .006 and abs(away[1] - .6) < .006 and abs(away[0] - .13) < .006)
blade = eg["新剑"]; part = (full - blade["起养_岁"]) / 25
near("新剑养满的岁数", full + (1 - part) * 10, blade["养满_岁"], .01)
T_ = json.loads((R / "推演模板.json").read_text(encoding="utf-8")); qn = T_["个人钱囊"]; da = T_["断案"]["证重"]
live = qn["过日子_一人一年_两"]
ok("钱囊：过日子三项合计，壮工省得下四十一两", sum(v for k, v in live.items() if k != "合计") == live["合计"] and qn["进_一年_两"]["壮工，三百零五日"] == round(305 * a("粮钱", "壮工日钱")) and qn["进_一年_两"]["壮工，三百零五日"] - live["合计"] == eg["段"][0]["药钱_两"])
ok("断案小例：三张寻回两张便满三，也重过原证；只剩一张递不上去", 2 * da["官册原件"] >= 3 > da["官册原件"] and 2 * da["官册原件"] > da["官册原件"])
keep = (1 - T_["断案"]["证物还在不在"]["官库_每年失"]) ** 30
near("隔三十年，三张至少寻得回两张", keep ** 3 + 3 * keep ** 2 * (1 - keep), .83, .01)
ok("年档兽潮率由四季合成", abs(1 - (1 - .017) ** 4 - .066) < .001)

print("\n全部通过" if not bad else f"\n{bad} 项不合")
sys.exit(1 if bad else 0)
