#!/usr/bin/env python3
"""检查旁传登记卡。只用标准库，不联网。用法：python3 kit/check_sidestories.py [目录]"""
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

LIMITS = {"题名": 40, "作者": 39, "类型": 10, "简介": 120, "网址": 300, "仓库": 300,
          "基于版本": 40, "年代": 40, "地点": 40, "正史剧透": 10, "AI参与": 80}
KINDS = {"小说", "漫画", "图集", "音乐", "影像", "游戏", "设定", "其他"}
SPOILERS = {"无", "轻", "重"}
NAME = re.compile(r"([a-z0-9](?:[a-z0-9-]{0,37}[a-z0-9])?)--([a-z0-9]+(?:-[a-z0-9]+)*)\.json")


def no_repeats(pairs):
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError("有重复的字段")
    return dict(pairs)


def web(url):
    try:
        u = urlsplit(url)
        return (u.scheme == "https" and "." in (u.hostname or "") and not u.username
                and not u.password and not re.search(r"[\s<>\"'\\]", url))
    except ValueError:
        return False


def check(path):
    try:
        card = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=no_repeats)
    except (ValueError, OSError) as e:
        if isinstance(e, json.JSONDecodeError):
            return [f"JSON 格式不对，第 {e.lineno} 行附近。看看是不是多了逗号、少了引号"], None
        return [f"读不出来：{e}"], None
    if not isinstance(card, dict):
        return ["最外层要是一组字段"], None
    bad = [f"缺「{k}」" for k in LIMITS if k not in card]
    bad += [f"不认得「{k}」" for k in card if k not in LIMITS]
    for k, most in LIMITS.items():
        v = card.get(k)
        if k not in card:
            continue
        if not isinstance(v, str) or not v.strip():
            bad.append(f"「{k}」要填文字")
        elif len(v) > most:
            bad.append(f"「{k}」最多 {most} 字，现在 {len(v)}")
        elif re.search(r"[<>\x00-\x1f\u202a-\u202e\u2066-\u2069]", v):
            bad.append(f"「{k}」里有不能用的符号")
    if bad:
        return bad, None
    if card["类型"] not in KINDS:
        bad.append("「类型」只能是：" + "、".join(sorted(KINDS)))
    if card["正史剧透"] not in SPOILERS:
        bad.append("「正史剧透」只能是：无、轻、重")
    bad += [f"「{k}」要是 https 网址" for k in ("网址", "仓库") if not web(card[k])]
    if not re.fullmatch(r"[0-9a-f]{40}", card["基于版本"]):
        bad.append("「基于版本」要填 40 位提交号，用 git merge-base HEAD upstream/main 查")
    if path.name != "_example.json":
        m = NAME.fullmatch(path.name)
        if not m:
            bad.append("文件名要像 用户名--作品短名.json，只用小写字母、数字和短横")
        elif m[1] != card["作者"].lower():
            bad.append("文件名里的用户名跟「作者」不一致")
    return bad, card


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "sidestories"
    if not root.is_dir():
        sys.exit(f"没有这个目录：{root}")
    failed, seen = 0, {}
    files = sorted(p for p in root.iterdir() if not p.name.startswith(".") and p.name != "README.md")
    for p in files:
        if p.is_symlink() or not p.is_file() or p.suffix != ".json":
            bad, card = ["这里只放 .json 登记卡"], None
        else:
            bad, card = check(p)
        if card and card["网址"].rstrip("/") in seen:
            bad.append(f"网址跟 {seen[card['网址'].rstrip('/')]} 重复")
        elif card:
            seen[card["网址"].rstrip("/")] = p.name
        for b in bad:
            print(f"{p.name}：{b}")
        failed += bool(bad)
    print(f"查过 {len(files)} 张卡，{failed} 个有问题。")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
