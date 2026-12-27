#!/usr/bin/env python3
"""查断链、密钥、邮箱、本机路径、不能公开的文件和 world.json。只用标准库，不联网。

  python3 kit/check_world.py [目录]
"""
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

TEXT = {".md", ".json", ".py", ".mjs", ".js", ".ts", ".tsx", ".css", ".html", ".svg", ".yml", ".yaml", ".txt", ".toml", ""}
SKIP = {"node_modules", ".git", ".cloudflare", ".react-router", "__pycache__", "generated", "media", "build"}
BAD_FILE = re.compile(r"(^\.env($|\.(?!example$)))|\.(pem|key|p12|p8|jks|keystore|mobileprovision)$", re.I)
LEAKS = {
    "像是密钥": re.compile(r"sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{30,}|AKIA[0-9A-Z]{16}|AIza[\w-]{35}|xox[abprs]-[\w-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY"),
    "本机路径": re.compile(r"/Users/[A-Za-z0-9._-]+/|/home/[a-z0-9._-]+/|[A-Z]:\\Users\\"),
    "邮箱": re.compile(r"[A-Za-z0-9._%+-]+@(?!users\.noreply\.github\.com|example\.(?:com|org))[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.(?:com|org|net|io|cn|art|dev|me|ai|app|co|edu)\b"),
}
PLACEHOLDER = {"一句话": "用一句话说清", "不可推翻": "写三到十条", "授权": "先想好别人"}
NO_LEAK_CHECK = {"package-lock.json", "check_world.py"}


def slug(text):
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[*`]", "", text).strip().lower()
    return re.sub(r"\s", "-", re.sub(r"[^\w\s-]", "", text))


def anchors(path, cache={}):
    if path not in cache:
        seen, out = {}, set()
        body = re.sub(r"```.*?```", "", path.read_text(encoding="utf-8"), flags=re.S)
        for m in re.finditer(r"^#{1,6}\s+(.+?)\s*$", body, re.M):
            s = slug(m[1])
            n = seen.get(s, 0)
            seen[s] = n + 1
            out.add(f"{s}-{n}" if n else s)
        out |= set(re.findall(r'<a\s+(?:id|name)="([^"]+)"', body))
        cache[path] = out
    return cache[path]


def files(root):
    """有 git 就只查要提交的，没有就全查。"""
    try:
        top = subprocess.run(["git", "-C", str(root), "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True).stdout.strip()
        if Path(top).resolve() == root:
            names = subprocess.run(["git", "-C", str(root), "ls-files", "-co", "--exclude-standard", "-z"], capture_output=True, check=True).stdout.decode().split("\0")
            return [root / n for n in names if n and (root / n).is_file()]
    except (OSError, subprocess.CalledProcessError):
        pass
    return [p for p in root.rglob("*") if p.is_file() and not SKIP & set(p.relative_to(root).parts)]


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent).resolve()
    bad, todo, links, listed = [], [], 0, files(root)
    if (root / "world.json").exists():
        try:
            w = json.loads((root / "world.json").read_text(encoding="utf-8"))
            for k in ("名称", "一句话", "导读", "不可推翻", "授权"):
                if not w.get(k):
                    bad.append(f"world.json：缺「{k}」")
            for k, v in PLACEHOLDER.items():
                if v in json.dumps(w.get(k), ensure_ascii=False):
                    todo.append(f"world.json：「{k}」还是模板里的话")
            if w.get("导读") and not (root / w["导读"]).is_file():
                bad.append(f"world.json：导读指向的 {w['导读']} 不在")
        except (ValueError, AttributeError) as e:
            bad.append(f"world.json：读不出来，{e}")
    else:
        bad.append("没有 world.json")
    for p in listed:
        name = p.relative_to(root).as_posix()
        if BAD_FILE.search(p.name):
            bad.append(f"{name}：这种文件不能进仓库")
        if p.suffix.lower() not in TEXT:
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if p.name not in NO_LEAK_CHECK:
            for kind, pattern in LEAKS.items():
                m = pattern.search(text)
                if m:  # 只报在哪一行，不把内容打到公开的日志里
                    bad.append(f"{name}:{text.count(chr(10), 0, m.start()) + 1}：{kind}")
        if p.suffix == ".json":
            try:
                json.loads(text)
            except ValueError as e:
                if p.name != "tsconfig.json":
                    bad.append(f"{name}：JSON 读不出来，{e}")
        if p.suffix != ".md" or "kit/模板/" in name:
            continue
        body = re.sub(r"```.*?```|`[^`\n]*`", "", text, flags=re.S)
        for m in re.finditer(r"\]\(<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\)", body):
            href = unquote(m[1])
            if re.match(r"[a-z][a-z0-9+.-]*:|//", href, re.I):
                continue
            links += 1
            where, _, mark = href.partition("#")
            target = (p.parent / where).resolve() if where else p
            if root not in target.parents and target != root:
                bad.append(f"{name}：链接出了仓库 {href}")
            elif not target.exists():
                bad.append(f"{name}：断链 {href}")
            elif mark and target.suffix == ".md" and slug(mark) not in anchors(target):
                bad.append(f"{name}：没有这一节 {href}")
    for b in bad[:80]:
        print(b)
    for t in todo:
        print(f"还没填：{t}")
    print(f"查过 {len(listed)} 个文件、{links} 条站内链接，{len(bad)} 处有问题。")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
