# Glossary

> **EN** — Terms used across this wiki keep their English names in the Chinese text.
> The groups are navigation, runtime, orchestration, data, governance, and interface.
>
> **中文** — 本 wiki 各页通用的术语。中文正文中保留英文原词，以便与代码、crate 名和 commit message 一一对应。按导航、运行时、编排、数据、治理五组排列。

---

## 导航与工程协作

```mermaid
flowchart LR
    P["Project<br/>第一级 · 授权根"] --> B["Cloud Branch<br/>远端合并目标"]
    B --> R["Engineering Run<br/>canonical 协作工作区"]
    R --> W["Run Worktree<br/>本地 checkout · focus 目标"]
    R --> APP["Run App<br/>Task Card / Canvas / Workflow / BI"]
    APP --> EXEC["TaskExecutionRun<br/>单次执行尝试"]
    R -.->|不取代主导航| IDX["Project Worktree Index<br/>只读汇总 · 非授权依据"]
    EXEC -.->|"绝不混用"| R
```

| 术语 | 含义 |
|---|---|
| **Project** | 左侧导航第一级，授权根，项目容器 |
| **Cloud Branch** | 远端分支身份，即合并目标 |
| **Engineering Run** | 跨 App 的 canonical 协作工作区；协作、任务、Canvas 与分析的归属主体 |
| **Run Worktree** | 绑定到 Branch 的本地 checkout；被选中后打开该 Run 的右侧 tabs 并设为 focus / CLI / Git 目标 |
| **Project Worktree Index** | Project 级跨 Branch / Run / Worktree 状态汇总视图；**不取代** Branch → Run 主导航 |
| **Run App** | Engineering Run 内的 App（Task Card、Canvas、Workflow、BI、Plugin 等），与 Task Card 同级 |
| **Task Card** | 任务卡 UI，与 canonical `work_item_id` 同 ID；CLI 在其内打开 |
| **TaskExecutionRun** | 单次执行尝试；**绝不与 EngineeringRun 混用** |
| **RunContext** | 授权与上下文边界，贯穿 Task / Canvas / Agent / LangGraph / Plugin |
| **Focus** | 当前焦点目标（Worktree 级），决定 CLI 与 Git 操作落在哪 |

## 运行时

| 术语 | 含义 |
|---|---|
| **L0 派发层** | Agent Runtime 的调度层：TaskQueue、Dispatcher、ProcessPool、RateLimiter、Backpressure、RetryPolicy、Observer |
| **L1 ECS Runtime** | ECS 运行时：9 Archetype、12 Components、13 Systems |
| **L2 业务共享池** | 跨 agent 复用的昂贵对象：LLM Pool、MCP Pool、HTTP Pool、Tool Registry、RAG Pool、Tokenizer、Prompt Registry、Circuit Breaker |
| **Archetype** | ECS 中一组 Component 的组合模板，9 种对应 SA-01..SA-09 |
| **Lightweight / ECS 双模式** | 常驻 agent <10 走 Lightweight，10–11 为迟滞区，≥12 且持续 30s 切 ECS |
| **Hysteresis（迟滞区）** | 防止模式抖动的缓冲区：降到 ≤8 且持续 300s 才回退 |
| **Resource Budget（资源预算）** | 每个 Project/Worktree/Run/Agent/Plugin 的 token、时间、并发上限 |
| **Backpressure（背压）** | 有界队列 + 溢出策略，防止无限堆积 |
| **DLQ** | Dead Letter Queue，重试耗尽后的落点 |
| **drain** | 取消后把在途工作安全收尾的过程 |

## 编排

| 术语 | 含义 |
|---|---|
| **L0 Top Agent** | 每 session 单例的全体代理，7 个节点 `T-N1..T-N7` |
| **L1 Sub-Agent Pool** | 子代理池，9+1 种类型（SA-01..SA-10） |
| **TMO** | TaskOperationsManager，唯一的跨任务 actor，7 个节点 `M-N1..M-N7` |
| **SA 类型** | Sub-Agent 原型：code-review、test-gen、5-域-lead-audit、git-ops、doc-sync、refactor、db-migration、domain-dev、free-form、task-orchestrator |
| **Reducer** | LangGraph channel 的合并语义（append / replace / custom merge / FIFO） |
| **DAGValidator** | 依赖图的 O(V+E) 环检测组件 |
| **Interrupt（human-in-the-loop）** | 需人工决策时挂起，收到 `interrupt_response` 后恢复 |
| **跨任务只能经 L0** | 禁止 L1↔L1 直连，防止状态污染 |

## 数据

| 术语 | 含义 |
|---|---|
| **W / T / M 三类** | Work（临时）/ Transaction（事实、审计）/ Master（参考、慢变）；**100% 表覆盖，禁止混合分类** |
| **SCD Type 2** | 慢变维第二版式，用 `valid_from` / `valid_to` / `version` 保留历史 |
| **RLS** | Row-Level Security，行级安全策略；Master 与 Transaction 表必带 |
| **WORM** | Write Once Read Many，一次写入不可改（如审计事件） |
| **3-tier Checkpoint** | Memory（session 内）/ SQLite（默认跨进程）/ PostgreSQL（生产跨 session） |
| **checkpoint 5 表** | `checkpoints`、`checkpoint_writes`、`checkpoint_summaries`、`checkpoint_metadata`、`audit_audit_event` |
| **retention** | 保留期；Work 类表必须显式声明 |
| **append-only** | 只追加不修改，对应 Transaction 类 |

## 治理与工程纪律

| 术语 | 含义 |
|---|---|
| **守门（Gate）** | 不可绕过的硬约束，违反必须撤回 |
| **四道 cargo 门** | `check --all-targets`、`fmt --check`、`clippy`、`test --lib` |
| **`-j 4`** | Windows 上强制的降并行参数，防宿主进程崩溃 |
| **fail-closed** | 失败即拒绝；安全关键 Hook 由 Rust 核心原生执行，不可被插件替代或减弱 |
| **0 unsafe** | 代码守门，`unsafe` 块必须有论证 |
| **缺标比错标安全** | 文档没写的宁可留空，不编造 |
| **禁回溯叙事** | 不写无 git 实证的「原本是 / 升版前 / 历史形态」 |
| **IPA V 模型** | 要件定義書(SRS) → 基本設計書(BD) → 詳細設計書(DD) |
| **SRS / BD / DD / ADR** | 需求 / 基本设计 / 详细设计 / 架构决策记录 |
| **DAG 交付矩阵** | 写内容、结构、状态、语义、样式五要素 + 必查项 |
| **无证据叙事 = 禁止** | 派发子代理时必须写明的授权边界 |

## 界面

| 术语 | 含义 |
|---|---|
| **Agent View** | 派生视图：store 三集合经 7 个纯函数算出画布；只读，不调其他视图 action |
| **Canvas** | 无限画布，Run 内与 Task Card 同级的入口 |
| **Connector** | 画布节点之间的连线，按状态着色 |
| **派生纯函数** | 无副作用、可单测的视图计算函数（selectors 5 个 + layout 2 个） |
| **minimap** | 画布缩略图导航（部分交互尚未实现） |
| **WORM 审计事件** | 工具调用与治理动作的不可变记录 |

---

相关页面：[Home](Home) · [Architecture-Overview](Architecture-Overview) · [Engineering-Run-and-Worktree](Engineering-Run-and-Worktree)
