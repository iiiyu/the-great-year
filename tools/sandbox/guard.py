"""推演记录的门卫。查一条分支的事件合不合规矩，列出下一段日子该问谁。只读，只用标准库。

在仓库根目录运行：
  python3 tools/sandbox/guard.py --记录 stories/推演/正
  python3 tools/sandbox/guard.py --记录 stories/推演/正 --该问 T-30.1.1 --至 T-30.3.30
  python3 tools/sandbox/guard.py --该问 T-30.1.1 --至 T-30.3.30        只看开局表
  python3 tools/sandbox/guard.py --自检

brief.py 带 --记录 时先过这里，有一处不合，简报不出。查的是：
  分支对不对，id 重不重，日子有没有倒着写；
  在场的人当时活着、就在那里；亲见的人在「在场」里；
  每条所见写给人名，写了「涉及」，送达日不早于路程；收的人活着，不在半路；
  走漏的秘密有出处、有传递人、有动身日，传递人自己知道、当时活着、就在动身的地方；
  不是亲见的所见写明「发出」是谁。发话的人知道而收的人不知道的秘密，逐件写进「涉及」或「无涉」；
  路程按天时.json 的旬天气折过；被更正的事件整条作废，它的移动、存亡、所见都不算。
"""
import argparse, json, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import brief as B

L = B.aslist
FAR = -10 ** 9


RELATIVE = __import__("re").compile("[东西南北]头|坎[下上脚根]|缺口|墙[上顶下]")


def travel(w, a, b, by, go, south=False):
    """go 那天从 a 动身，最早第几日到。照 geo.trek 按沿途旬天气逐日走，水路按水行折。走不通给 None。
    south：事发地其实在墙南、只是挂靠在墙北的城，出发不必越墙。"""
    if a == b:
        return 0
    try:
        import geo
        d = B.Day.of(go)
        r = geo.trek(a, b, by, (d.T, d.m, d.d), south)
    except (Exception, SystemExit):
        r = None
    return r and r[0]


def modes():
    try:
        import geo
        return set(geo.MODES) | {"羽信"}
    except (Exception, SystemExit):
        return set()


def shape(w, e, roster):
    """白名单：事件、行动、所见、移动、往返、准，只许模板里有的栏；人物 id 要在册，走法要在路程表里。"""
    F = ((w.d.get("推演模板") or {}).get("记录") or {}).get("事件字段") or {}
    bad, i = [], e.get("id")
    who = lambda p: isinstance(p, str) and (p in w.people or p in roster)
    if set(e) - set(F):
        bad.append((i, f"不认得的栏：{sorted(set(e) - set(F))}。栏名照模板「事件字段」"))
    for k in ("在场", "亡"):
        for p in L(e.get(k)):
            if not who(p):
                bad.append((i, f"「{k}」里的 {p} 不是在册的人物 id"))
    for k, need in (("行动", ("谁", "做了")), ("所见", ("谁", "说法", "途径", "送达")), ("移动", ("谁", "从", "到", "到日", "走")), ("往返", ("谁", "从", "到", "起", "会", "止")),
                    ("定位", ("谁", "地")), ("换势力", ("谁", "到")), ("准", ("谁准", "项", "过"))):
        v = e.get(k)
        if v is None:
            continue
        if not isinstance(v, list):
            bad.append((i, f"「{k}」要写成表，一人一项"))
            continue
        ok = set(F[k][0]) if isinstance(F.get(k), list) and F[k] and isinstance(F[k][0], dict) else None
        for n, x in enumerate(v, 1):
            tag = f"{i}/{k}{n}"
            if not isinstance(x, dict):
                bad.append((tag, "要写成一项一个对象"))
                continue
            if ok and set(x) - ok:
                bad.append((tag, f"不认得的栏：{sorted(set(x) - ok)}。只许 {sorted(ok)}"))
            lack = [c for c in need if x.get(c) in (None, "", [])]
            if lack:
                bad.append((tag, f"缺 {lack}"))
            ps = L(x.get("谁")) + L(x.get("发出")) if k == "所见" else [x.get("谁")] if k != "准" else []
            if k != "所见" and "谁" in x and not isinstance(x["谁"], str):
                bad.append((tag, "「谁」写一个人物 id，一人一项"))
            for p in ps:
                if isinstance(p, str) and not who(p) or (k != "所见" and isinstance(p, str) and p in roster):
                    bad.append((tag, f"{p} 不是在册的人物 id" + ("（名册里的职名只能发信）" if p in roster else "")))
            if x.get("走") is not None and x["走"] not in modes():
                bad.append((tag, f"不认识的走法「{x['走']}」。路程表里有：{'、'.join(sorted(modes()))}"))
            if k == "行动" and "代投" in x and (e.get("类") != "表决" or len(str(x["代投"]).strip()) < 4):
                bad.append((tag, "「代投」只写在类「表决」的事件里，写明依据，如「立场栏：夫」"))
            if k == "准":
                t = x.get("票")
                if x.get("项") not in ("大修", "调砖", "挪银") or x.get("谁准") not in ("cheng-yi", "chao-ting", "san-shu") or not isinstance(x.get("过"), bool):
                    bad.append((tag, "准：谁准写 cheng-yi、chao-ting 或 san-shu，项写 大修、调砖 或 挪银，过写 true 或 false"))
                elif {"cheng-yi": "表决", "chao-ting": "批文"}.get(x["谁准"], e.get("类")) != e.get("类"):
                    bad.append((tag, "城议的准只写在类「表决」的事件里，朝廷的准只写在类「批文」的事件里"))
                elif x["谁准"] == "san-shu" and len(set(L(x.get("署")))) < 3:
                    bad.append((tag, "三署的准要写「署」：三位署名的人"))
                elif x["谁准"] == "cheng-yi":
                    if not (isinstance(t, dict) and all(isinstance(t.get(c), int) for c in ("到会", "赞成"))):
                        bad.append((tag, "城议的准要记票：{到会, 赞成}"))
                    elif x["过"] and not (t["到会"] >= 14 and 11 <= t["赞成"] <= t["到会"]):
                        bad.append((tag, f"到会 {t['到会']} 席、赞成 {t['赞成']} 票，照章程（十四席开会，十一票过）不该算过"))
    return bad


def signers(w, row, fallen=()):
    """临急三署的人：须是常驻在册的剑仙，让砖、受砖两谷各至少一人。返回 (不合, 提醒)。人物档没写的只提醒。"""
    import re
    bad, warn, posts, unsure = [], [], set(), False
    valley = {s["名"]: s["id"] for s in L((w.d.get("营造") or {}).get("城段")) if isinstance(s, dict) and s.get("类") == "重墙"}
    names = "|".join(map(re.escape, valley))
    for p in sorted(set(map(str, L(row.get("署"))))):
        x = w.people.get(p)
        skill = (x or {}).get("修为") or {}
        if p in fallen:
            bad.append(f"署名的 {p} 当时已故")
        elif skill.get("境") is None:
            unsure = True
            warn.append(f"署名的 {p} 查不到{'境界' if x else '人物档'}，是不是常驻在册的剑仙，请自己核")
        elif skill.get("体系") != "五境" or skill["境"] < 5:
            bad.append(f"署名的 {w.name(p) or p} 不是剑仙（人物档：{skill.get('体系') or '没写体系'}，境 {skill['境']}）。后来登境的，先改人物档")
        else:
            text = str(x.get("出身") or "") + "；" + "；".join(map(str, L(x.get("资源"))))
            m = re.search(f"三谷剑仙·({names})", str(x.get("城议席") or "")) or re.search(f"({names})常驻", text) or re.search(f"常驻({names})", text)
            if m:
                posts.add(valley[m.group(1)])
            elif x.get("所在") in ("xi-cheng", "zhong-cheng", "dong-cheng"):
                unsure = True
                warn.append(f"署名的 {w.name(p) or p} 是剑仙，人物档没写常驻哪一谷，请自己核")
            else:
                bad.append(f"署名的 {w.name(p) or p} 不常驻城上（人物档所在 {x.get('所在')}）")
    for side, k in (("让砖", row.get("从")), ("受砖", row.get("到"))):
        if k in valley.values() and k not in posts:
            name = next(n for n, i in valley.items() if i == k)
            (warn if unsure else bad).append(f"{side}的{name}没有{'查得到的' if unsure else ''}常驻剑仙署名，两谷各至少一人")
    return bad, warn


