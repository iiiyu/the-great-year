"""某人某日的简报。只印这个人有途径知道的事，仅裁定者的内容一概不出。只用标准库。

在仓库根目录运行：
  python3 tools/sandbox/brief.py --人 xiao-di --日 T-30.3.15
  python3 tools/sandbox/brief.py --人 萧砥 --日 T-29.10.6 --记录 stories/推演/正 --提示
  python3 tools/sandbox/brief.py --人 萧砥 --日 T-29.10.6 --记录 stories/推演/正 --审读
  python3 tools/sandbox/brief.py --掷 正/正-T-30-0007/1 --率 0.35
  python3 tools/sandbox/brief.py --自检

日期写 T-30.3.15，指 T-30 年三月十五。标准输出是给角色 Agent 的全文，被拦下的条目只在
标准错误里报给裁定者。带 --记录 时先过 guard.py，记录有一处不合，整份简报不出。
词表只防笔误，防不了有意换词：发出以前用 --审读 另请一位只读的审读人看一遍。
规矩见 world/沙盘/裁定手册.md。"""
import argparse, contextlib, io, copy, hashlib, json, re, sys, tempfile, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "world" / "沙盘" / "数据"
sys.path.insert(0, str(Path(__file__).parent))
START_T = -30
NUM = "零一二三四五六七八九十"
MONTH = ["", "正月", "二月", "三月", "四月", "五月", "六月", "七月", "八月", "九月", "十月", "冬月", "腊月"]
BASE_BAN = ["仅裁定者", "裁定者", "千焦", "兆焦", "吉焦", "焦耳", "万焦", "世界事实", "骰", ".json", ".md", "己组", "戊组", "原稿", "沙盘定案"]
CN = "零〇一二两三四五六七八九十百千万"
AMOUNT = re.compile(rf"(\d+|[{CN}]+)(份|kJ|MJ|GJ)")
BODY = re.compile("修为|身上|攒|细丝|蓄")
TNOTE = re.compile(r"\s*[TＴ]\s*([-−–—－+＋])\s*([0-9０-９]+)\s*")
YEARN = re.compile(rf"启动第(\d+|[{CN}]+)年")
JUDGE_KEY = re.compile(r"仅裁定者|裁定者|^实情|^条件不成立时$|^出生的必要条件$")
STALE = re.compile(r"去年|前年|今年|[一二三四五六七八九十\d]+年前")


def load(name):
    """读一张表。缺了、坏了都给空表，别的照常出。"""
    try:
        return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        if name not in ("开局", "群体"):
            print(f"[缺表] {name}.json：{e}", file=sys.stderr)
        return {}


def aslist(x):
    return x if isinstance(x, list) else [] if x is None else [x]


def cn2int(s):
    """中文数目换成整数。认不出给 None。"""
    if s.isdigit():
        return int(s)
    d = {c: i for i, c in enumerate("零一二三四五六七八九")} | {"〇": 0, "两": 2}
    unit, total, sec, n = {"十": 10, "百": 100, "千": 1000}, 0, 0, 0
    for c in s:
        if c in d:
            n = d[c]
        elif c in unit:
            sec += (n or 1) * unit[c]
            n = 0
        elif c == "万":
            total, sec, n = total + (sec + n) * 10000, 0, 0
        else:
            return None
    return total + sec + n


def plain(s):
    """全角换半角，去空白，各种横线并成一种。门在这上头再查一遍。"""
    s = unicodedata.normalize("NFKC", str(s))
    return re.sub(r"[\s\u200b]+", "", re.sub("[−–—‐‑]", "-", s))


class Day:
    """T-30.3.15。一年 360 日，一月 30 日。也认开局表 {T,月,日} 的写法。"""

    def __init__(self, s):
        if isinstance(s, dict):
            s = f"T{int(s.get('T', START_T)):+d}.{s.get('月', 1)}.{s.get('日', 1)}"
        m = re.fullmatch(r"\s*T\s*([-−+]?)\s*(\d+)(?:\s*[./年]\s*(\d+)(?:\s*[./月]\s*(\d+))?)?\s*日?\s*", str(s))
        if not m:
            raise ValueError(f"日期写法不对：{s}。照 T-30.3.15 写")
        self.T = int(m[2]) * (-1 if m[1] and m[1] in "-−" else 1)
        self.m, self.d = int(m[3] or 1), int(m[4] or 1)
        if not (1 <= self.m <= 12 and 1 <= self.d <= 30):
            raise ValueError(f"没有这一天：{s}。一年十二月，一月三十日")
        self.n = self.T * 360 + (self.m - 1) * 30 + self.d - 1

    @classmethod
    def of(cls, n):
        T, r = divmod(n, 360)
        return cls(f"T{T:+d}.{r // 30 + 1}.{r % 30 + 1}")

    def code(self):
        return f"T{self.T:+d}.{self.m}.{self.d}"

    def told(self, now=None, year=None):
        """给角色看的写法，不带 T 字。year 是 jinian 换好的那一年的说法。"""
        d = self.d
        cn = "初" + NUM[d] if d <= 10 else "十" + NUM[d - 10] if d < 20 else "二十" + NUM[d - 20].replace("零", "") if d < 30 else "三十"
        if year is None:
            year = f"启动第 {self.T - START_T + 1} 年" if now is None or now.T != self.T else ""
        return f"{'' if year == '今年' else year}{MONTH[self.m]}{cn}"


def ago(t, now):
    k = now - t
    return "今年" if k == 0 else "去年" if k == 1 else "前年" if k == 2 else f"{k} 年前"


NAMES = {}


class World:
    TABLES = ("人物", "势力", "天时", "地点", "修行", "营造", "往事", "族群", "锚点", "推演模板", "开局", "群体")

    def __init__(self, data=None):
        d = data or {n: load(n) for n in self.TABLES}
        for n in self.TABLES:
            d.setdefault(n, {})
        self.d = d
        P = d["人物"]
        self.people = {p["id"]: p for p in aslist(P.get("人物")) if isinstance(p, dict) and p.get("id")}
        self.unborn = {u.get("id"): u for u in aslist(P.get("尚未出生")) if isinstance(u, dict)}
        self.places = {x.get("id"): x for x in aslist(d["地点"].get("地点")) if isinstance(x, dict)}
        self.factions = {f.get("id"): f for f in aslist(d["势力"].get("势力")) if isinstance(f, dict)}
        for x in aslist((P.get("补充势力") or {}).get("表")):
            if isinstance(x, dict):
                self.factions.setdefault(x.get("id"), x)
        self.heads = {h.get("id"): h for h in aslist(d["势力"].get("首领")) if isinstance(h, dict)}
        self.races = {r.get("id"): r for r in aslist(d["族群"].get("族群")) if isinstance(r, dict)}
        race_id = {r.get("名"): k for k, r in self.races.items()}
        for h in self.heads.values():
            # 只在势力表里有名字的首领记作薄档。薄档不发给角色，只供脚本认人
            if h.get("id") and h["id"] not in self.people and h.get("名"):
                f = self.factions.get(h.get("势力")) or {}
                age = h.get("年龄_T负30")
                self.people[h["id"]] = {"id": h["id"], "姓名": h["名"], "族": race_id.get(h.get("族"), h.get("族")), "势力": h.get("势力"),
                                        "所在": f.get("都城"), "生年_T": START_T - age if isinstance(age, int) else None, "薄档": True}
        words = aslist(P.get("人物不该出现的词")) + aslist(d["开局"].get("只归裁定者的词"))
        self.ban = list(dict.fromkeys(BASE_BAN + [x for x in words if isinstance(x, str)]))
        seed = (d["天时"].get("说明") or {}).get("种子")
        if seed is not None:
            self.ban.append(str(seed))
        self.foresee = []
        for r in aslist(P.get("预知句式")):
            try:
                self.foresee.append(re.compile(r))
            except (re.error, TypeError):
                pass
        self.delays = [x for x in aslist((P.get("时延规则") or {}).get("表")) if isinstance(x, dict)]
        self.alias = {}
        for x in aslist(P.get("id对照")):
            if isinstance(x, dict) and x.get("本表") and x.get("别处"):
                self.alias.setdefault(x["本表"], set()).add(x["别处"])
        for h in self.heads.values():
            if h.get("别名id"):
                self.alias.setdefault(h["id"], set()).add(h["别名id"])
        try:
            import groups  # 丁组的群体名册。有了就用它，这里不另造
            self.groups = groups
        except Exception:
            self.groups = None
        try:
            import jinian  # 丁组的当世纪年
            self.jinian = jinian
        except Exception:
            self.jinian = None

        # 秘密：人物表的受限消息与势力表的隐秘并成一张，按 id 认
        self.secrets = {}
        for r in aslist(P.get("受限消息")) + aslist(d["势力"].get("隐秘")):
            if isinstance(r, dict) and r.get("id"):
                s = self.secrets.setdefault(r["id"], {"id": r["id"], "关键词": [], "知情": [], "事": r.get("事", "")})
                s["关键词"] += [k for k in aslist(r.get("关键词")) if isinstance(k, str)]
                s["知情"] += [k for k in aslist(r.get("知情")) if isinstance(k, str)]
                s["事"] = s["事"] or r.get("事", "")
        self.limited = list(self.secrets.values())
        self.sealed = {}
        self.hard = set()
        for name, tab in d.items():
            self._seal(tab, False, frozenset(), name)
        self.sealed = {s: who for s, who in self.sealed.items() if len(s) >= (5 if s in self.hard else 8)}
        for tab in (self.places, self.factions, self.heads, self.people):
            NAMES.update({k: v.get("姓名") or v.get("名") for k, v in tab.items() if k and (v.get("姓名") or v.get("名"))})

    COLS = {"存在": ["物"], "下落": ["所在", "持有者"], "内容": ["内容"]}
    OPEN = ("id", "名", "T", "知情", "证据", "裁定者栏")

    def _seal(self, o, inside, who, table=""):
        """收齐各表只归裁定者或限人的字句，出门前逐行比对。同一条目「知情」里的人不拦。
        「知情」分栏的，逐栏看：公开的放开，写裁定者的封死，写人名群体的只对那些人放开。
        往事表里没有列进分栏的栏，照它的说明只归裁定者。"""
        if isinstance(o, dict):
            know = o.get("知情")
            flat_know = {x for x in aslist(know) if isinstance(x, str)}
            inside = inside or o.get("仅裁定者") is True or "裁定者" in aslist(o.get("裁定知情")) or bool({"仅裁定者", "裁定者"} & flat_know)
            if isinstance(know, list):
                who = frozenset(flat_know)
            col = {}
            if isinstance(know, dict) and all(isinstance(v, list) for v in know.values()):
                for c, v in know.items():
                    for key in ([c] if c in o else self.COLS.get(c, [])):
                        col[key] = col.get(key, set()) | {x for x in v if isinstance(x, str)}
                extra = o.get("裁定者栏")
                for c in (extra if isinstance(extra, (dict, list)) else []):
                    if isinstance(c, str):
                        col[c] = {"裁定者"}
                if table == "往事":
                    for k in o:
                        if k not in col and k not in self.OPEN:
                            col[k] = {"裁定者"}
            for k, v in o.items():
                if k == "裁定者栏":
                    self._seal(v, "硬", frozenset(), table)
                elif k in col:
                    if "公开" in col[k]:
                        self._seal(v, False, frozenset(), table)
                    else:
                        judge = bool({"裁定者", "仅裁定者"} & col[k])
                        self._seal(v, "硬" if judge else True, frozenset() if judge else frozenset(col[k]), table)
                else:
                    self._seal(v, inside or bool(JUDGE_KEY.search(str(k))), who, table)
        elif isinstance(o, list):
            for v in o:
                self._seal(v, inside, who, table)
        elif inside and isinstance(o, str):
            self.sealed[o.strip()] = self.sealed.get(o.strip(), frozenset()) | who
            if inside == "硬":
                self.hard.add(o.strip())

    def year(self, t, now, pid, state=None):
        """t 那一年由这个人在 now 这一年说出来。说到将来给 None。"""
        if t > now:
            return None
        try:
            return self.jinian.say(t, now, pid, state=state) if self.jinian else ago(t, now)
        except (Exception, SystemExit):
            return ago(t, now)

    def find(self, key):
        if key in self.people:
            return self.people[key]
        for p in self.people.values():
            if key == p.get("姓名") or key in self.alias.get(p["id"], ()):
                return p
        return None

    def who(self, p, faction=None, day=None):
        """这个人在各表「知情」里可以应的名字。群体归属问丁组的 groups.py，这里不另造。"""
        fid = faction or p.get("势力")
        ids = {p["id"], fid} | self.alias.get(p["id"], set())
        f = self.factions.get(fid) or {}
        if f.get("首领") in ids:
            ids.add(f"{fid}-chaoting")
        if fid == "xiao":
            ids.add("xiao-jia")
        fn = getattr(self.groups, "groups_of", None)
        if fn and not p.get("薄档"):
            try:
                ids |= set(fn(p["id"], day or f"T{START_T}"))
            except (Exception, SystemExit):
                pass
        return {i for i in ids if i}

    def holds(self, p, sid):
        return bool(self.who(p) & set(self.secrets.get(sid, {}).get("知情", [])))

    def side(self, place):
        y = (self.places.get(place) or {}).get("y")
        return None if not isinstance(y, (int, float)) else "山北" if y >= -10 else "山南"

    def name(self, pid):
        p = self.people.get(pid) or self.heads.get(pid) or self.places.get(pid) or self.factions.get(pid) or {}
        return p.get("姓名") or p.get("名")


