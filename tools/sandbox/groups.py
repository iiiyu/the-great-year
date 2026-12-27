#!/usr/bin/env python3
"""群体名册：某人在某日属于哪些群体，某条「知情」展开成哪些人。

别的脚本这样用：

    import groups
    r = groups.load()
    r.groups_of("nie-chuan", "T-30.3.15")      # {'wu', 'ling-xiu-shijia', 'jian-xiu', ...}
    e = r.expand(["cheng-yi", "账房"], "T-30")  # e.people, e.groups, e.public, e.judge, e.unknown
    r.knows("dai-min", ["jian-xiu", "yan-zhuan-ren"], "T-30")

命令行：

    python3 tools/sandbox/groups.py --查            # 名册外的群体名、没有成员的群体、写法不合规的字段
    python3 tools/sandbox/groups.py --人 nie-chuan  # 这个人今天属于哪些群体
    python3 tools/sandbox/groups.py --群 shou-jun   # 这个群体今天有谁

名册在 world/沙盘/数据/群体.json。己组 人物.json 的「群体」表每次运行时现读，不抄一份。
只用标准库，只读不写。
"""
import argparse
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
DATA = ROOT / "world" / "沙盘" / "数据"
START_T = -30
CHILD = 12   # 创作取值：十二岁以下不因家里或族里知道而算知情
ZU = {"人族": "ren-zu", "泽族": "ze-zu", "角族": "jiao-zu", "羽族": "yu-zu", "林族": "lin-zu", "鳞族": "lin2-zu"}
ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
# 键名里带「知情」而装的是说明文字或别的结构，不当名单读
NOT_A_LIST = {"知情说明", "知情增补", "天时知情", "预知句式", "群体与知情"}
JUDGE = {"裁定者", "仅裁定者"}


def _load(name, folder=DATA):
    try:
        return json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"[缺表] {name}.json：{e}", file=sys.stderr)
        return {}


def aslist(x):
    return x if isinstance(x, list) else [] if x is None else [x]


def year(day):
    """接受整数 T、'T-30.3.15'、'T-30'，或带 .T 的对象。不给就是启动那年。"""
    if day is None:
        return START_T
    if isinstance(day, (int, float)):
        return int(day)
    if hasattr(day, "T"):
        return int(day.T)
    m = re.match(r"\s*T?\s*([-−+]?)\s*(\d+)", str(day))
    if not m:
        raise ValueError(f"看不懂的日期：{day!r}")
    return -int(m.group(2)) if m.group(1) in ("-", "−") else int(m.group(2))


class Expansion:
    """一条知情展开的结果。"""

    def __init__(self):
        self.public = False      # 写了「公开」
        self.judge = False       # 写了「裁定者」「仅裁定者」，或同条目有布尔 仅裁定者
        self.people = set()      # 展开出的人物 id
        self.groups = set()      # 认得的群体 id，已换成名册里的 id
        self.relative = []       # 身边人一类，要看是谁的
        self.unknown = []        # 名册里没有的名字
        self.malformed = []      # 不是名单的写法：整句话、一格两义、指路的话
        self.columns = {}        # 分栏写法时，各栏各自的展开

    def allows(self, pid):
        return self.public or pid in self.people

    def as_dict(self):
        return {"公开": self.public, "裁定者": self.judge, "人": sorted(self.people), "群体": sorted(self.groups),
                "相对": self.relative, "不识": self.unknown, "不合规": self.malformed,
                **({"分栏": {k: v.as_dict() for k, v in self.columns.items()}} if self.columns else {})}

    def merge(self, o):
        self.public |= o.public
        self.judge |= o.judge
        self.people |= o.people
        self.groups |= o.groups
        for a, b in ((self.relative, o.relative), (self.unknown, o.unknown), (self.malformed, o.malformed)):
            b_new = [x for x in b if x not in a]
            a.extend(b_new)


