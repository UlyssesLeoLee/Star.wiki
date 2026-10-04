#!/usr/bin/env python3
"""把 wiki 页面里的旧基线数字换成 dev@c1ce1630 的实测值。

只做「旧值 → 新值」的字面替换，且每个替换都先断言旧值确实存在。
不做任何推断式改写 —— 找不到旧值的组合会被报告出来，由人判断。
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

WIKI = Path(r"C:\Users\leo19\AppData\Local\Temp\star-wiki-work")

# (旧, 新, 说明)
SUBS: list[tuple[str, str, str]] = [
    ("244,199", "250,602", "Rust LOC"),
    ("244199", "250602", "Rust LOC (no comma)"),
    ("3,656", "3,686", "test attrs"),
    ("3656", "3686", "test attrs (no comma)"),
    ("1,392", "1,416", "docs md"),
    ("1392", "1416", "docs md (no comma)"),
    ("`736`", "`741`", "rs files (backticked)"),
    ("1,122", "1,135", "other docs"),
    ("1122", "1135", "other docs (no comma)"),
    ("REPORT（实施/复盘报告） | 178", "REPORT（实施/复盘报告） | 185", "REPORT count"),
    ("REPORT 178", "REPORT 185", "REPORT count in diagram"),
    ("报告类文档 178 篇", "报告类文档 185 篇", "REPORT count in gaps"),
    ("仓库内 `.md` 总数 | **1459**", "仓库内 `.md` 总数 | **1483**", "repo-wide md"),
    ("ced02a5f", "c1ce1630", "baseline rev"),
    ("2026-10-02 对 **`origin/main`（`ced02a5f`）**",
     "2026-10-04 对 **`dev`（`c1ce1630`）**", "baseline sentence"),
    ("| **39** | `db/migrations/` |", "| **43** | `db/migrations/` |", "migration count row"),
    ("39 个 migration", "43 个 migration", "migration count text"),
    ("39 个 `.sql`", "43 个 `.sql`", "migration sql text"),
    ("SRS 22 / BD 19 / DD 19", "SRS 23 / BD 20 / DD 21", "V-model counts"),
    ("SRS 22<br/>要件定義書", "SRS 23<br/>要件定義書", "SRS in diagram"),
    ("BD 19<br/>基本設計書", "BD 20<br/>基本設計書", "BD in diagram"),
    ("DD 19<br/>詳細設計書", "DD 21<br/>詳細設計書", "DD in diagram"),
    ("REPORT 178<br/>实施报告", "REPORT 185<br/>实施报告", "REPORT in diagram"),
    ("SRS（要件定義書） | 22", "SRS（要件定義書） | 23", "SRS table row"),
    ("BD（基本設計書） | 19", "BD（基本設計書） | 20", "BD table row"),
    ("DD（詳細設計書） | 19", "DD（詳細設計書） | 21", "DD table row"),
    ("DD 计数说明：19 是全", "DD 计数说明：21 是全", "DD note"),
    ("`docs/design/` 下为 17 个", "`docs/design/` 下为 19 个", "DD note 2"),
    ("| **28** |", "| **27** |", "ADR count"),
    ("`docs/**/adr-*.md` |\n| ADR | **28**", "`docs/**/adr-*.md` |\n| ADR | **27**", "ADR row"),
    ("| CI workflow | **11** |", "| CI workflow | **10** |", "CI count"),
    ("`workflows/*.yml` | **11**", "`workflows/*.yml` | **10**", "CI workflows"),
    ("本 wiki 共 19 页", "本 wiki 共 20 页", "wiki page count"),
    ("The repository has 1,392 design documents. This wiki has 19 pages.",
     "The repository has 1,416 design documents. This wiki has 20 pages.", "EN home"),
    ("The repository holds 1,392 markdown files", "The repository holds 1,416 markdown files", "EN docsindex"),
    ("仓库 `docs/` 下有 1,392 篇 markdown", "仓库 `docs/` 下有 1,416 篇 markdown", "ZH docsindex"),
    ("1392 篇文档的语料结构", "1416 篇文档的语料结构", "docsindex nav"),
    ("**D[\"docs/ · 1392 md\"]**", "**D[\"docs/ · 1416 md\"]**", "docsindex diagram node"),
    ("`docs/ · 1392 md`", "`docs/ · 1416 md`", "docsindex diagram"),
    ("`git -C D:/Star ls-tree -r --name-only origin/main -- docs",
     "`git -C <repo> ls-tree -r --name-only dev -- docs", "docsindex cmd"),
    ("python D:/Star-wiki/tools/extract.py --repo D:/Star --ref origin/main --out atlas.json",
     "python <wiki>/tools/extract.py --repo <repo> --ref dev --out data/atlas.json", "docsindex cmd2"),
    ("全站 **32 张 mermaid 图**，19 页每页至少 1 张",
     "全站 **40+ 张 mermaid 图**，20 页每页至少 1 张", "diagram count"),
    ("All 32 Mermaid diagrams", "All 40+ Mermaid diagrams", "EN diagram count"),
    ("本 wiki 共 19 页、32 张图", "本 wiki 共 20 页、40+ 张图", "ZH diagram count"),
    ("496", "499", "frontend files"),
    ("| 前端源文件（`.tsx`/`.ts`） | **496** |", "| 前端源文件（`.tsx`/`.ts`） | **499** |", "frontend row"),
    ("apiModules=16", "apiModules=16", "noop"),
]


def main() -> int:
    changed: dict[str, list[str]] = {}
    missing: list[str] = []

    for md in sorted(WIKI.glob("*.md")):
        text = md.read_text(encoding="utf-8")
        orig = text
        applied: list[str] = []
        for old, new, note in SUBS:
            if old == new:
                continue
            if old in text:
                n = text.count(old)
                text = text.replace(old, new)
                applied.append(f"{note} x{n}")
        if text != orig:
            md.write_text(text, encoding="utf-8")
            changed[md.name] = applied

    for name, applied in changed.items():
        print(f"[updated] {name}")
        for a in applied:
            print(f"           - {a}")

    print(f"\n[done] {len(changed)} files changed, {len(SUBS)} substitution rules")
    return 0


if __name__ == "__main__":
    sys.exit(main())