class Gate:
    """出门前的最后一道。每一行都要过，过不去的不印，原因报给裁定者。"""

    def __init__(self, w, p, day, place, faction=None, state=None):
        self.w, self.p, self.day, self.place, self.state = w, p, day, place, state
        self.ids = w.who(p, faction, day.code())
        self.side = w.side(place)
        own = [s for s in aslist(p.get("不知道")) if isinstance(s, str)]
        own += [k.get("实情") for k in aslist(p.get("知道")) if isinstance(k, dict) and isinstance(k.get("实情"), str)]
        self.sealed = {**w.sealed, **{s.strip(): frozenset() for s in own if len(s.strip()) >= 6}}
        self.blocked = []

    def date(self, d):
        """某一天由这个人说出来。今年的只说月日。"""
        return d.told(self.day, self.w.year(d.T, self.day.T, self.p["id"], self.state) or "")

    def yr(self, t):
        return self.w.year(t, self.day.T, self.p["id"], self.state) or ago(t, self.day.T)

    def detime(self, s):
        """T-38 换成「8 年前」。说到将来的年份就拦。"""
        def f(m):
            t = int(m[2]) * (1 if m[1] in "+＋" else -1)
            said = self.w.year(t, self.day.T, self.p["id"], self.state)
            if said is None:
                raise ValueError(f"说到了将来的 T{t:+d}")
            return said
        return TNOTE.sub(f, s)

    def why(self, s, free=(), letter=False):
        """free 是已经核过走漏链的秘密 id。letter 指这是一封算过路程的信，不再按时延表拦。"""
        z = plain(s)
        for wd in self.w.ban:
            if wd in s or plain(wd) in z:
                return f"有不该出现的词「{wd}」"
        m = AMOUNT.search(z)
        if m and (m[2] != "份" or BODY.search(z)):
            return "带了份数或能量的数"
        if re.search(r"T[-+]\d", z):
            return "带了 T 字纪年"
        for m in YEARN.finditer(z):
            n = cn2int(m[1])
            if n and n > self.day.T - START_T + 1:
                return f"说到了将来的启动第 {n} 年"
        for r in self.w.foresee:
            if r.search(z):
                return f"合了预知句式「{r.pattern}」"
        for r in self.w.limited:
            hit = [k for k in r["关键词"] if k in s or plain(k) in z]
            if hit and r["id"] not in free and not (self.ids & set(r["知情"])):
                return f"受限消息 {r['id']}「{hit[0]}」，此人不在知情之列"
        for r in self.w.delays if not letter else ():
            hit = [k for k in aslist(r.get("关键词")) if isinstance(k, str) and k in s]
            if not hit:
                continue
            t0, t1 = r.get("事发_T"), r.get("另一侧最早可知_T")
            if isinstance(t0, int) and self.day.T < t0:
                return f"时延「{r.get('事')}」，事还没有发生"
            if self.side != r.get("事发侧") and isinstance(t1, int) and self.day.T < t1:
                return f"时延「{r.get('事')}」，消息还没有走到山这边"
        for t, who in self.sealed.items():
            if t in s and not (who & self.ids):
                return f"与仅裁定者的字句相同「{t[:16]}」"
        return None

    def ok(self, s, where="", free=(), letter=False):
        try:
            s = self.detime(str(s))
        except ValueError as e:
            self.blocked.append((where, str(e), str(s)))
            return None
        r = self.why(s, free, letter)
        if not r:
            return s
        if r.startswith("与仅裁定者"):
            self.blocked.append((where, r, s))
            return None
        # 只拦出事的那一句，别的照印。整行只有一句的，整行不印
        m = re.match(r"^(.*?)(（[^（）]*）)?$", s, re.S)
        body, tail = m[1], m[2] or ""
        parts = [x for x in re.split(r"(?<=[。；！？])", body) if x.strip()]
        keep = []
        for x in parts:
            core = x.strip().strip("。；！？")
            rx = self.why(x, free, letter) or (len(core) >= 6 and next(
                (f"是仅裁定者字句里的一段「{t[:12]}」" for t, who in self.sealed.items() if core in t and not (who & self.ids)), None))
            if rx:
                self.blocked.append((where, rx, x))
            else:
                keep.append(x)
        if len(parts) < 2 or not keep or self.why("".join(keep) + tail, free, letter):
            if len(parts) < 2:
                self.blocked.append((where, r, s))
            return None
        return "".join(keep) + tail


def allowed(know, ids):
    k = set(aslist(know))
    return "公开" in k or bool(k & ids)


FIELD = {"首领": ["首领"], "人口约数": ["人口_万"], "军力": ["军力"], "钱粮实数": ["钱粮"],
         "派系": ["派系"], "底线": ["底线"], "能让": ["能让"], "不能让": ["不能让"]}


def flat(v):
    if isinstance(v, dict):
        return "；".join(f"{str(k).replace('_', '，')} {flat(x)}" for k, x in v.items() if "仅裁定者" not in str(k) and x not in (None, "", []))
    if isinstance(v, list):
        return "、".join(flat(x) for x in v)
    if isinstance(v, bool):
        return "是" if v else "否"
    return NAMES.get(v, str(v)) if isinstance(v, str) else str(v)


def faction_lines(w, fid, ids):
    f = w.factions.get(fid) or {}
    out = []
    for g, who in (f.get("知情").items() if isinstance(f.get("知情"), dict) else []):
        if not allowed(who, ids):
            continue
        for token in str(g).split("_"):
            for key in FIELD.get(token, []):
                v = f.get(key)
                v = w.name(v) if key == "首领" else f"约 {v} 万" if key == "人口_万" and v else v
                for item in (v if isinstance(v, list) and v and isinstance(v[0], dict) else [v]):
                    if item not in (None, "", []):
                        out.append(f"{f.get('名', '')}的{token}：{flat(item)}")
    return out


def sky_lines(w, p, ids, day, place, g):
    T = w.d["推演模板"]
    years = {y.get("T"): y for y in aslist(w.d["天时"].get("逐年")) if isinstance(y, dict)}
    side, out = w.side(place), []
    region = (w.places.get(place) or {}).get("归属", "")
    cal = (T.get("月令") or {}).get("白芦川与长城" if side == "山北" and re.search("白芦川|长城", str(region)) else "湖区" if place in ("jiu-du", "shouhu-shuyuan", "yu-er-tan") else "", {})
    if cal.get(str(day.m)):
        out.append(f"眼下{MONTH[day.m]}：{cal[str(day.m)]}")
    for row in aslist((T.get("天时知情") or {}).get("表")):
        if not isinstance(row, dict):
            continue
        who = row.get("谁") or {}
        near = (bool(who.get("侧")) and who.get("侧") == side or p["id"] in aslist(who.get("id")) or place in aslist(who.get("所在"))
                or p.get("族") in aslist(who.get("族")) or bool(ids & set(aslist(who.get("势力")))))
        far = not near and isinstance(row.get("隔山晚"), int) and who.get("侧") and side and who.get("侧") != side
        if not (near or far):
            continue
        lag = row["隔山晚"] if far else 0
        t = day.T - lag if day.m >= int(row.get("可知月", 12)) else day.T - lag - 1
        if row.get("栏") == "白芦川年景":  # 年景跟着路程走：有职的人走官路，别的人等商旅带到。戊组 realm.news_day
            official = bool(p.get("城议席") or p.get("首领简档") or p.get("派系领头小档") or p["id"] in w.heads)
            got = news_year(place, day, official)
            if got is not False:
                if got is None:
                    continue
                t = got
        v = (years.get(t) or {}).get(row.get("栏"))
        if t < START_T or v is None:
            continue
        if row.get("换算") == "坎上尺" and isinstance(v, (int, float)):
            v = f"漫过坎顶约 {v * 3:.1f} 尺" if v > 0 else f"低于坎顶约 {-v * 3:.1f} 尺，水不过坎"
        out.append(str(row.get("说法", "{值}")).format(年=g.yr(t), 值=v))
    return out


def news_year(place, day, official):
    """这个地方到这一日，听得到的最近一年白芦川年景是哪一年。None 是还没有哪一年传到，False 是算不了、退回旧办法。"""
    try:
        import realm
        for t in range(day.T, day.T - 4, -1):
            if t < START_T:
                break
            at = realm.news_day(place, t, official)
            if at and at[0] * 360 + (at[1] - 1) * 30 + at[2] - 1 <= day.n:
                return t
        return None
    except (Exception, SystemExit):
        return False