class Roster:
    def __init__(self, folder=DATA):
        self.folder = folder
        R = _load("群体", folder)
        P = _load("人物", folder)
        S = _load("势力", folder)
        L = _load("地点", folder)
        self.raw = R
        self.places = {x["id"]: x for x in aslist(L.get("地点")) if isinstance(x, dict) and x.get("id")}
        self.factions = {x["id"]: x for x in aslist(S.get("势力")) if isinstance(x, dict) and x.get("id")}
        self.extra_factions = {x["id"]: x for x in aslist((P.get("补充势力") or {}).get("表")) if isinstance(x, dict) and x.get("id")}
        self.leaders = {f.get("首领"): fid for fid, f in self.factions.items() if f.get("首领")}

        # 人：人物册为主，势力表里只有名字的首领记成薄档，尚未出生的按预定生年
        self.people = {}
        for h in aslist(S.get("首领")):
            if isinstance(h, dict) and h.get("id"):
                age = h.get("年龄_T负30")
                self.people[h["id"]] = {"id": h["id"], "姓名": h.get("名"), "族": ZU.get(h.get("族"), h.get("族")), "势力": h.get("势力"),
                                        "生年_T": START_T - age if isinstance(age, int) else None, "薄档": True, "关系": []}
        for p in aslist(P.get("人物")):
            if isinstance(p, dict) and p.get("id"):
                self.people[p["id"]] = p
        for p in aslist(P.get("尚未出生")):
            if isinstance(p, dict) and p.get("id"):
                self.people[p["id"]] = {"id": p["id"], "姓名": p.get("姓名"), "生年_T": p.get("预定生年_T"), "关系": [], "尚未出生": True}

        # 别名
        self.alias = {k: v for k, v in (R.get("别名") or {}).items() if k != "说明" and isinstance(v, str)}
        self.alias.update({k: v for k, v in ((R.get("特殊词") or {}).get("别名") or {}).items()})
        for h in aslist(S.get("首领")):
            if isinstance(h, dict) and h.get("别名id"):
                self.alias[h["别名id"]] = h["id"]

        # 群体：己组的表在先，本表补它没有的
        self.groups, self.dup, self.stale = {}, [], []
        for g in aslist(P.get("群体")):
            if isinstance(g, dict) and g.get("id"):
                self.groups[g["id"]] = dict(g, 来自="人物.json")
        for g in aslist(R.get("群体")):
            if isinstance(g, dict) and g.get("id"):
                if g["id"] in self.groups:
                    self.dup.append(g["id"])
                    continue
                self.groups[g["id"]] = dict(g, 来自="群体.json")
        for gid, add in (R.get("己组条目增补") or {}).items():
            if gid == "说明" or not isinstance(add, dict):
                continue
            if gid not in self.groups:
                self.stale.append(gid)
                continue
            self.groups[gid] = {**self.groups[gid], **add}
        for gid, g in self.groups.items():
            for a in aslist(g.get("别名")):
                self.alias.setdefault(a, gid)
        self.relative = {x["id"]: x for x in aslist(R.get("相对群体")) if isinstance(x, dict) and x.get("id")}
        for rid, x in self.relative.items():
            for a in aslist(x.get("别名")):
                self.alias[a] = rid   # 相对的称呼优先，免得「本段守军」被悄悄读成全体守军
        self.not_group = {k for k in (R.get("不是群体的写法") or {})}
        self.court_extra = {k: set(aslist(v)) for k, v in (R.get("朝廷增补") or {}).items() if k != "说明"}
        self.children = {}
        for gid, g in self.groups.items():
            for up in aslist(g.get("上级群体")):
                self.children.setdefault(up, set()).add(gid)

    # ---- 名字 ----
    def canon(self, name):
        seen = set()
        while name in self.alias and name not in seen:
            seen.add(name)
            name = self.alias[name]
        return name

    def is_faction(self, x):
        return x in self.factions or x in self.extra_factions

    def kind(self, name):
        """人、群体、势力、朝堂、相对、公开、裁定者、不是群体、不识"""
        n = self.canon(name)
        if n == "公开":
            return "公开"
        if n in JUDGE:
            return "裁定者"
        if n in self.people:
            return "人"
        if n in self.relative:
            return "相对"
        if n in self.groups:
            return "群体"
        if self.is_faction(n):
            return "势力"
        if n.endswith("-chaoting") and self.is_faction(n[:-9]):
            return "朝堂"
        if name in self.not_group:
            return "不是群体"
        return "不识"

    # ---- 人在某年的样子 ----
    def _person(self, pid, T, state):
        p = self.people.get(self.canon(pid))
        if not p:
            return None
        st = ((state or {}).get("人物") or {}).get(p["id"]) or {}
        born = p.get("生年_T")
        if isinstance(born, int) and born > T:
            return None
        gone = st.get("卒_T")
        if st.get("已故") is True or (isinstance(gone, int) and gone < T):
            return None
        q = dict(p)
        for k in ("所在", "势力"):
            if st.get(k):
                q[k] = st[k]
        q["_岁"] = T - born if isinstance(born, int) else None
        return q

    def _clause(self, c, q):
        fid = q.get("势力")
        place = self.places.get(q.get("所在")) or {}
        rank = q.get("修为") or {}
        for k, v in c.items():
            if k == "势力":
                ok = fid in aslist(v)
            elif k == "族":
                ok = q.get("族") in aslist(v)
            elif k == "所在":
                ok = q.get("所在") in aslist(v)
            elif k == "归属":
                ok = place.get("归属") in aslist(v)
            elif k == "边":
                ok = (self.factions.get(fid) or {}).get("边") == v
            elif k == "侧":
                y = place.get("y")
                ok = isinstance(y, (int, float)) and ("山北" if y >= -10 else "山南") == v
            elif k == "境至少":
                ok = isinstance(rank.get("境"), int) and rank["境"] >= v
            elif k == "体系":
                ok = rank.get("体系") == v
            elif k == "岁至少":
                ok = isinstance(q.get("_岁"), int) and q["_岁"] >= v
            elif k == "首领":
                ok = (self.leaders.get(q["id"]) == fid and fid is not None) is bool(v)
            else:
                ok = False   # 不认得的条件一律不成立，宁可少算
            if not ok:
                return False
        return True

    def _direct(self, gid, q, T):
        g = self.groups[gid]
        if isinstance(g.get("自_T"), int) and T < g["自_T"] or isinstance(g.get("至_T"), int) and T > g["至_T"]:
            return False
        span = (g.get("成员期") or {}).get(q["id"])
        if q["id"] in aslist(g.get("册中成员")):
            return not span or (span[0] is None or span[0] <= T) and (span[1] is None or T <= span[1])
        return any(self._clause(c, q) for c in aslist((g.get("算入") or {}).get("任")) if isinstance(c, dict))

    def _at(self, pid, T, state):
        q = self._person(pid, T, state)
        if not q:
            return set()
        out = set()
        fid = q.get("势力")
        if fid:
            out.add(fid)
            if q["id"] in self.leaders and self.leaders[q["id"]] == fid or q["id"] in self.court_extra.get(fid, ()):
                out.add(f"{fid}-chaoting")
        for gid in self.groups:
            if self._direct(gid, q, T):
                out.add(gid)
        todo = list(out)
        while todo:                     # 属于子群就属于上级
            for up in aslist((self.groups.get(todo.pop()) or {}).get("上级群体")):
                if up not in out:
                    out.add(up)
                    todo.append(up)
        return out

    def groups_of(self, pid, day=None, state=None, ever=False, since=None):
        """某人在某日属于哪些群体。

        ever=True 时连曾经属于的也算，从出生（或 since 那年）数到这一天。
        state 用 brief.py 读的 状态.json 的形状：{"人物": {id: {"所在":…, "势力":…, "已故":…, "卒_T":…}}}。
        册里的所在与势力是启动时的，推演中换了地方要靠 state 传进来；ever 回看时也只认这一份。
        """
        T = year(day)
        if not ever:
            return self._at(pid, T, state)
        p = self.people.get(self.canon(pid)) or {}
        lo = year(since) if since is not None else p.get("生年_T") if isinstance(p.get("生年_T"), int) else T
        out = set()
        for t in range(min(lo, T), T + 1):
            out |= self._at(pid, t, state)
        return out

    def members(self, gid, day=None, state=None, ever=False, since=None):
        gid = self.canon(gid)
        return {pid for pid in self.people if gid in self.groups_of(pid, day, state, ever, since)}

    def _grown(self, pid, T):
        """群体知道的事，不满 CHILD 岁的孩子不算知道。点名写进名单的不受此限。"""
        born = (self.people.get(pid) or {}).get("生年_T")
        return not isinstance(born, int) or T - born >= CHILD

    def _near(self, pid, T, state):
        """身边人：两人之间有一条「强」的关系。"""
        out = set()
        for q in self.people.values():
            for r in aslist(q.get("关系")):
                if isinstance(r, dict) and r.get("强弱") == "强":
                    if q["id"] == pid:
                        out.add(r.get("对象"))
                    elif r.get("对象") == pid:
                        out.add(q["id"])
        return {x for x in out if x and self._person(x, T, state)}

    # ---- 知情 ----
    def expand(self, know, day=None, state=None, since=None, context=None, judge_flag=False):
        """把一条「知情」展开成人。现有各表的写法都认：

        1 名单 ["a", "b"]，人物、群体、势力、朝堂、别名混写
        2 ["公开"]
        3 ["裁定者"] 或 ["仅裁定者"]
        4 []，配同条目的布尔「仅裁定者」（调用时传 judge_flag=True）
        5 分栏 {"栏": [...], ...}，营造.json 知情表、势力.json 各方知情
        6 一句话 "古渡尺人与守湖书院知道……"，记入 malformed
        7 名单里夹自由文字 ["各当家", "公开，秘密一栏除外"]，认得的换成群体，认不得的记入 malformed
        8 选择器 {"侧":…, "族":…, "势力":…, "id":…, "所在":…}，推演模板「天时知情」的「谁」，任一项合上就算

        since 给出这件事是哪年起在群体里传的：那年以后属过该群体的人都算。不给就只算今天的成员。
        context 供相对的称呼用：{"人": [...], "势力": id}。
        """
        T = year(day)
        e = Expansion()
        e.judge = bool(judge_flag)
        ctx = context or {}
        if know is None:
            return e
        if isinstance(know, bool):
            e.judge = e.judge or know
            return e
        if isinstance(know, str):
            if self.kind(know) in ("不识", "不是群体") and not ID.match(know):
                e.malformed.append(know)
                return e
            know = [know]
        if isinstance(know, dict):
            if know and set(know) <= {"侧", "族", "势力", "id", "所在"}:
                for pid in self.people:
                    q = self._person(pid, T, state)
                    if q and ((bool(know.get("侧")) and self._clause({"侧": know["侧"]}, q))
                              or pid in aslist(know.get("id")) or q.get("所在") in aslist(know.get("所在"))
                              or q.get("族") in aslist(know.get("族")) or q.get("势力") in aslist(know.get("势力"))):
                        e.people.add(pid)
                return e
            for k, v in know.items():
                if k == "说明":
                    continue
                sub = self.expand(v, day, state, since, context)
                e.columns[k] = sub
                e.merge(sub)
            return e
        names = [x for x in know if isinstance(x, str)]
        for x in know:
            if not isinstance(x, str):
                e.malformed.append(json.dumps(x, ensure_ascii=False))
        here = [self.canon(n) for n in names if self.kind(n) == "人"] + [x for x in aslist(ctx.get("人"))]
        for n in names:
            k, c = self.kind(n), self.canon(n)
            if k == "公开":
                e.public = True
            elif k == "裁定者":
                e.judge = True
            elif k == "人":
                e.people.add(c)
            elif k in ("群体", "势力", "朝堂"):
                e.groups.add(c)
                e.people |= {m for m in self.members(c, T, state, ever=since is not None, since=since) if self._grown(m, T)}
            elif k == "相对":
                e.relative.append(c)
                if c == "shen-bian-ren":
                    for h in here:
                        e.people |= self._near(h, T, state)
                elif c == "ben-duan-shou-jun":
                    e.people |= self.members("shou-jun", T, state)
            elif k == "不是群体" or not ID.match(n):
                e.malformed.append(n)
            else:
                e.unknown.append(n)
        return e

    def knows(self, pid, know, day=None, state=None, since=None, context=None):
        return self.expand(know, day, state, since, context).allows(self.canon(pid))


