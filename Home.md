# Star

> **EN** — Star is a Rust workspace and a Next.js frontend for AI-first project management.
> The workspace has 105 crates, 250,602 lines, and 3,686 test attributes.
> The repository has 1,416 design documents. This wiki has 20 pages.
> Read Design-vs-Implemented first. It separates real code from design intent.
> All 35 Mermaid diagrams zoom and pan in the browser.
>
> **中文** — Star 是为「AI 即工作流节点」时代重做的项目管理平台。仓库本体是 Rust Cargo workspace + Next.js 前端：**105 个 crate 目录**（97 个 workspace member、741 个 `.rs` 文件、250,602 行、3,686 个测试属性），`docs/` 下 **1,416 篇设计文档**。本 wiki 共 20 页、35 张 mermaid 图、14 张实拍截图。请先读 [Design-vs-Implemented](Design-vs-Implemented)：它说明哪些能力在代码里，哪些只在文档里。mermaid 图均可缩放拖拽。

---

## 1. 项目定位

Star 不把 AI 当作旧工具的插件，而是把它当作工作流里的一等公民。三个由此推出的核心决策：

| 决策 | 含义 |
|---|---|
| **AI 是一等节点** | Agent 不是外挂功能，而是有独立身份、状态机、权限、预算和生命周期的运行时实体 |
| **工程导航是一等结构** | 主导航固定为 `Project → Cloud Branch → Engineering Run → Run Worktree`，先解决多 Agent 归属与 checkout 绑定，再谈功能 |
| **执行必须可审计** | 任何标为"可用"的 Agent / 任务卡 CLI 能力，都必须贯通授权绑定 → 实际执行 → 取消/恢复 → 独立验证 → 结果回写；只有 UI、mock、seed 或 REST 契约的一律不算 |

## 2. 现状快照

> 全部数字于 2026-10-04 对 **`dev`（`c1ce1630`）** 用 `git ls-tree` / `git grep` 直接在 git 对象上统计，不经工作区，因此与任何本地分支或未提交改动无关。`dev` 领先 `origin/main` 198 个 commit —— 以 main 为基线的旧数据会完全缺失 Automation Schedule 与 Engineering Run 两个子系统。

| 维度 | 实测值 | 取证方式（对 `dev`） |
|---|---|---|
| crate 目录 | **105** | `git ls-tree -d dev:crates/` |
| Cargo workspace member（`crates/*`） | **97** | `git show dev:Cargo.toml` |
| Rust 源文件 | **741** | `git ls-tree -r dev -- crates/` |
| `#[test]` / `#[tokio::test]` 属性 | **3686** | `git grep -c -E -e '#\[(tokio::)?test' dev -- crates` |
| `domain-*` / `star-*` crate | **40 / 31** | 目录名过滤 |
| 前端源文件（`.tsx`/`.ts`） | **499** | `git ls-tree -r dev -- frontend/src/` |
| 设计文档（`docs/**/*.md`） | **1416** | `git ls-tree -r dev -- docs/` |
| 仓库内 `.md` 总数 | **1483** | 含 `AGENTS.md` / `README.md` / `CHANGELOG.md` 等 |
| ADR | **27** | `docs/**/adr-*.md` |
| 需求/基本设计/详细设计 | **SRS 23 / BD 20 / DD 21** | `docs/` 全范围（`docs/design/` 下 DD 为 18） |
| CI workflow | **10** | `.github/workflows/*.yml` |
| PostgreSQL migration | **43 个 `.sql`** | `db/migrations/` |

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
| **[Design-vs-Implemented](Design-vs-Implemented)** | **每一项能力的已实装 / 仅设计 / 未验证判定与举证** | **所有人，先读这页** |
| **[Automation-Schedule](Automation-Schedule)** | **最新子系统：cron/DST 物化、7 表 W/T/M、4 handler、19 测试、未接线清单** | **架构读者** |
| [Crate-Browser](Crate-Browser) | 105 个 crate 实测行数、测试数、命名空间分布 | 工程师 |
| [Docs-Index](Docs-Index) | 1416 篇文档的语料结构与入口路径 | 所有人 |
| [ADR-Audit](ADR-Audit) | ADR 编号重号 / 缺号自动审计、架构 view 分布 | 决策追溯 |
| [DB-Tables](DB-Tables) | 93 张表卡、26 个 schema、43 个 migration、W/T/M 分类 | 数据层 |
| [Getting-Started](Getting-Started) | 5 分钟上手、构建与测试命令、阅读路径 | 所有人 |
| [Architecture-Overview](Architecture-Overview) | 6 层总览、3 视图平行约束、跨层数据流 | 架构读者 |
| [Agent-View-and-UI](Agent-View-and-UI) | Agent View 三层结构、7 个派生纯函数、布局算法、annotation 覆盖层 | 前端 |
| [Orchestration-LangGraph](Orchestration-LangGraph) | L0 七节点、TMO 七节点、9+1 Sub-Agent 类型、通信协议 | 编排层 |
| [Agent-Runtime-ECS](Agent-Runtime-ECS) | 双模式切换、L0 派发、12 Components、13 Systems | 运行时 |
| [Domain-Crates](Domain-Crates) | 40 个 `domain-*` 现状、Tier 1-6 接入顺序、验收门 | 领域层 |
| [Persistence-and-Checkpoint](Persistence-and-Checkpoint) | 3-tier Checkpoint、5 张表 W/T/M 分类、12 Reducer | 数据层 |
| [Engineering-Run-and-Worktree](Engineering-Run-and-Worktree) | Project → Branch → Run → Worktree 导航契约与授权边界 | 全部工程师 |
| [CLI](CLI) | `star` CLI 十三个子命令、Task CLI Session 闭环 | 工程师 / Agent |
| [Quality-Gates](Quality-Gates) | 4 道 cargo 门 + 文档治理规则、为什么 `-j 4` | 贡献者 |
| [ADR-Index](ADR-Index) | 28 篇 ADR 索引 + 14 个架构 view 目录 | 决策追溯 |
| [Roadmap-and-Known-Gaps](Roadmap-and-Known-Gaps) | 当前进度、已知缺口、诚实边界 | 所有人 |
| [Glossary](Glossary) | 术语表 | 新读者 |