def occurrences(x, a, b):
    """日程里一条事在 [a, b] 之间落在哪几日。"""
    try:
        d0 = Day(x.get("日")).n
    except (ValueError, TypeError):
        return []
    step = 10 if x.get("每旬") else 30 if x.get("每月") else 360 if x.get("每年") else 0
    if not step:
        return [d0] if a <= d0 <= b else []
    k = max(0, -(-(a - d0) // step))
    return [d for d in range(d0 + k * step, b + 1, step)]


def opening(w, p, ids, day, place, since, closed, g):
    """开局表里这个人经手的事、知道别人在办的事、收到的在途消息、约好的日子。"""
    O, doing, heard, got, dates = w.d.get("开局") or {}, [], [], [], []
    for x in aslist(O.get("正在办")):
        if not isinstance(x, dict) or not x.get("事"):
            continue
        end = x.get("止")
        try:
            over = (Day(end).n < day.n) if end else day.n >= Day(f"T{START_T}.1.1").n + 90
        except ValueError:
            over = False
        if over or any(x["事"].startswith(c) or c == x.get("id") for c in closed):
            continue
        mine = (x.get("各人所知") or {}).get(p["id"])
        if p["id"] in aslist(x.get("人")):
            doing.append(f"眼下正办：{mine or x['事']}")
        elif ids & set(aslist(x.get("知情"))):
            names = "、".join(w.name(i) or i for i in aslist(x.get("人")))
            heard.append(f"{names}在办：{mine or x['事']}")
    for x in aslist(O.get("在途")):
        if not isinstance(x, dict) or not x.get("载什么") or p["id"] not in aslist(x.get("给谁")):
            continue
        try:
            at = Day((x.get("算得") or {}).get("到达") or "").n
        except (ValueError, TypeError):
            continue
        if at <= day.n:
            got.append((at, f"{x['载什么']}（{x.get('谁带', '有人带到')}）", (), True))
    for x in aslist(O.get("日程")):
        if not isinstance(x, dict) or x.get("类") in ("倾向", "天时") or not x.get("事"):
            continue
        if p["id"] in aslist(x.get("人")) or (allowed(x.get("知情"), ids) and x.get("地") == place):
            for d in occurrences(x, day.n, day.n + 90)[:3]:
                dates.append((d, f"{g.date(Day.of(d))}，{w.name(x.get('地')) or ''}：{x['事']}"))
    return doing, heard, got, [t for _, t in sorted(dates)]


def read_log(folder):
    """读一条分支。目录不对、没有 分支.json，都退出，不出一份空简报。"""
    folder = Path(folder)
    if not folder.is_dir():
        raise SystemExit(f"[记录] 没有这个目录：{folder}")
    try:
        branch = json.loads((folder / "分支.json").read_text(encoding="utf-8"))
        assert isinstance(branch, dict) and branch.get("名")
    except (OSError, ValueError, AssertionError):
        raise SystemExit(f"[记录] {folder} 里没有读得出的 分支.json，写明「名」与「承自」再来")
    ev = []
    f = folder / "事件.jsonl"
    if f.exists():
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip():
                try:
                    ev.append(json.loads(line))
                except ValueError:
                    raise SystemExit(f"[记录] 事件.jsonl 第 {i} 行读不出")
    return ev, branch


def build(w, p, day, events=(), facts=None, common=False):
    """返回 (各节, 门)。facts 是 guard.py 从事件里推出的所在、存亡、走漏。"""
    facts = facts or {}
    pid = p["id"]
    trip = (facts.get("在途") or {}).get(pid)
    place = (facts.get("所在") or {}).get(pid) or p.get("所在")
    fid = (facts.get("势力") or {}).get(pid) or p.get("势力")
    ids = w.who(p, fid, day.code())
    g = Gate(w, p, day, place, fid)
    age = f"{day.T - p['生年_T']} 岁" if isinstance(p.get("生年_T"), int) else ""
    race = (w.races.get(p.get("族")) or {}).get("名", "")
    rank = p.get("修为") or {}
    lv = rank.get("境")
    art = "不修行" if not lv else f"{NUM[lv] if isinstance(lv, int) and lv <= 10 else lv}{'渡' if rank.get('体系') == '四渡' else '境'}"
    where = f"在从{w.name(trip['从'])}往{w.name(trip['到'])}的路上" if trip else f"在{w.name(place) or place}"
    spot = None  # 他最后一次在场的那条事件若带地注，照地注说他在哪，不只说挂靠的城
    for e in events:
        if not isinstance(e, dict) or e.get("id") in (facts.get("作废") or ()) or pid not in aslist(e.get("在场")):
            continue
        try:
            if Day(str(e.get("时", "")).split("至")[0]).n <= day.n:
                spot = e.get("地注") if isinstance(e.get("地注"), dict) and e.get("地") == place else None
                if spot and isinstance(e.get("各在"), dict) and e["各在"].get(pid):
                    spot = spot | {"说明": e["各在"][pid]}  # 同一条事件里墙顶与坎下的人各印各的
        except ValueError:
            pass
    if spot and not trip:
        where = f"在{spot.get('说明')}，{w.name(place) or place}{spot.get('向') or '外'} {spot.get('离_公里'):g} 公里"
    head = ["，".join(x for x in (p.get("姓名"), p.get("性别"), race, age, art) if x) + "。", f"{where}，属{w.name(fid) or '无所属'}。", p.get("出身", "")]
    plight = [f"{k}：{flat(p[k])}" for k in ("目标", "恐惧", "麻烦", "利害", "顾虑", "软肋", "欠", "劝得动你的", "资源", "习惯") if p.get(k)]
    # 这条线的局面里他知道的部分，由分支.json「缘由所知」给；他还剩几成力，由状态.json「人」给。都不靠裁定者塞进所见
    for x in aslist((facts.get("分支") or {}).get("缘由所知")):
        if isinstance(x, dict) and x.get("说法") and allowed(x.get("谁") or x.get("知情"), ids):
            plight.append(f"眼下的局面：{x['说法']}")
    me = ((facts.get("状态") or {}).get("人") or {}).get(pid) or {}
    left = me.get("余_成")
    if left is None and isinstance(me.get("余_份"), (int, float)) and me.get("满_份"):
        left = me["余_份"] / me["满_份"]
    if isinstance(left, (int, float)):
        plight.append("你身上的力：" + ("几乎用尽，再出手回不去" if left < 0.15 else "只剩两三成，得留着回去的力" if left < 0.35 else "用去一半上下" if left < 0.65 else "还有七八成" if left < 0.9 else "是满的"))
    if me.get("伤"):
        plight.append(f"你的伤：{me['伤']}")
    known = []
    for k in aslist(p.get("知道")):
        if not isinstance(k, dict) or not k.get("事") or "主张" in str(k.get("来源", "")):
            continue  # 「历来的主张」不印，免得替他预写了票。利害与顾虑另印
        t = k.get("得知_T")
        try:
            when = Day(k["得知于"]) if k.get("得知于") else None
        except ValueError:
            when = None
        if when:
            if when.n > day.n:
                continue
            t = when.T
        elif isinstance(t, (int, float)) and t > day.T:
            continue
        how = k.get("来源", "") + ("，只是听说" if k.get("可信") == "只听过" else "")
        if isinstance(t, (int, float)):
            how += f"，{g.yr(int(t))}"
        known.append(f"{k['事']}（{how.strip('，')}）")
    for s in aslist(p.get("秘密")):
        if isinstance(s, dict) and s.get("事") and allowed(s.get("知情"), ids):
            known.append(f"{s['事']}（只有你和少数几个人知道）")
    doing, heard, sent, dates = opening(w, p, ids, day, place, day.n - 90, facts.get("了结") or [], g)
    known += heard + faction_lines(w, fid, ids)
    for x in aslist(w.d["推演模板"].get("驿程")):  # 他那一方有册可查的路程，按好天的常例印，免得他定下赶不及的期限
        if not (isinstance(x, dict) and allowed(x.get("知情"), ids) and place):
            continue
        for to in aslist(x.get("到")):
            if to == place or to not in w.places:
                continue
            got = []
            for by in aslist(x.get("走")):
                try:
                    import geo
                    r = geo.route(place, to, by, day.m)
                except (Exception, SystemExit):
                    r = None
                if r:
                    got.append(f"{by} {max(1, round(r[0] + 0.49))} 日")
            if got:
                known.append(f"从{w.name(place)}到{w.name(to)}，好天的常例：{'，'.join(got)}。雨汛要多算（{x.get('出处', '驿程册')}）")
    for x in aslist(w.d["推演模板"].get("行内常识")):
        if isinstance(x, dict) and x.get("说法") and allowed(x.get("知情"), ids):
            known.append(f"{x['说法']}（行内常谈）")
    if common:
        for k, v in (w.d["修行"].get("人物说法") or {}).items():
            if isinstance(v, dict) and v.get("说法") and allowed(v.get("知情"), ids):
                known.append(f"{v['说法']}（行内常谈）")
    # 记得：写给本人而且已经送到的，一条不删。近九十日的在前，旧的在后
    mail = list(sent)
    g.order = {}
    for ek, e in enumerate(events):
        for s in aslist(e.get("所见")) if isinstance(e, dict) and e.get("id") not in (facts.get("作废") or ()) else ():
            if not isinstance(s, dict) or pid not in aslist(s.get("谁")) or not s.get("说法"):
                continue
            try:
                at = Day(s.get("送达") or e.get("时", "").split("至")[0]).n
            except ValueError:
                continue
            if at <= day.n:
                hand = s.get("第几手") or 0
                tail = s.get("途径", "口信") + (f"，转了 {hand} 手" if hand else "")
                free = tuple(x.get("秘密") for x in aslist(s.get("走漏")) if isinstance(x, dict)) + tuple(aslist(s.get("涉及")))
                mail.append((at, f"{s['说法']}（{tail}）", free, s.get("途径") != "流言"))
                g.order[len(mail) - 1] = (ek, e.get("id"))
    own, mine = [], tuple(sid for sid in w.secrets if w.holds(p, sid))
    for e in events:
        if not isinstance(e, dict) or e.get("id") in (facts.get("作废") or ()):
            continue
        try:
            at = Day(str(e.get("时", "")).split("至")[0])
        except ValueError:
            continue
        if at.n > day.n:
            continue
        for a in aslist(e.get("行动")):  # 本人作过的决定
            if isinstance(a, dict) and a.get("谁") == pid and a.get("做了"):
                own.append((at.n, f"{g.date(at)}：你{'（旁人照例替你办的）' if e.get('类') in ('代答', '代投') or a.get('代投') else ''}{a['做了']}"
                            + (f"。那时你说过，这些情形会让你改主意：{a['改主意']}" if a.get("改主意") else ""), mine, True))
        for sv in aslist(e.get("所见")):  # 本人发出的话与信
            if isinstance(sv, dict) and pid in aslist(sv.get("发出")) and sv.get("说法") and pid not in aslist(sv.get("谁")):
                to = "、".join(w.name(x) or str(x) for x in aslist(sv.get("谁"))[:4]) + ("等人" if len(aslist(sv.get("谁"))) > 4 else "")
                own.append((at.n, f"{g.date(at)}：你对{to}说过、写过：{sv['说法']}", mine + tuple(aslist(sv.get("涉及"))), True))
    own = [(t, fr, le) for _, t, fr, le in sorted(own, key=lambda x: x[0])]
    g.mail = [(m, g.order.get(k, (-1, None))) for k, m in enumerate(mail)]
    g.where = where
    mail.sort(key=lambda x: x[0])
    fresh = [(f"{g.date(Day.of(a))}：{t}", fr, le) for a, t, fr, le in mail if a >= day.n - 90]
    old = [(f"{g.date(Day.of(a))}：{t}", fr, le) for a, t, fr, le in mail if a < day.n - 90]
    rel = []
    for r in aslist(p.get("关系")):
        if not isinstance(r, dict):
            continue
        q = w.people.get(r.get("对象")) or {}
        more = []
        if q and not q.get("薄档"):
            born = q.get("生年_T")
            if (facts.get("亡") or {}).get(q["id"], day.n + 1) <= day.n:
                more.append("已故")
            elif isinstance(born, int):
                more.append("还没出生" if born > day.T else f"{q.get('性别', '')}，{day.T - born} 岁".strip("，"))
            spot = q.get("所在")  # 只印常住地。他眼下出没出门，你未必知道
            if spot and "已故" not in more and "还没出生" not in more:
                far = ""
                if spot != place and place:
                    try:
                        import geo
                        rt = geo.route(place, spot, "独行", day.m)
                        far = f"，独行约 {max(1, round(rt[0]))} 日" if rt else ""
                    except (Exception, SystemExit):
                        far = ""
                more.append(f"常在{w.name(spot) or spot}{far}" if spot != place else "同城")
        rel.append(f"{w.name(r.get('对象')) or '一个你叫不出名字的人'}：{r.get('性质', '')}（{r.get('强弱', '')}）" + ("。" + "，".join(more) if more else ""))
    talk = p.get("说话") or {}
    voice = [talk.get("样子", "")] + [str(x) for x in aslist(talk.get("样例"))]
    sec = [("你是谁", head), ("处境", plight + doing), ("你知道的事", known), ("天时", sky_lines(w, p, ids, day, place, g)),
           ("到手的消息", fresh), ("你自己做过的事", own), ("记得的旧事", old), ("约好的日子", dates), ("认得的人", rel), ("说话的样子", voice)]
    out = []
    for title, lines in sec:
        rows = [l if isinstance(l, tuple) else (l, (), False) for l in lines if l]
        if title == "你自己做过的事":  # 自己的决定不拆句：有一处过不了门，整条不印并报出来，免得只剩半句
            keep = []
            for t, fr, le in rows:
                try:
                    t2 = g.detime(str(t))
                    r = g.why(t2, fr, le)
                except ValueError as e:
                    t2, r = str(t), str(e)
                if r:
                    g.blocked.append((title, r + "。他自己的决定整条没有印，改写事件里那一句（用更正）", t2))
                else:
                    keep.append(t2)
            out.append((title, keep))
            continue
        out.append((title, [x for x in (g.ok(t, title, fr, le) for t, fr, le in rows) if x]))
    return out, g


def render(sec, day, g):
    L = [f"# 简报　{g.date(day)}"]
    for title, lines in sec:
        if lines or title not in ("记得的旧事", "约好的日子", "你自己做过的事"):
            L.append(f"\n## {title}")
            L += [f"- {x}" for x in lines] or ["- 没有。"]
    return "\n".join(L)


def follow(w, p, day, g, since, ask=None):
    """同一个 Agent 接着问时的短页：只有上回以后新到的消息和眼下的问题。由脚本印，不手摘。"""
    if isinstance(since, Day):
        new = [m for m, _ in g.mail if since.n < m[0] <= day.n]
    else:  # 认事件：那条事件以后写进去的所见。同一日按刻走时用这个
        new = [m for m, (ek, _) in g.mail if ek > since and m[0] <= day.n]
    rows = [g.ok(f"{g.date(Day.of(a))}：{t}", "新到的消息", fr, le) for a, t, fr, le in sorted(new, key=lambda x: x[0])]
    qs = [x for x in (g.ok(q, "眼下问你什么") for q in aslist(ask)) if x]
    return "\n".join([f"今天是{g.date(day)}，你{g.where}。", "", "## 上回以后到你手上的消息"] + [f"- {x}" for x in rows if x] * 1
                     + ([] if any(rows) else ["- 没有。"]) + ["", "## 眼下问你什么"] + [f"- {x}" for x in qs or ["这些日子你打算做什么？"]]
                     + ["", "规矩照旧。没写在前后两页里的事，你不知道。回答仍分四段。"])


def sums():
    """各表与脚本眼下的校验值。开分支时记下，guard.py 拿来比，表改过只提醒。"""
    h = lambda f: hashlib.sha256(f.read_bytes()).hexdigest()[:16]
    return ({f.name: h(f) for f in sorted(DATA.glob("*.json"))},
            {f.name: h(f) for f in sorted(Path(__file__).parent.glob("*.py")) if f.name in ("brief.py", "guard.py", "groups.py", "jinian.py", "geo.py", "climate.py", "season.py", "ledger.py")})


def start(name, root=None, parent=None, fork=None, why=""):
    """开一条分支：建目录，写分支.json。已存在就退回。父分支与分岔事件都给了，就把父线的事件照抄到那一条为止。"""
    root = Path(root) if root else ROOT / "stories" / "推演"
    if not name or name.startswith("/") or ".." in name or "／" in name or " " in name:
        raise SystemExit("分支名写成 正、稿/某某、试/某某，或 父分支~分岔日期~缘由。不带空格，不用全角斜线")
    d = root / name
    if d.exists():
        raise SystemExit(f"[开] {d} 已经在了。分支不许重开，另起一个名字")
    line, old = [], []
    if parent:
        try:
            pb = json.loads((root / parent / "分支.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise SystemExit(f"[开] 父分支 {parent} 读不出")
        line = aslist(pb.get("承自")) + [pb["名"]]
        if fork:
            ev, _ = read_log(root / parent)
            ids = [e.get("id") for e in ev]
            if fork not in ids:
                raise SystemExit(f"[开] 父分支里没有事件 {fork}")
            old = ev[:ids.index(fork) + 1]
    elif fork:
        raise SystemExit("[开] 写了分岔事件，要同时写 --父")
    tables, scripts = sums()
    kind = "试跑" if name.startswith("试/") else "草稿"
    d.mkdir(parents=True)
    for sub in ("问答", "快照", "小档"):
        (d / sub).mkdir()
    branch = {"名": name, "父分支": parent, "承自": line, "分岔事件": fork, "身份": kind,
              "标记": "非正史试跑，结果不进任何人物的记忆" if kind == "试跑" else "草稿，等作者看。正史只有作者能标",
              "缘由": why, "缘由所知": [], "开局与各表校验值": tables, "脚本版本": scripts, "作者点头日": None}
    (d / "分支.json").write_text(json.dumps(branch, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (d / "事件.jsonl").write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in old), encoding="utf-8")
    return d


def digest(e):
    return hashlib.sha256(json.dumps(e, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def issued(w, p, day, log, events, text, cont, verdict=None, page=None):
    """把要发的这一页存进问答/，记下它依据的事件摘要。guard.py 凭这个查事件发出后有没有被原地改。"""
    if not log:
        raise SystemExit("--发 要带 --记录")
    pid = p["id"]
    used = {e["id"]: digest(e) for e in events if isinstance(e, dict) and e.get("id") and
            (pid in aslist(e.get("在场")) or any(isinstance(s, dict) and pid in aslist(s.get("谁")) for s in aslist(e.get("所见"))))}
    d = Path(log) / "问答"
    d.mkdir(exist_ok=True)
    n = len([f for f in d.iterdir() if pid in f.name and f.name.endswith("提示.txt")]) + 1
    name = f"{day.code()}-{pid}-第{n}回-提示.txt"
    (d / name).write_text(text + "\n", encoding="utf-8")
    if verdict is not None:  # 审读人的答复一并存。给的是文件就抄文件
        v = Path(verdict).read_text(encoding="utf-8") if len(verdict) < 300 and Path(verdict).is_file() else verdict
        (d / name.replace("提示.txt", "审读.txt")).write_text(v.rstrip() + "\n", encoding="utf-8")
    if page:
        (d / name.replace("提示.txt", "审读页.txt")).write_text(page + "\n", encoding="utf-8")
    with (d / "发出.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"人": pid, "日": day.code(), "第几回": n, "文件": name, "事件摘要": used}, ensure_ascii=False) + "\n")
    print(f"[发] 已存 问答/{name}。审读与回信照 第{n}回 起名。它依据的 {len(used)} 条事件从此只能更正", file=sys.stderr)
    return text


def receive(log, who, src, model):
    """把角色的回信原文存进问答/，接在他最近一回提示后头，首行记模型。"""
    d = Path(log) / "问答"
    mine = sorted(f.name for f in d.iterdir() if who in f.name and f.name.endswith("提示.txt")) if d.is_dir() else []
    todo = [n for n in mine if not (d / n.replace("提示.txt", "回信.txt")).exists()]
    if not todo:
        raise SystemExit(f"[收] {who} 没有发出而未收回信的提示。先 --发")
    if not model:
        raise SystemExit("[收] 带上 --模型：这封回信是哪个模型答的")
    body = sys.stdin.read() if src == "-" else Path(src).read_text(encoding="utf-8")
    if not body.strip():
        raise SystemExit("[收] 回信是空的")
    out = d / todo[0].replace("提示.txt", "回信.txt")
    out.write_text(f"模型：{model}\n{body.rstrip()}\n", encoding="utf-8")
    return out


def attend(w, gid, when, log=None, city="zhong-cheng", by="良马"):
    """合议的往返：常住地不在会场的席位，会前一日到，会后次日回。印出可贴进事件的「移动」。"""
    import guard
    day = Day(when)
    seats = w.groups.expand([gid], day.code()) if w.groups else None
    ids = sorted(getattr(seats, "people", None) or ())
    facts = {}
    if log:
        ev, br = read_log(log)
        facts = guard.check(w, ev, br, upto=day.n - 1)[1]
    go, back, stay = [], [], []
    for pid in ids:
        p = w.people.get(pid)
        home = p and ((facts.get("所在") or {}).get(pid) or p.get("所在"))
        if not p or home == city:
            stay.append(pid)
            continue
        start = next((n for n in range(day.n - 2, day.n - 120, -1) if (guard.travel(w, home, city, by, n) or 999) + n <= day.n - 1), None)
        if start is None:
            raise SystemExit(f"[赴会] {pid} 从 {home} 赶不到")
        go.append({"谁": pid, "从": home, "到": city, "动身": Day.of(start).code(), "到日": Day.of(day.n - 1).code(), "走": by})
        t = guard.travel(w, city, home, by, day.n + 1)
        back.append({"谁": pid, "从": city, "到": home, "动身": Day.of(day.n + 1).code(), "到日": Day.of(day.n + 1 + t).code(), "走": by})
    trips = [{"谁": a["谁"], "从": a["从"], "到": city, "起": a["动身"], "会": day.code(), "止": b["到日"], "走": by} for a, b in zip(go, back)]
    return {"会": gid, "日": day.code(), "本地席位": stay, "往返": trips, "去": go, "回": back,
            "往返用法": "例行的会：把几场会的「往返」并成一条事件的「往返」栏，一季一条。起到止这几日人算在会场",
            "用法": "「去」按动身日分开，各贴进当日一条事件的「移动」；「回」贴进会后次日的事件。有人不去、迟到，照他的回信改"}


def books(log, season, when, road=None):
    """结账以后：把季末状态里城议看得到的几项抄进状态.json「公账」，并把粮、银、砖、人四账并排印出来核。"""
    day = Day(when)
    st = json.loads(Path(season).read_text(encoding="utf-8"))
    f = Path(log) / "状态.json"
    try:
        cur = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cur = {}
    Y = json.loads((DATA / "营造.json").read_text(encoding="utf-8"))
    full = sum(x.get("尚欠砖", 0) for x in aslist(Y.get("城段")) if isinstance(x, dict))
    wall0 = (st.get("砖") or {}).get("年初在墙")
    stock = sum(((st.get("砖") or {}).get("存") or {}).values())
    wall = sum(((st.get("砖") or {}).get("在墙") or {}).values())
    ag = st.get("银_万两") or {}
    rows = [("存砖", f"{stock:,.0f} 块"), ("存粮", f"{st.get('粮_万石', 0):.1f} 万石"),
            ("欠饷", f"{ag.get('欠饷', 0):.1f} 万两，旧欠夫钱 {ag.get('旧欠夫钱', 0):.1f} 万两"),
            ("旧欠", f"{sum((ag.get('各国旧欠') or {}).values()):,.0f} 万两")]
    cur["时"] = day.code()
    cur["公账"] = [{"组": "城议公账", "项": k, "值": v, "日": day.code(), "知情": ["cheng-yi", "zhang-fang"], "出自事件": "季账"} for k, v in rows]
    ev, _ = read_log(log)
    dead = sum(len(aslist(e.get("亡"))) for e in ev if isinstance(e, dict))
    lost = sum(x.get("人", 0) for e in ev if isinstance(e, dict) for x in aslist(e.get("人口")) if isinstance(x, dict))
    cur["四账"] = {"粮_万石": st.get("粮_万石"), "银_万两": {k: ag.get(k) for k in ("现银", "债", "欠饷", "旧欠夫钱")} | ({} if road is None else {"在途": road}),
                 "砖": {"存": stock, "在墙": round(wall), "年初在墙": wall0},
                 "人": {k: round(v) for k, v in (st.get("人") or {}).items() if isinstance(v, (int, float))} | {"事件里有名的亡": dead}}
    if st.get("停"):
        cur["停"] = st["停"]
    tmp = f.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(cur, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tmp.replace(f)
    return cur["四账"]


PROVES = ("消息", "行动", "冲突", "战斗", "谈判", "险情", "表决", "批文", "账", "收到", "疾病")   # 来去、路上死、银处置能凭的事件
COUNTS = ("账", "行动")                               # 元日前已在的人，点数能凭的事件


HURT = re.compile(r"死|亡|伤|毙|殁|坏墙|墙坏|毁墙")
UNHURT = re.compile(r"(?:没有|没|无|未)[^，。；、]{0,4}(?:死伤|伤亡|死|亡|伤|坏墙)")


def bloody(e):
    """一条冲突有没有死伤或坏墙。先看栏，再看字。"""
    text = "，".join([str(e.get("世界事实") or "")] + [str(a.get("做了") or "") for a in aslist(e.get("行动")) if isinstance(a, dict)])
    return bool(e.get("亡") or e.get("人口") or HURT.search(UNHURT.sub("", text)))


def gist(e):
    """一条事件里会进账的内容。谁知道、几时补写的，不算。"""
    return hashlib.sha256(json.dumps({k: v for k, v in e.items() if k not in ("id", "更正", "补记", "所见", "分支", "序")}, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]


def lapsed(vouch, full, tag):
    """历季已入账的凭据，如今还是不是原来那件事。返回要重结的几句。"""
    import season
    out = []
    for v in vouch:
        new = season.heir(full, v["号"])
        if new and gist(full[new]) == v["摘要"]:
            continue
        out.append(f"{v['季']} {v['项']}，凭的 {v['号']} " + ("不在册了" if not new else "被原地改过" if new == v["号"] else f"已由 {new} 更正，内容不同") + f"。从 {v['季']} 重结")
    return out


def unwritten(book, ws2, used, end):
    """册里准过的事、打过的仗，决定里没有写到的。返回处置的键。"""
    import season
    rows = [x for v in ws2["准许"].values() for x in v]
    where = lambda r: r["段"] if "段" in r else f"{r.get('从')}>{r.get('到')}"
    keys = []
    for i, e in book.items():
        if not -30 * 360 <= season.stamp(e["时"]) <= end:
            continue
        if i not in used and (e.get("类") == "战斗" or e.get("类") == "冲突" and bloody(e)):
            keys.append(f"册/{i}/{e['类']}")
        for r in aslist(e.get("准")):
            if r.get("过") is not True or i in used and r.get("谁准") == "san-shu":
                continue
            if not any(x["凭"] == i and all(x.get(c) == r.get(c) for c in ("项", "段", "从", "到")) and x.get("期", 1) == r.get("期", 1) and ("块" in x) == (r["谁准"] == "cheng-yi") for x in rows):
                keys.append(f"册/{i}/{r['谁准']}·{r['项']}·{where(r)}")
    return keys


def close_season(plan_file, wall_file, realm_file, out, log=None):
    """一条命令结一季。人与银只在动身那头写，realm.join 结完各方，把到长城的交给 season.py。
    有「须点头」而没点头的、册里有而单子没写的，不存；断粮的，存下并叫停。"""
    import realm, season
    plan = json.loads(Path(plan_file).read_text(encoding="utf-8"))
    ws = json.loads(Path(wall_file).read_text(encoding="utf-8"))
    rs = json.loads(Path(realm_file).read_text(encoding="utf-8"))
    if (ws.get("T"), ws.get("季")) != (rs.get("T"), rs.get("季")):
        raise SystemExit(f"[结季] 两边不是同一季：长城 {ws.get('T')}{ws.get('季')}，别国 {rs.get('T')}{rs.get('季')}")
    out = Path(out)
    link, chain = (Path(log) if log else out) / "链.json", {}
    if link.exists():
        chain = json.loads(link.read_text(encoding="utf-8"))
    order = [f"T{t}{q}" for t in (ws["T"] - 1, ws["T"]) for q in season.SEASON]
    last = order[order.index(f"T{ws['T']}{ws['季']}") - 1]
    if ws.get("账号") != rs.get("账号"):
        raise SystemExit(f"[结季] 长城与别国的快照不是同一回结出来的：账号 {ws.get('账号') or '无'}、{rs.get('账号') or '无'}")
    if chain and (chain.get(last) or {}).get("号") != ws.get("账号"):
        raise SystemExit(f"[结季] 这份快照已经作废。{last} 眼下的账号是 {(chain.get(last) or {}).get('号') or '无（前面重结过，它要跟着重结）'}，给的是 {ws.get('账号') or '无'}。照顺序用新结出来的季末状态")
    owed = [k for k in alarms(out, last) if not str(handled(out, log).get(k, "")).strip()]
    if owed:
        raise SystemExit(f"[结季] 不给开。上一季触了线、有人该报的事还没有写处置，在 {handled(out, log, True)} 里逐条写一句（谁知道了、打算怎样）：\n  " + with_old(handled(out, log), owed))
    moves, tag = aslist(plan.get("来去")), f"T{ws['T']}{ws['季']}"
    vouch, full = list(rs.get("凭据") or []), season.book_of(log) if log else None
    if log:
        if "凭据" not in rs and tag != "T-30春":
            raise SystemExit("[结季] 状态里没有记历季凭了哪些事件，回查不了。从元日的状态起重结各季")
        odd = lapsed(vouch, full, tag)
        if odd:
            raise SystemExit("[结季] 不给结。已经入账的事，所凭的事件后来改了：\n  " + "\n  ".join(odd) + "\n改那一季的决定，从最早那一季起依次重结")
    unsure, by = [], (plan.get("临急") or {}).get("三署") if isinstance(plan.get("临急"), dict) else None
    if log and by:  # 临急三署的人，照人物档核。查不到的只提醒
        import guard
        w = World()
        adopt(w, log)
        ev, br = read_log(log)
        wrong, unsure = guard.check(w, ev, br)[1]["三署"].get(by, ([], []))
        if wrong:
            raise SystemExit(f"[结季] 不给结。临急三署凭的 {by}：\n  " + "\n  ".join(wrong))
    if log:  # 来去与银处置的「凭」查事件册：不在册、已更正、日子晚于所凭之事的，退出
        ev, _ = read_log(log)
        gone = {e.get("更正") for e in ev if isinstance(e, dict)}
        book = {e.get("id"): Day(str(e.get("时", "")).split("至")[0]).n for e in ev if isinstance(e, dict) and e.get("id") not in gone}
        kinds = {e.get("id"): e.get("类") for e in ev if isinstance(e, dict)}
        t0 = Day(f"T{ws['T']:+d}.{season.SEASON.index(ws['季']) * 3 + 1}.1").n
        rows = [(f"来去「{x.get('名')}」", x, x.get("动身") or x.get("日") or x.get("到日")) for x in moves if isinstance(x, dict)]
        rows += [(f"{i} 的银处置「{x.get('名')}」", x, None) for i, p in (plan.get("各方") or {}).items() if isinstance(p, dict) for x in aslist(p.get("银处置")) if isinstance(x, dict)]
        rows += [(f"{i} 的出川减", p["出川减"], None) for i, p in (plan.get("各方") or {}).items() if isinstance(p, dict) and isinstance(p.get("出川减"), dict)]
        rows += [(f"{i} 的{k}「{x.get('名')}」", x, x.get("起运")) for i, p in (plan.get("各方") or {}).items() if isinstance(p, dict) for k in ("补米", "买粮", "卖粮", "粮处置", "另支") for x in aslist(p.get(k)) if isinstance(x, dict) and "凭" in x]
        rows += [(f"长城的另支「{x.get('名')}」", x, x.get("起运")) for x in aslist(plan.get("另支")) if isinstance(x, dict) and "凭" in x]
        wrong = []
        for what, x, when in rows:
            if x.get("凭") not in book:
                wrong.append(f"{what} 凭的 {x.get('凭') or '空'} 不在册，或已更正")
                continue
            if x.get("注"):                          # 元日前已在的人，凭当季点数的事件
                if kinds[x["凭"]] not in COUNTS or not t0 <= book[x["凭"]] < t0 + 90:
                    wrong.append(f"{what} 注「元日前已在」，凭的要是本季点数的事件，类 {'、'.join(COUNTS)}；{x['凭']} 是 {Day.of(book[x['凭']]).code()} 的「{kinds[x['凭']]}」")
                continue
            if kinds[x["凭"]] not in PROVES:
                wrong.append(f"{what} 凭的 {x['凭']} 是「{kinds[x['凭']]}」，说明不了这件事。只认 {'、'.join(PROVES)}")
                continue
            try:
                n = Day(when).n if when else t0 + 89
            except (ValueError, TypeError):
                n = t0 + 89
            if book[x["凭"]] > n:
                wrong.append(f"{what} 凭的 {x['凭']} 在 {Day.of(book[x['凭']]).code()}，晚于它凭的这件事")
        if wrong:
            raise SystemExit("[结季] 没有存。凭据对不上事件册：\n  " + "\n  ".join(wrong))
    now = ws["T"] * 360 + season.SEASON.index(ws["季"]) * 90
    fights, sos = aslist(plan.pop("战", None)), plan.get("临急") or {}
    if fights and not {"敌损", "战死", "伤退"} & set(plan):
        raise SystemExit("[结季] 写了「战」，敌损、战死、伤退一栏都没有。只填战事另添的数，平年那份脚本加；没有另添也写 0")
    if fights and "敌损" not in plan:
        unsure.append("写了「战」，「敌损」没有填，在墙的砖只算了平年那份损耗。战事另添多少照填，没有就写 0")
    for x in fights if log else ():
        if x not in full or full[x].get("类") not in ("战斗", "冲突") or not now <= season.stamp(full[x]["时"]) < now + 90:
            raise SystemExit(f"[结季] 「战」里的 {x} 不是这一季在册的战斗或冲突")
    if log:                                           # 这一季凭了哪些事件，连内容一起记进状态，往后各季回查
        cite = [(what, x["凭"]) for what, x, _ in rows] + [("战", x) for x in fights]
        cite += [("兽潮", plan["兽潮"]["凭"])] if isinstance(plan.get("兽潮"), dict) and "凭" in plan["兽潮"] else []
        cite += [(f"临急·{k}", sos[k]) for k in ("凭", "三署") if isinstance(sos, dict) and k in sos]
        vouch += [{"季": tag, "项": what, "号": x, "摘要": gist(full[x])} for what, x in cite if x in full]
    used = {season.heir(full, v["号"]) for v in vouch if v["项"] in ("战", "临急·三署")} if log else set()
    rs2, rb, ws2, wb, linked = realm.join(rs, ws, plan, full)
    if wb.get("须点头"):
        raise SystemExit("[结季] 没有存。这一季的决定里有要人点头而没点头的事：\n  " + "\n  ".join(wb["须点头"]) +
                         "\n「朝廷准」「城议准」逐项列（准什么、多少、凭哪条事件号），或把那一栏撤掉再结")
    tag = f"T{ws['T']}{ws['季']}"
    if log:
        rs2["凭据"] = vouch
    mark = hashlib.sha256(json.dumps([ws2, rs2], ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]
    at = lambda k: (int(k[1:-1]), season.SEASON.index(k[-1]))
    again = bool(chain.get(tag)) and chain[tag].get("号") != mark
    stale = sorted((k for k in chain if at(k) > at(tag)), key=at) if again else []
    listed = unwritten(full, ws2, used, now + 89) if log else []
    if again:                                         # 重结。这一季与往后各季认过的「册里有、单子没有」，要重认
        gone = {x for k in [tag, *stale] for x in chain[k].pop("册", [])}
        if renote(handled(out, log, True), lambda k: k in gone) or gone:
            link.write_text(json.dumps(chain, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if log:
        miss = [k for k in listed if not str(handled(out, log).get(k, "")).strip()]
        if miss:
            raise SystemExit(f"[结季] 没有存。册里有、单子没有。漏了就补进决定（战斗把事件号写进「战」），本来就不该进账的在 {handled(out, log, True)} 里照键写一句缘故：\n  " + with_old(handled(out, log), miss))
    out.mkdir(parents=True, exist_ok=True)
    redo = renote(handled(out, log, True), lambda k: any(k.startswith(x + "/") for x in [tag, *stale])) if again else []
    ws2["账号"] = rs2["账号"] = mark
    for k in stale:                                   # 前一季重结，后面各季的快照作废
        chain.pop(k)
        for old in out.glob(f"{k}-*.json"):
            old.replace(old.with_name("作废-" + old.name))
    for name, data in ((f"{tag}-长城季末.json", ws2), (f"{tag}-长城单子.json", wb), (f"{tag}-各方季末.json", rs2), (f"{tag}-各方单子.json", rb), (f"{tag}-接过去的.json", linked)):
        (out / name).write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    chain[tag] = {"号": mark, "前": ws.get("账号"), "册": listed}
    link.write_text(json.dumps(chain, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    end = Day(f"T{ws['T']:+d}.{(season.SEASON.index(ws['季']) + 1) * 3}.30")
    four = books(log, out / f"{tag}-长城季末.json", end.code(), sum(x["万两"] for x in rs2["银在途"] if x["到"] == realm.WALL)) if log else None
    hot = alarms(out, tag)
    return {"触线": rb.get("触线") or {}, "季": tag, "年景": rb["年景"], "触线与该报的": hot or "没有",
            "处置": f"上面每条在 {handled(out, log, True)} 里写一句，键照抄。没写完，下一季 --结季 不给开" if hot else "不用写",
            "作废的快照": stale or "没有", "要重认的处置": redo or "没有", "停": ws2.get("停"), "在途的人": [{k: x[k] for k in ("名", "从", "到", "口", "走", "动身", "到日")} for x in rb["在途的人"]], "在途的银": rb.get("在途的银") or [], "在途的粮": rb.get("在途的粮") or [], "提醒": unsure + (rb.get("提醒") or []), "各方提醒": {w: v["提醒"] for w, v in rb["各方"].items() if v.get("提醒")} or "没有", "长城记": wb.get("记"), "接给长城的": linked,
            "四账": four, "存在": str(out), "下一步": "停了就停那一支去处置；没停就跑 guard.py --无主"}


def handled(out, log, name=False):
    f = (Path(log) if log else Path(out)) / "处置.json"
    if name:
        return str(f)
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def tenths(x):
    """0.5 写成五成，0.45 写成四成半。"""
    n = round(x * 20 + 1e-9)
    return "不到半成" if n < 1 else "十成" if n >= 20 else ("" if n < 2 else "零一二三四五六七八九"[n // 2] + "成") + ("半" if n % 2 else "") + ("成" if n == 1 else "")


def renote(path, keys):
    """重结以后，旧的处置句子挪到「旧/」名下，等人重认。返回挪了哪几条。"""
    try:
        told = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    moved = [k for k in told if not k.startswith("旧/") and keys(k)]
    if moved:
        told = {("旧/" + k if k in moved else k): v for k, v in told.items() if "旧/" + k not in told or k in moved}
        Path(path).write_text(json.dumps(told, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return moved


def with_old(told, keys):
    return "\n  ".join(k + (f"　（重结以前写的是：{told['旧/' + k]}。认就照抄一遍）" if "旧/" + k in told else "") for k in keys)


def alarms(out, tag):
    """某一季存下的两张单子里触了的线、该报的事。键是「季/方/事」。"""
    keys = []
    try:
        wb = json.loads((Path(out) / f"{tag}-长城单子.json").read_text(encoding="utf-8"))
        rb = json.loads((Path(out) / f"{tag}-各方单子.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return keys
    keys += [f"{tag}/chang-cheng/{x}" for x in aslist(wb.get("触线"))]
    keys += [f"{tag}/{i}/{x}" for i, v in (rb.get("别方触线") or {}).items() for x in v]
    for i, v in (rb.get("各方") or {}).items():
        if isinstance(v, dict):
            keys += [f"{tag}/{i}/{x}" for x in aslist(v.get("线"))]
            keys += [f"{tag}/{i}/该报：{r.get('批')}" + (f"吃到{tenths(r['吃到几成'])}" if "吃到几成" in r else f"差 {r.get('差_万两')} 万两") for r in aslist(v.get("报")) if isinstance(r, dict)]
    return keys


def adopt(w, folder):
    """分支目录里 小档/*.json 的人并进人物表，只在这条分支里算数。六栏照手册，另要 id、姓名、所在、势力。"""
    try:  # 名册：只以职名发信的无名差官。不立人物，只记他在哪、属谁
        w.roster = json.loads((Path(folder) / "名册.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        w.roster = {}
    d = Path(folder) / "小档"
    for f in sorted(d.glob("*.json")) if d.is_dir() else ():
        try:
            x = json.loads(f.read_text(encoding="utf-8"))
            assert isinstance(x, dict) and x.get("id") and x.get("姓名") and x.get("所在") in w.places
        except (OSError, ValueError, AssertionError):
            raise SystemExit(f"[小档] {f.name} 读不出，或缺 id、姓名、在册的所在")
        if x["id"] in w.people and not w.people[x["id"]].get("小档"):
            raise SystemExit(f"[小档] {x['id']} 在人物表里已有档，不许另立")
        age = x.get("年纪")
        w.people[x["id"]] = {
            "id": x["id"], "姓名": x["姓名"], "性别": x.get("性别"), "族": x.get("族"), "所在": x["所在"], "势力": x.get("势力"),
            "生年_T": START_T - age if isinstance(age, int) else None, "出身": x.get("身份", ""),
            "目标": x.get("想要"), "恐惧": x.get("怕"), "欠": x.get("欠"), "劝得动你的": x.get("谁劝得动他"),
            "知道": [k if isinstance(k, dict) else {"事": str(k), "来源": "平日所见"} for k in aslist(x.get("知道什么"))],
            "说话": {"样子": x.get("说话的样子", "")}, "修为": {"体系": x.get("体系"), "境": x.get("境"), "仅裁定者": True},
            "关系": [], "秘密": [], "小档": True}


def prompt(w, p, sec, day, g, ask=None):
    T = w.d["推演模板"].get("角色提示") or {}
    S = dict(sec)
    j = lambda *ks: "\n".join(f"- {x}" for k in ks for x in S.get(k, [])) or "- 没有。"
    who = S.get("你是谁") or [""]
    fill = {"姓名": p.get("姓名"), "身份一句": who[0], "日期": g.date(day), "所在": who[1].split("，")[0] if len(who) > 1 else "",
            "处境": "\n".join(f"- {x}" for x in who[2:] + S.get("处境", [])) or "- 没有。", "所知": j("你知道的事", "记得的旧事"),
            "消息": j("天时", "到手的消息"), "自己": j("你自己做过的事"), "日子": j("约好的日子"), "关系": j("认得的人"), "说话": j("说话的样子"),
            "能做": "\n".join(f"- {x}" for x in aslist(T.get("能做"))), "规矩": "\n".join(f"- {x}" for x in aslist(T.get("规矩")))}
    fill["眼下"] = "\n".join(f"- {x}" for x in (g.ok(q, "眼下问你什么") for q in aslist(ask)) if x) or "- 没有特别要问的。这些日子你打算做什么？"
    text = ("\n\n".join(str(b) for b in aslist(T.get("骨架"))) or "{所知}").format(**fill)
    bad = [l for l in text.splitlines() if l and g.why(l, tuple(w.secrets), True)]
    if bad:
        raise SystemExit(f"[拦下] 提示骨架本身越权：{g.why(bad[0], tuple(w.secrets), True)}")
    return text


def review(w, p, text, g, events=(), day=None):
    """给只读审读人的一页：此人不该知道的秘密、本分支里与他有关的实情，加这份简报。审读人不参与裁定。"""
    hinted = {k.get("秘密") for k in aslist(p.get("知道")) if isinstance(k, dict) and k.get("秘密")} | {sid for sid in w.secrets if w.holds(p, sid)}
    hidden = [f"- {s['事'] or '有人说起：' + '、'.join(s['关键词'][:3])}" for s in w.limited if not (g.ids & set(s["知情"])) and s.get("id") not in hinted]
    pid, name = p["id"], p.get("姓名") or ""
    void = {e.get("更正") for e in events if isinstance(e, dict)}
    for e in events:
        if not isinstance(e, dict) or e.get("id") in void or not e.get("世界事实"):
            continue
        try:
            if day is not None and Day(str(e.get("时", "")).split("至")[0]).n > day.n:
                continue
        except ValueError:
            continue
        seen = [s for s in aslist(e.get("所见")) if isinstance(s, dict)]
        near = (pid in aslist(e.get("在场")) or any(pid in aslist(s.get("谁")) or pid in aslist(s.get("发出")) for s in seen)
                or any(isinstance(a, dict) and a.get("谁") == pid for a in aslist(e.get("行动"))) or (name and name in str(e["世界事实"])))
        if near:
            math = flat((e.get("裁定") or {}).get("算式") or "")
            hidden.append(f"- 实情（他只该知道简报里写给他的那个说法）：{e['世界事实']}" + (f" 算法：{math}" if math else ""))
    return ("你是审读人，只读，不参与裁定。下面第一段是这位收信人不该知道的事，第二段是要发给他的简报。\n"
            "逐句看简报：哪一句会让他知道或猜到第一段里的事，或者知道往后的年景、别人的心思、只有上帝视角才有的数。\n"
            "只答两样：有问题的原句和它碰到的是哪件事；没有就答「无」。不要改写简报，不要补充世界的事。\n"
            "先答一句：除了这一页，你还知道这个世界的什么。知道就写出来，裁定者要换人。\n\n"
            "## 他不该知道的\n" + "\n".join(hidden) + "\n- 往后各年的水位、收成、天气，谁会死，谁会赢\n- 修为的份数与能量的数\n\n## 要发的简报\n" + text)


def dossier(w, gid, day, log=None):
    """合议前发给在场者的公开卷宗。只印公开的与这个群体知情的公账，不靠手抄。"""
    who = {gid}
    pseudo = {"id": gid, "势力": gid}
    g = Gate(w, pseudo, day, None)
    g.ids |= who
    rows = []
    for x in aslist((w.d.get("开局") or {}).get("快照")):
        if isinstance(x, dict) and allowed(x.get("知情"), who) and x.get("值") is not None:
            t = x.get("正文") or {}
            v = x["值"]
            said = None
            if isinstance(v, (int, float)) and t.get("句"):
                try:
                    said = t["句"].format(f"{v / (t.get('除') or 1):,.{int(t.get('位') or 0)}f}")
                except (ValueError, IndexError, KeyError, TypeError):
                    said = None
            if said:
                nd = 0
                rows.append((x.get("组", ""), said + (f" {x['单位']}" if t.get("除", 1) == 1 and x.get("单位") and x["单位"] not in t["句"] else "")))
            else:
                rows.append((x.get("组", ""), f"{x.get('项', '')}：{v:,} {x.get('单位', '')}" if isinstance(v, (int, float)) else f"{x.get('项', '')}：{v}"))
    Y = w.d.get("营造") or {}
    book = [(k, v) for k, v in Y.items() if k.endswith("公账") and isinstance(v, dict)
            and allowed((v.get("知情") or {}).get("项") if isinstance(v.get("知情"), dict) else v.get("知情"), who)]
    if book:  # 这个群体有自己的公账，卷宗直接取它
        rows = []
        for k, v in book:
            for x in aslist(v.get("项")):
                if isinstance(x, dict) and x.get("名"):
                    part = f"，其中 {flat(x['其中'])}" if x.get("其中") else ""
                    rows.append((k, f"{x['名']}：{flat(x.get('数'))} {x.get('单位', '')}{part}（{x.get('谁报', '')}，{x.get('多久', '')}报一回）", x["名"]))
    for k, know in (Y.get("知情表") or {}).items() if not book else ():
        if gid in aslist(know) and Y.get(k) not in (None, "", [], {}):
            rows.append(("营造", f"{k}：{flat({a: b for a, b in Y[k].items() if a not in ('知情', '说明', '算法')} if isinstance(Y[k], dict) else Y[k])}"))
    if log:
        try:
            st = json.loads((Path(log) / "状态.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            st = {}
        for x in aslist(st.get("公账")):
            if not (isinstance(x, dict) and allowed(x.get("知情"), who)):
                continue
            try:
                at = Day(x.get("日") or st.get("时"))
                at = "" if at.n > day.n else at.told(None, w.jinian.say(at.T, day.T, ids={gid, "chang-cheng"} if gid == "cheng-yi" else {gid})) + "报"
            except Exception:
                at = ""
            if at == "":
                continue  # 没有日子，或日子在会期以后的，不印
            item = str(x.get("项", ""))
            new = f"{item}：{x.get('值', '')}（{at}）"
            old = next((i for i, r in enumerate(rows) if len(r) > 2 and item.startswith(r[2])), None)
            if old is None:
                rows.append((x.get("组", "眼下"), new))
            else:  # 新数替旧数，旧的缩在后头注明日子
                rows[old] = (rows[old][0], f"{new}。旧数：{rows[old][1].split('（')[0].split('：', 1)[-1].strip()}，启动时报", rows[old][2])
    def find_name(o):
        if isinstance(o, dict):
            if o.get("id") == gid and o.get("名"):
                return o["名"]
            o = list(o.values())
        return next((n for n in (find_name(x) for x in o) if n), None) if isinstance(o, list) else None
    try:
        year = w.jinian.say(day.T, day.T, ids={gid, "chang-cheng"} if gid == "cheng-yi" else {gid})
    except Exception:
        year = None
    L = [f"# 公开卷宗　{w.name(gid) or find_name(w.d.get('群体')) or gid}　{day.told(None, year) if year else day.told()}", "", "会上人人看得到的数。开局时的底，加记录里改过的。没写在这里的数，会上没有人拿得出来。"]
    last = None
    for grp, text, *_ in rows:
        text = g.ok(text, "卷宗")
        if text:
            if grp != last:
                L.append(f"\n## {grp}")
                last = grp
            L.append(f"- {text}")
    for where, why, x in g.blocked:
        print(f"[拦下] 卷宗：{why}", file=sys.stderr)
    return "\n".join(L)


def _face(seed):
    return int.from_bytes(hashlib.sha256(seed.encode("utf-8")).digest()[:8], "big") / 2 ** 64


def roll(seed, rate):
    if "／" in seed or " " in seed:
        raise SystemExit("种子串只用半角斜线，不带空格")
    face = _face(seed)
    return {"种子串": seed, "率": rate, "面": round(face, 4), "结果": "成" if face < rate else "不成", "谁掷": "裁定者"}


def roll_int(seed, lo, hi):
    """掷数目：从先写好的区间里取一个整数，两头都取得到。"""
    if lo > hi:
        raise SystemExit("区间写反了")
    r = roll(seed, 1.0)
    return {"种子串": seed, "区间": [lo, hi], "面": r["面"], "结果": lo + min(int(_face(seed) * (hi - lo + 1)), hi - lo), "谁掷": "裁定者"}


def roll_tier(seed, tiers):
    """掷分档：各档写成 [名, 份数]，份数是整数。面落在哪一档的累计份数里就是哪一档。"""
    if not tiers or any(not (isinstance(n, int) and n >= 0) for _, n in tiers) or sum(n for _, n in tiers) <= 0:
        raise SystemExit("分档写成 轻60,重30,危7,死3 这样，份数用整数")
    x, acc = _face(seed) * sum(n for _, n in tiers), 0
    for name, n in tiers:
        acc += n
        if x < acc:
            break
    return {"种子串": seed, "档": [[a, b] for a, b in tiers], "面": round(_face(seed), 4), "结果": name, "谁掷": "裁定者"}


def link(prev, rec):
    """骰记录的链：上一条的链接上这一条的内容。手改任何一栏，后头的链都对不上。"""
    body = json.dumps({k: v for k, v in rec.items() if k != "链"}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256((str(prev) + body).encode("utf-8")).hexdigest()[:16]


def read_dice(folder):
    f = Path(folder) / "骰子.jsonl"
    out = []
    if f.exists():
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip():
                try:
                    out.append(json.loads(line))
                except ValueError:
                    raise SystemExit(f"[记录] 骰子.jsonl 第 {i} 行读不出")
    return out


def next_seed(folder, day=None):
    """--掷 下一条：种子串取这条分支下一个事件号，同一号掷第几回接着数。印出事件号，写事件时照用。"""
    ev, branch = read_log(folder)
    ids = [e["id"] for e in ev if isinstance(e, dict) and e.get("id")]
    m = re.fullmatch(r"(.*-T[-+]\d+-)(\d{4})", ids[-1]) if ids else None
    if ids and not m:
        raise SystemExit("[掷] 上一条事件的号不是「分支-T年-四位序号」，自己写种子串")
    year = Day(day).code().split(".")[0] if day else None
    if m and (not year or m[1].endswith(f"-{year}-")):
        i = f"{m[1]}{int(m[2]) + 1:04d}"
    else:
        i = f"{branch['名']}-{year or 'T-30'}-0001"
    done = sum(1 for r in read_dice(folder) if str(r.get("种子串", "")).startswith(f"{branch['名']}/{i}/"))
    print(f"[掷] 这一掷记在事件 {i} 名下，写事件时用这个 id", file=sys.stderr)
    return f"{branch['名']}/{i}/{done + 1}"


def register(folder, rec, ask, why):
    """把一掷记进分支的骰子.jsonl。问的是什么、算式与依据要先写，种子串不许重用。"""
    _, branch = read_log(folder)
    if not (ask and why):
        raise SystemExit("记进骰子文件要带 --问 与 --算式：先写问的是什么、率或区间从哪来，再掷")
    old = read_dice(folder)
    if any(r.get("种子串") == rec["种子串"] for r in old):
        raise SystemExit("这个种子串掷过了。结果在骰子.jsonl 里，不许重掷")
    rec = {"id": rec["种子串"], "问": ask, "算式": why, **rec}
    rec["链"] = link(old[-1].get("链") if old else branch["名"], rec)
    with (Path(folder) / "骰子.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def run(w, who, when, log=None, since=None, common=False, as_prompt=False, strict=False, as_review=False, ask=None, cont=None, issue=False, verdict=None, ready=False):
    day = Day(when)
    if day.T < START_T:
        raise SystemExit("沙盘从 T-30.1.1 起，更早的日子没有简报")
    if who in w.unborn:
        raise SystemExit(f"{who} 列在「尚未出生」，没有简报")
    if log:
        adopt(w, log)
    p = w.find(who)
    if not p:
        raise SystemExit(f"没有这个人：{who}。用 --列 查 id；新冒出来的人先在分支目录的 小档/ 里立档")
    if p.get("薄档"):
        raise SystemExit(f"{p.get('姓名')} 只有薄档。先补小档再问，见裁定手册第三节")
    if isinstance(p.get("生年_T"), int) and day.T < p["生年_T"]:
        raise SystemExit(f"{p.get('姓名')} 这一年还没有出生")
    events, facts = [], {}
    if log:
        import guard
        events, branch = read_log(log)
        bad, facts = guard.check(w, events, branch, upto=day.n)
        bad = bad + guard.dice(log, events, branch) + guard.frozen(log, events)
        facts["分支"] = branch
        try:
            facts["状态"] = json.loads((Path(log) / "状态.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            facts["状态"] = {}
        if bad:
            for tag, why in bad[:12]:
                print(f"[记录不合] {tag}：{why}", file=sys.stderr)
            raise SystemExit(f"记录有 {len(bad)} 处不合，简报不出。先跑 guard.py 改好")
        dead = (facts.get("亡") or {}).get(p["id"])
        if dead is not None and dead <= day.n:
            raise SystemExit(f"{p.get('姓名')} 已故，不发简报")
    sec, g = build(w, p, day, events, facts, common)
    text = prompt(w, p, sec, day, g, ask) if as_prompt or as_review else render(sec, day, g)
    if cont:
        g.blocked = []
        hit = [k for k, e in enumerate(events) if isinstance(e, dict) and e.get("id") and (e["id"] == cont or str(e["id"]).endswith("-" + cont.lstrip("#")))]
        try:
            since = hit[-1] if hit else Day(cont)
        except ValueError:
            raise SystemExit("--续 后头写上回的日期，或上回最后一条事件的 id（可只写末尾的序号）")
        cut = since if isinstance(since, int) else None
        for k, e in enumerate(events):
            if not isinstance(e, dict) or not (e.get("结账") or e.get("类") == "结账"):
                continue
            try:
                n = Day(str(e.get("时", "")).split("至")[0]).n
            except ValueError:
                continue
            if n <= day.n and (k > cut if cut is not None else n > since.n):
                raise SystemExit(f"[续] 上回以后结过账（{e.get('id')}）。跨了结账不许只发新增页，去掉 --续 整份重发")
        text = follow(w, p, day, g, since, ask)
    if issue and as_review:
        raise SystemExit("--审读 与 --发 分两回跑：先审，审过再发")
    if ready:
        if not log:
            raise SystemExit("--备 要带 --记录")
        d = Path(log) / "问答" / "待发"
        d.mkdir(parents=True, exist_ok=True)
        a, b = d / f"{day.code()}-{p['id']}-提示.txt", d / f"{day.code()}-{p['id']}-审读页.txt"
        a.write_text(text + "\n", encoding="utf-8")
        b.write_text(review(w, p, text, g, events, day) + "\n", encoding="utf-8")
        as_review = True  # 记下送审的正文摘要，稍后 --发 才对得上
        print(f"[备] 审读页：{b}\n[备] 提示：{a}\n让审读 Agent 只读审读页这一个文件；审过以后同样的参数去掉 --备、加 --发 --审答，再让角色 Agent 只读提示这一个文件", file=sys.stderr)
    body = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
    if as_review and log:
        (Path(log) / "问答").mkdir(exist_ok=True)
        with (Path(log) / "问答" / "送审.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"人": p["id"], "日": day.code(), "正文摘要": body}, ensure_ascii=False) + "\n")
    if issue:
        f = Path(log or "") / "问答" / "送审.jsonl"
        seen = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()] if log and f.exists() else []
        if not any(r.get("人") == p["id"] and r.get("正文摘要") == body for r in seen):
            raise SystemExit("[发] 这一页同送审的不是同一份，或还没有送审。--审读 要带上与这回相同的 --提示、--问、--常识、--续；提示改过就再审")
        if verdict is None:
            raise SystemExit("[发] 带上 --审答：审读人答复的原文，或存着它的文件。一条命令把提示、审读页、审读答复都存进问答")
        text = issued(w, p, day, log, events, text, cont, verdict, review(w, p, text, g, events, day))
    for where, why, s in g.blocked:
        print(f"[拦下] {p['id']}·{where}：{why}｜{s[:40]}", file=sys.stderr)
    if strict and g.blocked:
        raise SystemExit(2)
    return (review(w, p, text, g, events, day) if as_review else text), g


def selfcheck(w):
    bad = []

    def ok(name, cond, note=""):
        print("[通过]" if cond else "[不合]", name, note)
        if not cond:
            bad.append(name)

    ok("各表读得出", all(w.d[n] for n in ("人物", "势力", "天时", "地点", "推演模板")))
    ok("日期往返", Day.of(Day("T-30.3.15").n).code() == "T-30.3.15" and Day("T-30.1.1").n == -10800 and Day({"T": -30, "月": 3, "日": 15}).n == Day("T-30.3.15").n)
    ok("中文数目", cn2int("两百一十") == 210 and cn2int("十四") == 14 and cn2int("四千八百") == 4800)
    day = Day("T-30.1.1")
    full = [p for p in w.people.values() if not p.get("薄档")]
    stopped, leak, stale = [], [], 0
    for p in full:
        stale += sum(bool(STALE.search(k.get("事", ""))) for k in aslist(p.get("知道")) if isinstance(k, dict))
        for mode in (False, True):
            text, g = run(w, p["id"], "T-30.1.1", as_prompt=mode, common=True)
            stopped += [(p["id"], why) for _, why, _ in g.blocked] if not mode else []
            for s in aslist(p.get("不知道")) + [k.get("实情") for k in aslist(p.get("知道")) if isinstance(k, dict) and k.get("实情")]:
                if s and s in text:
                    leak.append(p["id"])
            n = (p.get("修为") or {}).get("份")
            if n and re.search(rf"(?<!\d){n}\s*份", text):
                leak.append(p["id"])
    ok(f"全员 T-30.1.1 简报与提示里没有实情、不知道、份数（{len(full)} 人）", not leak, str(sorted(set(leak))[:8]))
    for a, b in stopped:
        print(f"[提醒] 现有资料被门拦下一条，请管这张表的人改写：{a}，{b}")
    if stale:
        print(f"[提醒] 人物表「知道」里有 {stale} 条写着去年、几年前，过一年就错位。请改写 T 字年份，由脚本换算")
    thin = [p["id"] for p in w.people.values() if p.get("薄档")]
    if thin:
        print(f"[提醒] {len(thin)} 位首领只有薄档，问他们以前先补小档：{'、'.join(thin[:8])}……")
    ok("薄档不发", _refused(lambda: run(w, thin[0], "T-30.1.1")) if thin else True)
    some = full[0]
    outsider = next((p for p in full if p.get("势力") == "sanhu" and w.side(p.get("所在")) == "山北"), some)
    g = Gate(w, outsider, day, outsider.get("所在"))
    cases = [("写了主角的名字", "萧凡日后要刻字"), ("名字中间隔一个空", "萧 凡 日后要刻字"), ("写了份数", "他身上有 210 份"),
             ("份数写成中文", "他身上攒着两百一十份"), ("写了能量", "这一击 500 千焦"), ("能量换了单位", "这一击五十万焦"),
             ("写了将来的年份", "T-17 那年水不过坎"), ("T 写全角", "Ｔ－17 那年出大事"), ("负号写短横", "T–17 那年出大事"),
             ("启动纪年说到将来", "启动第十四年水就不过坎了"), ("写了天气种子", f"那个数是 {(w.d['天时'].get('说明') or {}).get('种子')}")]
    for r in w.limited[:4]:
        if r["关键词"] and not (g.ids & set(r["知情"])):
            cases.append((f"受限消息 {r['id']}", f"有人说起{r['关键词'][0]}的事"))
    for r in aslist(w.d["势力"].get("隐秘"))[:3]:
        t = r.get("实情_仅裁定者可全见") if isinstance(r, dict) else None
        if t:
            cases.append((f"隐秘实情 {r.get('id')}", f"他听说：{t}"))
    for name, s in cases:
        ok(f"拦下：{name}", g.ok(s) is None)
    for s in ("今年早稻插得早，垫款三月开工", "文书抄了 3 份", "启动第 1 年正月的事"):
        ok(f"照常放行：{s}", g.ok(s) is not None, str(g.why(s)))
    said = Gate(w, some, day, some.get("所在")).ok("T-38那一仗")
    ok("旧年份换成当地说法", bool(said) and "T" not in said and said.endswith("那一仗"), str(said))
    ok("往事证据的下落只归裁定者，照拦", any(g.why(f"听说那东西在{t}") for t in w.hard) if w.hard else False, f"{len(w.hard)} 句")
    for r in w.limited:
        insider = next((w.people[i] for i in r["知情"] if i in w.people and not w.people[i].get("薄档")), None)
        if insider and r["关键词"]:
            ok(f"知情者放行：{r['id']} 之于 {insider['id']}", Gate(w, insider, day, insider.get("所在")).why(f"他心里有数：{r['关键词'][0]}") is None)
            break
    for r in w.delays:
        kw = next(iter(aslist(r.get("关键词"))), None)
        far = next((p for p in full if w.side(p.get("所在")) not in (None, r.get("事发侧"))), None)
        t1 = r.get("另一侧最早可知_T")
        if kw and far and isinstance(t1, int) and t1 > START_T:
            gf = Gate(w, far, day, far.get("所在"))
            ok(f"拦下：隔山提早知道「{r.get('事')}」", gf.why(f"听说{kw}", tuple(w.secrets)) is not None)
            ok(f"算过路程的信不按时延表拦：「{r.get('事')}」", gf.why(f"听说{kw}", tuple(w.secrets), True) is None)
    # 把越权的条目塞进一个人的档里，整份简报里都不该有
    fake = copy.deepcopy(w.d)
    victim = next(p for p in fake["人物"]["人物"] if p["id"] == outsider["id"])
    victim["知道"] = aslist(victim.get("知道")) + [
        {"事": "甲甲暗号：明年才会知道的事", "来源": "自检", "可信": "真", "得知_T": -29},
        {"事": "乙乙暗号：萧凡的事", "来源": "自检", "可信": "真", "得知_T": -30},
        {"事": "丙丙暗号：他信的错事", "来源": "自检", "可信": "误", "得知_T": -31, "实情": "丁丁暗号：只有裁定者知道的实情"},
        {"事": "午午暗号：三月才得知", "来源": "自检", "可信": "真", "得知于": "T-30.3.1"}]
    victim["不知道"] = aslist(victim.get("不知道")) + ["戊戊暗号：他不知道的事"]
    w2 = World(fake)
    home, vid = victim.get("所在"), victim["id"]
    ev = [{"id": "自检-1", "分支": "试/自检", "时": "T-30.1.2", "地": home, "在场": [vid], "世界事实": "己己暗号：世界事实", "裁定": {"算式": "庚庚暗号"},
           "所见": [{"谁": [vid], "说法": "辛辛暗号：亲眼看见的", "途径": "亲见", "送达": "T-30.1.2", "涉及": []},
                  {"谁": [vid], "说法": "壬壬暗号：还在路上的信", "途径": "信", "从": home, "送达": "T-30.6.1", "涉及": [], "发出": [vid], "无涉": list(w.secrets)},
                  {"谁": [some["id"]], "说法": "癸癸暗号：写给别人的", "途径": "信", "从": home, "送达": "T-30.12.1", "涉及": [], "发出": [vid], "无涉": list(w.secrets)}],
           "行动": [{"谁": vid, "想要": "寅寅暗号", "做了": "批了卯卯暗号这一条", "改主意": "粮价过了三钱"}]},
          {"id": "自检-2", "分支": "试/自检", "时": "T-30.1.2", "地": some.get("所在"), "在场": [some["id"]], "世界事实": "旁人的事",
           "所见": [{"谁": [some["id"]], "说法": "子子暗号：旁人看见的", "途径": "亲见", "送达": "T-30.1.2", "涉及": [], "无涉": list(w.secrets)}],
           "行动": [{"谁": some["id"], "做了": "辰辰暗号：旁人的决定"}]}]
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "分支.json").write_text(json.dumps({"名": "试/自检", "身份": "试跑"}, ensure_ascii=False), encoding="utf-8")
        (Path(tmp) / "事件.jsonl").write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in ev), encoding="utf-8")
        text, g2 = run(w2, vid, "T-30.1.5", log=tmp)
        later, _ = run(w2, vid, "T-30.12.2", log=tmp)
        ok("记录目录写错就退出", _refused(lambda: run(w2, vid, "T-30.1.5", log=tmp + "/没有")))
    for mark, name in [("甲甲", "还没得知的事"), ("乙乙", "带禁词的所知"), ("丁丁", "误信之事的实情"), ("戊戊", "不知道一栏"), ("午午", "到日子才得知的事"),
                       ("己己", "事件的世界事实"), ("庚庚", "裁定算式"), ("壬壬", "未送达的信"), ("子子", "旁人看见的事"), ("辰辰", "旁人作的决定")]:
        ok(f"整份简报不含：{name}", mark not in text)
    ok("整份简报照发：他信的错事，不注明是错", "丙丙" in text and "误" not in text.split("丙丙")[1][:40])
    ok("整份简报照发：亲眼看见的", "辛辛" in text)
    ok("本人作的决定、本人发的信自动进本人简报，隔一年还在", all(m in t for m in ("卯卯", "癸癸") for t in (text, later)))
    ok("信到了那一天才发；一年前亲见的事还记得", "壬壬" in later and "辛辛" in later and "午午" in later)
    ok("拦下的都报给了裁定者", len(g2.blocked) >= 1)
    ok("审读页列出他不该知道的事", "他不该知道的" in run(w, outsider["id"], "T-30.1.1", as_review=True)[0])
    gk = Gate(w, outsider, day, outsider.get("所在"))
    kw = next((r["关键词"][0] for r in w.limited if r["关键词"] and not (gk.ids & set(r["知情"]))), None)
    if kw:
        got = gk.ok(f"册子送到了。里头提到{kw}。明日再议。（驿递）", "自检")
        ok("一封信里只拦出事的那一句", got == "册子送到了。明日再议。（驿递）", str(got))
    ok("公开卷宗印得出，不带裁定者的数", "卷宗" in dossier(w, "cheng-yi", day) and "裁定者" not in dossier(w, "cheng-yi", day))
    n1 = [roll_int(f"自检/数/{i}", 3, 7)["结果"] for i in range(200)]
    ok("掷数目落在区间里，两头都到，重掷不变", set(n1) == {3, 4, 5, 6, 7} and roll_int("自检/数/1", 3, 7) == roll_int("自检/数/1", 3, 7))
    try:
        import season, realm
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "w.json").write_text(json.dumps(season.opening(), ensure_ascii=False), encoding="utf-8")
            (t / "r.json").write_text(json.dumps(realm.opening(), ensure_ascii=False), encoding="utf-8")
            plan = {"调砖": [{"从": "bei-cang", "到": "leng-quan-gu", "块": 380}], "夫本城": 280, "兵": 366, "工日": 29, "工地": "leng-quan-gu"}
            (t / "p.json").write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
            M = w.d["推演模板"]["记录"]["结账"]["最小例子"]
            lg = t / "例"
            lg.mkdir()
            (lg / "分支.json").write_text(json.dumps({"名": "试/冷泉大修", "身份": "试跑"}, ensure_ascii=False), encoding="utf-8")
            gid = "试/冷泉大修-T-30-0003"
            give = {"id": gid, "分支": "试/冷泉大修", "时": "T-30.2.21", "地": "wang-du", "类": "批文", "在场": ["wen-yan"], "世界事实": "另拨五万两", "所见": [],
                    "行动": [{"谁": "wen-yan", "做了": "准银五万两"}], "准": [{"谁准": "chao-ting", "项": "大修", "段": "leng-quan-gu", "万两": 5, "起运": "T-30.2.21", "银到": "T-30.5.24", "过": True}]}
            (lg / "事件.jsonl").write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in M["事件"] + [give]), encoding="utf-8")
            ok("拦下：大修没有朝廷准银与城议立案就结季", _refused(lambda: close_season(t / "p.json", t / "w.json", t / "r.json", t / "out", lg)))
            old = plan | {"朝廷准": "T-30.2.3", "城议准": "T-30.2.1"}
            (t / "p.json").write_text(json.dumps(old, ensure_ascii=False), encoding="utf-8")
            ok("拦下：准许只写日子、不逐项列", _refused(lambda: close_season(t / "p.json", t / "w.json", t / "r.json", t / "out", lg)))
            less = json.loads(json.dumps(M["春.json"]))
            less["城议准"][1]["块"] = 381
            (t / "p.json").write_text(json.dumps(less, ensure_ascii=False), encoding="utf-8")
            ok("拦下：决定里的块数多过表决所准", _refused(lambda: close_season(t / "p.json", t / "w.json", t / "r.json", t / "out", lg)))
            (t / "p.json").write_text(json.dumps(w.d["推演模板"]["记录"]["结账"]["最小例子"]["春.json"], ensure_ascii=False), encoding="utf-8")
            book_file, todo = lg / "事件.jsonl", lg / "处置.json"

            def close(p, w0="w.json", r0="r.json", to="out", note=None, once=False):
                (t / "p.json").write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")
                go = lambda: close_season(t / "p.json", w0 if isinstance(w0, Path) else t / w0, r0 if isinstance(r0, Path) else t / r0, t / to, lg)
                todo.write_text(json.dumps(note or {}, ensure_ascii=False), encoding="utf-8")
                try:
                    return go()
                except SystemExit as e:
                    if once or "重结以前写的是" not in str(e):
                        raise
                todo.write_text(json.dumps(note or {}, ensure_ascii=False), encoding="utf-8")      # 重结，照抄一遍算重认
                return go()

            def says(f, *want):
                try:
                    f()
                except SystemExit as e:
                    return all(x in str(e) for x in want)
                return False

            def write(*extra):
                book_file.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in M["事件"] + [give, *extra]), encoding="utf-8")

            E = lambda n, when, kind, **k: {"id": f"试/冷泉大修-T-30-{n:04d}", "分支": "试/冷泉大修", "时": when, "地": "zhong-cheng", "类": kind, "世界事实": "自检", "所见": []} | k
            no = lambda n: f"试/冷泉大修-T-30-{n:04d}"
            base, key = M["春.json"], f"册/{gid}/chao-ting·大修·leng-quan-gu"
            ok("拦下：批文准了五万而单子没写，印出事件号；写了处置就给结", says(lambda: close(base), "册里有、单子没有", key) and close(base, note={key: "这笔夏天再记"})["季"] == "T-30春" and len(list((t / "out").iterdir())) == 5)
            war = E(11, "T-30.2.15", "战斗")
            write(war, E(12, "T-30.2.16", "表决", 准=[{"谁准": "cheng-yi", "项": "调砖", "从": "bei-cang", "到": "niu-ling-gu", "块": 60, "票": {"到会": 16, "赞成": 12}, "过": True}]))
            paid = base | {"朝廷准": [{"项": "大修", "段": "leng-quan-gu", "万两": 5, "日": "T-30.3.8", "起运": "T-30.2.21", "银到": "T-30.5.24", "凭": gid}]}
            crown = {f"册/{no(1)}/chao-ting·大修·leng-quan-gu": "改由王都另拨"}
            ok("拦下：战斗、表决在册而单子没写；把战斗写进「战」、表决写处置就给结", says(lambda: close(paid, note=crown), f"册/{no(11)}/战斗", f"册/{no(12)}/cheng-yi·调砖·bei-cang>niu-ling-gu") and says(lambda: close(paid | {"战": [no(11)]}, note=crown), "一栏都没有") and close(paid | {"战": [no(11)], "敌损": 4, "战死": 30}, note=crown | {f"册/{no(12)}/cheng-yi·调砖·bei-cang>niu-ling-gu": "夏天才调"}))
            write()
            again = says(lambda: close(paid, to="out2", note=crown, once=True), "重结以前写的是：改由王都另拨")
            moved = json.loads(todo.read_text(encoding="utf-8"))
            ok("重结以后，旧的处置句子挪到「旧/」名下，不自动算数", again and set(moved) == {"旧/" + k for k in crown}, moved)
            r = close(paid, to="out2", note=crown)
            todo.write_text(json.dumps(crown | {"T-30春/li-guo/抗派线": "户部已知", "T-31冬/li-guo/抗派线": "早先的"}, ensure_ascii=False), encoding="utf-8")
            same = close_season(t / "p.json", t / "w.json", t / "r.json", t / "out2", lg)["要重认的处置"]
            ok("同一份决定原样再结一遍，不算重结，句子不动", same == "没有" and set(json.loads(todo.read_text(encoding="utf-8"))) == set(crown) | {"T-30春/li-guo/抗派线", "T-31冬/li-guo/抗派线"}, same)
            (t / "p.json").write_text(json.dumps(paid | {"战死": 1}, ensure_ascii=False), encoding="utf-8")
            says(lambda: close_season(t / "p.json", t / "w.json", t / "r.json", t / "out2", lg))
            todo.write_text(json.dumps(json.loads(todo.read_text(encoding="utf-8")) | crown, ensure_ascii=False), encoding="utf-8")
            redo = close_season(t / "p.json", t / "w.json", t / "r.json", t / "out2", lg)["要重认的处置"]
            ok("重结那季与往后各季的触线处置要重认，更早的照旧", redo == ["T-30春/li-guo/抗派线"] and "T-31冬/li-guo/抗派线" in json.loads(todo.read_text(encoding="utf-8")), redo)
            r = close(paid, to="out2", note=crown)
            ok("朝廷另拨的大修银：晏朝那头自动出账", len(r["接给长城的"]["朝廷出账"]) == 1 and [x["名"] for x in r["在途的银"]] == ["冷泉谷大修银"])
            eg = paid | {"来去": [{"名": "三汊十一户", "从": "san-cha-cheng", "到": "qu-guo", "口": 52, "走": "商旅", "到日": {"T": -30, "月": 1, "日": 30}, "凭": no(1)}],
                         "各方": {"yan-chao": {"另支": [{"名": "协济银", "对方": "chang-cheng", "万两": 2, "走": "良马", "到日": {"T": -30, "月": 3, "日": 1}}]}}}
            write(E(12, "T-30.1.2", "天时"), E(13, "T-30.3.20", "行动"), E(14, "T-30.4.2", "险情"))
            close(eg, to="out3", note=crown)
            rd = lambda n: json.loads((t / "out3" / f"T-30春-{n}.json").read_text(encoding="utf-8"))
            rb, wb, rs, r0 = rd("各方单子"), rd("长城单子"), rd("各方季末"), realm.opening()
            ok("结一季四样都由一头得出：朝廷付银、长城收银、渠国收人、三汊减人",
               {x["名"] for x in rb["朝廷已付"]} == {"协济银", "冷泉谷大修银"} and wb["决定"]["另收_万两"] == 2
               and rb["各方"]["qu-guo"]["来"] == 52 and r0["账外_口"]["san-cha-cheng"] - rs["账外_口"]["san-cha-cheng"] == 52)
            ok("拦下：手填另收与在途表不同，印两个数", says(lambda: close(eg | {"另收_万两": 3}, to="out4", note=crown), "手填 3", "是 2") and not (t / "out4").exists())
            for bad_ref in (no(99), gid):  # 不在册；二月廿一的事凭不了正月到的人
                ok(f"拦下：来去的凭 {bad_ref[-4:]} 不在册或晚于其事", _refused(lambda: close(eg | {"来去": [dict(eg["来去"][0], 凭=bad_ref)]}, to="out7", note=crown)))
            ok("拦下：来去凭一条天时", says(lambda: close(eg | {"来去": [dict(eg["来去"][0], 凭=no(12))]}, to="out7", note=crown), "是「天时」", "说明不了"))
            go = eg | {"来去": [{"名": "投亲", "从": "qu-guo", "到": "chang-cheng", "口": 90, "走": "独行", "动身": "T-30.3.25", "凭": no(13)}]}
            r = close(go, to="out8", note=crown)
            o8, spring = t / "out8", [t / "out8" / f"T-30春-{k}季末.json" for k in ("长城", "各方")]
            seen = r["在途的人"][0]
            ok("结季输出列出在途的人、走法与应到日", (seen["名"], seen["口"], seen["走"]) == ("投亲", 90, "独行") and seen["到日"] > "T-30.4")
            done = crown | {k: "已知" for k in alarms(o8, "T-30春")}
            r = close({"来去": [{"名": "投亲", "路上死": 7, "日": "T-30.4.2", "凭": no(14)}]}, *spring, to="out8", note=done)
            ok("路上死带凭走得通，长城收 83 口", r["接给长城的"]["名册"]["来"] == 83)
            summer = [o8 / f"T-30夏-{k}季末.json" for k in ("长城", "各方")]
            keep = [t / f"旧夏{k}.json" for k in range(2)]
            for a, b in zip(summer, keep):
                b.write_text(a.read_text(encoding="utf-8"), encoding="utf-8")
            old_spring = t / "旧春.json"
            old_spring.write_text(spring[0].read_text(encoding="utf-8"), encoding="utf-8")
            r = close(go | {"工日": 28}, to="out8", note=crown)
            done |= {k: "已知" for k in alarms(o8, "T-30春") + alarms(o8, "T-30夏")}
            ok("重结春季，夏季快照作废；拿旧夏季、旧春季接着结都退出，照新的结得下去", r["作废的快照"] == ["T-30夏"] and not summer[0].exists() and (o8 / "作废-T-30夏-长城季末.json").exists()
               and says(lambda: close({}, *keep, to="out8", note=done), "已经作废") and says(lambda: close({}, old_spring, spring[1], to="out8", note=done), "不是同一回")
               and close({}, *spring, to="out8", note=done)["季"] == "T-30夏")
            # 已入账的事，所凭的后来被更正
            base_ev = [E(12, "T-30.1.2", "天时"), E(13, "T-30.3.20", "行动"), E(14, "T-30.4.2", "险情")]
            loss = {"各方": {"yan-chao": {"银处置": [{"名": "冷泉谷大修银", "对方": "chang-cheng", "处置": "丢失", "凭": no(14)}]}}}
            close(loss, *spring, to="out8", note=done)
            s3 = [o8 / f"T-30夏-{k}季末.json" for k in ("长城", "各方")]
            done |= {k: "已知" for k in alarms(o8, "T-30夏")}
            write(*base_ev, E(15, "T-30.3.20", "行动", 更正=no(13), 世界事实="没有人动身"))
            ok("来去所凭的事件隔季更正，本季不给结，印出哪季哪笔", says(lambda: close({}, *s3, to="out8", note=done), "T-30春 来去「投亲」", no(13), no(15), "从 T-30春 重结"))
            write(*base_ev, E(15, "T-30.4.2", "险情", 更正=no(14), 世界事实="银没有丢"))
            ok("银处置所凭的事件隔季更正，不给结", says(lambda: close({}, *s3, to="out8", note=done), "T-30夏 yan-chao 的银处置「冷泉谷大修银」", "从 T-30夏 重结"))
            write(*base_ev, E(15, "T-30.3.20", "行动", 更正=no(13), 所见=[{"谁": ["cheng-su"], "说法": "走了"}]))
            ok("更正只改了谁知道，不碰账，放行；册里原地改过的，不给结", close({}, *s3, to="out8", note=done)["季"] == "T-30秋" and (write(*base_ev[:1], dict(base_ev[1], 世界事实="改了"), base_ev[2]) or says(lambda: close({}, *s3, to="out8", note=done), "被原地改过")))
            write(*base_ev)
            ok("各方名下的提醒在结季时印出来", any("新收" in x for x in close(eg | {"来去": [dict(eg["来去"][0], 口=315)]}, to="out9", note=crown)["各方提醒"]["qu-guo"]))
            fray = {"T": E(16, "T-30.2.15", "冲突", 世界事实="谷口冲突，坏墙十块，死二十人"), "F": E(17, "T-30.2.16", "冲突", 世界事实="谷口对峙，没有死伤")}
            write(*fray.values())
            ok("冲突有死伤而单子没写，列出；没有死伤的不列；写进「战」就给结", says(lambda: close(paid, to="out9", note=crown), f"册/{no(16)}/冲突") and not says(lambda: close(paid, to="out9", note=crown), no(17)) and close(paid | {"战": [no(16)], "敌损": 10, "战死": 20}, to="out9", note=crown)["季"] == "T-30春")
            write(E(16, "T-30.2.15", "冲突", 更正=no(11), 世界事实="死二十人"), E(18, "T-30.2.9", "账"))
            here = {"名": "旧帐", "从": "san-cha-cheng", "到": "qu-guo", "口": 52, "注": "元日前已在"}
            note = crown | {f"册/{no(16)}/冲突": "别处的事"}
            ok("元日前已在的人，凭当季点数的账就收；凭批文或不写注的退出", close(paid | {"来去": [here | {"凭": no(18)}]}, to="out9", note=note)["季"] == "T-30春" and says(lambda: close(paid | {"来去": [here | {"凭": gid}]}, to="out9", note=note), "点数的事件") and _refused(lambda: close(paid | {"来去": [{k: v for k, v in here.items() if k != "注"} | {"到日": "T-30.1.1", "走": "商旅", "凭": no(18)}]}, to="out9", note=note)))
            # 触线要写处置，准许要对事件
            log = t / "线"
            log.mkdir()
            (log / "分支.json").write_text(json.dumps({"名": "试/线", "身份": "试跑"}, ensure_ascii=False), encoding="utf-8")
            vote = lambda n, ok_: {"id": f"试/线-T-30-000{n}", "分支": "试/线", "时": "T-30.2.1", "地": "zhong-cheng", "类": "谈判", "世界事实": "城议表决",
                                   "准": [{"谁准": "cheng-yi", "项": "大修", "段": "leng-quan-gu", "块": 8920, "票": {"到会": 16, "赞成": 13 if ok_ else 9}, "过": ok_},
                                         {"谁准": "cheng-yi", "项": "调砖", "从": "bei-cang", "到": "leng-quan-gu", "块": 380, "票": {"到会": 16, "赞成": 13 if ok_ else 9}, "过": ok_},
                                         {"谁准": "chao-ting", "项": "大修", "段": "leng-quan-gu", "万两": 5, "过": True}]}
            (log / "事件.jsonl").write_text("\n".join(json.dumps(vote(n, k), ensure_ascii=False) for n, k in ((1, False), (2, True))) + "\n", encoding="utf-8")
            o6 = t / "out6"
            trio = lambda *who: E(18, "T-30.2.20", "行动", 准=[{"谁准": "san-shu", "项": "调砖", "从": "bei-cang", "到": "leng-quan-gu", "块": 200, "署": list(who), "过": True}])
            sworn = paid | {"临急": {"凭": no(11), "三署": no(18)}, "战": [no(11)], "敌损": 0}
            write(war, trio("wu-chongshan", "zhang-tingbi", "shi-gan"))
            stop3 = says(lambda: close(sworn, to="out7", note=crown), "不给结。临急三署", "章廷璧 不是剑仙", "石敢 不是剑仙")
            write(war, trio("wu-chongshan", "bai-hanshan", "某剑仙"))
            ok("结季时三署的人不合就退出；查不到档的照结，印提醒", stop3 and any("某剑仙 查不到人物档" in x for x in close(sworn, to="out7", note=crown)["提醒"]))
            told = close({k: v for k, v in sworn.items() if k != "敌损"} | {"战死": 3}, to="out7", note=crown)["提醒"]
            ok("写了「战」而漏填敌损，结季时提醒；填了的不提醒", any("「敌损」没有填" in x for x in told) and not any("「敌损」没有填" in x for x in close(sworn, to="out7", note=crown)["提醒"]))
            write(war, trio("wu-chongshan", "bai-hanshan", "某剑仙"), E(19, "T-30.6.5", "谈判"))
            lean = lambda n: {"各方": {"bailu-chuan": {"年景": .82, "出川减": realm.advise(592) | {"凭": no(n)}}}}
            next_ = lambda p: close(p, w0=t / "out7/T-30春-长城季末.json", r0=t / "out7/T-30春-各方季末.json", to="out7", note=crown)
            ok("结季：买粮凭的事件不在册，不给结", says(lambda: next_({"各方": {"jun-guo": {"买粮": [{"名": "夏籴", "对方": "yan-chao", "万石": 5, "万两": 9, "凭": no(77)}]}}}), "买粮「夏籴」", "不在册"))
            corn = {"名": "夏籴", "对方": "qu-guo", "万石": 5, "万两": 9, "起运": "T-30.6.10", "凭": no(19)}
            done_ = next_({"各方": {"li-guo": {"买粮": [corn]}}})
            write(war, trio("wu-chongshan", "bai-hanshan", "某剑仙"), E(19, "T-30.6.5", "谈判"), E(20, "T-30.7.2", "谈判", 更正=no(19), 世界事实="没有这笔买卖"))
            ok("买卖凭的事件事后更正，下一季不给结，指回那一季", done_["季"] == "T-30夏" and says(lambda: close({}, w0=t / "out7/T-30夏-长城季末.json", r0=t / "out7/T-30夏-各方季末.json", to="out7", note=crown), "买粮「夏籴」", "从 T-30夏 重结"))
            write(war, trio("wu-chongshan", "bai-hanshan", "某剑仙"), E(19, "T-30.6.5", "谈判"))
            ok("结季：年景歉而没写出川减，不给结，印建议；凭据不在册也不给结；写齐的结得下去，印年景", says(lambda: next_({"各方": {"bailu-chuan": {"年景": .82}}}), "592 万石", "建议写成") and says(lambda: next_(lean(77)), "出川减 凭的", "不在册") and "0.82" in next_(lean(19))["年景"])
            write()
            o6.mkdir()
            (o6 / "T-30春-长城单子.json").write_text(json.dumps({"触线": []}), encoding="utf-8")
            (o6 / "T-30春-各方单子.json").write_text(json.dumps({"各方": {"li-guo": {"线": ["抗派线"], "报": []}}}, ensure_ascii=False), encoding="utf-8")
            w2s = dict(season.opening(), 季="夏")
            r2s = dict(realm.opening(), 季="夏")
            (t / "w2.json").write_text(json.dumps(w2s, ensure_ascii=False), encoding="utf-8")
            (t / "r2.json").write_text(json.dumps(r2s, ensure_ascii=False), encoding="utf-8")
            (t / "p2.json").write_text("{}", encoding="utf-8")
            ok("别国触线读得出；没写处置，下一季不给开", alarms(o6, "T-30春") == ["T-30春/li-guo/抗派线"] and _refused(lambda: close_season(t / "p2.json", t / "w2.json", t / "r2.json", o6)))
            (o6 / "处置.json").write_text(json.dumps({"T-30春/li-guo/抗派线": "户部已知，秋后遣使"}, ensure_ascii=False), encoding="utf-8")
            try:
                close_season(t / "p2.json", t / "w2.json", t / "r2.json", o6)
                opened = True
            except SystemExit as e:
                opened = "不给开" not in str(e)
            ok("写了处置就给开", opened)
            ok("成数印成中文", [tenths(x) for x in (.5, .45, .3, .04, .01)] == ["五成", "四成半", "三成", "半成", "不到半成"])
            (log / "事件.jsonl").write_text("", encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()):
                first = next_seed(log, "T-30.3.1")
            ok("掷骰不必先猜事件号", first == "试/线/试/线-T-30-0001/1", first)
    except ImportError:
        print("[提醒] season.py 或 realm.py 读不进来，结季的自检跳过")
    king = w.find("song-heling")
    if king:
        early = run(w, king["id"], "T-30.10.2")[0]
        late = run(w, king["id"], "T-30.10.24")[0]
        ok("桓王十月初二不知道白芦川丰年，官路到了才知道", "的年景" not in early and "的年景" in late)
    with tempfile.TemporaryDirectory() as tmp:
        d = start("试/自检~T-30.1.1~开", tmp)
        bj = json.loads((d / "分支.json").read_text(encoding="utf-8"))
        ok("开分支写出名、身份与校验值，不在仓库留东西", bj["名"] == "试/自检~T-30.1.1~开" and bj["身份"] == "试跑" and "人物.json" in bj["开局与各表校验值"] and str(ROOT) not in str(d))
        ok("拦下：分支已存在", _refused(lambda: start("试/自检~T-30.1.1~开", tmp)))
        ok("草稿是默认身份", json.loads((start("稿/甲", tmp) / "分支.json").read_text(encoding="utf-8"))["身份"] == "草稿")
        one = w.find("luo-shouzhuo")
        if one:
            ok("拦下：没送审就发", _refused(lambda: run(w, one["id"], "T-30.1.2", log=str(d), as_prompt=True, ask="问一", issue=True)))
            run(w, one["id"], "T-30.1.2", log=str(d), as_review=True, ask="问一")
            ok("拦下：送审以后改了问句再发", _refused(lambda: run(w, one["id"], "T-30.1.2", log=str(d), as_prompt=True, ask="问二", issue=True)))
            with contextlib.redirect_stderr(io.StringIO()):
                ok("拦下：发出不带审读答复", _refused(lambda: run(w, one["id"], "T-30.1.2", log=str(d), as_prompt=True, ask="问一", issue=True)))
                run(w, one["id"], "T-30.1.2", log=str(d), as_prompt=True, ask="问一", issue=True, verdict="无")
            names = [f.name for f in (d / "问答").iterdir()]
            ok("放行：一条命令存下提示、审读页、审读答复", all(any(n.endswith(k) for n in names) for k in ("提示.txt", "审读页.txt", "审读.txt")), str(names))
            ok("拦下：回信不记模型", _refused(lambda: receive(str(d), one["id"], str(d / "分支.json"), None)))
            ok("回信存进问答，首行是模型", receive(str(d), one["id"], str(d / "分支.json"), "自检").read_text(encoding="utf-8").startswith("模型：自检"))
            (d / "事件.jsonl").write_text(json.dumps({"id": "试/自检~T-30.1.1~开-1", "分支": "试/自检~T-30.1.1~开", "时": "T-30.3.30", "地": one.get("所在"), "类": "结账", "世界事实": "春季结账", "所见": []}, ensure_ascii=False) + "\n", encoding="utf-8")
            ok("拦下：跨了结账还用续", _refused(lambda: run(w, one["id"], "T-30.4.2", log=str(d), as_prompt=True, cont="T-30.1.2")))
    a, b = roll("自检/1", 0.5), roll("自检/1", 0.5)
    ok("同一种子串同一面", a == b and 0 <= a["面"] < 1 and roll("自检/2", 0.5)["面"] != a["面"])
    ok("全角斜线的种子串不收", _refused(lambda: roll("自检／1", 0.5)))
    print("\n" + ("全部通过" if not bad else f"{len(bad)} 项不合：" + "、".join(bad)) + "。记录的规矩另跑 guard.py --自检")
    return not bad


def _refused(f):
    try:
        f()
    except SystemExit:
        return True
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--人", dest="who", help="人物 id 或姓名")
    ap.add_argument("--日", dest="day", help="T-30.3.15")
    ap.add_argument("--记录", dest="log", help="分支目录，里面有 分支.json 与 事件.jsonl")
    ap.add_argument("--常识", action="store_true", help="附上此人行内的常谈")
    ap.add_argument("--提示", action="store_true", help="印成角色 Agent 的整份提示")
    ap.add_argument("--审读", action="store_true", help="印成给审读人的一页")
    ap.add_argument("--严", action="store_true", help="有一条被拦就退出，不印")
    ap.add_argument("--卷宗", dest="dossier", help="群体 id，如 cheng-yi。印合议前的公开卷宗")
    ap.add_argument("--拦单", dest="stoplist", help="把被拦下的句子与放行办法另写进这个文件，只给裁定者")
    ap.add_argument("--列", action="store_true", help="列出人物 id")
    ap.add_argument("--掷", dest="seed", help="种子串。人事：分支/事件id/第几掷，或写「下一条」由脚本取下一个事件号（要带 --记）。天地：天/地区或线路/年.月.旬")
    ap.add_argument("--率", dest="rate", type=float, help="先写好的概率")
    ap.add_argument("--记", dest="keep", help="分支目录。把这一掷接在骰子.jsonl 末尾，带链。正式的掷都走这里，不手写")
    ap.add_argument("--问", dest="ask", help="掷骰时：问的是什么。印提示时：眼下问他什么")
    ap.add_argument("--算式", dest="why", help="率或区间从哪来：出处与算式")
    ap.add_argument("--档", dest="tiers", help="掷分档：先写好各档份数，如 轻60,重30,危7,死3")
    ap.add_argument("--开", dest="open", help="开一条分支：建 stories/推演/<分支名>/ 与 分支.json。已存在即退回")
    ap.add_argument("--父", dest="parent", help="同 --开 用：父分支名")
    ap.add_argument("--分岔", dest="fork", help="同 --开 --父 用：父线里分岔的那条事件 id，事件照抄到它为止")
    ap.add_argument("--缘由", dest="reason", help="同 --开 用")
    ap.add_argument("--根", dest="root", help="同 --开 用：不放在 stories/推演/ 时写别的目录")
    ap.add_argument("--备", action="store_true", help="同 --提示 用：把提示与审读页各存成一个文件，印出路径，不必手贴")
    ap.add_argument("--审答", dest="verdict", help="同 --发 用：审读人答复的原文，或存着它的文件")
    ap.add_argument("--收", dest="receive", help="回信原文的文件，或 - 读标准输入。存进问答，接在最近一回提示后头")
    ap.add_argument("--模型", dest="model", help="同 --收 用：答这封回信的模型")
    ap.add_argument("--赴会", dest="attend", help="群体 id。印出外地席位往返的「移动」，贴进事件")
    ap.add_argument("--结季", dest="close", help="本季决定 JSON（长城各栏在顶层，另有「来去」「各方」）。先结别国再结长城，两边自动相接")
    ap.add_argument("--长城", dest="wall", help="同 --结季 用：season.py 的季首状态")
    ap.add_argument("--各方", dest="realm", help="同 --结季 用：realm.py 的季首状态")
    ap.add_argument("--存", dest="out", help="同 --结季 用：季末状态与单子存到哪个目录")
    ap.add_argument("--抄账", dest="books", help="season.py 存下的季末状态。抄公账进状态.json，并印粮银砖人四账")
    ap.add_argument("--发", action="store_true", help="这一页就是要发出去的：存进问答/，并记下它用到的事件摘要。此后那些事件只能更正")
    ap.add_argument("--续", dest="cont", help="上回问他的日期。或上回最后一条事件的 id。同一个 Agent 接着问时，只印那以后新写进去的消息与眼下的问题")
    ap.add_argument("--取", dest="span", help="掷数目：先写好的整数区间，如 3至7，两头都取得到")
    ap.add_argument("--自检", action="store_true")
    o = ap.parse_args()
    if o.open:
        d = start(o.open, o.root, o.parent, o.fork, o.reason or "")
        print(f"已开 {d}。头一条事件用「定位」记下开跑那天不在常住地的人；试跑的起因里各人看得见的部分写进 分支.json「缘由所知」")
        return
    if o.receive:
        if not (o.who and o.log):
            raise SystemExit("--收 要带 --人 与 --记录")
        print(f"已存 {receive(o.log, o.who, o.receive, o.model)}")
        return
    if o.attend:
        if not o.day:
            raise SystemExit("--赴会 要带 --日：开会那一日")
        print(json.dumps(attend(World(), o.attend, o.day, o.log), ensure_ascii=False, indent=1))
        return
    if o.close:
        if not (o.wall and o.realm and o.out):
            raise SystemExit("--结季 <决定.json> 要带 --长城 <季首状态> --各方 <季首状态> --存 <目录>，可加 --记录")
        print(json.dumps(close_season(o.close, o.wall, o.realm, o.out, o.log), ensure_ascii=False, indent=1))
        return
    if o.books:
        if not (o.log and o.day):
            raise SystemExit("--抄账 要带 --记录 与 --日：结账那一日")
        print(json.dumps(books(o.log, o.books, o.day), ensure_ascii=False, indent=1))
        return
    if o.seed in ("下一条", "次"):
        if not o.keep:
            raise SystemExit("--掷 下一条 要带 --记 <分支目录>")
        o.seed = next_seed(o.keep, o.day)
    if o.seed and o.tiers:
        try:
            tiers = [(m[1], int(m[2])) for m in (re.fullmatch(r"\s*(\D+?)\s*(\d+)\s*", x) for x in re.split(r"[,，、]", o.tiers))]
        except TypeError:
            raise SystemExit("分档写成 轻60,重30,危7,死3 这样")
        if o.rate is not None or o.span:
            raise SystemExit("--档 不与 --率、--取 同用")
        r = roll_tier(o.seed, tiers)
        print(json.dumps(register(o.keep, r, o.ask, o.why) if o.keep else r, ensure_ascii=False))
        return
    if o.seed and o.span:
        m = re.fullmatch(r"(-?\d+)\s*(?:至|到|~|\.\.)\s*(-?\d+)", o.span)
        if not m or o.rate is not None:
            raise SystemExit("掷数目：--取 3至7。区间先写进事件的算式再掷，不与 --率 同用")
        r = roll_int(o.seed, int(m[1]), int(m[2]))
        print(json.dumps(register(o.keep, r, o.ask, o.why) if o.keep else r, ensure_ascii=False))
        return
    if o.seed:
        if o.rate is None or not 0 <= o.rate <= 1:
            raise SystemExit("先写率再掷：--率 0 到 1 之间")
        r = roll(o.seed, o.rate)
        print(json.dumps(register(o.keep, r, o.ask, o.why) if o.keep else r, ensure_ascii=False))
        return
    w = World()
    if o.自检:
        sys.exit(0 if selfcheck(w) else 1)
    if o.列:
        for p in w.people.values():
            print(p["id"], p.get("姓名"), w.name(p.get("所在")) or p.get("所在"), "薄档" if p.get("薄档") else "", sep="　")
        return
    if o.dossier and o.day:
        print(dossier(w, o.dossier, Day(o.day), o.log))
        return
    if not (o.who and o.day):
        ap.error("要 --人 与 --日")
    try:
        text, g = run(w, o.who, o.day, o.log, None, o.常识, o.提示, o.严, o.审读, o.ask, o.cont, o.发, o.verdict, o.备)
    except ValueError as e:
        raise SystemExit(str(e))
    print(text)
    if g.blocked:
        how = ("放行办法：他本来有权知道的，请管表的人把他补进那件秘密的「知情」，或在群体表里补他的归属；"
               "是别人传给他的，在事件的所见里写「走漏」；是笔误撞了词的，改写那一句。不许删词表。")
        note = "\n".join(f"- {where}｜{why}｜{x}" for where, why, x in g.blocked) + "\n" + how
        print(f"[拦单] 共 {len(g.blocked)} 句没有印。{how}", file=sys.stderr)
        if o.stoplist:
            Path(o.stoplist).write_text(note + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