_default = None


def load(folder=DATA):
    global _default
    if folder == DATA:
        if _default is None:
            _default = Roster(folder)
        return _default
    return Roster(folder)


def groups_of(pid, day=None, state=None, ever=False, since=None):
    return load().groups_of(pid, day, state, ever, since)


def expand(know, day=None, state=None, since=None, context=None, judge_flag=False):
    return load().expand(know, day, state, since, context, judge_flag)


# ---- --查 ----
def scan(r):
    """走遍数据目录里的各表，收齐每一处知情。返回 [(文件, 路径, 键, 值, 所在条目)]。"""
    found = []

    def walk(o, f, path):
        if isinstance(o, dict):
            for k, v in o.items():
                if ("知情" in k or k in ("谁知道", "谁知道总数")) and k not in NOT_A_LIST and not (f == "群体"):
                    found.append((f, f"{path}/{k}", k, v, o))
                    if isinstance(v, (dict, list)) and k in ("知情", "知情表"):
                        continue
                if k == "谁" and isinstance(v, dict) and set(v) <= {"侧", "族", "势力", "id", "所在"}:
                    found.append((f, f"{path}/{k}", k, v, o))
                    continue
                walk(v, f, f"{path}/{k}")
        elif isinstance(o, list):
            for i, x in enumerate(o):
                tag = x.get("id") if isinstance(x, dict) and isinstance(x.get("id"), str) else i
                walk(x, f, f"{path}[{tag}]")

    for fp in sorted(r.folder.glob("*.json")):
        try:
            walk(json.loads(fp.read_text(encoding="utf-8")), fp.stem, "")
        except ValueError as e:
            print(f"[坏表] {fp.name}：{e}", file=sys.stderr)
    return found


