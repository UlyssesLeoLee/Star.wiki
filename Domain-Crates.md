# Domain Crates

> **EN** — The workspace has 40 domain crates and 31 star service crates.
> The design integrates domain crates in six dependency tiers. Each tier has a test and sign-off gate.
> The plan named 22 crates. More have landed. Nine planned runtime crates use star names instead.
>
> **中文** — workspace 现有 **40 个 `domain-*` crate** 和 **31 个 `star-*` service crate**。设计按依赖顺序分六层接入（基础 → 业务原子 → 业务实体 → 业务复合 → 业务扩展 → 业务高级），每层有测试、DDD Review 与域 Lead 签字门。本页对照实测树与 22+1 crate 接入计划，并如实记录差异：计划针对 22 个 crate，实际落地更多，设计里"待新建"的 9 个运行时 crate 最终落在 `star-*` 命名空间。

---

## 1. 实测现状

| 类别 | 数量 | 说明 |
|---|---|---|
| `crates/` 目录总数 | **105** | 全部 crate 目录 |
| Cargo workspace member | **97** | `crates/*` 成员 |
| `domain-*` | **40** | 领域 crate |
| `star-*` | **31** | 服务 crate（MCP / CLI / saga / cache / telemetry / quota / scheduler / taskqueue / dispatch / pg-adapter / context / memory / eventbus / sse / webhook ...） |
| `domain-` 之外 | 其余 | `arg*`、`agent-*`、`*-wasm`、`api`/`application`/`infrastructure` 等 |

## 2. 领域 crate 完整清单（实测 40 个）

| 组 | crate |
|---|---|
| 身份与权限 | `domain-tenant`、`domain-identity`、`domain-permission`、`domain-kms` |
| 工作空间与工程 | `domain-workspace`、`domain-worktree`、`domain-work-item`、`domain-project`、`domain-scm`、`domain-local-runtime` |
| Agent 运行时 | `domain-agent`、`domain-agent-windows`、`domain-ai`、`domain-llm`、`domain-mcp`、`domain-tool`、`domain-automation` |
| 画布与协作 | `domain-canvas`、`domain-collaboration`、`domain-comment`、`domain-board`、`domain-relation` |
| 流程与状态 | `domain-workflow`、`domain-validation`、`domain-task`、`domain-notification`、`domain-planning` |
| 内容与检索 | `domain-context`、`domain-search`、`domain-form`、`domain-report`、`domain-dashboard` |
| 开发体验与横切 | `domain-development`、`domain-cli`、`domain-hook`、`domain-integration`、`domain-audit`、`domain-batch`、`domain-theme`、`domain-feedback` |

`star-*` 侧 31 个：`star-api-rest`、`star-cache`、`star-canvas`、`star-cli`、`star-context`、`star-context-tiering`、`star-credential`、`star-desktop`、`star-dispatcher`、`star-dto`、`star-eventbus`、`star-game`、`star-mcp`、`star-memory`、`star-mutex`、`star-ops`、`star-pg-adapter`、`star-quota`、`star-registry`、`star-sa`、`star-saga`、`star-scheduler`、`star-sse`、`star-task`、`star-taskgraph`、`star-taskqueue`、`star-telemetry`、`star-treesitter`、`star-vcs`、`star-webhook`、`star-workflow`。

## 3. 设计接入顺序（Tier 1–6）

```mermaid
flowchart TB
    T1["Tier 1 基础数据<br/>domain-tenant / identity / permission"]
    T2["Tier 2 业务原子<br/>workspace / project / work-item"]
    T3["Tier 3 业务实体<br/>worktree / agent / feedback / decision"]
    T4["Tier 4 业务复合<br/>scm / validation / automation / search"]
    T5["Tier 5 业务扩展<br/>policy / notification / context / resume"]
    T6["Tier 6 业务高级<br/>audit / integration / event / flow / lease"]
    T1 --> T2 --> T3 --> T4 --> T5 --> T6
    T1 -.->|每层测试 + DDD Review + 域 Lead 签字| G["验收门"]
    T2 -.-> G
    T3 -.-> G
    T4 -.-> G
    T5 -.-> G
    T6 -.-> G
    N1["★ 实测：树中 40 个 domain-*<br/>plan / lease / resume / policy / decision 未落地"]
    T6 -.-> N1
```

设计文档（`docs/architecture/2026-08-26-upgrade/spec/integration/`）规定按依赖深度分 6 层接入，每层有独立验收门：

