# Star

> **EN** — Star is a project-management platform rebuilt for the era where AI is a first-class workflow node. The repository is a Rust Cargo workspace plus a Next.js frontend: **105 crate directories** (97 workspace members, 736 `.rs` files, 40 `domain-*` and 31 `star-*` crates) and **1,397 design documents** under `docs/`. This wiki is the curated public map of the system — 13 pages covering architecture, orchestration, runtime, persistence, engineering navigation, CLI, quality gates, ADRs, roadmap and honest known gaps. Node-level notes and the full 100-table database catalogue deliberately stay in the repository so the wiki stays small enough to read end to end.
>
> **中文** — Star 是为「AI 即工作流节点」时代重做的项目管理平台。仓库本体是 Rust Cargo workspace + Next.js 前端：**105 个 crate 目录**（97 个 workspace member、736 个 `.rs` 文件、40 个 `domain-*` + 31 个 `star-*`），`docs/` 下 **1397 篇设计文档**。本 wiki 是面向外部读者的精选地图，共 13 页，覆盖架构、编排、运行时、持久化、工程导航、CLI、质量门、ADR、路线图和诚实的已知缺口。节点级笔记和 100 张数据库表刻意留在仓库里，让 wiki 保持「能一口气读完」的体量。

---

## 1. 项目定位

Star 不把 AI 当作旧工具的插件，而是把它当作工作流里的一等公民。三个由此推出的核心决策：

| 决策 | 含义 |
|---|---|
| **AI 是一等节点** | Agent 不是外挂功能，而是有独立身份、状态机、权限、预算和生命周期的运行时实体 |
| **工程导航是一等结构** | 主导航固定为 `Project → Cloud Branch → Engineering Run → Run Worktree`，先解决多 Agent 归属与 checkout 绑定，再谈功能 |
| **执行必须可审计** | 任何标为"可用"的 Agent / 任务卡 CLI 能力，都必须贯通授权绑定 → 实际执行 → 取消/恢复 → 独立验证 → 结果回写；只有 UI、mock、seed 或 REST 契约的一律不算 |

## 2. 现状快照

> 全部数字为 2026-10-02 在 `main`（`78adb5d5`）工作树上实测，非文档转述。

| 维度 | 实测值 | 取证方式 |
|---|---|---|
| crate 目录 | **105** | `crates/` 目录计数 |
| Cargo workspace member（`crates/*`） | **97** | `Cargo.toml` `[workspace] members` |
| Rust 源文件 | **736** | `crates/**/*.rs` |
| `#[test]` 属性 | **2240** | `crates/**/*.rs` 递归计数 |
| `domain-*` / `star-*` crate | **40 / 31** | 目录名过滤 |
| 前端源文件（`.tsx`/`.ts`） | **496** | `frontend/src` |
| 设计文档（`.md`） | **1397** | `docs/**` |
| ADR | **28** | `docs/**/adr-*.md` |
| 需求/基本设计/详细设计 | **SRS 22 / BD 19 / DD 16** | `docs/requirements`、`docs/design` |
| CI workflow | **10** | `.github/workflows/` |

## 3. 分层架构一览

```mermaid
flowchart TB
    UI["UI Tier — Next.js 14 App Router<br/>Agent View / Kanban / Task Card / Canvas"]
    ORCH["编排 Tier — L0 Top Agent + L1 Sub-Agent Pool<br/>（设计态：LangGraph 2-level）"]
    RT["运行时 Tier — Rust Agent Runtime Core<br/>L0 派发 / L1 ECS / L2 业务共享池"]
    DOM["领域 Tier — domain-* bounded context<br/>40 个 domain crate"]
    PERS["持久化 Tier — 3-tier Checkpoint<br/>Memory / SQLite / PostgreSQL"]
    PLAT["平台 Tier — k3s + Envoy + mTLS"]
    UI --> ORCH --> RT --> DOM --> PERS
    PERS --> PLAT
```

各层细节分别见 [Architecture-Overview](Architecture-Overview)、[Orchestration-LangGraph](Orchestration-LangGraph)、[Agent-Runtime-ECS](Agent-Runtime-ECS)、[Domain-Crates](Domain-Crates)、[Persistence-and-Checkpoint](Persistence-and-Checkpoint)。

## 4. 页面导航

