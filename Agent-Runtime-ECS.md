# Agent Runtime — ECS

> **EN** — The Rust Agent Runtime Core is designed as three layers (L0 dispatch, L1 ECS, L2 shared business pools) with an automatic **dual-mode** switch: Lightweight below 10 resident agents, a hysteresis zone at 10–11, ECS mode at 12 or more held for 30 seconds. L0's building blocks (dispatcher, scheduler, task queue, telemetry, quota) already exist as separate crates; the L1 ECS (9 archetypes, 12 components, 13 systems) is design-only. The mode switch must be lossless: no dropped events, no duplicated tool calls, no lost agent state.
>
> **中文** — Rust Agent Runtime Core 设计为三层（L0 派发、L1 ECS、L2 业务共享池），并带**双模式**自动切换：常驻 agent 少于 10 走 Lightweight，10–11 为迟滞区，≥12 并持续 30 秒切 ECS。L0 的构件（dispatcher、scheduler、task queue、telemetry、quota）已作为独立 crate 落地；L1 ECS（9 Archetype / 12 Components / 13 Systems）目前仅有设计。模式切换必须无损：不丢 Event、不重复 Tool、不丢 Agent State。

---

## 1. 三层结构

```mermaid
flowchart TB
    PLUG["业务 Agent / Plugin<br/>通过 Plugin API 注册 Component / System / Tool"]
    MODE["Runtime Mode Manager<br/>Lightweight · 迟滞区 · ECS"]
    L0["L0 派发层（7 组件）"]
    L1["L1 ECS Runtime<br/>World + Components + Systems"]
    L2["L2 业务共享池"]
    EXT["外部状态层<br/>Context / Memory / Event / Payload / Durable / Cache / Vector"]
    PLUG --> MODE
    MODE --> L0
    L0 -->|Tokio task| L1
    L1 -->|业务请求| L2
    L2 --> EXT
```

## 2. 双模式与迟滞区

```mermaid
stateDiagram-v2
    [*] --> Lightweight
    Lightweight --> Hysteresis: 常驻 ≥ 10
    Hysteresis --> ECS: 常驻 ≥ 12 持续 30s
    Hysteresis --> Lightweight: 常驻 ≤ 8 持续 300s
    ECS --> Hysteresis: 常驻 ≤ 11
```

| 模式 | Entity | 调度 | 生命周期 |
|---|---|---|---|
| Lightweight | struct 实例 | Tokio async task，1 agent 1 task | 隐式 |
| ECS | ECS Entity（9 Archetype） | System 按列批处理 | 显式 HOT / WARM / COLD |

迟滞区（10–11）的作用是防止模式抖动。**模式切换一致性要求**：不丢 Event、不重复 Tool、不丢 Agent State、不丢 ContextRef、不重复 LLM 请求，零停机迁移。

## 3. L0 派发层

| 组件 | 职责 | 对应 crate 状态 |
|---|---|---|
| `TaskQueue` | SQLite WAL 持久化队列，`enqueue/dequeue/mark_done/mark_failed` | `star-taskqueue` 已有 |
| `Dispatcher` | Tokio async 调度，`dispatch/cancel` | `star-dispatcher` 已有 |
| `ProcessPool` | 8–16 worker 预热的 subprocess 池 | 设计（`star-scheduler` 部分覆盖） |
| `RateLimiter` | Token Bucket，按 tenant 限流 | `star-quota` 已有 |
| `Backpressure` | 有界队列 + 溢出策略 | 设计 |
| `RetryPolicy` | 有界重试 + 幂等 + DLQ | 设计 |
| `Observer` | metrics + trace | `star-telemetry` 已有 |

性能目标：L0 派发延迟 p95 < 100ms。

## 4. L1 ECS 的 12 个 Component

| Component | 字段要点 |
|---|---|
| `AgentIdentity` | `agent_id` / `tenant_id` / `agent_type`（SA-01..SA-09） |
| `AgentState` | `current` / `prev` / `since` / `retry_count` |
| `LifecycleState` | `current`（Hot/Warm/Cold）/ `last_active` / `timeout` |
| `ContextRef` | `context_id` / `tier`（L1Hot/L2Recent/L3Full）/ `loaded` |
| `MemoryRef` | `memory_id` / `memory_type`（Semantic/Episodic/User/Workflow/Knowledge） |
| `ModelRef` | `provider` / `model` / `profile` / `temperature` / `max_tokens` |
| `ToolPolicyRef` | `policy_id` / `tool_allowlist` |
| `McpPolicyRef` | `policy_id` / `server_allowlist` |
| `PermissionRef` | `acl_id` / `tenant_id` |
| `TokenBudget` | `max_ctx` / `max_out` / `remaining` / `cost` |
| `Priority` | Critical / High / Normal / Low / Background |
| `MailboxRef` | `mailbox_id` / `unread_count` |

Agent 状态机取值共 12 个：`Idle` `Ready` `Scheduled` `Planning` `WaitingLlm` `WaitingTool` `WaitingEvent` `Processing` `Completed` `Failed` `Suspended` `Cancelled`。

## 5. L1 ECS 的 13 个 System

| System | 触发时机 | 职责 |
|---|---|---|
| `SchedulerSystem` | 每 frame | Ready Queue + 优先级调度 |
| `LifecycleSystem` | 每 frame | HOT/WARM/COLD 转换 |
| `EventSystem` | 事件驱动 | 事件路由 + mailbox 投递 |
| `PlannerSystem` | 调度时 | 任务规划 |
| `LlmSystem` | LLM 调用时 | LLM 请求 + token 计量 |
| `ToolSystem` | 工具调用时 | 工具调用 + 权限检查 |
| `McpSystem` | MCP 调用时 | MCP 调用 |
| `RetrievalSystem` | RAG 调用时 | 检索 |
| `ContextSystem` | 需要 context 时 | 懒加载 / 卸载 |
| `MemorySystem` | 访问 memory 时 | 读写 |
| `PermissionSystem` | 任何外部调用 | 权限检查（跨域 Tenant + ACL） |
| `PersistenceSystem` | 状态变更时 | Checkpoint + 持久化 |
| `MetricsSystem` | 每 frame | 可观测指标采集 |

## 6. L2 业务共享池

`LLM Pool`（provider + model + tokenizer）、`MCP Pool`（registry + 连接 + 能力缓存）、`HTTP Pool`（keep-alive 连接池）、`Tool Registry`（全局共享）、`RAG Pool`（retriever + 缓存 + 向量）、`Tokenizer`、`Prompt Registry`、`Rate Limiter`、`Circuit Breaker`。

共享池的意义：provider 连接、tokenizer、提示模板这些昂贵对象在多 agent 之间复用，而不是每个 agent 各建一份。

## 7. 资源预算与背压

多 agent 并行的硬性要求：所有层都必须定义**资源预算、公平调度、有界队列、背压、取消与 drain**。桌面端 Rust 前端还必须分页/虚拟化、按需加载、有界缓存，避免 UI 阻塞和无界日志驻留。

## 已知缺口

- **L1 ECS 未实装**：仓库中没有 ECS world crate，12 Components / 13 Systems / 9 Archetype 均为设计
- `ProcessPool` 的 worker 预热与 DLQ 落地路径未定
- 迟滞区阈值（10 / 11 / 12、30s / 300s）缺少压测实证，目前是设计取值
- L2 共享池与 domain crate 的所有权边界（谁持有 provider 配置）尚未收敛

---

相关页面：[Orchestration-LangGraph](Orchestration-LangGraph) · [Domain-Crates](Domain-Crates) · [Quality-Gates](Quality-Gates)