def check(w, events, branch=None, upto=None):
    """返回 (不合的条目, 推出的事实)。事实里有各人所在、在途、存亡、势力、了结与作废。"""
    bad, seen, last = [], {}, FAR
    line = {(branch or {}).get("名")} | set(L((branch or {}).get("承自"))) if branch else None
    holds = {sid: {p["id"]: FAR for p in w.people.values() if w.holds(p, sid)} for sid in w.secrets}
    loc = {pid: [(FAR, p.get("所在"), None)] for pid, p in w.people.items()}
    dead, side, closed, signed = {}, {}, [], {}
    void = {e["更正"] for e in events if isinstance(e, dict) and e.get("更正")}
    roster = {k: v for k, v in (getattr(w, "roster", None) or {}).items() if isinstance(v, dict)}
    for k, v in roster.items():
        if v.get("所在") not in w.places or not v.get("属"):
            bad.append((f"名册/{k}", "名册每项要写在册的「所在」与「属」哪一方"))

    def at(p, n):
        z = [x for x in loc.get(p, []) if x[0] <= n]
        return z[-1][1:] if z else (None, None)

    def alive(p, n):
        return p in w.people and dead.get(p, -FAR) > n

    for e in events:
        if not isinstance(e, dict):
            continue
        i = e.get("id")
        if not i or i in seen:
            bad.append((str(i), "没有 id，或 id 重复"))
            continue
        if line is not None and e.get("分支") not in line:
            bad.append((i, f"分支「{e.get('分支')}」不属于这条线 {sorted(x for x in line if x)}"))
            continue
        try:
            n = B.Day(str(e.get("时", "")).split("至")[0]).n
        except ValueError as x:
            bad.append((i, str(x)))
            continue
        late = e.get("补记")
        if i not in void:
            wrong = shape(w, e, roster)
            if wrong:  # 写法不对的整条不往下算，免得错栏悄悄漏掉
                bad += wrong
                seen[i] = n
                last = max(last, n)
                continue
        if late:
            try:
                wrote = B.Day(late.get("写于") if isinstance(late, dict) else "").n
                if wrote < n or wrote < last:
                    bad.append((i, "补记的「写于」不能早于它说的那一日，也不能早于前一条事件"))
                last = max(last, wrote)
            except (ValueError, TypeError):
                bad.append((i, "补记要写 {写于: 补写那一日, 缘故: 一句}"))
        elif n < last:
            bad.append((i, "日子比上一条早。漏记的旧事用「补记」写明补写日期，写错的用「更正」"))
        else:
            last = n
        if e.get("更正"):
            if e["更正"] not in seen:
                bad.append((i, f"更正的 {e['更正']} 不在前头"))
        if i in void:  # 被更正的整条作废，不留下任何后果
            seen[i] = n
            continue
        for row in L(e.get("准")):
            if row.get("谁准") == "san-shu" and row.get("过") is True:
                wrong, warn = signers(w, row, [p for p in L(row.get("署")) if isinstance(p, str) and p in w.people and not alive(p, n)])
                bad += [(i, x) for x in wrong]
                a, b = signed.setdefault(i, ([], []))
                a += wrong
                b += warn
        here = e.get("地")
        if here is not None and here not in w.places:
            bad.append((i, f"「地」{here} 不在地点表。写最近的在册地点，另加「地注」"))
        note = e.get("地注")
        names = [x for x in ([v.get("名") for v in w.places.values()] + [v.get("名") for v in L((w.d.get("营造") or {}).get("城段")) if isinstance(v, dict)]) if x]
        if isinstance(note, dict) and note.get("说明") and not any(x in str(note["说明"]) for x in names):
            bad.append((i, "「地注」的说明要带所属的谷名或地名，例如 冷泉谷坎下东头"))
        if isinstance(note, dict):
            for k, sv in enumerate(L(e.get("所见"))):
                t = str(sv.get("说法", "")) if isinstance(sv, dict) else ""
                if RELATIVE.search(t) and not any(x in t for x in names):
                    bad.append((f"{i}/所见{k + 1}", "说法里有「东头」「坎下」这类相对说法，却没有带谷名或地名"))
        if note is not None and not (isinstance(note, dict) and isinstance(note.get("离_公里"), (int, float)) and 0 <= note["离_公里"] <= 60 and note.get("说明")):
            bad.append((i, "「地注」要写 离_公里（六十以内）与 说明，可加 向。再远的地方先补进地点表"))
        for m in L(e.get("定位")):
            # 开跑时人不在常住地的，先记一条。只许用在本分支头一日
            if isinstance(m, dict) and m.get("谁") in w.people and m.get("地"):
                if seen and n > min(seen.values()) and not late:
                    bad.append((i, "「定位」只许记在开跑那一日，往后用「移动」"))
                loc.setdefault(m["谁"], []).append((n, m["地"], None))
                loc[m["谁"]].sort(key=lambda x: x[0])
        for p in L(e.get("在场")):
            if p in w.people and (not alive(p, n) or at(p, n)[0] != here):
                bad.append((i, f"在场的 {p} 当时{'已故' if not alive(p, n) else '不在 ' + str(here)}"))
        for m in L(e.get("移动")):
            try:
                p, go, arr = m["谁"], B.Day(m.get("动身") or e["时"]).n, B.Day(m["到日"]).n
            except (KeyError, ValueError, TypeError):
                bad.append((i, "移动要写 谁、从、到、动身、到日、走"))
                continue
            if not alive(p, go) or at(p, go)[0] != m.get("从"):
                bad.append((i, f"{p} 动身那天不在 {m.get('从')}，或已故"))
            t = travel(w, m.get("从"), m.get("到"), m.get("走") or "独行", go)
            if t is None or arr < go + t:
                bad.append((i, f"{p} 到不了那么早：{m.get('从')} 到 {m.get('到')} 连天气要 {t} 日"))
            loc.setdefault(p, []).append((go + 1, None, {"从": m.get("从"), "到": m.get("到"), "到日": arr}))
            loc[p].append((arr, m.get("到"), None))
            loc[p].sort(key=lambda x: x[0])
        told = {p for sv in L(e.get("所见")) if isinstance(sv, dict) for p in L(sv.get("谁")) + L(sv.get("发出"))} | {x.get("谁") for x in L(e.get("行动")) if isinstance(x, dict)}
        for p in L(e.get("在场")):
            if p in w.people and p not in told and e.get("类") not in ("结账", "账", "天时", "补规"):
                bad.append((i, f"在场的 {p} 没有一条「所见」也没有「行动」，这件事进不了他的简报"))
        for m in L(e.get("往返")):
            # 例行赴会：一季一条。起日从常住地动身，会前到，会后次日回，止日到家
            try:
                p, go, meet, end = m["谁"], B.Day(m["起"]).n, B.Day(m["会"]).n, B.Day(m["止"]).n
            except (KeyError, ValueError, TypeError):
                bad.append((i, "往返要写 谁、从、到、起、会、止、走"))
                continue
            if not alive(p, go) or at(p, go)[0] != m.get("从"):
                bad.append((i, f"{p} 起程那天不在 {m.get('从')}，或已故"))
            t1 = travel(w, m.get("从"), m.get("到"), m.get("走") or "独行", go)
            t2 = travel(w, m.get("到"), m.get("从"), m.get("走") or "独行", meet + 1)
            if t1 is None or t2 is None or go + t1 > meet or meet + 1 + t2 > end:
                bad.append((i, f"{p} 往返赶不上：去要 {t1} 日，回要 {t2} 日"))
                continue
            loc.setdefault(p, []).extend([
                (go + 1, None, {"从": m.get("从"), "到": m.get("到"), "到日": go + t1}), (go + t1, m.get("到"), None),
                (meet + 2, None, {"从": m.get("到"), "到": m.get("从"), "到日": end}), (end, m.get("从"), None)])
            loc[p].sort(key=lambda x: x[0])
        for k, s in enumerate(L(e.get("所见"))):
            tag = f"{i}/所见{k + 1}"
            if not isinstance(s, dict):
                continue
            who = L(s.get("谁"))
            if s.get("解禁"):
                bad.append((tag, "仍用「解禁」。改写「走漏」，要有出处和传递人"))
            if "涉及" not in s:
                bad.append((tag, "没有写「涉及」。不碰秘密也要写空表"))
            if not s.get("送达"):
                bad.append((tag, "没有写死送达日"))
                continue
            try:
                d, go = B.Day(s["送达"]).n, B.Day(s.get("动身") or str(e["时"]).split("至")[0]).n
            except ValueError as x:
                bad.append((tag, str(x)))
                continue
            a = s.get("从") or here
            if go < n:
                bad.append((tag, "信在事发前动身"))
            leaks = [x for x in L(s.get("走漏")) if isinstance(x, dict)]
            eye = s.get("途径") == "亲见"
            said = [q for q in L(s.get("发出")) if q in w.people]
            post = [q for q in L(s.get("发出")) if q in roster]  # 名册里的职名：只发信，不立人物
            for q in post:
                if (roster[q] or {}).get("所在") != a:
                    bad.append((tag, f"名册里 {q} 在 {(roster[q] or {}).get('所在')}，不在 {a}"))
            if not eye and not said and not post:
                bad.append((tag, "不是亲见的，要写「发出」是谁。流言写上一手的人名"))
            for q in said:
                if not alive(q, go) or (not eye and at(q, go)[0] != a):
                    bad.append((tag, f"发出的 {q} 动身那天已故，或不在 {a}"))
            said = said or ([q for q in L(e.get("在场")) if q in w.people] if eye else [])
            for x in leaks:
                q, sid, frm = x.get("传递人"), x.get("秘密"), x.get("出自事件")
                try:
                    B.Day(x.get("动身") or "")
                except (ValueError, TypeError):
                    bad.append((tag, f"走漏 {sid} 没有写动身日"))
                if sid not in holds:
                    bad.append((tag, f"没有这件秘密 {sid}"))
                    continue
                if frm not in seen or seen[frm] > go:
                    bad.append((tag, f"出自事件 {frm} 不存在或在后头"))
                if q not in w.people or holds[sid].get(q, -FAR) > go:
                    bad.append((tag, f"传递人 {q} 自己不知道 {sid}"))
                elif not alive(q, go):
                    bad.append((tag, f"传递人 {q} 动身前已故"))
                elif at(q, go)[0] != a:
                    bad.append((tag, f"传递人 {q} 动身那天不在 {a}"))
            for p in who:
                if p not in w.people:
                    bad.append((tag, f"{p} 不是一个人。写给势力、地点、群体的，落笔时展开成人名"))
                    continue
                if not alive(p, d):
                    bad.append((tag, f"{p} 收到以前已故"))
                    continue
                spot, trip = at(p, d)
                if s.get("途径") == "亲见":
                    if p not in L(e.get("在场")) or d != n:
                        bad.append((tag, f"{p} 写亲见，却不在「在场」里，或送达不是当日"))
                else:
                    target = s.get("交于") or spot
                    if target is None:
                        bad.append((tag, f"{p} 那天在路上。写「交于」哪一站，或等他到了再交"))
                    else:
                        t = travel(w, a, target, s.get("走") or "商旅", go, bool(s.get("墙南") if "墙南" in s else (note or {}).get("墙南")) and a == here)
                        if t is None:
                            bad.append((tag, f"{a} 到 {target} 走不通"))
                        elif d < go + t:
                            bad.append((tag, f"连天气算最早 {B.Day.of(go + t).code()} 到，写成 {s['送达']}"))
                told = set(L(s.get("涉及"))) | {x.get("秘密") for x in leaks} | set(L(s.get("无涉")))
                gap = sorted(sid for sid in holds if sid not in told and holds[sid].get(p, -FAR) > d
                             and any(q != p and holds[sid].get(q, -FAR) <= go for q in said))
                if gap:
                    bad.append((tag, f"发话的人知道、{p} 不知道的秘密有 {'、'.join(gap)}。说法碰到的写进「涉及」并补走漏，没碰到的逐件写进「无涉」"))
                for sid in L(s.get("涉及")) + [x.get("秘密") for x in leaks]:
                    if sid not in holds:
                        bad.append((tag, f"涉及里没有这件秘密 {sid}"))
                    elif holds[sid].get(p, -FAR) > d and sid not in [x.get("秘密") for x in leaks]:
                        bad.append((tag, f"涉及 {sid}，{p} 不知情，又没有走漏的出处"))
                    elif sid in [x.get("秘密") for x in leaks]:
                        holds[sid][p] = min(holds[sid].get(p, -FAR), d)
        for p in L(e.get("亡")):
            dead[p] = min(dead.get(p, -FAR), n)
        for m in L(e.get("换势力")):
            if isinstance(m, dict) and (upto is None or n <= upto):
                side[m.get("谁")] = m.get("到")
        if upto is None or n <= upto:
            closed += [c for c in L(e.get("了结")) if isinstance(c, str)]
        seen[i] = n
    now = upto if upto is not None else last
    facts = {"所在": {p: at(p, now)[0] for p in loc if at(p, now)[0]}, "在途": {p: at(p, now)[1] for p in loc if at(p, now)[1]},
             "亡": dead, "势力": side, "了结": closed, "作废": void, "知情": holds, "三署": signed}
    return bad, facts


