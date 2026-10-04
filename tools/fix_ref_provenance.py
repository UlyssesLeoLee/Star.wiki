#!/usr/bin/env python3
"""把 wiki 页面里指向 origin/main 的取证命令改为 dev（当前实测基线）。

同时修正 Home.md 基线表格中漏改的 `736`（Rust 源文件数，真实值 741）。
只改「取证命令」性质的字符串，不改任何叙述性文字。
"""

from __future__ import annotations

import re
from pathlib import Path

WIKI = Path(r"C:\Users\leo19\AppData\Local\Temp\star-wiki-work")

# 只替换出现在反引号内的 git 取证命令引用
CMD_SUBS = [
    ("origin/main:crates/", "dev:crates/"),
    ("origin/main:Cargo.toml", "dev:Cargo.toml"),
    ("origin/main -- crates", "dev -- crates"),
    ("origin/main -- docs", "dev -- docs"),
    ("origin/main -- frontend", "dev -- frontend"),
    ("origin/main -- db/migrations", "dev -- db/migrations"),
    ("origin/main -- .github", "dev -- .github"),
    ("--ref origin/main", "--ref dev"),
    ("origin/main", "dev"),
]


def main() -> int:
    total = 0
    for md in sorted(WIKI.glob("*.md")):
        text = md.read_text(encoding="utf-8")
        orig = text
        for old, new in CMD_SUBS:
            # 只在反引号包裹的代码片段内替换
            text = re.sub(
                r"(`[^`\n]*?)" + re.escape(old) + r"([^`\n]*?`)",
                lambda m, new=new: m.group(1) + new + m.group(2),
                text,
            )
        # Home.md 基线表格里漏改的 736
        if md.name == "Home.md":
            text = text.replace(
                "| Rust 源文件 | **736** |", "| Rust 源文件 | **741** |"
            )
            text = text.replace(
                "于 2026-10-02 对 **`origin/main`",
                "于 2026-10-04 对 **`dev`",
            )
            text = text.replace(
                "取证方式（对 `origin/main`）",
                "取证方式（对 `dev@c1ce1630`）",
            )
        if text != orig:
            md.write_text(text, encoding="utf-8")
            n = sum(1 for _ in re.finditer(r"dev", text))
            print(f"[updated] {md.name}")
            total += 1
    print(f"\n[done] {total} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
