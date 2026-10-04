#!/usr/bin/env python3
"""统计 wiki 实际 mermaid 图数量与分布（自审用）。"""

from __future__ import annotations

import pathlib

WIKI = pathlib.Path(r"C:\Users\leo19\AppData\Local\Temp\star-wiki-work")
FENCE = "```mermaid"

total = 0
rows = []
for f in sorted(WIKI.glob("*.md")):
    n = f.read_text(encoding="utf-8").count(FENCE)
    rows.append((f.name, n))
    total += n

for name, n in rows:
    if n:
        print(f"{name:<34} {n}")
print(f"\nTOTAL mermaid = {total}")
print(f"pages with 0 mermaid = {[r[0] for r in rows if r[1] == 0]}")
print(f"total pages = {len(rows)}")