def dice(folder, events, branch):
    """骰子.jsonl 逐条重算。种子串、率或区间、面、结果、链要对得上；事件引的骰要在，掷了的骰要有事件引。"""
    bad, name = [], (branch or {}).get("名") or ""
    recs = B.read_dice(folder)
    prev, seeds = name, set()
    cited = {d for e in events if isinstance(e, dict) and e.get("id") not in {x.get("更正") for x in events if isinstance(x, dict)}
             for d in L((e.get("裁定") or {}).get("骰"))}
    ids = {e.get("id") for e in events if isinstance(e, dict)}
    for k, r in enumerate(recs, 1):
        tag = f"骰子第 {k} 行"
        seed = r.get("种子串") or ""
        if not seed or seed in seeds:
            bad.append((tag, "没有种子串，或种子串用过了。重掷不算"))
            continue
        seeds.add(seed)
        if not (r.get("问") and r.get("算式")):
            bad.append((tag, "没有写问的是什么、率从哪来"))
        try:
            good = (B.roll_tier(seed, [tuple(x) for x in r["档"]]) if "档" in r else
                    B.roll_int(seed, *r["区间"]) if "区间" in r else B.roll(seed, float(r["率"])))
        except (KeyError, TypeError, ValueError, SystemExit):
            bad.append((tag, "率或区间读不出，或种子串写法不对"))
            continue
        if not 0 <= good.get("率", 0) <= 1 or good["面"] != r.get("面") or good["结果"] != r.get("结果"):
            bad.append((tag, f"重算对不上：面该是 {good['面']}，结果该是 {good['结果']}"))
        if r.get("链") != B.link(prev, r):
            bad.append((tag, "链对不上。这一条或它前头的被手改过，或不是用 brief.py --掷 … --记 写进去的"))
        prev = r.get("链")
        if seed.startswith("天/"):
            pass
        elif not any(seed.startswith(b + "/") for b in [name] + L((branch or {}).get("承自")) if b):
            bad.append((tag, "人事的种子串要以分支名开头，天地的以「天/」开头"))
        elif not any(i and i in seed for i in ids):
            bad.append((tag, "种子串里的事件 id 不在事件.jsonl 里"))
        if not ({seed, r.get("id")} & cited):
            bad.append((tag, "没有事件引这一掷。掷了不用也要记进事件的「骰」"))
    have = seeds | {r.get("id") for r in recs}
    for e in events:
        if isinstance(e, dict) and e.get("分支") == name:
            for d in L((e.get("裁定") or {}).get("骰")):
                if d not in have:
                    bad.append((e.get("id"), f"引的骰 {d} 不在骰子.jsonl 里"))
    return bad


