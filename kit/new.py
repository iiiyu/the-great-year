#!/usr/bin/env python3
"""起一部作品，或另起一个空白世界。只用标准库。

  python3 kit/new.py 作品 <短名> "<题名>"
  python3 kit/new.py 世界 <新目录> "<名字>"
"""
import json
import re
import shutil
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent


def lay(source, target, name):
    """照模板铺开。目标已经有了就停，不覆盖任何东西。"""
    if target.exists():
        sys.exit(f"已经有 {target}，换个名字，免得盖掉。")
    for p in sorted(source.rglob("*")):
        if not p.is_file() or p.name.startswith("."):
            continue
        out = target / p.relative_to(source)
        out.parent.mkdir(parents=True, exist_ok=True)
        text = p.read_text(encoding="utf-8")
        safe = json.dumps(name, ensure_ascii=False)[1:-1] if p.suffix == ".json" else name
        out.write_text(text.replace("{{名字}}", safe), encoding="utf-8")


def main():
    if len(sys.argv) != 4 or sys.argv[1] not in ("作品", "世界"):
        sys.exit(__doc__.strip())
    kind, where, name = sys.argv[1], sys.argv[2], sys.argv[3].strip()
    if not name or re.search(r"[\x00-\x1f<>]", name):
        sys.exit("名字不能空着，也不能有换行和尖括号。")
    if kind == "作品":
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", where) or where in ("art", "novels", "film", "companion", "gate", "answer"):
            sys.exit("短名只用小写字母、数字和短横，比如 salt-seller，也不能跟已有的重名。")
        target = KIT.parent / "works" / where
        lay(KIT / "模板/作品", target, name)
        print(f"建好了 works/{where}/。写好几章，就把目录.json 里的 published 改成几，网站就会显示。volumes 里的 to 是全书打算写到第几章。")
    else:
        target = Path(where).expanduser().resolve()
        lay(KIT / "模板/世界", target, name)
        (target / "kit").mkdir()
        for f in ("check_world.py", "new.py"):
            shutil.copy(KIT / f, target / "kit" / f)
        shutil.copytree(KIT / "模板/作品", target / "kit/模板/作品")
        (target / ".gitignore").write_text(".DS_Store\n__pycache__/\n.env\n.env.*\n*.pem\n*.key\nnode_modules/\n", encoding="utf-8")
        print(f"建好了 {target}。从 world/天地.md 填起，再跑 python3 kit/check_world.py。要留改动记录，就在里面 git init。")


if __name__ == "__main__":
    main()
