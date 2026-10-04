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
| ✅ **已实装** | 能在 `dev` 的 git 对象中定位到实现代码 | 给出文件路径，必要时给出 grep 命中 |
| 🟡 **仅设计** | 设计文档完整，但仓库中搜不到对应实现 | 给出设计文档路径 + 说明「搜什么、搜不到」 |
| ⬜ **未验证** | 资产存在（脚本 / chart / 配置），但本机未跑通 | 给出探针命令与实际输出 |

**为什么单独开一页**：仓库 `README.md` 里的工程统计已明显滞后（例如 70 crate / 1308 文档），而 `docs/wiki/pgwiki` 的 MOC 只列了 5/15 个架构 view。分散的索引一旦不同步，读者会默认「文档写了 = 有了」。本页把判定和举证绑在一起。

## 2. 总览图

```mermaid
flowchart LR
    subgraph IMPL["✅ 已实装"]
        I1["Rust workspace<br/>105 crates"]
        I2["Group API<br/>16 模块"]
        I3["CLI<br/>13 子命令"]
        I4["Agent View<br/>+ annotation 覆盖层"]
        I5["Engineering Run<br/>目录与深链"]
        I6["43 个 SQL migration"]
        I7["Schedule 领域契约<br/>+ 7 表 + 4 handler"]
    end
    subgraph PARTIAL["🟠 已写未接线"]
        P1["Schedule 租约适配器<br/>唯一调用方=测试"]
        P2["Schedule outbox 表<br/>无消费者"]
        P3["Run Apps / 目录树<br/>硬编码关闭"]
    end
    subgraph DESIGN["🟡 仅设计"]
        D1["LangGraph 编排 view<br/>star-lg"]
        D2["L1 ECS Runtime<br/>12 Comp / 13 Sys"]
        D3["TMO 七节点"]
        D4["Checkpoint Tier 3<br/>五张表"]
        D5["9 个 domain 运行时 crate"]
        D6["Schedule 触发链路<br/>到点执行未闭合"]
    end
    subgraph UNVER["⬜ 未验证"]
        U1["k3s 本地集群"]
        U2["Helm chart 渲染"]
        U3["Playwright E2E"]
        U4["cargo test --workspace"]
        U5["43 个 migration<br/>未在目标库执行"]
    end
    IMPL -.->|缺口所在| PARTIAL
    PARTIAL -.->|待接线| DESIGN
    IMPL -.->|未跑过| UNVER
    DESIGN -.->|待落地路径| IMPL
```

> **新增「已写未接线」一档（2026-10-04）**：Schedule 租约适配器与 Run Apps 目录树属于「代码存在且 router 已挂载，但**没有任何生产调用方**」—— 既不能算实装，也不是纯设计。混在「已实装」里会高估，混在「仅设计」里会低估，故单列。
>
> 举证见 [Automation-Schedule](Automation-Schedule) §5 与 [Engineering-Run-and-Worktree](Engineering-Run-and-Worktree) §6.7。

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
    subgraph TREE["dev 中实际存在"]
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
| PostgreSQL migration | ✅ 已实装 | `db/migrations/` 43 个 `.sql` |
| Checkpoint Tier 3 五张表 | 🟡 **仅设计** | 43 个 `.sql` 中 **0 处**出现 `checkpoints` / `checkpoint_writes` / `checkpoint_summaries` / `checkpoint_metadata` 建表语句 |
| `audit_audit_event`（WORM） | 🟡 仅设计 | 同上 |
| 12 个 Reducer 落库映射 | 🟡 仅设计 | 设计见 ADR-0047 §3.3 |
| 93 张业务表卡 | ✅ 已实装（文档） | `docs/wiki/pgwiki/20-database/_table/` |
| RLS 策略 migration | ✅ 已实装 | `2026-09-10-rls-7policy-*.sql` 等 |

> 五张表这件事要说清楚：**不是「接线未完成」，是表结构本身没进过 migration**。仓库里另一套 93 张业务表是真实存在的（见 [DB-Tables](DB-Tables)），但那是业务表，不是 checkpoint 表。

## 5A. 新增子系统（2026-10-04 实测，`dev@c1ce1630`）

这两个子系统在 `origin/main` 上**完全不存在**，是本轮新纳入判定的范围。

### Automation Schedule

| 能力 | 结论 | 举证 |
|---|---|---|
| 领域契约 + 有界 cron/IANA/DST 物化 | ✅ 已实装 | `domain-automation/src/schedule.rs:530`，9 内联测试 |
| 5 个封闭策略枚举 | ✅ 已实装 | `schedule.rs:135-195`，与 SQL CHECK 一一对应 |
| 7 张表 schema + 3 守卫函数 | ✅ 已实装 | `2026-10-02` / `2026-10-03` 两个 migration |
| 7/7 表 FORCE RLS | ✅ 已实装 | `2026-10-02:400-443`、`2026-10-03:97-104,128-135` |
| 4 个 REST handler + 认证授权幂等事务 | ✅ 已实装 | `schedule_rules.rs:272-960`，已挂载 `group_api.rs:670` |
| PG 租约 / fencing / retry 适配器 | 🟠 **已写未接线** | `automation_schedule.rs` 7 个方法，唯一调用方是 `tests/schedule_postgres.rs`；**无 worker / binary / handler** |
| 物化落库（写 occurrence） | 🟠 已写未接线 | `materialize_schedule_window` 调用在 `validate_recurrence` 内（`:668`），**只校验不落库** |
| `schedule_rule_outbox` 消费端 | 🟠 已写未接线 | 表已建，grep 该表名**仅命中 SQL**，无 Rust 读/投递代码 |
| 到点触发执行（occurrence → TaskRun） | 🟡 仅设计 | 9F4A 报告 `:17` 自述全部未启用；代码 not-found |
| 资源预留 / BI join / pause-resume-cancel | 🟡 仅设计 | 9F3 §3.2/3.3/3.4/3.7 列为 open |
| 目标环境 migration 已安装 | ⬜ 未验证 | 9F4A §3.2/3.3「not installed or verified」 |