def check(r, verbose=False):
    found = scan(r)
    unknown, alias_used, bad = {}, {}, []
    shapes = {}
    for f, path, k, v, o in found:
        shape = ("布尔" if isinstance(v, bool) else "一句话" if isinstance(v, str) else "选择器" if k == "谁"
                 else "分栏" if isinstance(v, dict) else "空名单" if v == [] else "名单")
        if k not in ("知情", "谁"):
            shape += f"（键「{k}」）"
        shapes[shape] = shapes.get(shape, 0) + 1
        if isinstance(v, str):
            if len(v) > 12 and path.count("/") <= 2 and "说明" in path:
                continue                      # 表头的说明文字
            bad.append((f, path, "一句话，脚本读不出是谁", v[:40]))
            continue
        ctx = {"势力": o.get("id")} if isinstance(o, dict) and r.is_faction(o.get("id")) else {}
        e = r.expand(v, START_T, context=ctx, judge_flag=isinstance(o, dict) and o.get("仅裁定者") is True)
        if v == [] and not (isinstance(o, dict) and o.get("仅裁定者") is True):
            bad.append((f, path, "空名单，旁边又没有 仅裁定者", ""))
        for n in e.unknown:
            unknown.setdefault(n, []).append(f"{f}{path}")
        for n in e.malformed:
            bad.append((f, path, "一格两义或指路的话" if n in r.not_group else "自由文字，名册里没有", n[:40]))
        flat = []

        def names(x):
            if isinstance(x, str):
                flat.append(x)
            elif isinstance(x, list):
                for y in x:
                    names(y)
            elif isinstance(x, dict) and k != "谁":
                for kk, y in x.items():
                    if kk != "说明":
                        names(y)
        names(v)
        for n in flat:
            if n in r.alias and n not in JUDGE:
                alias_used.setdefault(f"{n} → {r.canon(n)}", []).append(f"{f}{path}")
            if n == "仅裁定者":
                alias_used.setdefault("仅裁定者 → 裁定者", []).append(f"{f}{path}")
        for leaf in ([v] if isinstance(v, list) else [x for x in v.values() if isinstance(x, list)] if isinstance(v, dict) and k != "谁" else []):
            if "公开" in leaf and len(leaf) > 1:
                bad.append((f, path, "「公开」与名单同写", "、".join(map(str, leaf))[:40]))

    empty = sorted(g for g in r.groups if not r.members(g, START_T))
    empty_ever = [g for g in empty if not r.members(g, START_T, ever=True)]

    def show(title, rows):
        print(f"\n【{title}】{len(rows)}")
        for x in rows:
            print("  " + x)

    print(f"共 {len(found)} 处知情；人物 {len(r.people)}（薄档 {sum(1 for p in r.people.values() if p.get('薄档'))}），"
          f"群体 {len(r.groups)}（己组 {sum(1 for g in r.groups.values() if g['来自'] == '人物.json')}），相对称呼 {len(r.relative)}，"
          f"势力 {len(r.factions) + len(r.extra_factions)}")
    show("写法分布", [f"{k}：{n}" for k, n in sorted(shapes.items(), key=lambda x: -x[1])])
    show("名册里没有的群体名", [f"{n}　{len(ps)} 处，如 {ps[0]}" for n, ps in sorted(unknown.items())])
    show("启动时没有成员的群体", [f"{g}　{r.groups[g].get('名', '')}" + ("" if g in empty_ever else "（曾有）") for g in empty])
    show("写法不合规的字段", [f"{f}{p}　{why}" + (f"：{t}" if t else "") for f, p, why, t in bad] if verbose
         else [f"{why}　{n} 处，如 {ex}" for why, (n, ex) in _fold(bad).items()])
    show("用了别名的地方", [f"{n}　{len(ps)} 处" for n, ps in sorted(alias_used.items())])
    if r.dup:
        show("与己组重名、本表未取的条目", r.dup)
    if r.stale:
        show("己组已改名或删去、增补落空的条目", r.stale)
    return not unknown and not r.stale