def archive(w, folder, events, branch):
    """问过的人，问答/ 里要有提示、审读、回信三份原文。摘录不算。"""
    bad, name = [], (branch or {}).get("名")
    d = Path(folder) / "问答"
    files = [f.name for f in d.iterdir()] if d.is_dir() else []
    for e in events:
        if not isinstance(e, dict) or e.get("分支") != name or e.get("类") in ("代答", "代投", "照前言"):
            continue
        for a in L(e.get("行动")):
            p = a.get("谁") if isinstance(a, dict) else None
            if isinstance(a, dict) and a.get("代投") and e.get("类") == "表决":
                continue                              # 表决里照立场栏代投的席，注明依据就不要问答
            if p in w.people:
                lack = [k for k in ("提示", "审读", "回信") if not any(p in f and k in f for f in files)]
                for f in files:
                    if p in f and f.endswith("回信.txt"):
                        head = ((d / f).read_text(encoding="utf-8").splitlines() or [""])[0]
                        if not head.startswith("模型"):
                            lack.append(f"首行「模型：…」（{f}）")
                rounds = [sum(1 for f in files if p in f and f.endswith(k + ".txt")) for k in ("提示", "审读", "回信")]
                if not lack and len(set(rounds)) > 1:
                    lack = [f"第几回对不齐（提示 {rounds[0]} 份，审读 {rounds[1]} 份，回信 {rounds[2]} 份）的"]
                if lack:
                    bad.append((e.get("id"), f"{p} 作了决定，问答/ 里缺他的{'、'.join(lack)}原文。文件名带人物 id 与这两个字"))
    return bad


def frozen(folder, events):
    """发出过提示的事件不得原地改。brief.py --发 记下了摘要，这里逐条比。"""
    f, bad = Path(folder) / "问答" / "发出.jsonl", []
    now = {e.get("id"): B.digest(e) for e in events if isinstance(e, dict)}
    for line in f.read_text(encoding="utf-8").splitlines() if f.exists() else ():
        try:
            r = json.loads(line)
        except ValueError:
            bad.append(("发出.jsonl", "有一行读不出"))
            continue
        for i, h in (r.get("事件摘要") or {}).items():
            if now.get(i) != h:
                bad.append((i, f"给 {r.get('人')} 发过提示（{r.get('文件')}）以后被改过或删了。改回原样，另记一条「更正」"))
        try:
            sent = B.Day(r.get("日")).n
        except (ValueError, TypeError):
            continue
        for e in events:  # 补记的消息不许落在已发出的提示以前：那一页里本该有它
            late = e.get("补记") if isinstance(e, dict) else None
            if not isinstance(late, dict):
                continue
            try:
                wrote = B.Day(late.get("写于")).n
            except (ValueError, TypeError):
                continue
            if wrote <= sent:
                continue
            for sv in L(e.get("所见")):
                try:
                    got = B.Day(sv.get("送达")).n if isinstance(sv, dict) else None
                except (ValueError, TypeError):
                    got = None
                if got is not None and r.get("人") in L(sv.get("谁")) and got <= sent:
                    bad.append((e.get("id"), f"补记的消息写成 {sv.get('送达')} 送到 {r.get('人')}，可他 {r.get('日')} 已经发过提示，那一页里没有它。只能作当时没送到：送达改到补写日以后，写明缘故"))
    return bad