测试合计 **19**（9 domain + 6 API + 4 PG 集成）。详见 [Automation-Schedule](Automation-Schedule)。

### Engineering Run 四层导航

| 能力 | 结论 | 举证 |
|---|---|---|
| 四层路由 + Shell + 树组件 | ✅ 已实装 | 57 条前端路由中唯一四层参数路由；`RunWorkspaceShell.tsx` / `ProjectRunTree.tsx` |
| 两级 grant 授权，缺一即 404 | ✅ 已实装 | `engineering_runs.rs:294-311`，`FOR SHARE` |
| keyset 分页 + scope-bound 游标 | ✅ 已实装 | `:86-108`，游标越界即 `directory_cursor_scope_mismatch` |
| 7 张表（SCD2 + append-only） | ✅ 已实装 | `2026-10-01` / `2026-10-02` 两个 migration |
| 双向归属守卫触发器 | ✅ 已实装 | `guard_task_worktree_run_owner:151` / `guard_engineering_run_worktree_task_owner:196` |
| CLI session 服务端授予 Run 身份 | ✅ 已实装 | `StartTaskCliSessionBody` 拒绝客户端自带 `engineering_run_id` |
| Hooks 深链（走既有选项卡） | ✅ 已实装 | `HookPolicyPage.tsx`，2 文件纯前端 |
| **目录树运行时可用** | 🟠 **硬编码关闭** | `app/layout.tsx:70` 未传 `runDirectorySession` → 树恒为 `missing` |
| **Run-owned Apps** | 🟠 硬编码关闭 | `engineering_runs.rs:525` 硬编码 `run_owned_apps_available: false` |
| **卡内打开 CLI** | 🟠 硬编码关闭 | `RunTaskCardsPanel.tsx:102` 按钮 `disabled` |
| owner migration 已在目标库执行 | ⬜ 未验证 | P3 报告 §3.3 自述未执行 |

> 特别注意第 8-10 行：这些能力在 UI 上「看起来存在」，但代码里被显式 `false` / `disabled`。**按「已实装」对外表述会高估**。详见 [Engineering-Run-and-Worktree](Engineering-Run-and-Worktree) §6.7。

### 本轮共性

| 约束 | 结论 | 说明 |
|---|---|---|
| 全部测试是否通过 | ⬜ **未验证** | 本轮为只读静态侦察，cargo / vitest / playwright **一次都没跑**。「已实装」仅指代码存在且 router 已挂载 |
| 43 个 migration 是否在目标库执行 | ⬜ 未验证 | 全部 DB 层结论无实测证据 |
| License/SBOM 门 | ⬜ 未闭合 | 9F4A §3.7：无 `cargo-deny` 策略文件，默认全 workspace 检查失败 |

## 6. 领域层

| 能力 | 结论 | 举证 |
|---|---|---|
| 40 个 `domain-*` crate | ✅ 已实装 | `dev:crates/` 目录实测 |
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
| Group API 16 模块 | ✅ 已实装 | `crates/star-api-rest/src/group_api/` |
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
git -C D:/Star rev-parse --short dev

# 2. checkpoint 五表是否真的不存在
git -C D:/Star grep -ci checkpoint dev -- 'db/migrations/*.sql'
# 期望输出：0（或无匹配）

# 3. star-lg 是否存在
git -C D:/Star ls-tree -d --name-only dev -- crates/ | grep -i 'star-lg\|langgraph'
# 期望输出：只有 arg* 相关，看不到 star-lg crate

# 4. 域 crate 实况
git -C D:/Star ls-tree -d --name-only dev -- crates/ | grep -c 'domain-'
# 期望输出：40

# 5. 重新生成本 wiki 的全部数据
python <wiki>/tools/extract.py --repo <repo> --ref dev --out data/atlas.json
```

## 已知缺口

- 本页的「已实装」只证明**代码存在**，不证明**能跑通**。两者是不同性质的结论，请勿混用
- 判定基于 `dev`；`main` 每天都在推进，结论会变
- 提取脚本只做静态检索，不做语义判断；「搜不到」既可能是没实现，也可能是命名不同（`domain-*` vs `star-*` 的双命名空间就是实例）
- 部分能力的「应该在哪里」依赖设计文档的意图描述，本身可能有误

---

相关页面：[Roadmap-and-Known-Gaps](Roadmap-and-Known-Gaps) · [Domain-Crates](Domain-Crates) · [ADR-Audit](ADR-Audit) · [Crate-Browser](Crate-Browser)