def _fold(bad):
    out = {}
    for f, p, why, t in bad:
        n, ex = out.get(why, (0, f"{f}{p}" + (f"「{t}」" if t else "")))
        out[why] = (n + 1, ex)
    return out


def main():
    ap = argparse.ArgumentParser(description="群体名册")
    ap.add_argument("--查", dest="check", action="store_true", help="列出名册外的群体名、没有成员的群体、写法不合规的字段")
    ap.add_argument("--细", dest="verbose", action="store_true", help="--查 时逐处列出不合规字段")
    ap.add_argument("--人", dest="person", help="某人属于哪些群体")
    ap.add_argument("--群", dest="group", help="某群体有谁")
    ap.add_argument("--日", dest="day", default=None, help="如 T-30.3.15，缺省为启动那年")
    ap.add_argument("--曾", dest="ever", action="store_true", help="连曾经属于的也算")
    a = ap.parse_args()
    r = load()
    if a.person:
        if r.canon(a.person) not in r.people:
            sys.exit(f"册里没有这个人：{a.person}")
        print("、".join(sorted(r.groups_of(a.person, a.day, ever=a.ever))) or "无")
    if a.group:
        e = r.expand([a.group], a.day, since=-10**6 if a.ever else None)
        print(json.dumps(e.as_dict(), ensure_ascii=False, indent=1))
    if a.check or not (a.person or a.group):
        sys.exit(0 if check(r, a.verbose) else 1)


if __name__ == "__main__":
    main()
