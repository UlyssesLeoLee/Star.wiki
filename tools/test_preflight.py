#!/usr/bin/env python3
"""preflight 变异测试：证明它真有牙，而不是「永远绿」。

对每个用例：
  1. 备份原文件
  2. 注入一个已知违规（或不注入，作为对照组）
  3. 跑 preflight，记录 exit code
  4. 还原文件

判据（缺一不可）：
  (a) 注入违规的用例必须 exit 2
  (b) 不注入的对照组必须 exit 0
  (c) 不能靠「因为错误的原因变红」蒙混 —— 故对每个注入用例断言诊断文本本身出现
"""

from __future__ import annotations

import pathlib
import subprocess
import sys

WIKI = pathlib.Path(r"C:\Users\leo19\AppData\Local\Temp\star-wiki-work")
PREFLIGHT = WIKI / "tools" / "preflight.py"

# (用例名, 目标文件, 原文, 注入文本, 期望诊断片段)
CASES: list[tuple[str, str, str, str, str]] = [
    (
        "stale LOC in Home",
        "Home.md",
        "250,602",
        "244,199",
        "stale LOC",
    ),
    (
        "stale group-api count",
        "Crate-Browser.md",
        "Group API 16",
        "Group API 15",
        "stale Group API",
    ),
    (
        "stale migration count",
        "DB-Tables.md",
        "43 个 .sql",
        "39 个 .sql",
        "stale migration",
    ),
    (
        "stale wiki page count",
        "Home.md",
        "This wiki has 20 pages",
        "This wiki has 19 pages",
        "stale wiki 19 pages",
    ),
    (
        "broken internal link",
        "Glossary.md",
        "(Home)",
        "(No-Such-Page-xyz)",
        "broken link",
    ),
    (
        "missing image",
        "Home.md",
        "# Star",
        "# Star\n\n![x](images/__nope__.png)",
        "missing image",
    ),
    (
        "diagram index points to bad section",
        "Home.md",
        "§2",
        "§99",
        "diagram index",
    ),
    # 反例守卫：这些必须仍然 PASS，否则规则过宽
    (
        "CONTROL: intentional changelog arrow kept",
        "Home.md",
        "LOC 244,199→**250,602**",
        "LOC 244,199→**250,602**",
        None,
    ),
    (
        "CONTROL: legit line ref 499 untouched",
        "Engineering-Run-and-Worktree.md",
        "COMMENT :499",
        "COMMENT :499",
        None,
    ),
]


def run_gate() -> tuple[int, str]:
    r = subprocess.run(
        [sys.executable, "-X", "utf8", str(PREFLIGHT)],
        capture_output=True,
        cwd=str(WIKI),
    )
    return r.returncode, r.stdout.decode("utf-8", "replace")


def main() -> int:
    base_code, base_out = run_gate()
    print(f"[baseline] exit={base_code}")
    if base_code != 0:
        print("[FAIL] baseline not green — fix current state first")
        print(base_out)
        return 2

    failures: list[str] = []
    for name, fname, old, new, expect in CASES:
        p = WIKI / fname
        orig = p.read_text(encoding="utf-8")
        if old not in orig:
            failures.append(f"{name}: anchor not found in {fname} ({old!r})")
            print(f"[SKIP] {name} — anchor missing")
            continue
        try:
            p.write_text(orig.replace(old, new, 1), encoding="utf-8")
            code, out = run_gate()
        finally:
            p.write_text(orig, encoding="utf-8")

        if expect is None:
            ok = code == 0
            verdict = "OK  " if ok else "BAD "
            print(f"[{verdict}] {name}: exit={code} (expect 0)")
            if not ok:
                failures.append(f"{name}: control case went red (exit {code})")
                out_lines = [l for l in out.splitlines() if "[err]" in l]
                print("       unexpected:", out_lines[:3])
        else:
            got_diag = expect in out
            ok = code == 2 and got_diag
            verdict = "OK  " if ok else "BAD "
            print(f"[{verdict}] {name}: exit={code} diag={got_diag} (expect 2 + '{expect}')")
            if not ok:
                failures.append(f"{name}: exit={code} diag={got_diag}")
                print("       out:", [l for l in out.splitlines() if "[err]" in l][:3])

    # 还原后必须重新变绿
    final_code, _ = run_gate()
    print(f"\n[restore-check] exit={final_code}")
    if final_code != 0:
        failures.append("files not restored cleanly")

    print(f"\n{'='*54}")
    if failures:
        print(f"[MUTATION TEST] FAIL — {len(failures)} problem(s):")
        for f in failures:
            print(f"  - {f}")
        return 2
    print(f"[MUTATION TEST] PASS — {len(CASES)} cases, gate has teeth")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
