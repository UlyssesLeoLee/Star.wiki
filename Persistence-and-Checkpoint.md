# Persistence and Checkpoint

> **EN** — Agent state uses a three-tier checkpoint: memory, SQLite, then PostgreSQL.
> The PostgreSQL tier has five tables. Each table follows the mandatory Work, Transaction, or Master class.
> All three tiers remain design. The five tables do not exist in db/migrations.
>
> **中文** — Agent 与工作流状态通过三层 store 做 checkpoint：内存（最快，session 内）、SQLite（默认，跨进程）、PostgreSQL（生产）。PostgreSQL 层是 5 张表，遵循项目强制的 **Work / Transaction / Master** 三类分类 —— 100% 表覆盖，禁止混合分类。Star 的每一份数据库设计都必须逐表分类。**诚实状态：三层全是设计态，那 5 张 PostgreSQL 表目前还不存在于 `db/migrations/`。**

---

## 1. 三层 Checkpoint

```mermaid
flowchart LR
    M["Tier 1 — Memory<br/>session 内，最快，无持久化"] -.->|async flush| S["Tier 2 — SQLite<br/>默认，跨进程，production-ready"]
    S -.->|async flush| P["Tier 3 — PostgreSQL<br/>生产，跨 session 续做"]
```

| Tier | 实现 | 特性 | 适用 |
|---|---|---|---|
| 1 | `MemoryCheckpointer` | 最快，不持久化 | 高频读、session 内状态 |
| 2 | `SqliteCheckpointer` | 持久化，跨进程 | v0.1 默认，生产可用 |
| 3 | `PostgresCheckpointer` | 生产级，跨 session 续做 | v0.2，5 张表全量落库 |

## 2. PostgreSQL 的五张表与分类

```mermaid
erDiagram
    CHECKPOINTS ||--o{ CHECKPOINT_WRITES : "1:N channel writes"
    CHECKPOINTS ||--o{ CHECKPOINT_SUMMARIES : "1:N summaries"
    CHECKPOINTS ||--|| CHECKPOINT_METADATA : "1:1 SCD2"
    CHECKPOINTS ||--|| AUDIT_AUDIT_EVENT : "1:1 WORM"
```

| # | 表 | 分类 | 物理删除 | 审计 | 特性 |
|---|---|---|---|---|---|
| 1 | `checkpoints` | **T** Transaction | ❌ 禁止 | ✅ 必须 | append-only，含 `superseded_by` 软取代 |
| 2 | `checkpoint_writes` | **T** Transaction | ❌ 禁止 | ✅ 必须 | 按 `channel` 顺序追加 |
| 3 | `checkpoint_summaries` | **T** Transaction | ❌ 禁止 | ✅ 必须 | 每个 thread 的最新汇总行 |
| 4 | `checkpoint_metadata` | **M** Master | ❌ 禁止 | ✅ 必须 | SCD Type 2（`valid_from` / `valid_to` / `version`） |
| 5 | `audit_audit_event` | **T** Transaction (WORM) | ❌ 禁止 | ✅ 自身即审计 | 写一次读不改 |

## 3. W / T / M 三类强制分类

这是项目对**所有**数据库设计的硬性要求，派生自日本 IPA SEC 规则：

| 类别 | 含义 | 强制要求 |
|---|---|---|
| **W** Work | 流程中的临时数据 | 物理删除 / 定时失效 / 显式短 TTL retention |
| **T** Transaction | 业务事实、审计、追加写 | 物理删除禁止 + 审计必须 + RLS 必带 |
| **M** Master | 参考数据、配置、慢变 | 物理删除禁止 + SCD Type 2 + RLS 必带 |

**100% 表覆盖**：不允许「混在一起来列」。一张表只能有一个主分类；若确实兼具多种性质，主分类单列，并在「已知缺口」中显式列出待 DDD Review Lead 确认的部分。

同类横展（status / role / permission / policy / event / tag / category 等）按同一规则展开，**禁止合并成一类**。

## 4. 十二个 Reducer 与落库位置

| Channel | Reducer | PostgreSQL 落点 |
|---|---|---|
| `active_subagents` | append | `checkpoint_writes` |
| `completed_subagents` | append | `checkpoint_writes` |
| `conversation_history` | append | `checkpoint_writes` |
| `intermediate_steps` | append | `checkpoint_writes` |
| `superseded_tasks` | append | `checkpoint_writes` |
| `bulk_operations` | FIFO 队列 | `checkpoint_writes` |
| `global_context` | custom merge（按 key 后写胜出） | `checkpoint_metadata`（SCD2，`key=global_context.{ns}`） |
| `task_relationships` | custom merge（DAG 边并集） | `checkpoint_metadata`（SCD2） |
| `active_tmo_operation` | replace | `checkpoint_metadata`（SCD2） |
| `last_response` | replace | `checkpoints.state` |
| `interrupt_id` | replace | `checkpoints.state` |
| `last_summarize_result` | replace | `checkpoint_summaries` 最新行 |

Reducer 决定合并语义，落点决定物理表 —— 两件事分开定义，避免「换个 channel 就换种合并规则」。

## 5. TMO 节点与落库的对应

| TMO 节点 | 写操作 |
|---|---|
| M-N1 merge | 写新 checkpoint + `superseded_tasks` 追加旧任务 |
| M-N2 split | `active_subagents` 追加新 sub-ID |
| M-N3 reorder | `task_relationships` SCD2 新版本 |
| M-N4 bulk | `bulk_operations` FIFO |
| M-N5 summarize | `checkpoint_summaries` 新行 |
| M-N6 reassign | 写新 `last_response` + `active_tmo_operation` SCD2 |
| M-N7 metadata | 任意 key SCD2 新版本 |

跨 sub-agent 写共享表必须经 RLS 校验，防止 L1↔L1 绕过 L0 直接写。

## 6. 部署要点

| 维度 | 内容 |
|---|---|
| 连接串 | 通过环境变量 `DATABASE_URL` 引用，**禁止打印** |
| 迁移 | `db/migrations/` + `scripts/sql/`，迁移文件走 `migrations/checkpoints/V001__initial.sql` 约定 |
| 连接池 | `PgPool`（sqlx），上限 20 连接 |
| 边缘 | Envoy 独立 deployment 前置，不使用 nginx，不引入 istio sidecar |

## 已知缺口

- **PostgreSQL Tier 3 的五张表在仓库中尚不存在**：`db/migrations/` 下 43 个 `.sql` 中零处出现 `checkpoints` / `checkpoint_writes` / `checkpoint_summaries` / `checkpoint_metadata` / `audit_audit_event` 的建表语句。这不是「接线未完成」，而是**表结构本身尚未落地**——本页的 schema 全部来自 ADR-0047 的设计，而非已迁移的数据库
- 跨 session 续做的端到端验证尚未完成
- TMO 节点与五张表的交互设计已完成，但 TMO 整体未实装（见 [Orchestration-LangGraph](Orchestration-LangGraph)）
- `checkpoint_metadata` 的 SCD2 清理策略（何时关闭 `valid_to`）未定
- 93 张业务表卡在 `docs/wiki/pgwiki/20-database/_table/`，与本 Tier 的五张表是两套东西；每张业务表的 W/T/M 分类与 retention 策略需逐表复核

---

相关页面：[Orchestration-LangGraph](Orchestration-LangGraph) · [Domain-Crates](Domain-Crates) · [ADR-Index](ADR-Index)
