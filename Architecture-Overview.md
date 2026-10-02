# Architecture Overview

> **EN** — Star is organised as six layers: UI, orchestration, runtime, domain, persistence and platform. Three architecture views (Agent View, LangGraph orchestration view, Agent Runtime view) are deliberately kept **parallel**: no business-subdomain-to-bounded-context mapping is drawn between them, and the Agent View shares data with the others only through the zustand store. The master topology below is the "should-be" state derived from seven design sources; the delta against the implemented tree is tracked in [Roadmap-and-Known-Gaps](Roadmap-and-Known-Gaps).
>
> **中文** — Star 按六层组织：UI、编排、运行时、领域、持久化、平台。三个架构视图（Agent View、LangGraph 编排 view、Agent Runtime view）刻意保持**平行**：三者之间不画业务子域↔DDD bounded context 映射，Agent View 只通过 zustand store 与其他视图共享数据。下图主拓扑是从 7 份设计源头推导出的「设计应有态」，与实装树的差异记录在 [Roadmap-and-Known-Gaps](Roadmap-and-Known-Gaps)。

---

## 1. 七份设计源头

架构拓扑不是凭印象画的，每条边都对应一份设计文档：

| # | 源头 | 路径 | 关键内容 |
|---|---|---|---|
| S1 | Agent View 基本设计书 | `docs/design/BD-AGENT-VIEW-001.md` | 三层 UI / 10 模块 / 7 个派生纯函数 / 7 节点画布 |
| S2 | LangGraph view 基本设计 | `docs/architecture/2026-09-03-langgraph/02-basic-design.md` | 两级层次 + 22 组件 + 7 个 TMO 节点 + 9 类 SA |
| S3 | LangGraph view 详细设计 | `docs/architecture/2026-09-03-langgraph/03-detailed-design.md` | 25 模块 + 7 subgraph + LangGraph 节点 |
| S4 | Agent Runtime 基本设计 | `docs/architecture/2026-09-03-agent-runtime/02-basic-design.md` | L0 派发 + L1 ECS + L2 业务共享池 + 13 Systems |
| S5 | Agent Runtime 详细设计 | `docs/architecture/2026-09-03-agent-runtime/03-detailed-design.md` | ECS Component 12 类 + 状态机 + DB schema |
| S6 | 22 domain 接入顺序 | `docs/architecture/2026-08-26-upgrade/spec/integration/01-22-domain-integration-spec.md` | 6 Tier × domain crate + 工作量估算 |
| S7 | PostgreSQL Checkpointer Tier 3 | `docs/architecture/2026-08-26-upgrade/adr/0047-postgresql-checkpointer-tier3.md` | 5 张表 schema + W/T/M 分类 + 12 Reducer |

## 2. 主拓扑

```mermaid
flowchart TB
    subgraph UI["UI Tier — Next.js 14"]
        AV["Agent View<br/>派生视图 · SVG 画布"]
        LGF["LangGraph Frontend<br/>AppShell 5-tab + Chat Bar + Task Card"]
        ZS["Shared State<br/>zustand store"]
        AV --> ZS
        LGF --> ZS
    end

    subgraph ORCH["编排 Tier — 设计态 · LangGraph"]
        L0["L0 全体代理<br/>7 节点 T-N1..T-N7"]
        TMO["TMO 任务操作<br/>7 节点 M-N1..M-N7"]
        SA["L1 Sub-Agent Pool<br/>9+1 种 SA 类型"]
        L0 --> SA
        TMO --> L0
    end

    subgraph RT["运行时 Tier — Rust Agent Runtime Core"]
        MODE["Runtime Mode Manager<br/>&lt;10 / 10-11 / ≥12"]
        L0D["L0 派发层<br/>TaskQueue / Dispatcher / ProcessPool"]
        L1E["L1 ECS Runtime<br/>9 Archetype / 12 Components / 13 Systems"]
        L2P["L2 业务共享池<br/>LLM / MCP / HTTP / Tool / RAG"]
        MODE --> L0D --> L1E --> L2P
    end

    subgraph DOM["领域 Tier — domain-* bounded context"]
        T1["Tier 1 tenant / identity / permission"]
        T3["Tier 3 worktree / agent / feedback / decision"]
        T6["Tier 6 audit / integration / event / flow / lease"]
        T1 --> T3 --> T6
    end

    subgraph PERS["持久化 Tier — 3-tier Checkpoint"]
        M["Tier 1 Memory"]
        S["Tier 2 SQLite"]
        P["Tier 3 PostgreSQL<br/>5 张表 · W/T/M 分类"]
        M -.->|async flush| S
        S -.->|async flush| P
    end

    subgraph PLAT["平台 Tier"]
        E["Envoy 独立 deployment"]
        K["k3s"]
        T["mTLS via cert-manager"]
        K -.-> E --> T
    end

    ZS --> LGF
    LGF --> L0
    L0D --> L0
    L1E --> DOM
    L2P --> PERS
    P --> PLAT
```

