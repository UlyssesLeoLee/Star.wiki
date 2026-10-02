# Orchestration — LangGraph View

> **EN** — The orchestration view is a two-level hierarchy: a singleton **L0 Top Agent** (seven nodes) that fans work out to an **L1 Sub-Agent Pool** of nine agent archetypes plus a task-orchestrator type, coordinated by **TMO** (TaskOperationsManager, seven cross-task nodes). Cross-task operations must go through L0 — L1↔L1 direct communication is prohibited. **Implementation status: this view is designed but not yet implemented**; the Python `star-lg` crate does not exist in the tree, and the Rust side only touches LangGraph through `arg-bridge`.
>
> **中文** — 编排 view 是两级层次结构：单例 **L0 全体代理**（7 节点）把工作扇出到 **L1 Sub-Agent Pool**（9 种 agent 原型 + 1 种任务编排型），跨任务操作由 **TMO**（TaskOperationsManager，7 个跨任务节点）协调。跨任务操作必须经 L0，**禁止 L1↔L1 直连**。**落地状态：本 view 仅有设计，尚未实装** —— Python `star-lg` crate 不在仓库树中，Rust 侧只有 `arg-bridge` 接触 LangGraph。

---

## 1. L0 全体代理（七节点）

```mermaid
flowchart LR
    START([用户输入]) --> T1["T-N1 parse_intent<br/>LLM + 意图分类"]
    T1 -->|intent=tool_call| T3["T-N3 tool_node<br/>直接 MCP 调用"]
    T1 -->|intent=dispatch| T2["T-N2 dispatch<br/>spawn sub-agent"]
    T1 -->|intent=clarify| T6["T-N6 interrupt<br/>顶层打断"]
    T1 -->|其他| T5["T-N5 respond<br/>LLM 聚合"]
    T2 --> T4["T-N4 collect<br/>asyncio.gather"]
    T4 -->|存在 critical 违规| T6
    T4 -->|正常| T5
    T5 --> END([last_response])
    T6 -->|interrupt_response| T1
    T7["T-N7 guard_check<br/>治理门校验"] -.->|违规清单| T1
```

L0 每 session 单例，状态由 `TopAgentState` 承载：活跃子代理列表、已完成子代理列表、会话历史、当前响应、打断 ID、任务关系。

## 2. TMO 七个跨任务节点

`TaskOperationsManager`（组件 C-16 / 模块 M-19）是**唯一的跨任务 actor**：

| 节点 | 操作 | 语义 |
|---|---|---|
| M-N1 | `merge` | a + b → merged_task，原任务 stash 并标记 superseded |
| M-N2 | `split` | a → a1 + a2，快照 + fork |
| M-N3 | `reorder` | 调整 DAG 边 |
| M-N4 | `bulk` | N 张任务卡批量操作 |
| M-N5 | `summarize` | 跨 N 个子代理状态汇总 |
| M-N6 | `reassign` | 切换 SA 类型，保留 checkpoint |
| M-N7 | `metadata` | 写任务元数据 |

依赖变更走 `DAGValidator`（C-20）做 O(V+E) 环检测，检测到环则拒绝。

**硬约束：TMO 全部在 L0 协调，禁止 L1↔L1。** 理由是防止状态污染 —— 两个子代理直接互相写入共享状态会导致不可重放的结果。

## 3. L1 Sub-Agent Pool 与 9+1 种类型

所有 SA 复用同一套共通节点模板：

```
init → plan → execute → guard_check → verify → report
         ↓          ↓          ↓           ↓
    需用户输入   违规 → interrupt   retry → execute    abort → report
```

| SA 类型 | 用途 |
|---|---|
| SA-01 `code-review` | 代码审查（plan → execute → report） |
| SA-02 `test-gen` | 测试生成与验证 |
| SA-03 `5-域-lead-audit` | 跨 domain crate 与治理矩阵审计 |
| SA-04 `git-ops` | Git 操作（plan → execute → verify） |
| SA-05 `doc-sync` | 文档同步（AGENTS.md / WBS / ADR） |
| SA-06 `refactor` | 重构 |
| SA-07 `db-migration` | 数据库迁移，遵循 W/T/M 分类 |
| SA-08 `domain-dev` | 领域开发（DDD bounded context） |
| SA-09 `free-form` | 默认兜底 |
| SA-10 `task-orchestrator` | 跨任务编排型（随 TMO 引入） |

`verify` 节点不是形式主义：它对应项目质量门的实证要求（见 [Quality-Gates](Quality-Gates)）。

## 4. 跨切面组件

| 组件 | 职责 |
|---|---|
| C-04 `CheckpointStore` | 3-tier ABC，状态落盘 |
| C-05 `McpClient` | `star-mcp` 工具代理 |
| C-06 `UIStreamer` | WebSocket / SSE / REST 三通道 |
| C-07 `TaskCardManager` | UI ↔ 子代理状态镜像 |
| C-08 `AuditLogger` | 全部 tool call 记录 |
| C-09 `TokenTelemetry` | token 计量 |
| C-10 `GuardEnforcer` | 治理门强制执行，fail-closed |
| C-11 `StateSchemaRegistry` | LangGraph state schema |
| C-12 `InterruptManager` | human-in-the-loop |
| C-13 `SubAgentRegistry` | SA 类型注册表 |
| C-15 `HealthCheck` | `/api/health` |
| C-20 `DAGValidator` | 环检测 |

## 5. 通信协议

| 方向 | 消息 |
|---|---|
| L0 → L1 | `dispatch`、`cancel`、`interrupt_response`、`merge_request`、`split_request`、`dep_set`、`bulk_action`、`reassign_request` |
| L1 → L0 | `progress`、`result`、`interrupt_request`、`error` |
| L0/L1 ↔ UI | `stream`（token/state/event）、`user_input`、`card_action`、`tmo_action`、`summarize_result` |
| L1 ↔ L1 | ❌ **禁止** |

## 6. Human-in-the-Loop

```mermaid
sequenceDiagram
    participant SA as L1 Sub-Agent
    participant L0 as L0 Top Agent
    participant UI as Task Card
    actor U as User
    SA->>SA: execute 遇到需决策点
    SA->>L0: interrupt_request（decision_needed + options + default）
    L0->>UI: 推送决策提示（卡片高亮为 waiting_input）
    U->>UI: Approve / Modify / Cancel
    UI->>L0: interrupt_response（decision）
    L0->>SA: 恢复执行
    SA->>UI: 恢复 streaming 输出
```

## 已知缺口

- **本 view 整体未实装**：`star-lg`（Python）不在仓库树中；Rust 侧只有 `crates/arg-bridge/src/langgraph_updater.rs` 等少数文件引用 LangGraph
- TMO 七节点的 PostgreSQL 交互设计已出（见 [Persistence-and-Checkpoint](Persistence-and-Checkpoint)），但未接线
- `star-mcp` 工具数在设计中记为 16，实际可用工具集需以运行时注册表为准
- 子代理并发上限设计中为 ≤50，实装时应受资源预算与背压约束

---

相关页面：[Agent-Runtime-ECS](Agent-Runtime-ECS) · [Persistence-and-Checkpoint](Persistence-and-Checkpoint) · [Architecture-Overview](Architecture-Overview)