def orphans(w, folder, events, a, b):
    """季末列出没人承担的事：发生了而无人得知，得知了而无人回应，死伤了而没有抚恤。每条要裁定者在 去向.json 里写一句。"""
    try:
        told = json.loads((Path(folder) / "去向.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        told = {}
    void = {e.get("更正") for e in events if isinstance(e, dict)}
    rows, acted, heard = [], {}, {}
    day = lambda e: B.Day(str(e.get("时", "")).split("至")[0]).n
    live = [e for e in events if isinstance(e, dict) and e.get("id") not in void]
    for e in live:
        for x in L(e.get("行动")):
            if isinstance(x, dict) and x.get("谁"):
                acted[x["谁"]] = max(acted.get(x["谁"], FAR), day(e))
    season = f"{B.Day.of(a).code().split('.')[0]}{'春夏秋冬'[(B.Day.of(a).m - 1) // 3]}"
    care = any("抚恤" in json.dumps(e, ensure_ascii=False) for e in live)
    for e in live:
        n = day(e)
        if not a <= n <= b or e.get("类") in ("结账", "账", "天时", "补规", "收到"):
            continue
        seen = [sv for sv in L(e.get("所见")) if isinstance(sv, dict)]
        if not seen and not L(e.get("在场")) and not L(e.get("行动")) and not e.get("往返"):
            rows.append((f"无人得知/{e['id']}", f"{e.get('时')} {str(e.get('世界事实', ''))[:40]}"))
        for sv in seen:
            for p in L(sv.get("谁")):
                try:
                    got = B.Day(sv.get("送达")).n
                except (ValueError, TypeError):
                    continue
                if a <= got <= b and acted.get(p, FAR) < got and e.get("类") not in ("代答", "代投"):
                    heard.setdefault(p, []).append(e["id"])
        hurt = L(e.get("亡")) or any(k in str(e.get("代价", "")) + str(e.get("世界事实", "")) for k in ("战死", "伤亡", "病死", "折了", "死 "))
        if hurt and not care:
            rows.append((f"无抚恤/{e['id']}", f"{e.get('时')} 有死伤，这条线里还没有一处提到抚恤"))
    for p, ids in sorted(heard.items()):
        rows.append((f"无人回应/{p}/{season}", f"{w.name(p) or p} 这一季收到消息后没有再作过决定：{'、'.join(i.split('-')[-1] for i in ids[:6])}"))
    lack = [(k, v) for k, v in rows if not str(told.get(k, "")).strip()]
    return rows, lack


def script(w, path):
    """写剧本以前的核对：提到的 id 在不在册，叫剑仙的是不是五境，投石机在不在射程里。"""
    import re
    T = (w.d.get("推演模板") or {}).get("剧本核对") or {}
    reach, pace = T.get("投石机射程_米", 250), T.get("一步_米", 5 / 3)
    segs = {v.get("id") for v in L((w.d.get("营造") or {}).get("城段")) if isinstance(v, dict)}
    known = set(w.people) | set(w.places) | set(w.secrets) | segs
    bad, met = [], {}
    text = Path(path).read_text(encoding="utf-8")
    months = {int(m) for m in re.findall(r"T[-+]\d+\.(\d+)\.\d+", text)}
    seasons = {"春夏秋冬"[(m - 1) // 3] for m in months if 1 <= m <= 12}
    for n, line in enumerate(text.splitlines(), 1):
        here = [p for pid, p in w.people.items() if pid in line or (p.get("姓名") and p["姓名"] in line)]
        sex = {p.get("性别") for p in here}
        if len(sex) == 1 and sex <= {"男", "女"}:
            wrong = "她" if sex == {"男"} else "他"
            if wrong in line.replace("其他", "").replace("他们", "").replace("她们", ""):
                bad.append((n, f"这一行只提到{'、'.join(p['姓名'] for p in here)}，人物表里是{sex.pop()}，却写了「{wrong}」"))
        for x in re.findall(r"([春夏秋冬])季", line):
            if seasons and x not in seasons:
                bad.append((n, f"写了{x}季，剧本里的日子却在{'、'.join(sorted(seasons))}季（正月至三月为春）"))
        for x in re.findall(r"`([a-z0-9]+(?:-[a-z0-9]+)+)`", line):
            if x in w.people:
                met[x] = w.people[x]
            elif x not in known and not w.name(x):
                bad.append((n, f"`{x}` 不在人物、地点、势力、城段里"))
        for pid, p in w.people.items():
            if (pid in line or (p.get("姓名") and p["姓名"] in line)) and "剑仙" in line and "不是剑仙" not in line:
                rank = p.get("修为") or {}
                if not (rank.get("体系") == "五境" and rank.get("境") == 5):
                    bad.append((n, f"{p.get('姓名')} 在人物表里是{rank.get('体系', '')}第 {rank.get('境')}，不是剑仙"))
        if "投石机" in line:
            for num, unit in re.findall(r"([0-9一二三四五六七八九十百千两]+)\s*(步|米|丈)", line):
                v = B.cn2int(num) if not num.isdigit() else int(num)
                m = v * {"步": pace, "米": 1, "丈": 10 / 3}[unit]
                if m > reach:
                    bad.append((n, f"投石机离墙 {num}{unit}约 {m:.0f} 米，过了 {reach} 米的射程"))
    for pid, p in met.items():
        rank = p.get("修为") or {}
        print(f"[人] {pid}　{p.get('姓名')}　{rank.get('体系', '')}{rank.get('境', '')}　常在 {w.name(p.get('所在')) or p.get('所在')}　属 {w.name(p.get('势力')) or p.get('势力')}")
    for n, why in bad:
        print(f"[不合] 第 {n} 行：{why}")
    print("剧本核对：" + ("没有查出错" if not bad else f"{len(bad)} 处不合") + "。兵力、起因是否合情理脚本不查")
    return not bad


def ask(w, events, facts, a, b):
    """[a, b] 这段日子里该问谁。返回 {(日序, 人): [缘由]}。同日同地相碰、账过触线两样要裁定者自己看。"""
    wake = {}
    add = lambda d, p, why: wake.setdefault((d, p), []).append(why) if a <= d <= b and p in w.people else None
    O = w.d.get("开局") or {}
    for x in L(O.get("在途")):
        try:
            d = B.Day(x["算得"]["到达"]).n
        except (KeyError, ValueError, TypeError):
            continue
        for p in L(x.get("给谁")):
            add(d, p, f"到信：{x.get('名', '')}")
    for x in L(O.get("日程")):
        if isinstance(x, dict) and x.get("类") not in ("倾向", "天时"):
            for d in B.occurrences(x, a, b):
                for p in L(x.get("人")):
                    add(d, p, f"日程：{str(x.get('事', ''))[:16]}")
    for e in events:
        if not isinstance(e, dict) or e.get("id") in (facts.get("作废") or ()):
            continue
        try:
            n = B.Day(str(e.get("时", "")).split("至")[0]).n
        except ValueError:
            continue
        for s in L(e.get("所见")):
            if isinstance(s, dict) and s.get("送达") and s.get("途径") != "亲见":
                for p in L(s.get("谁")):
                    add(B.Day(s["送达"]).n, p, f"到信：{str(s.get('说法', ''))[:16]}")
        for m in L(e.get("移动")):
            if isinstance(m, dict) and m.get("到日"):
                add(B.Day(m["到日"]).n, m.get("谁"), f"到达 {w.name(m.get('到')) or m.get('到')}")
        for p in L(e.get("亡")):
            for q in w.people.values():
                if any(isinstance(r, dict) and r.get("对象") == p for r in L(q.get("关系"))) and (facts.get("所在") or {}).get(q["id"]) == e.get("地"):
                    add(n, q["id"], f"身边的 {w.name(p)} 死了")
        for act in L(e.get("行动")):
            if isinstance(act, dict) and act.get("改主意"):
                add(max(n, a), act.get("谁"), f"待核，他说过：{str(act['改主意'])[:24]}")
    return wake


def selfcheck(w):
    bad = []

    def ok(name, cond, note=""):
        print("[通过]" if cond else "[不合]", name, note)
        if not cond:
            bad.append(name)

    need = ("luo-shouzhuo", "cheng-su", "ke-mancang", "liao-yuan", "wen-yan")
    if not all(p in w.people for p in need) or "mi-kongzhuan" not in w.secrets:
        print("[提醒] 人物表换过名字，自检用的几个人找不到，跳过")
        return True
    city = w.people["luo-shouzhuo"]["所在"]
    for p in ("cheng-su", "ke-mancang"):
        if w.people[p].get("所在") != city:
            w.people[p] = {**w.people[p], "所在": city}
    br = {"名": "试/门"}
    E = lambda i, *s, **k: {"分支": "试/门", "时": "T-30.1.2", "地": city, "id": i, "所见": list(s), **k}
    S = lambda who, **k: {"谁": [who], "说法": "x", "途径": "口信", "从": city, "送达": "T-30.1.4", "涉及": [], "发出": ["luo-shouzhuo"], "无涉": list(w.secrets), **k}
    leak = lambda frm, q, **k: {"秘密": "mi-kongzhuan", "出自事件": frm, "传递人": q, "动身": "T-30.1.2", **k}
    move = lambda to, arr: {"谁": "ke-mancang", "从": city, "到": to, "动身": "T-30.1.2", "到日": arr, "走": "独行"}
    z = E("z", 在场=["luo-shouzhuo", "cheng-su"], 行动=[{"谁": "luo-shouzhuo", "做了": "x"}, {"谁": "cheng-su", "做了": "x"}])
    cases = {
        "解禁随手写": [E("a", S("ke-mancang", 解禁=["mi-kongzhuan"]))],
        "没有写涉及": [E("a", {k: v for k, v in S("ke-mancang").items() if k != "涉及"})],
        "涉及秘密却没有走漏": [E("a", S("ke-mancang", 涉及=["mi-kongzhuan"]))],
        "走漏没有出处": [E("a", S("ke-mancang", 走漏=[leak("无", "luo-shouzhuo")]))],
        "传递人自己不知道": [z, E("a", S("ke-mancang", 走漏=[leak("z", "cheng-su")]))],
        "传递人已故": [z, E("y", 亡=["luo-shouzhuo"]), E("a", S("ke-mancang", 走漏=[leak("z", "luo-shouzhuo")]), 时="T-30.1.3", )],
        "传递人不在动身的地方": [z, E("a", S("liao-yuan", 从="xia-jin", 送达="T-30.1.3", 走漏=[leak("z", "luo-shouzhuo")]), 地="xia-jin")],
        "送达早于路程": [E("a", S("liao-yuan", 途径="信", 走="商旅", 送达="T-30.1.3"))],
        "送达早于事发": [E("a", S("ke-mancang", 送达="T-30.1.1", 动身="T-30.1.1"))],
        "人不在场而亲见": [E("a", S("liao-yuan", 途径="亲见", 送达="T-30.1.2"), 在场=["luo-shouzhuo"])],
        "在场的人其实在别处": [E("a", 在场=["liao-yuan"])],
        "写给整个势力": [E("a", S("chang-cheng"))],
        "写给已故的人": [E("y", 亡=["ke-mancang"]), E("a", S("ke-mancang"), 时="T-30.1.3")],
        "收信人在半路": [E("m", 移动=[{"谁": "ke-mancang", "从": city, "到": "dong-cheng", "动身": "T-30.1.2", "到日": "T-30.1.9", "走": "独行"}]), E("a", S("ke-mancang"))],
        "换了说法又不写涉及": [E("a", S("ke-mancang", 无涉=[]))],
        "亲见的在场者里有知情人，不写无涉": [E("a", S("ke-mancang", 途径="亲见", 送达="T-30.1.2", 发出=[], 无涉=[]), 在场=["luo-shouzhuo", "ke-mancang"])],
        "不写是谁发出的": [E("a", S("ke-mancang", 发出=[]))],
        "走漏缺动身": [z, E("a", S("cheng-su", 走漏=[{"秘密": "mi-kongzhuan", "出自事件": "z", "传递人": "luo-shouzhuo"}]))],
        "别的分支混入": [E("a", 分支="试/乙")],
        "日子倒着写": [E("a", 时="T-30.1.5"), E("b", 时="T-30.1.3")],
        "id 重复": [E("a"), E("a")],
    }
    for name, ev in cases.items():
        r, _ = check(w, ev, br)
        ok(f"拦下：{name}", bool(r), r[0][1] if r else "")
    good = [z, E("a", S("cheng-su", 走漏=[leak("z", "luo-shouzhuo")])),
            E("b", S("ke-mancang", 送达="T-30.1.9", 走漏=[leak("a", "cheng-su")]), 时="T-30.1.5")]
    r, f = check(w, good, br)
    ok("放行：合规的两手链", not r, str(r[:2]))
    ok("两手以后收的人记作知情", f["知情"]["mi-kongzhuan"].get("ke-mancang", 0) < 0)
    r, f = check(w, [E("m", 移动=[{"谁": "ke-mancang", "从": city, "到": "dong-cheng", "动身": "T-30.1.2", "到日": "T-30.1.9", "走": "独行"}])], br, upto=B.Day("T-30.1.5").n)
    ok("人在路上认得出", not r and "ke-mancang" in f["在途"], str(r[:1]))
    fix = [E("m", 移动=[move("dong-cheng", "T-30.1.9")]), E("n", 更正="m"), E("a", S("ke-mancang"), 时="T-30.1.3")]
    r, f2 = check(w, fix, br)
    ok("更正以后，原来的移动作废", not r and "ke-mancang" not in f2["在途"], str(r[:1]))
    dry, wet = travel(w, "zhong-cheng", "wang-du", "商旅", B.Day("T-30.1.2").n), travel(w, "zhong-cheng", "wang-du", "商旅", B.Day("T-30.4.24").n)
    ok("雨旬里走得慢", dry and wet and wet > dry, f"正月动身 {dry} 日，四月廿四动身 {wet} 日")
    ok("柴若谦的信走 88 日，七月廿二到", wet == 88 and B.Day.of(B.Day("T-30.4.24").n + wet).code() == "T-30.7.22", str(wet))
    late = [E("a", S("feng-jizhi", 途径="信", 走="商旅", 从="zhong-cheng", 动身="T-30.4.24", 送达="T-30.7.21", 发出=["chai-ruoqian"]), 时="T-30.4.24", 地="zhong-cheng")]
    if "feng-jizhi" in w.people and w.people.get("chai-ruoqian", {}).get("所在") == "zhong-cheng":
        r1, _ = check(w, late, br)
        late[0]["所见"][0]["送达"] = "T-30.7.22"
        r2, _ = check(w, late, br)
        ok("早一日退回，当日放行", bool(r1) and not r2, str((r1[:1], r2[:1])))
    wk = ask(w, good, f, B.Day("T-30.1.1").n, B.Day("T-30.3.30").n)
    ok("该问单列得出到信的人", any(p == "ke-mancang" for _, p in wk) and len(wk) > 3, f"{len(wk)} 条")
    two = [E("a", 时="T-30.1.5"), E("b", 时="T-30.1.3", 补记={"写于": "T-30.1.6", "缘故": "漏了"})]
    ok("放行：补记写明补写日期", not check(w, two, br)[0], str(check(w, two, br)[0][:1]))
    ok("拦下：补记的写于早于前一条", bool(check(w, [E("a", 时="T-30.1.5"), E("b", 时="T-30.1.3", 补记={"写于": "T-30.1.4"})], br)[0]))
    ok("拦下：地点不在表里", bool(check(w, [E("a", 地="某处坎下")], br)[0]))
    ok("放行：挂靠地点加地注", not check(w, [E("a", 地注={"离_公里": 3, "向": "南", "说明": "冷泉谷坎下东头"})], br)[0])
    ok("拦下：地注没有距离", bool(check(w, [E("a", 地注={"说明": "冷泉谷坎下东头"})], br)[0]))
    ok("拦下：地注不带谷名", bool(check(w, [E("a", 地注={"离_公里": 3, "说明": "坎下东头"})], br)[0]))
    note = {"离_公里": 3, "说明": "冷泉谷坎下东头"}
    ok("拦下：说法里的东头不带谷名", bool(check(w, [E("a", S("cheng-su", 说法="东头有人上墙"), 地注=note)], br)[0]))
    ok("放行：说法带了谷名", not check(w, [E("a", S("cheng-su", 说法="冷泉谷东头有人上墙"), 地注=note)], br)[0])
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "分支.json").write_text(json.dumps(br, ensure_ascii=False), encoding="utf-8")
        ev = [E("a", 裁定={"骰": ["试/门/a/1"]})]
        B.register(tmp, B.roll("试/门/a/1", 0.4), "问一件事", "自检，率取 0.4")
        ok("放行：照规矩记的一掷", not dice(tmp, ev, br), str(dice(tmp, ev, br)[:1]))
        ok("拦下：同一种子串再掷", B._refused(lambda: B.register(tmp, B.roll("试/门/a/1", 0.9), "问", "式")))
        ok("拦下：掷了没有事件引", bool(dice(tmp, [E("a")], br)))
        ok("拦下：事件引的骰不存在", bool(dice(tmp, [E("a", 裁定={"骰": ["试/门/a/1", "试/门/a/2"]})], br)))
        raw = (t / "骰子.jsonl").read_text(encoding="utf-8")
        for what, a, b in (("改率", '"率": 0.4', '"率": 0.9'), ("改结果", '"结果": "不成"', '"结果": "成"'), ("改结果", '"结果": "成"', '"结果": "不成"'), ("改种子串成全角", "试/门/a/1", "试／门／a／1"), ("改算式", "率取 0.4", "率取 0.5")):
            if a in raw:
                (t / "骰子.jsonl").write_text(raw.replace(a, b), encoding="utf-8")
                ok(f"拦下：骰子文件{what}", bool(dice(tmp, ev, br)))
        (t / "骰子.jsonl").unlink()
        B.register(tmp, B.roll_tier("试/门/a/2", [("轻", 60), ("重", 30), ("危", 7), ("死", 3)]), "伤势分档", "修行细则附表，剑仙")
        ok("放行：分档的一掷", not dice(tmp, [E("a", 裁定={"骰": ["试/门/a/2"]})], br))
        (t / "骰子.jsonl").unlink()
        act = [E("a", 行动=[{"谁": "cheng-su", "做了": "x"}])]
        ok("拦下：问过的人没有存原文", bool(archive(w, tmp, act, br)))
        (t / "问答").mkdir()
        for k in ("提示", "审读", "回信"):
            (t / "问答" / f"T-30.1.2-cheng-su-{k}.txt").write_text("模型：自检\nx", encoding="utf-8")
        ok("放行：提示、审读、回信三份都在", not archive(w, tmp, act, br))
        (t / "问答" / "T-30.1.2刻一-cheng-su-提示.txt").write_text("x", encoding="utf-8")
        ok("拦下：第二回只有提示", bool(archive(w, tmp, act, br)))
        (t / "问答" / "T-30.1.2刻一-cheng-su-提示.txt").unlink()
        (t / "问答" / "发出.jsonl").write_text(json.dumps({"人": "cheng-su", "文件": "x", "事件摘要": {"a": B.digest(act[0])}}, ensure_ascii=False), encoding="utf-8")
        ok("放行：发出后没改", not frozen(tmp, act))
        ok("拦下：发出后原地改了事件", bool(frozen(tmp, [dict(act[0], 世界事实="改了")])))
        late = dict(E("b", S("cheng-su", 送达="T-30.1.4"), 时="T-30.1.2"), 补记={"写于": "T-30.2.1", "缘故": "漏了"})
        (t / "问答" / "发出.jsonl").write_text(json.dumps({"人": "cheng-su", "日": "T-30.1.10", "文件": "x", "事件摘要": {}}, ensure_ascii=False), encoding="utf-8")
        ok("拦下：补记的消息落在已发出的提示以前", bool(frozen(tmp, [late])))
        late["所见"][0]["送达"] = "T-30.2.2"
        ok("放行：补记作当时没送到", not frozen(tmp, [late]))
        rows, lack = orphans(w, tmp, [E("q", 世界事实="墙外塌了一段，没人看见"), E("r", S("cheng-su"))], B.Day("T-30.1.1").n, B.Day("T-30.3.30").n)
        ok("没人承担的事列得出，无人回应按人与季", {k.split("/")[0] for k, _ in lack} == {"无人得知", "无人回应"} and any(k == "无人回应/cheng-su/T-30春" for k, _ in lack), str([k for k, _ in rows]))
        ok("拦下：在场而没有所见也没有行动", bool(check(w, [E("a", 在场=["cheng-su"])])[0]))
        A = lambda **k: [E("a", 在场=["cheng-su"], 行动=[{"谁": "cheng-su", "做了": "x"} | k])]
        hit = lambda ev, word: any(word in why for _, why in check(w, ev)[0])
        ok("白名单：栏名写错、谁写成名单或姓名或错 id、行动不写成表、不认识的走法、顶层生栏，都退回",
           not check(w, A())[0] and hit(A(决定="准"), "不认得的栏") and hit(A(谁=["cheng-su"]), "一人一项") and hit(A(谁="程肃肃"), "不是在册") and hit(A(谁="chengsu"), "不是在册")
           and hit([E("a", 行动={"谁": "cheng-su", "做了": "x"})], "写成表") and hit([E("a", S("cheng-su", 走="飞鸽"))], "不认识的走法") and hit([E("a", 备注="x")], "不认得的栏"))
        V = lambda **k: [E("a", 类="表决", 在场=["cheng-su"], 行动=[{"谁": "cheng-su", "做了": "x"}], 准=[{"谁准": "cheng-yi", "项": "大修", "段": "leng-quan-gu", "块": 8920, "票": {"到会": 16, "赞成": 13}, "过": True} | k])]
        ok("准栏：十三票记过放行；九票记过、不记票，退回", not check(w, V())[0] and hit(V(票={"到会": 16, "赞成": 9}), "不该") and hit(V(票=None), "记票"), str(check(w, V())[0]))
        P = lambda **k: [V()[0] | {"行动": [{"谁": "ke-mancang", "做了": "赞成"} | k]}]
        ok("表决里代投的席，注明依据就不要问答；没注的照要；依据空着、写在别类里的退回", not archive(w, tmp, P(代投="立场栏：砖"), br) and bool(archive(w, tmp, P(), br)) and hit(P(代投=""), "代投") and hit(A(代投="立场栏：砖"), "代投") and not hit(P(代投="立场栏：砖"), "代投"))
        rows, _ = orphans(w, tmp, [E("q", 往返=[])| {"往返": [{"谁": "cheng-su"}]}], B.Day("T-30.1.1").n, B.Day("T-30.3.30").n)
        ok("例行往返不列入无人得知", not rows)
        n0 = B.Day("T-30.1.3").n
        far = next((q for q, v in w.people.items() if v.get("所在") != city and 2 < (travel(w, v.get("所在"), city, "良马", n0) or 99) < 20 and (travel(w, city, v.get("所在"), "良马", n0 + 29) or 99) < 20), None)
        home = far and w.people[far]["所在"]
        trip = lambda **k: [E("a", 往返=[{"谁": far, "从": home, "到": city, "起": "T-30.1.3", "会": "T-30.2.1", "止": "T-30.3.1", "走": "良马"} | k], 时="T-30.1.2", 地=city),
                            E("b", 在场=[far], 行动=[{"谁": far, "做了": "x"}], 时="T-30.2.1", 地=city)]
        if far:
            ok("往返一条：会日人在会场；赶不上的拦下", not check(w, trip())[0] and bool(check(w, trip(起="T-30.1.30"))[0]), str(check(w, trip())[0]))
        (t / "名册.json").write_text(json.dumps({"冷泉谷差官": {"所在": city, "属": "chang-cheng"}}, ensure_ascii=False), encoding="utf-8")
        B.adopt(w, tmp)
        post = lambda frm: [E("a", S("cheng-su", 发出=["冷泉谷差官"], 从=frm, 送达="T-30.3.30"))]
        ok("名册里的职名可以发信，不在出发地的拦下；不在名册的拦下", not check(w, post(city))[0] and bool(check(w, post(next(x for x in w.places if x != city)))[0]) and bool(check(w, [E("a", S("cheng-su", 发出=["某差官"]))])[0]), str(check(w, post(city))[0]))
        w.roster = {}
        (t / "小档").mkdir()
        (t / "小档" / "xin-ren.json").write_text(json.dumps({"id": "xin-ren", "姓名": "辛壬", "所在": city, "势力": "chang-cheng", "年纪": 40, "想要": "交班", "怕": "乱", "知道什么": ["架子哪几处松"], "说话的样子": "短"}, ensure_ascii=False), encoding="utf-8")
        B.adopt(w, tmp)
        ok("小档的人认得，可在场可发出", not check(w, [E("a", S("cheng-su", 发出=["xin-ren"]), 在场=["xin-ren"])], br)[0], str(check(w, [E("a", S("cheng-su", 发出=["xin-ren"]), 在场=["xin-ren"])], br)[0]))
        page = B.run(w, "xin-ren", "T-30.1.2", log=None, as_prompt=True)[0]
        ok("小档的人印得出提示", "辛壬" in page and "架子哪几处松" in page)
        w.people.pop("xin-ren", None)
    vow = lambda *who, 从="bei-cang", 到="leng-quan-gu", **k: [E("z", 类="行动", 准=[{"谁准": "san-shu", "项": "调砖", "从": 从, "到": 到, "块": 200, "署": list(who), "过": True}], **k)]
    said = lambda ev: (" ".join(y for _, y in check(w, ev)[0]), " ".join(y for _, b in check(w, ev)[1]["三署"].values() for y in b))
    three = ("wu-chongshan", "bai-hanshan", "luo-shouzhuo")
    ok("三署：三位常驻剑仙，受砖的谷有人，放行；出身里写着常驻的也认", said(vow(*three)) == ("", "") and said(vow("xiao-qiming", "bai-hanshan", "luo-shouzhuo", 到="ying-chao-gu")) == ("", ""), str(said(vow(*three))))
    ok("三署：司正、三境的主将、后方的剑仙，都拦下", all(x in said(vow("wu-chongshan", "bai-hanshan", p))[0] for p, x in (("zhang-tingbi", "不是剑仙"), ("shi-gan", "不是剑仙"), ("fan-jiu", "不常驻城上"))))
    ok("三署：让砖或受砖的谷没有人署名，拦下", "受砖的迎潮谷" in said(vow(*three, 到="ying-chao-gu"))[0] and "让砖的迎潮谷" in said(vow(*three, 从="ying-chao-gu"))[0])
    ok("三署：查不到档的只提醒", (lambda r: r[0] == "" and "查不到人物档" in r[1] and "受砖的冷泉谷" in r[1])(said(vow("某剑仙", "bai-hanshan", "luo-shouzhuo"))), str(said(vow("某剑仙", "bai-hanshan", "luo-shouzhuo"))))
    south = travel(w, "xi-cheng", "chang-cao-tan", "良马", B.Day("T-30.4.6").n, True)
    ok("墙南的信：挂靠西城、注明墙南，良马走得通", travel(w, "xi-cheng", "chang-cao-tan", "良马", B.Day("T-30.4.6").n) is None and bool(south), f"{south} 日")
    with tempfile.TemporaryDirectory() as tmp:
        sc = Path(tmp) / "剧本.md"
        sc.write_text("剑仙 聂川（`nie-chuan`）在段上\n坎下四百步外立着一架投石机\n`mei-zhe-ge-ren`\nT-30.4.6 岳停云去不去，问她本人\n对一次春季的账\n", encoding="utf-8")
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()) as out:
            r = script(w, sc)
        ok("剧本核对查出三境称剑仙、投石机过远、id 不在册、称谓、季节", not r and out.getvalue().count("[不合]") == 5, out.getvalue().count("[不合]"))
        t = Path(tmp)
        (t / "分支.json").write_text(json.dumps(br, ensure_ascii=False), encoding="utf-8")
        mark = "墙里有六千来块砖是空的"
        ev = [z, E("a", S("ke-mancang", 说法=mark, 涉及=["mi-kongzhuan"]))]
        (t / "事件.jsonl").write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in ev), encoding="utf-8")
        ok("记录不合，整份简报不出", B._refused(lambda: B.run(w, "ke-mancang", "T-30.1.9", log=tmp)))
        ev[1] = E("a", S("ke-mancang", 说法=mark, 涉及=["mi-kongzhuan"], 走漏=[leak("z", "luo-shouzhuo")]))
        (t / "事件.jsonl").write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in ev), encoding="utf-8")
        text, _ = B.run(w, "ke-mancang", "T-30.1.9", log=tmp)
        ok("走漏链齐了才发", mark in text)
        ok("收过的信一年后还在，不按路程重算", mark in B.run(w, "ke-mancang", "T-29.3.1", log=tmp)[0])
    print("\n" + ("全部通过" if not bad else f"{len(bad)} 项不合：" + "、".join(bad)))
    return not bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--记录", dest="log")
    ap.add_argument("--该问", dest="a", help="起日")
    ap.add_argument("--至", dest="b", help="止日，默认起日后九十日")
    ap.add_argument("--无主", action="store_true", help="同 --该问 起日 --至 止日 用：列出这一段没人承担的事。每条要在分支目录的 去向.json 里写一句")
    ap.add_argument("--剧本", dest="script", help="核对一份小剧本：id、境界、投石机射程")
    ap.add_argument("--自检", action="store_true")
    o = ap.parse_args()
    w = B.World()
    if o.script:
        sys.exit(0 if script(w, o.script) else 1)
    if o.自检:
        sys.exit(0 if selfcheck(w) else 1)
    if o.log:
        B.adopt(w, o.log)
    events, branch = B.read_log(o.log) if o.log else ([], None)
    bad, facts = check(w, events, branch)
    roster = {k: v for k, v in (getattr(w, "roster", None) or {}).items() if isinstance(v, dict)}
    total = len(events)
    events = [e for e in events if not isinstance(e, dict) or not shape(w, e, roster)]  # 写法不对的已在上面报过，后几道不再读它
    if o.log:
        bad = bad + dice(o.log, events, branch) + archive(w, o.log, events, branch) + frozen(o.log, events)
    for tag, why in bad:
        print(f"[不合] {tag}：{why}")
    for tag, (_, warn) in facts["三署"].items():
        for why in warn:
            print(f"[提醒] {tag}：{why}")
    if branch:
        tables, scripts = B.sums()
        for kind, now, was in (("表", tables, branch.get("开局与各表校验值") or {}), ("脚本", scripts, branch.get("脚本版本") or {})):
            moved = sorted(k for k in was if k in now and now[k] != was[k])
            if moved:
                print(f"[提醒] 开分支以后改过的{kind}：{'、'.join(moved)}。用到它们的旧事回头查一遍，不拦")
    if o.log:
        print(f"{total} 条事件，" + ("合规" if not bad else f"{len(bad)} 处不合"))
    if o.无主 and o.log and o.a:
        a = B.Day(o.a).n
        rows, lack = orphans(w, o.log, events, a, B.Day(o.b).n if o.b else a + 89)
        for k, v in rows:
            print(("[待写]" if (k, v) in lack else "[已写]"), k, "：", v)
        print(f"没人承担的事 {len(rows)} 条，{len(lack)} 条还没有写去向。写进 {o.log}/去向.json：{{\"上面的键\": \"一句去向\"}}")
        sys.exit(1 if bad or lack else 0)
    if o.a:
        a = B.Day(o.a).n
        b = B.Day(o.b).n if o.b else a + 89
        wake = ask(w, events, facts, a, b)
        for d in sorted({d for d, _ in wake}):
            print(B.Day.of(d).code(), "；".join(f"{w.name(p)}（{'，'.join(wake[(dd, p)])}）" for dd, p in sorted(wake) if dd == d))
        print(f"共 {len(wake)} 人次，{len({d for d, _ in wake})} 个日子。同日同地相碰、账过触线两样不在此列")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