## 5. 图解索引

全站 **35 张 mermaid 图**，20 页每页至少 1 张。GitHub 的 mermaid 块**可交互**：滚轮缩放、拖拽平移，状态图与甘特图可点节点。另有 **14 张实拍截图**（`images/`）嵌入 [Engineering-Run-and-Worktree](Engineering-Run-and-Worktree) §7。

| 图解 | 位置 | 看什么 |
|---|---|---|
| 分层总览 | [Architecture-Overview](Architecture-Overview) §2 | 六层结构与跨层流向 |
| 跨层时序 | [Architecture-Overview](Architecture-Overview) §4 | 用户输入到落库的完整链路 |
| 仓库地图 | [Getting-Started](Getting-Started) §4 | 后端 / 前端 / 数据 / 运维 / 文档 |
| **Schedule 物化管线** | **[Automation-Schedule](Automation-Schedule) §2** | **cron + IANA + DST → 有界 UTC 槽批次** |
| **Schedule 实装边界** | **[Automation-Schedule](Automation-Schedule) §5** | **已实装 / 已写未接线 / 仅设计三段** |
| **四层导航硬编码关闭** | **[Engineering-Run-and-Worktree](Engineering-Run-and-Worktree) §6.7** | **UI 存在但代码显式禁用的 5 项** |
| **Hooks 深链复核流程** | **[Engineering-Run-and-Worktree](Engineering-Run-and-Worktree) §6** | **深链 hint 必须经 API 复核才生效** |
| L0 状态流转 | [Orchestration-LangGraph](Orchestration-LangGraph) §1 | 七节点路由 |
| HITL 时序 | [Orchestration-LangGraph](Orchestration-LangGraph) §6 | 人工决策打断与恢复 |
| 迟滞区状态机 | [Agent-Runtime-ECS](Agent-Runtime-ECS) §2 | 双模式切换 |
| 派生画布局 | [Agent-View-and-UI](Agent-View-and-UI) §4 | 环形布局算法 |
| 画布状态机 | [Agent-View-and-UI](Agent-View-and-UI) §5 | 平移 / 缩放 / 选择 |
| Tier 依赖链 | [Domain-Crates](Domain-Crates) §3 | 六层接入顺序与验收门 |
| Checkpoint 三层 | [Persistence-and-Checkpoint](Persistence-and-Checkpoint) §1 | 内存 / SQLite / PostgreSQL |
| 导航与归属 | [Engineering-Run-and-Worktree](Engineering-Run-and-Worktree) §3 | 四层导航与领域归属 |
| 执行安全边界 | [CLI](CLI) §4 | 签名前到执行前的六道校验 |
| 门失败模式 | [Quality-Gates](Quality-Gates) §2 | 五种失败与正确调用 |
| W/T/M 分类 | [DB-Tables](DB-Tables) §4 | 三类强制规则 |
| schema 分布 | [DB-Tables](DB-Tables) §3 | 26 个 schema 表数 |
| migration 主题 | [DB-Tables](DB-Tables) §5 | 43 个 migration 分类 |
| 判定总览 | [Design-vs-Implemented](Design-vs-Implemented) §2 | 已实装 / 设计 / 未验证 |
| 编排实测对照 | [Design-vs-Implemented](Design-vs-Implemented) §3 | 树中有 vs 树中无 |
| 编号轴 | [ADR-Audit](ADR-Audit) §3 | 重号 0034 与缺号 42/48 |
| ADR 主题分布 | [ADR-Audit](ADR-Audit) §7 | 三组决策主题 |
| 语料结构 | [Docs-Index](Docs-Index) §2 | 1416 篇文档分布 |
| IPA V 模型 | [Docs-Index](Docs-Index) §3 | SRS→BD→DD→ADR→报告 |
| 命名空间 | [Crate-Browser](Crate-Browser) §3 | 105 个 crate 六类分法 |
| 依赖方向 | [Crate-Browser](Crate-Browser) §7 | 三种 namespace 的依赖 |
| 导航术语 | [Glossary](Glossary) 导航组 | Project→Branch→Run→Worktree |
| ERUN 甘特 | [Roadmap-and-Known-Gaps](Roadmap-and-Known-Gaps) §2 | P1/P2/P3 推进节奏 |

