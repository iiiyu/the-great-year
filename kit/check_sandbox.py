#!/usr/bin/env python3
"""《大椿》自己的数目对不对得上：路程、天时、钱粮、修为、人物。几项同时跑。"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JOBS = """anchor_check
beast_check
opening_check
opening_snapshot_check
factions_check
people_check
xiuxing_check
ledger
climate
season --自检
realm --自检
geo --check
geo --sea
brief --自检
guard --自检
jinian --自检
groups --查
charts --查""".splitlines()


def run(job):
    name, *args = job.split()
    try:
        r = subprocess.run([sys.executable, "-B", str(ROOT / f"tools/sandbox/{name}.py"), *args], cwd=ROOT, capture_output=True, text=True, timeout=300)
        return job, r.returncode, (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired:
        return job, 1, "超过五分钟"


with ThreadPoolExecutor(max(1, min(4, (os.cpu_count() or 2) - 1))) as pool:
    results = list(pool.map(run, JOBS))
failed = [r for r in results if r[1]]
for job, code, out in failed:
    print(f"== {job}，退出码 {code}\n" + "\n".join(out.splitlines()[-25:]))
print(f"{len(results)} 项，{len(failed)} 项没有通过。")
sys.exit(1 if failed else 0)
