# Docs Index

> **EN** — The repository holds 1,392 markdown files under docs.
> The IPA V-model documents are a small group inside a large corpus.
> This page shows the corpus structure and the entry points.
>
> **中文** — 仓库 `docs/` 下有 1,392 篇 markdown。IPA V 模型文档只是其中的一个小群体。本页给出语料结构与入口。

---

## 1. 总量

| 类型 | 数量 |
|---|---:|
| 全部 `.md` | **1,392** |
| REPORT（实施/复盘报告） | 178 |
| ADR | 28 |
| SRS（要件定義書） | 22 |
| BD（基本設計書） | 19 |
| DD（詳細設計書） | 19 |
| HANDOFF | 4 |
| 其他 | 1,122 |

DD 计数说明：19 是全 `docs/` 范围内的 `DD-*` 文件数；`docs/design/` 下为 17 个，其余 2 个在 `docs/architecture/` 等子目录。

## 2. 语料结构

```mermaid
flowchart TB
    D["docs/ · 1392 md"]
    D --> R["reports/ · 239"]
    D --> N["wiki/docswiki/nodes/ · 179"]
    D --> B["briefs/ · 135"]
    D --> I["data-design/ipa-detail/tables/ · 96"]
    D --> T["wiki/pgwiki/20-database/_table/ · 93"]
    D --> C["wiki/pgwiki/10-workspace/_crates/ / 52"]
    D --> DS["design/ · 40"]
    D --> S["specs/ · 38"]
    D --> A["architecture/ · 多 view"]
    D --> RE["requirements/ · 23"]
    D --> P["plans/ · 20"]
    D --> RFC["rfcs/ · 15"]
    D --> PO["poc/ · 15"]
```

| 目录 | 数量 | 性质 |
|---|---:|---|
| `reports/` | 239 | 实施报告、复盘报告，过程产物 |
| `wiki/docswiki/nodes/` | 179 | 设计拓扑节点笔记 |
| `briefs/` | 135 | 任务卡与 brief |
| `data-design/ipa-detail/tables/` | 96 | IPA 数据设计表 |
| `wiki/pgwiki/20-database/_table/` | 93 | 数据库表卡 |
| `wiki/pgwiki/10-workspace/_crates/` | 52 | crate 索引卡 |
| `design/` | 40 | BD / DD / charts |
| `specs/` | 38 | 单域 spec |
| `requirements/` | 23 | SRS |
| `plans/` | 20 | 计划 |
| `rfcs/` | 15 | RFC |
| `poc/` | 15 | 概念验证 |
| `architecture/2026-08-26-upgrade/adr/` | 37 | 架构决策 |
| `architecture/2026-08-26-upgrade/spec/acceptance/` | 17 | 验收 spec |
| `wiki/pgwiki/30-architecture/adr/` | 27 | ADR 镜像 |
| `wiki/pgwiki/20-database/_schema/` | 26 | schema 卡 |
| `docs/` 根 | 27 | 入口与索引 |

## 3. IPA V 模型

```mermaid
flowchart LR
    S["SRS 22<br/>要件定義書"] --> B["BD 19<br/>基本設計書"] --> D["DD 19<br/>詳細設計書"] --> A["ADR 28<br/>架构决策"] --> I["REPORT 178<br/>实施报告"]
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
git -C D:/Star ls-tree -r --name-only origin/main -- docs | grep '\.md$'
python D:/Star-wiki/tools/extract.py --repo D:/Star --ref origin/main --out atlas.json
python D:/Star-wiki/tools/summary.py atlas.json
```

## 已知缺口

- 1,122 篇「其他」未细分，命名规则不统一
- docswiki 的 MOC 列出 152 份节点笔记，`ls-tree` 实际为 179 个文件，两者口径不同（笔记数 vs 文件数）
- 多套自动生成索引（pgwiki MOC、表卡、crate 卡）生成后未重跑，存在滞后
- 报告类文档 178 篇占语料 12.8%，查阅时噪声较大，缺少状态标记

---

相关页面：[ADR-Audit](ADR-Audit) · [Architecture-Overview](Architecture-Overview) · [Design-vs-Implemented](Design-vs-Implemented) · [Crate-Browser](Crate-Browser)