| 页面 | 内容 | 主要读者 |
|---|---|---|
| [Getting-Started](Getting-Started) | 5 分钟上手、构建与测试命令、阅读路径 | 所有人 |
| [Architecture-Overview](Architecture-Overview) | 6 层总览、3 视图平行约束、跨层数据流 | 架构读者 |
| [Agent-View-and-UI](Agent-View-and-UI) | Agent View 三层结构、7 个派生纯函数、布局算法、路由 | 前端 |
| [Orchestration-LangGraph](Orchestration-LangGraph) | L0 七节点、TMO 七节点、9+1 Sub-Agent 类型、通信协议 | 编排层 |
| [Agent-Runtime-ECS](Agent-Runtime-ECS) | 双模式切换、L0 派发、12 Components、13 Systems | 运行时 |
| [Domain-Crates](Domain-Crates) | 40 个 `domain-*` 现状、Tier 1-6 接入顺序、验收门 | 领域层 |
| [Persistence-and-Checkpoint](Persistence-and-Checkpoint) | 3-tier Checkpoint、5 张表 W/T/M 分类、12 Reducer | 数据层 |
| [Engineering-Run-and-Worktree](Engineering-Run-and-Worktree) | Project → Branch → Run → Worktree 导航契约与授权边界 | 全部工程师 |
| [CLI](CLI) | `star` CLI 十三个子命令、Task CLI Session 闭环 | 工程师 / Agent |
| [Quality-Gates](Quality-Gates) | 4 道 cargo 门 + 文档治理规则、为什么 `-j 4` | 贡献者 |
| [ADR-Index](ADR-Index) | 28 篇 ADR 索引 + 5 大架构 view | 决策追溯 |
| [Roadmap-and-Known-Gaps](Roadmap-and-Known-Gaps) | 当前进度、已知缺口、诚实边界 | 所有人 |
| [Glossary](Glossary) | 术语表 | 新读者 |

## 5. 10 分钟阅读路径

1. 本页（定位 + 数字 + 导航）
2. [Getting-Started](Getting-Started) — 把项目跑起来
3. [Architecture-Overview](Architecture-Overview) — 建立整体心智模型
4. [Engineering-Run-and-Worktree](Engineering-Run-and-Worktree) — 理解主导航契约
5. [Quality-Gates](Quality-Gates) — 知道改动要过哪些门
6. [Roadmap-and-Known-Gaps](Roadmap-and-Known-Gaps) — 知道现在做到哪、还差什么

深入方向：编排层看 [Orchestration-LangGraph](Orchestration-LangGraph)，运行时看 [Agent-Runtime-ECS](Agent-Runtime-ECS)。

## 6. 文档体系

项目采用 IPA 风格 V 模型，签字栏可追溯：

```
要件定義書 (SRS)  →  基本設計書 (BD)  →  詳細設計書 (DD)  →  ADR  →  实施报告
   22 份                19 份              16 份          28 份
```

- 需求与设计：`docs/requirements/`、`docs/design/`
- 架构决策：`docs/architecture/`
- 数据库设计（IPA SEC 规则，Work / Transaction / Master 三类强制分类）：`docs/data-design/`、`db/migrations/`
- 设计拓扑（7 篇主拓扑 + 152 份节点笔记）：`docs/wiki/docswiki/`
- 数据/架构 MOC 与 100 张表卡：`docs/wiki/pgwiki/`
- 实施报告与复盘：`docs/reports/`

## 7. 本 wiki 的边界

为避免误解，明确声明本 wiki **不是**：

- ❌ 部署可用性证明 —— k3s / Docker / WSL 三件套在开发机上未整体跑通，`helm template` 存在已知 YAML 缺陷
- ❌ 内部治理档案 —— 代签规则、预算换算、招聘材料等内部治理内容不在此公开
- ❌ 节点级与表级全量索引 —— 152 份节点笔记和 100 张表卡留在 `docs/wiki/`
- ❌ 设计文档的复制品 —— 原始 IPA 文档才是权威来源，wiki 是索引 + 摘要

每页末尾都有「已知缺口」小节。项目治理要求**缺标比错标安全**：文档没写的宁可留空，不编造。

---

## 维护

| 项 | 说明 |
|---|---|
| 权威来源 | `docs/` 下的原始设计文档 |
| wiki 仓库 | `UlyssesLeoLee/Star.wiki.git`（独立 git 仓库，SSH 推送） |
| 生成方式 | 从 `docs/wiki/docswiki` 与 `docs/wiki/pgwiki` 精选重写，非机械拷贝 |
| 语言约定 | 每页顶部英文摘要 + 正文中文，术语保留英文原词 |
| 更新触发 | 架构决策变更、领域 crate 增减、导航契约修订 |