## 3. 三视图平行约束

| 视图 | 拥有什么 | 明确不做什么 |
|---|---|---|
| **Agent View** | 派生视图：从 store 纯函数计算出的画布布局 | 不调用其他视图的 action（NFR-7 只读）；不持有权威事实 |
| **LangGraph 编排 view** | 业务编排：L0/L1 代理、任务卡、跨任务操作 | 不做底层运行时调度（那是 ECS 的事） |
| **Agent Runtime view** | 底层运行时：ECS 调度、生命周期、资源预算 | 不做业务语义决策 |

**核心约束**：
- 三视图平行，**不建立业务子域 ↔ DDD bounded context 映射**（这是治理层的明确拍板）
- LangGraph subgraph 实现 SA-XX 业务逻辑，Agent Runtime ECS 提供底层 Runtime
- Agent View 通过 zustand store 共享数据（`agentSessions` / `worktrees` / `workItems`），**不**直接调用其他 view 的 action
- 历史治理命名的「5 域」（Permission / Worktree / Flow / Agent / Integration / Admin）**只是问责命名结构**，不等于 bounded context 分类

## 4. 跨层数据流

主流程（用户输入 → 编排 → 运行时 → 工具 → 落库 → 响应）：

```mermaid
sequenceDiagram
    actor U as User
    participant CB as Chat Bar
    participant L0 as L0 Top Agent
    participant POOL as Sub-Agent Pool
    participant SA as Sub-Agent
    participant TOOL as MCP Tool
    participant DB as Checkpoint Store
    U->>CB: 输入指令
    CB->>L0: POST /api/top-agent/dispatch
    L0->>L0: parse_intent（LLM 意图分类）
    L0->>POOL: dispatch（spawn N 个 sub-agent）
    POOL->>SA: 投入 asyncio.Queue
    loop 每个 sub-agent 并行
        SA->>TOOL: 受审计的 tool 调用
        TOOL-->>SA: tool_result
        SA->>DB: 保存 checkpoint
        SA->>POOL: progress
    end
    L0->>POOL: collect（asyncio.gather）
    L0->>DB: 保存最终状态
    L0-->>CB: stream 响应
```

## 5. 平台层约定

| 项 | 约定 | 理由 |
|---|---|---|
| 边缘代理 | **Envoy 独立 deployment** + ClusterIP service | 项目既定选型偏好；不用 nginx，不引入 istio sidecar 自动注入 |
| mTLS | cert-manager 签发 | 服务间双向认证 |
| 集群 | k3s | 本地与轻量生产 |
| 插件隔离 | 版本化 capability 边界 + 隔离运行时 | 禁止在主进程加载任意 native code |

## 已知缺口

- 主拓扑是「设计应有态」，不画阶段性演进的 commit 链 —— 实际是渐进落地
- 30+ 个单 domain spec 内部细节未画入，等 DDD Review 拍板
- 跨端 mobile-flutter-mvp 尚未与三视图整合
- 早期 `cross-domain-5b-mermaid` 图基于旧镜像建模，已被治理层否决，不作为依据

---

相关页面：[Orchestration-LangGraph](Orchestration-LangGraph) · [Agent-Runtime-ECS](Agent-Runtime-ECS) · [Domain-Crates](Domain-Crates) · [Persistence-and-Checkpoint](Persistence-and-Checkpoint)
