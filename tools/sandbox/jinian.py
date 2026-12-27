#!/usr/bin/env python3
"""当世怎样称呼年份：把 T 字纪年换成人物所属一方的说法。

    import jinian
    jinian.say(-30, -17, "wen-yan")        # '载宁元年'
    jinian.say(-38, -30, "luo-shouzhuo")   # '城约六百六十一年'
    jinian.say(-38, -30, "sangjie-agu")    # '8 年前，墙下那一趟'
    jinian.say(-38, -30, "maoxi")          # '8 年前，旱盟年'
    jinian.say(-35, -30, "wen-yan")        # '5 年前'    先帝年号元年未定，退回几年前

规则在 world/沙盘/数据/族群.json「纪年称呼_拟」。年号都是拟名，待作者定。
有名字又有元年的才换算，没有定数的一律退回「几年前」，写法与 brief.py 的 ago 相同。
换了皇帝或另立年号，由 状态.json 给：{"年号": [{"名": "某某", "属": ["yan-chao"], "元年_T": -12}]}，
同一方里取元年不晚于那一年的最近一条；状态里只要给了这一方的年号，表里这一方的拟名就在它的元年处截止。

命令行：python3 tools/sandbox/jinian.py --人 wen-yan --年 T-38 --今 T-17
"""
import argparse
import json

import groups

NUM = "零一二三四五六七八九"


def han(n):
    """1 至 9999 的中文数字。"""
    if not 0 < n < 10000:
        return str(n)
    out, zero = "", False
    for unit, name in ((1000, "千"), (100, "百"), (10, "十"), (1, "")):
        d, n = divmod(n, unit)
        if d:
            out += ("零" if zero and out else "") + NUM[d] + name
            zero = False
        else:
            zero = bool(out)
    return out[1:] if out.startswith("一十") else out


def ago(t, now):
    k = now - t
    return "今年" if k == 0 else "去年" if k == 1 else "前年" if k == 2 else f"{k} 年前"


def _table(roster):
    return (groups._load("族群", roster.folder).get("纪年称呼_拟") or {})


def say(t, now, who=None, ids=None, state=None, roster=None, named=True):
    """t 那一年在 now 这一年、由 who 说出来是什么。

    who 是人物 id；也可以不给人，直接给 ids（他能应的群体与势力 id）。说到将来返回 None。
    """
    r = roster or groups.load()
    t, now = groups.year(t), groups.year(now)
    if t > now:
        return None
    if ids is None:
        ids = r.groups_of(who, now, state) if who else set()
    ids = set(ids)
    tab = _table(r)
    live = [x for x in (state or {}).get("年号") or [] if isinstance(x, dict)]
    eras = []
    for x in live:
        if ids & set(x.get("属") or []):
            eras.append(dict(x))
    for x in tab.get("规则") or []:
        if not ids & set(x.get("属") or []):
            continue
        x = dict(x)
        later = [y["元年_T"] for y in live if set(y.get("属") or []) & set(x.get("属") or []) and isinstance(y.get("元年_T"), int)
                 and isinstance(x.get("元年_T"), int) and y["元年_T"] > x["元年_T"]]
        if later:
            x["止_T"] = min(later) - 1
        eras.append(x)
    text = None
    own = ((((state or {}).get("人物") or {}).get(who) or {}).get("势力") or (r.people.get(r.canon(who)) or {}).get("势力")) if who else None
    eras.sort(key=lambda x: own not in (x.get("属") or []))   # 本人所属的一方在先，其次先写的先用。监军住在长城，仍用晏朝年号
    first = next((x for x in eras), None)
    same = [x for x in eras if first and set(x.get("属") or []) & set(first.get("属") or [])]
    for x in sorted(same, key=lambda x: x["元年_T"] if isinstance(x.get("元年_T"), int) else -10**9, reverse=True):
        a, b = x.get("元年_T"), x.get("止_T")
        if isinstance(a, int) and a <= t and (not isinstance(b, int) or t <= b) and x.get("名"):
            n = t - a + 1
            text = f"{x['名']}{'元' if n == 1 else han(n)}年"
            break
    if text is None:
        text = ago(t, now)
        if named:
            for y in tab.get("名年") or []:
                if y.get("T") == t and ids & set(y.get("属") or []) and t != now:
                    text += f"，{y['名']}"
                    break
    return text


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--人", dest="who")
    ap.add_argument("--年", dest="t", default="T-38")
    ap.add_argument("--今", dest="now", default="T-30")
    ap.add_argument("--自检", dest="check", action="store_true")
    a = ap.parse_args()
    if a.check or not a.who:
        cases = [((-30, -17, "wen-yan"), "载宁元年"), ((-17, -17, "gan-kejian"), "载宁十四年"), ((-38, -30, "luo-shouzhuo"), "城约六百六十一年"),
                 ((-30, -30, "xiao-di"), "城约六百六十九年"), ((-35, -30, "wen-yan"), "5 年前"), ((-38, -30, "sangjie-agu"), "8 年前，墙下那一趟"),
                 ((-38, -30, "maoxi"), "8 年前，旱盟年"), ((-38, -30, "zhou-sanniang"), "8 年前，两谷并攻那年"), ((-25, -17, "chu-san"), "城约六百七十四年"), ((-31, -30, "chishui"), "去年"),
                 ((-10, -30, "wen-yan"), None), ((-700, -30, "luo-shouzhuo"), "670 年前")]
        bad = 0
        for (t, now, who), want in cases:
            got = say(t, now, who)
            good = got == want
            bad += not good
            print(f"[{'通过' if good else '不合'}] {who} 在 T{now:+d} 说 T{t:+d}：{got}")
        st = {"年号": [{"名": "某某", "属": ["yan-chao", "bailu-chuan"], "元年_T": -12}]}
        got = (say(-12, -10, "wen-yan", state=st), say(-13, -10, "wen-yan", state=st), say(-10, -10, "luo-shouzhuo", state=st))
        good = got == ("某某元年", "载宁十八年", "城约六百八十九年")
        bad += not good
        print(f"[{'通过' if good else '不合'}] 换了年号：{got}")
        print(han(1), han(10), han(14), han(105), han(661), han(1000), han(1010))
        raise SystemExit(1 if bad else 0)
    print(say(a.t, a.now, a.who))


if __name__ == "__main__":
    main()