| Tier | 依赖 | 代表 crate | 验收门 |
|---|---|---|---|
| **T1 基础数据** | 无依赖 | `domain-tenant` / `domain-identity` / `domain-permission` | 3 crate 全接入 + 3×3 测试 + DDD Review + 域 Lead 签字 |
| **T2 业务原子** | 依赖 T1 | `domain-workspace` / `domain-project` / `domain-work-item` | 3 crate + 9 测试 + 双域 Lead 签字 + Saga 跑通 |
| **T3 业务实体** | 依赖 T2 | `domain-worktree` / `domain-agent` / `domain-feedback` / `domain-decision` | 4 crate + 12 测试 + 3 域 Lead 签字 |
| **T4 业务复合** | 依赖 T3 | `domain-scm` / `domain-validation` / `domain-automation` / `domain-search` | 4 crate + 12 测试 + 4 域 Lead 签字 + Saga + SCM provider 联通 |
| **T5 业务扩展** | 依赖 T4 | `domain-policy` / `domain-notification` / `domain-context` / `domain-resume` | 4 crate + 12 测试 + 3 域 Lead 签字 + 缓存策略实装 |
| **T6 业务高级** | 依赖 T1–T5 | `domain-audit` / `domain-integration` / `domain-event` / `domain-flow` / `domain-lease` | 6 crate + 18 测试 + 全部域 Lead 签字 + 性能基线 + DDD Review 终审 |

每个 crate 的五项验收：Resources 四类、读权限矩阵、写权限矩阵、缓存 TTL 表、数据源清单。

## 4. 每个 crate 的五项验收

| # | 验收项 | 依据 |
|---|---|---|
| 1 | Resources 四类 | `spec/mcp/02-resources-prompts-spec.md` |
| 2 | 读权限矩阵 | `spec/agents/02-data-sources-spec.md` |
| 3 | 写权限矩阵 | `spec/agents/02-data-sources-spec.md` |
| 4 | 缓存 TTL 表 | `spec/cache/01-cache-contract-spec.md` |
| 5 | 数据源清单 | `spec/agents/02-data-sources-spec.md` |

## 5. 跨 crate 写入由 Saga 触发

领域 crate 之间不直接互调写库，跨域写入走 Saga：

| Tier | 触发的 Saga |
|---|---|
| T2 | 创建 workspace → tenant scope 校验 |
| T3 | 创建 worktree → 决策日志 + 审计 |
| T4 | 开 PR → 审计日志 + 通知 |
| T5 | 策略更新 → 审计 + 通知 + 缓存写穿透 |
| T6 | 集成事件 → 审计 + 通知 + 缓存失效广播 |

Saga 编排器由 `star-saga` crate 承载。

## 6. 设计与实装的命名空间差异（已记录的重要教训）

设计文档列出 9 个"待新建"的运行时 domain crate（`domain-dispatcher` / `domain-llm` / `domain-mcp` / `domain-tool` / `domain-rag` / `domain-context` / `domain-memory` / `domain-rate-limiter` / `domain-observability`），**实测 0/9 以该名字存在**。其中一部分能力先以 `star-*` 命名落地（`star-dispatcher`、`star-mcp`、`star-cache`、`star-quota`、`star-telemetry`、`star-memory`），形成双命名空间；另一部分至今没有落地。

设计里提到、但**至今不存在同名 crate** 的领域项：

| 设计中的 crate | 现状 |
|---|---|
| `domain-flow` | 未落地；流程能力分散在 `domain-workflow` 与 `star-workflow` |
| `domain-event` | 未落地；事件能力在 `star-eventbus` |
| `domain-lease` / `domain-resume` | 未落地；租约/续做语义尚未定型 |
| `domain-policy` | 未落地；策略相关能力分散 |
| `domain-decision` | 未落地 |
| `domain-memory` / `domain-rag` | 未落地；分别以 `star-memory` 与检索侧能力承接 |
| `domain-rate-limiter` / `domain-observability` / `domain-dispatcher` | 未落地；分别以 `star-quota` / `star-telemetry` / `star-dispatcher` 承接 |
| `domain-backpressure` / `domain-retry` | 未落地 |

后续规则：运行时基础设施能力归 `star-*`，业务领域能力归 `domain-*`，新增 crate 前先确认归属，避免同一能力出现两个命名空间。

## 已知缺口

- `domain-project` 的主键定义在设计文档中仍标为待补（`spec/agents/02` v0.2 未完成）
- 「22 core + 1 跨域」与实测 40 个 `domain-*` 之间缺少一份正式的收敛说明
- 5 域 Lead（RACI 问责命名）与 DDD bounded context 是**两套分类**，文档中已加免责声明，但仍有读者混淆
- 30+ 个单 domain spec 的读写矩阵细节未纳入 wiki，等 DDD Review

---

相关页面：[Architecture-Overview](Architecture-Overview) · [Agent-Runtime-ECS](Agent-Runtime-ECS) · [ADR-Index](ADR-Index)
