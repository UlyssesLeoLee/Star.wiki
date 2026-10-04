#!/usr/bin/env python3
"""按行号改写 ADR-Index.md 的 view 计数行。

匹配串从文件实际内容读取（见 patch_adr_index.py 的 PREV），不做猜测。
fail-closed：匹配数不等于预期即退出，不静默通过。
"""

from __future__ import annotations

import pathlib

P = pathlib.Path(r"C:\Users\leo19\AppData\Local\Temp\star-wiki-work\ADR-Index.md")
lines = P.read_text(encoding="utf-8").splitlines(keepends=True)

# 直接按行号定位 —— 此前靠猜中文子串连续失败两次，改用不依赖中文内容的前缀。
IDX_14 = 13  # "ADR 分布在 `docs/architecture/` 下的**15 个** view 目录中..."
IDX_30 = 29  # "ADR 密度最高的三个 view 是 ..."

NEW_14 = (
    "ADR 分布在 `docs/architecture/` 下的 **14 个** view 目录中。"
    "索引滞后问题已于 2026-10-04 修复：pgwiki MOC 当时只列 5 个 view，"
    "现已补到 **16 个**（14 个既有目录 + 2 个本轮新增的实测 view）。\n"
)

NEEDLE_30 = "ADR 密度最高的三个 view 是"
NEW_30_TAIL = (
    " 实测于 `dev@c1ce1630`：ADR 实际为 27 份 pgwiki 镜像卡"
    "（另 1 份在 `docs/briefs/`），编号重号 0034 两个，缺号 42/48。\n"
)

hit14 = hit30 = 0
if not lines[IDX_14].startswith("ADR 分布在 `docs/architecture/`"):
    raise SystemExit(f"line {IDX_14+1} is not the view-count line (fail-closed)")
lines[IDX_14] = NEW_14
hit14 = 1

if not lines[IDX_30].startswith(NEEDLE_30):
    raise SystemExit(f"line {IDX_30+1} is not the density line (fail-closed)")
lines[IDX_30] = lines[IDX_30].rstrip("\n") + NEW_30_TAIL
hit30 = 1

if hit14 != 1 or hit30 != 1:
    raise SystemExit(f"expected 1+1 matches, got {hit14}+{hit30} (fail-closed)")

P.write_text("".join(lines), encoding="utf-8")
print(f"[ok] patched line14 ({hit14}) and line30 ({hit30})")