## 6. 10 分钟阅读路径

1. 本页（定位 + 数字 + 导航）
2. [Design-vs-Implemented](Design-vs-Implemented) — 先知道哪些是真代码
3. [Getting-Started](Getting-Started) — 把项目跑起来
4. [Architecture-Overview](Architecture-Overview) — 建立整体心智模型
5. [Engineering-Run-and-Worktree](Engineering-Run-and-Worktree) — 理解主导航契约
6. [Quality-Gates](Quality-Gates) — 知道改动要过哪些门

深入方向：编排层看 [Orchestration-LangGraph](Orchestration-LangGraph)，运行时看 [Agent-Runtime-ECS](Agent-Runtime-ECS)，自动化触发看 [Automation-Schedule](Automation-Schedule)，代码规模看 [Crate-Browser](Crate-Browser)。

## 7. 文档体系

项目采用 IPA 风格 V 模型，签字栏可追溯：

```
要件定義書 (SRS)  →  基本設計書 (BD)  →  詳細設計書 (DD)  →  ADR  →  实施报告
   22 份                19 份              17 份          28 份
```

- 需求与设计：`docs/requirements/`、`docs/design/`
- 架构决策：`docs/architecture/`
- 数据库设计（IPA SEC 规则，Work / Transaction / Master 三类强制分类）：`docs/data-design/`、`db/migrations/`
- 设计拓扑（7 篇主拓扑 + 节点笔记）：`docs/wiki/docswiki/`
- 数据/架构 MOC 与表卡（93 张）：`docs/wiki/pgwiki/`
- 实施报告与复盘：`docs/reports/`

## 8. 本轮更新（2026-10-04）

基线从 `origin/main@ced02a5f`（10-02）切到 **`dev@c1ce1630`**（10-04）。`dev` 领先 main **198 个 commit**，旧基线完全缺失下列内容。

| 变更 | 内容 |
|---|---|
| **新增页面** | [Automation-Schedule](Automation-Schedule) —— 此前 wiki 无任何 Schedule 内容 |
| **新增截图** | 14 张真实 UI 截图（`images/`），嵌入 [Engineering-Run-and-Worktree](Engineering-Run-and-Worktree) §7 |
| **重刷数字** | LOC 244,199→**250,602**；测试 3,656→**3,686**；`.rs` 736→**741**；docs 1,392→**1,416**；migration 39→**43**；CI 11→**10**；前端 496→**499** |
| **V 模型修正** | SRS 22→**23**、BD 19→**20**、DD 19→**21**（`docs/design/` 下 18 + `docs/detailed-design/` 下 3） |
| **取证命令** | 全站 `git` 取证引用由 `origin/main` 改为 `dev`，数字与命令自洽 |
| **新增诚实边界** | Schedule 适配器无生产调用方；Run Apps / 目录树 / 卡内 CLI 显式硬编码关闭 |

关键事实：**Automation Schedule 与 Engineering Run 两个子系统在 `origin/main` 上完全不存在**。若沿用旧基线，wiki 会把它们整体漏掉。

## 9. 本 wiki 的边界

为避免误解，明确声明本 wiki **不是**：

- ❌ 部署可用性证明 —— k3s / Docker / WSL 三件套在开发机上未整体跑通，`helm template` 存在已知 YAML 缺陷
- ❌ 内部治理档案 —— 代签规则、预算换算、招聘材料等内部治理内容不在此公开
- ❌ 节点级与表级全量索引 —— 179 份节点笔记文件和 93 张表卡留在 `docs/wiki/`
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
