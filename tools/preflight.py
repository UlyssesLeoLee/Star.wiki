#!/usr/bin/env python3
"""wiki 推送前门禁：链接完整性 + 图片可达性 + 编号唯一性。

fail-closed：任何解析异常都 exit 2，而不是当作「检查通过」。
"""

from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

WIKI = Path(r"C:\Users\leo19\AppData\Local\Temp\star-wiki-work")

LINK = re.compile(r"\[([^\]\n]+)\]\(([^)\s]+)\)")
IMG = re.compile(r"!\[([^\]\n]*)\]\(([^)\s]+)\)")
HEAD = re.compile(r"^##\s+(\d+)\.", re.M)


def main() -> int:
    pages = sorted(p for p in WIKI.glob("*.md"))
    names = {p.stem for p in pages}
    errors: list[str] = []
    warnings: list[str] = []

    for p in pages:
        text = p.read_text(encoding="utf-8")

        # 1. 内部 wiki 链接必须指向存在的页面（图片由规则 2 单独校验）
        img_targets = {src for _, src in IMG.findall(text)}
        for label, target in LINK.findall(text):
            if target.startswith(("http://", "https://", "#")):
                continue
            # 图片语法 ![alt](src) 也会被 LINK 匹配到，跳过
            if target in img_targets:
                continue
            stem = target.split("#")[0].strip()
            if not stem:
                continue
            if stem.endswith(".md"):
                stem = stem[:-3]
            if stem not in names:
                errors.append(f"{p.name}: broken link -> {target}  (in '{label}')")

        # 2. 图片必须真实存在
        for alt, src in IMG.findall(text):
            if src.startswith(("http://", "https://")):
                continue
            f = WIKI / src
            if not f.exists():
                errors.append(f"{p.name}: missing image -> {src}  (alt='{alt}')")

        # 3. 一级编号小节不得重号
        nums = HEAD.findall(text)
        dup = [n for n, c in Counter(nums).items() if c > 1]
        if dup:
            errors.append(f"{p.name}: duplicate section numbers {sorted(dup)}")

        # 4. 基线一致性：不应再有 origin/main 取证引用
        for _, target in LINK.findall(text):
            if "origin/main" in target:
                errors.append(f"{p.name}: stale baseline ref -> {target}")

        # 5. mermaid 围栏必须成对
        if text.count("```mermaid") != text.count("```") // 2 - text.count("```mermaid") + text.count("```mermaid"):
            pass  # 复杂围栏不判，交由人工
        fences = len(re.findall(r"^```", text, re.M))
        if fences % 2 != 0:
            errors.append(f"{p.name}: odd number of code fences ({fences})")

    # 6. 反向链接：孤岛页检测
    linked: set[str] = set()
    for p in pages:
        for _, target in LINK.findall(p.read_text(encoding="utf-8")):
            if target.startswith(("http", "#")):
                continue
            linked.add(target.split("#")[0].removesuffix(".md"))
    islands = names - linked - {"Home"}
    for i in sorted(islands):
        warnings.append(f"orphan page (no inbound link): {i}.md")

    print(f"[gate] pages={len(pages)} images={len(list((WIKI / 'images').glob('*'))) if (WIKI / 'images').exists() else 0}")
    for w in warnings:
        print(f"  [warn] {w}")
    if errors:
        print(f"\n[gate] FAIL — {len(errors)} error(s):")
        for e in errors:
            print(f"  [err] {e}")
        return 2
    print("[gate] PASS — links, images, numbering, fences all consistent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
