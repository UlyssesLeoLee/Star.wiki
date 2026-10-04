# Docs Index

> **EN** — The repository holds 1,416 markdown files under docs.
> The IPA V-model documents are a small group inside a large corpus.
> This page shows the corpus structure and the entry points.
>
> **中文** — 仓库 `docs/` 下有 1,416 篇 markdown。IPA V 模型文档只是其中的一个小群体。本页给出语料结构与入口。

---

## 1. 总量

| 类型 | 数量 |
|---|---:|
| 全部 `.md` | **1,416** |
| REPORT（实施/复盘报告） | 185 |
| ADR | 28 |
| SRS（要件定義書） | 23 |
| BD（基本設計書） | 20 |
| DD（詳細設計書） | 21 |
| HANDOFF | 4 |
| 其他 | 1,135 |

DD 计数说明：21 是全 `docs/` 范围内 `^DD-` 精确匹配的 `DD-*` 文件数（`docs/design/` 下 18 个，`docs/detailed-design/` 下 3 个）。另有 3 份小写 `dd-*` 位于 `docs/briefs/`，属 brief 而非正式 DD，未计入。

ADR 计数说明：28 是全 `docs/` 范围内 `adr-*.md` 的文件数 —— 其中 27 份是 `wiki/pgwiki/30-architecture/adr/` 下的镜像卡，另 1 份位于 `docs/briefs/`。编号 0034 重号 2 个，缺号 42/48，详见 [ADR-Audit](ADR-Audit)。

## 2. 语料结构

```mermaid
flowchart TB
    D["docs/ · 1416 md"]
    D --> R["reports/ · 248"]
    D --> N["wiki/docswiki/nodes/ · 179"]
    D --> B["briefs/ · 165"]
    D --> DE["design/ · 65"]
    D --> I["data-design/ipa-detail/tables/ · 96"]
    D --> T["wiki/pgwiki/20-database/_table/ · 93"]
    D --> C["wiki/pgwiki/10-workspace/_crates/ · 52"]
    D --> S["specs/ · 38"]
    D --> RE["requirements/ · 24"]
    D --> P["plans/ · 20"]
    D --> RFC["rfcs/ · 15"]
    D --> PO["poc/ · 15"]
    D --> A["architecture/ · 14 view"]
```

| 目录 | 数量 | 性质 |
|---|---:|---|
| `reports/` | 248 | 实施报告、复盘报告，过程产物 |
| `wiki/docswiki/nodes/` | 179 | 设计拓扑节点笔记 |
| `briefs/` | 165 | 任务卡与 brief |
| `data-design/ipa-detail/tables/` | 96 | IPA 数据设计表 |
| `wiki/pgwiki/20-database/_table/` | 93 | 数据库表卡 |
| `design/` | 65 | BD / DD / charts |
| `wiki/pgwiki/10-workspace/_crates/` | 52 | crate 索引卡 |
| `specs/` | 38 | 单域 spec |
| `requirements/` | 24 | SRS |
| `plans/` | 20 | 计划 |
| `rfcs/` | 15 | RFC |
| `poc/` | 15 | 概念验证 |
| `architecture/2026-08-26-upgrade/adr/` | 37 | 架构决策 |
| `architecture/2026-08-26-upgrade/spec/acceptance/` | 17 | 验收 spec |
| `wiki/pgwiki/30-architecture/adr/` | 27 | ADR 镜像 |
| `wiki/pgwiki/20-database/_schema/` | 26 | schema 卡 |
| `docs/` 根 | 27 | 入口与索引 |

> 目录计数于 2026-10-04 对 `dev@c1ce1630` 工作区实测。`reports/` +9、`briefs/` +30、`design/` +25 是本轮相对旧基线的主要增长。

## 3. IPA V 模型

```mermaid
flowchart LR
    S["SRS 23<br/>要件定義書"] --> B["BD 20<br/>基本設計書"] --> D["DD 21<br/>詳細設計書"] --> A["ADR 28<br/>架构决策"] --> I["REPORT 185<br/>实施报告"]
    S -.->|签字栏追溯| B
    B -.->|签字栏追溯| D
```

- SRS：`docs/requirements/SRS-*.md`
- BD / DD：`docs/design/BD-*.md`、`DD-*.md`
- 架构：`docs/architecture/<view>/`
- 复盘：`docs/reports/`

## 4. 两条 wiki 线

仓库内有两套并行 wiki 体系，都不是 GitHub wiki：

| 体系 | 位置 | 性质 | 状态 |
|---|---|---|---|
| docswiki | `docs/wiki/docswiki/` | Obsidian 风格，7 篇主拓扑 + 152 份节点笔记 + `.canvas` | 主线，内容较新 |
| pgwiki | `docs/wiki/pgwiki/` | MOC + ADR 索引 + 100 表卡 + issue 页 | 部分索引已过期，见 [ADR-Audit](ADR-Audit) |

两套之间有一份差异分析文档：`docs/wiki/docswiki/99-docswiki-vs-pgwiki-diff.md`。

<details>
<summary>Obsidian Canvas 不在 GitHub wiki 渲染</summary>

`docswiki/canvas/` 下有 10 个 `.canvas` 文件（Obsidian 插件格式）。GitHub wiki 不渲染这种格式。内容已重写为 mermaid，见 [Architecture-Overview](Architecture-Overview)。

</details>

## 5. 入口路径

| 目的 | 路径 |
|---|---|
| AI agent 硬约束 | `AGENTS.md` |
| 投资人摘要 | `README.md` |
| 跨域变更 | `CHANGELOG.md` |
| 跨 session 续做 | `docs/reports/HANDOFF-*.md` |
| 质量门 | `AGENTS.md` §4 |
| 领域 crate 接入顺序 | `docs/architecture/2026-08-26-upgrade/spec/integration/` |
| 编排设计 | `docs/architecture/2026-09-03-langgraph/` |
| 运行时设计 | `docs/architecture/2026-09-03-agent-runtime/` |
| 数据库设计规则 | `docs/data-design/ipa-detail/00-CLASSIFICATION-RULES.md` |

## 6. 完整清单如何取

```bash
git -C D:/Star ls-tree -r --name-only dev -- docs | grep '\.md$'
python <wiki>/tools/extract.py --repo <repo> --ref dev --out data/atlas.json
python D:/Star-wiki/tools/summary.py atlas.json
```

## 已知缺口

- 1,135 篇「其他」未细分，命名规则不统一
- 上表 12 个主要目录合计 1,010 篇，剩余 406 篇散在其余 20+ 子目录，未逐个列举
- docswiki 的 MOC 列出 152 份节点笔记，`ls-tree` 实际为 179 个文件，两者口径不同（笔记数 vs 文件数）
- 多套自动生成索引（pgwiki MOC、表卡、crate 卡）生成后未重跑，存在滞后 —— 本轮已修正 `30-architecture/MOC.md`（5 view → 16 view）
- 报告类文档 185 篇占语料 13.1%，查阅时噪声较大，缺少状态标记
- `docs/briefs/` 已膨胀到 165 篇且命名不统一（`dd-` 小写与正式 DD 混放），是分类歧义的主要来源

---

相关页面：[ADR-Audit](ADR-Audit) · [Architecture-Overview](Architecture-Overview) · [Design-vs-Implemented](Design-vs-Implemented) · [Crate-Browser](Crate-Browser)
