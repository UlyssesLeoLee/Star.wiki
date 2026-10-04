# Design vs Implemented

> **EN** — This page records one verdict for every architecture capability: implemented, design only, or unverified.
> Each row names the command or path that produced the verdict.
> Several capabilities read as built in the design documents. Those rows are marked design only.
>
> **中文** — 这是 Star wiki 的诚实页。设计文档里的每一项架构能力，在这里都只有三种结论之一：**已实装**（代码存在，且已对代码树核实）、**仅设计**（有文档，无代码）、**未验证**（资产存在但未证明能跑）。结论不是主观判断 —— 每一行都记录了得出它所用的命令或路径。设计文档里读起来像「已建好」的能力，有几项实际只是设计，本页直说。

---

## 1. 判定标准

| 结论 | 判定条件 | 举证方式 |
|---|---|---|
| ✅ **已实装** | 能在 `origin/main` 的 git 对象中定位到实现代码 | 给出文件路径，必要时给出 grep 命中 |
| 🟡 **仅设计** | 设计文档完整，但仓库中搜不到对应实现 | 给出设计文档路径 + 说明「搜什么、搜不到」 |
| ⬜ **未验证** | 资产存在（脚本 / chart / 配置），但本机未跑通 | 给出探针命令与实际输出 |

**为什么单独开一页**：仓库 `README.md` 里的工程统计已明显滞后（例如 70 crate / 1308 文档），而 `docs/wiki/pgwiki` 的 MOC 只列了 5/15 个架构 view。分散的索引一旦不同步，读者会默认「文档写了 = 有了」。本页把判定和举证绑在一起。

## 2. 总览图

```mermaid
flowchart LR
    subgraph IMPL["✅ 已实装"]
        I1["Rust workspace<br/>105 crates"]
        I2["Group API<br/>15 模块"]
        I3["CLI<br/>13 子命令"]
        I4["Agent View<br/>+ annotation 覆盖层"]
        I5["Engineering Run<br/>目录与深链"]
        I6["39 个 SQL migration"]
    end
    subgraph DESIGN["🟡 仅设计"]
        D1["LangGraph 编排 view<br/>star-lg"]
        D2["L1 ECS Runtime<br/>12 Comp / 13 Sys"]
        D3["TMO 七节点"]
        D4["Checkpoint Tier 3<br/>五张表"]
        D5["9 个 domain 运行时 crate"]
    end
    subgraph UNVER["⬜ 未验证"]
        U1["k3s 本地集群"]
        U2["Helm chart 渲染"]
        U3["Playwright E2E"]
        U4["cargo test --workspace"]
    end
    IMPL -.->|缺口所在| DESIGN
    DESIGN -.->|待落地路径| IMPL
```

## 3. 编排层

| 能力 | 结论 | 举证 |
|---|---|---|
| L0 Top Agent 七节点（`T-N1..T-N7`） | 🟡 仅设计 | Python `star-lg` crate 不在树中；`scripts/` 下无编排包 |
| TMO 任务操作七节点（`M-N1..M-N7`） | 🟡 仅设计 | 同上 |
| L1 Sub-Agent Pool 9+1 类型 | 🟡 仅设计 | 同上 |
| Rust 侧接触 LangGraph | ✅ 已实装 | `crates/arg-bridge/src/langgraph_updater.rs`、`memgraph_listener.rs` |
| `star-mcp` 工具服务 | ✅ 已实装 | `crates/star-mcp/` |
| MCP stdio / Streamable transport | ✅ 已实装 | ADR-0032；`crates/star-mcp` |

```mermaid
flowchart TB
    subgraph TREE["origin/main 中实际存在"]
        ARG["crates/arg-bridge<br/>langgraph_updater.rs"]
        SA["crates/star-sa<br/>saga 编排"]
        MCP["crates/star-mcp"]
    end
    subgraph NOT["设计有、树中无"]
        LG["star-lg (Python)"]
        TMO["TaskOperationsManager"]
        SA9["SA-01..SA-10"]
    end
    ARG -.->|部分触及| LG
    SA -.->|跨域 Saga 替代| TMO
    MCP -.->|工具侧已实装| SA9
```

## 4. 运行时层

| 能力 | 结论 | 举证 |
|---|---|---|
| L0 派发：TaskQueue | ✅ 已实装 | `crates/star-taskqueue/` |
| L0 派发：Dispatcher | ✅ 已实装 | `crates/star-dispatcher/` |
| L0 派发：Scheduler | ✅ 已实装 | `crates/star-scheduler/` |
| L0 派发：RateLimiter | ✅ 已实装 | `crates/star-quota/` |
| L0 派发：Observer | ✅ 已实装 | `crates/star-telemetry/` |
| L0 派发：ProcessPool（8–16 worker 预热） | 🟡 仅设计 | 无对应 crate |
| L0 派发：Backpressure / RetryPolicy / DLQ | 🟡 仅设计 | 无对应 crate |
| L1 ECS World（9 Archetype） | 🟡 仅设计 | 树中无 ECS world crate |
| 12 个 ECS Component | 🟡 仅设计 | 设计见 Agent Runtime 详细设计 §3.2 |
| 13 个 ECS System | 🟡 仅设计 | 设计见 §3.4 |
| 双模式切换（迟滞区 10/11/12） | 🟡 仅设计 | 阈值无压测实证 |
| L2 共享池（LLM / MCP / HTTP / RAG） | 🟡 部分实装 | `star-ai-vault`、`domain-ai`、`star-cache` 覆盖部分能力，无统一 Pool 抽象 |

## 5. 数据层

