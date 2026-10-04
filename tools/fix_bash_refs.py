#!/usr/bin/env python3
"""把 wiki 页面 bash 代码块内的 git 取证命令由 origin/main 改为 dev。

上一版 fix_ref_provenance.py 只改反引号内联代码，漏掉了 ```bash 围栏块。
本版只处理围栏块内、行首为 git 命令的行，叙述性文字一律不动。
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

WIKI = Path(r"C:\Users\leo19\AppData\Local\Temp\star-wiki-work")
BASH_BLOCK = re.compile(r"(```bash\n)(.*?)(```)", re.S)
GIT_LINE = re.compile(r"^(\s*(?:#\s*)?.*\bgit\b.*)$", re.M)


def fix_block(m: re.Match[str]) -> str:
    head, body, tail = m.group(1), m.group(2), m.group(3)

    def repl(mo: re.Match[str]) -> str:
        line = mo.group(1)
        if "origin/main" not in line:
            return line
        return line.replace("origin/main", "dev")

    return head + GIT_LINE.sub(repl, body) + tail


def main() -> int:
    n_files = 0
    for md in sorted(WIKI.glob("*.md")):
        text = md.read_text(encoding="utf-8")
        new = BASH_BLOCK.sub(fix_block, text)
        if new != text:
            md.write_text(new, encoding="utf-8")
            print(f"[updated] {md.name}")
            n_files += 1
    print(f"\n[done] {n_files} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