| 能力 | 结论 | 举证 |
|---|---|---|
| PostgreSQL migration | ✅ 已实装 | `db/migrations/` 39 个 `.sql` |
| Checkpoint Tier 3 五张表 | 🟡 **仅设计** | 39 个 `.sql` 中 **0 处**出现 `checkpoints` / `checkpoint_writes` / `checkpoint_summaries` / `checkpoint_metadata` 建表语句 |
| `audit_audit_event`（WORM） | 🟡 仅设计 | 同上 |
| 12 个 Reducer 落库映射 | 🟡 仅设计 | 设计见 ADR-0047 §3.3 |
| 93 张业务表卡 | ✅ 已实装（文档） | `docs/wiki/pgwiki/20-database/_table/` |
| RLS 策略 migration | ✅ 已实装 | `2026-09-10-rls-7policy-*.sql` 等 |

> 五张表这件事要说清楚：**不是「接线未完成」，是表结构本身没进过 migration**。仓库里另一套 93 张业务表是真实存在的（见 [DB-Tables](DB-Tables)），但那是业务表，不是 checkpoint 表。

## 6. 领域层

| 能力 | 结论 | 举证 |
|---|---|---|
| 40 个 `domain-*` crate | ✅ 已实装 | `origin/main:crates/` 目录实测 |
| 31 个 `star-*` crate | ✅ 已实装 | 同上 |
| 9 个「待新建」运行时 domain crate | 🟡 **0/9 以该名存在** | 能力被 `star-*` 承接（见 [Domain-Crates](Domain-Crates)） |
| `domain-flow` / `domain-lease` / `domain-resume` / `domain-policy` / `domain-decision` | ⬜ 未落地 | 树中无同名 crate |
| Tier 1–6 验收门（测试 + DDD Review + 域 Lead 签字） | ⬜ 未验证 | 无自动化证据可引用 |

## 7. 前端与工程导航

| 能力 | 结论 | 举证 |
|---|---|---|
| `/agent-view` 派生画布 | ✅ 已实装 | `frontend/src/app/(app)/agent-view/page.tsx` |
| 7 个派生纯函数 + 25 个测试 | ✅ 已实装 | `lib/agent-view/selectors.ts`（14 `it`）+ `layout.ts`（11 `it`） |
| annotation 覆盖层 7 项能力 | ✅ 已实装 | `annotationApi.ts`、`annotationHistory.ts`、`AgentCanvasView.tsx` |
| canonical Run 深链 | ✅ 已实装 | `app/(app)/projects/[project_id]/branches/[branch_id]/runs/[engineering_run_id]/worktrees/[worktree_id]/page.tsx` |
| Project Worktree Index | ✅ 已实装 | `app/worktree/AuthorizedProjectSelector.tsx` |
| Group API 15 模块 | ✅ 已实装 | `crates/star-api-rest/src/group_api/` |
| Task CLI Session 5 条路由 | ✅ 已实装 | `group_api/cli_sessions.rs` |
| 前端路由总数 | ✅ 已实装 | 57 条 `page.tsx`（见 [Crate-Browser](Crate-Browser)） |

## 8. 部署与质量

| 能力 | 结论 | 举证 |
|---|---|---|
| kustomize 渲染 | ✅ 已实装 | `kubectl kustomize deploy/k3s-local` → 14 resource |
| k3s 本地起集群 | ⬜ 未验证 | `k3s` / `k3d` / `kind` 均未安装 |
| `docker` daemon | ⬜ 未验证 | `npipe:////./pipe/dockerDesktopLinuxEngine` 无法连接 |
| Helm chart | ⬜ 未验证 | `Chart.yaml` 第 3 行有未加引号冒号；本机 `helm` 未安装，无法复现渲染失败 |
| `cargo test --workspace` | ⬜ 未验证 | `star-context` 源码存在既有 panic，CI 改跑单 crate 规避 |
| Playwright E2E | ⬜ 未验证 | 近期 CI run 中 skipped |
| 前端 `tsc --noEmit` | ⬜ 未验证 | 4 个既有错误，CI 按 advisory 处理 |

## 9. 怎么自己复核

本页每个结论都可以在本地重跑，不需要相信作者：

```bash
# 1. 确认 ref（不要用工作区，工作区可能落后或有未提交改动）
git -C D:/Star rev-parse --short origin/main

# 2. checkpoint 五表是否真的不存在
git -C D:/Star grep -ci checkpoint origin/main -- 'db/migrations/*.sql'
# 期望输出：0（或无匹配）

# 3. star-lg 是否存在
git -C D:/Star ls-tree -d --name-only origin/main -- crates/ | grep -i 'star-lg\|langgraph'
# 期望输出：只有 arg* 相关，看不到 star-lg crate

# 4. 域 crate 实况
git -C D:/Star ls-tree -d --name-only origin/main -- crates/ | grep -c 'domain-'
# 期望输出：40

# 5. 重新生成本 wiki 的全部数据
python D:/Star-wiki/tools/extract.py --repo D:/Star --ref origin/main --out atlas.json
```

## 已知缺口

- 本页的「已实装」只证明**代码存在**，不证明**能跑通**。两者是不同性质的结论，请勿混用
- 判定基于 `origin/main`；`main` 每天都在推进，结论会变
- 提取脚本只做静态检索，不做语义判断；「搜不到」既可能是没实现，也可能是命名不同（`domain-*` vs `star-*` 的双命名空间就是实例）
- 部分能力的「应该在哪里」依赖设计文档的意图描述，本身可能有误

---

相关页面：[Roadmap-and-Known-Gaps](Roadmap-and-Known-Gaps) · [Domain-Crates](Domain-Crates) · [ADR-Audit](ADR-Audit) · [Crate-Browser](Crate-Browser)
