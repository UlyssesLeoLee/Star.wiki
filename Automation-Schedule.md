# Automation Schedule

> **EN** — Automation Schedule is the newest subsystem on `dev`, absent from `dev` entirely.
> Domain contract, cron/DST materialization, 7 tables and 4 REST handlers are implemented.
> The lease adapter has **no production caller** — triggering is not wired end to end.
>
> **中文** — Automation Schedule 是 `dev` 上最新的子系统，在 `dev` 上**完全不存在**。领域契约、cron/DST 物化、7 张表、4 个 REST handler 均已实装。但租约适配器**没有任何生产调用方** —— "到点触发执行"这条链路尚未闭合，生产仍 fail-closed。

---

## 1. 命名陷阱（先说，避免误引）

`crates/star-scheduler/` **不是**本子系统。它是 CPM 关键路径排程器（`crates/star-scheduler/src/lib.rs:82-485`，`Task` / `Dependency` / `critical_path`），与 Automation Schedule **无代码关系**。

真正的子系统只有 3 个 crate。

| crate | 文件 | 行数 | 作用 |
|---|---|---:|---|
| `domain-automation` | `src/schedule.rs` | 1140 | 领域契约 + cron/IANA/DST 物化器（纯函数） |
| `star-api-rest` | `src/group_api/schedule_rules.rs` | 1311 | Run-scoped REST handler（axum） |
| `star-pg-adapter` | `src/repository/automation_schedule.rs` | 878 | 租约 / fencing / 重试适配器 |

依赖精确锁版本：`cron = "=0.17.0"`、`chrono-tz = "=0.10.4"`（根 `Cargo.toml:216-217`）。parser 与 tzdb 版本被物化进 `rule_revision` 表 —— 这是**可复现物化**的前提：同一规则在任何机器上算出同一批槽位。

## 2. 物化管线

```mermaid
flowchart LR
    CR["cron 表达式<br/>+ IANA 时区"] --> MAT["materialize_schedule_window()<br/>schedule.rs:530"]
    VER["parser_version + tzdb_version<br/>物化进 rule_revision"] --> MAT
    MAT --> POL["5 个封闭策略枚举<br/>overlap / misfire / dst_gap<br/>dst_fold / pause"]
    POL --> BOUND["有界扫描<br/>窗口上限 + DST 32768 步上限"]
    BOUND --> SLOT["AutomationOccurrenceKey<br/>UTC 槽唯一键"]
    SLOT --> OCC[("automation.occurrence<br/>T · append-only")]
    RULE[("schedule_rule_revision<br/>M · close-only SCD2")] --> MAT
    OCC --> FENCE["fencing_generation<br/>代际单调校验"]
    FENCE --> DISP[("occurrence_dispatch<br/>W · 8 态 + TTL 30d")]
    DISP --> EVT[("occurrence_event<br/>T · 12 事件态")]
```

核心是 `materialize_schedule_window()`（`domain-automation/src/schedule.rs:530`）：cron + IANA 时区 + DST 策略 → 一批**有界** UTC 槽位。纯函数，无 IO，因此可完全测试。

DST 是这里最容易出错的地方 —— 夏令时导致某天 23 小时或 25 小时。设计用两个策略枚举分开处理：

- **gap**（跳过不存在的时间，如 02:30 在 spring forward 不存在）
- **fold**（重复的时间，如 01:30 在 fall back 出现两次）

且 DST 扫描有独立 32768 步上限（`:1123`），防止恶意/错误时区导致无界展开。

## 3. 数据模型：7 表全量 W/T/M 分类

守门 #13 要求基本设计阶段 100% 表覆盖 W/T/M 三类。实测 **7/7 全部满足**，且 RLS 与审计规则同样 100%。

| 表 | 分类 | 关键列 |
|---|---|---|
| `automation.schedule_rule_revision` | **M** close-only SCD2 | `rule_version` · `cron_expression` · `time_zone` · `parser_version` · `tzdb_version` · `valid_from`–`valid_to` · 5 个 policy · `engineering_run_id` |
| `automation.schedule_rule_audit` | **T** append-only | `action IN ('created','superseded')` · `actor_id` · `correlation_id` |
| `automation.occurrence` | **T** append-only | `UNIQUE (tenant_id, rule_id, rule_version, scheduled_for_utc)` · `target_snapshot_digest` |
| `automation.occurrence_dispatch` | **W** 有 TTL | `dispatch_state`(8 态) · `fencing_generation` · `lease_expires_at` · `retention_period DEFAULT 30 days` |
| `automation.occurrence_event` | **T** append-only | `event_type`(12 态) · `attempt_no` · `fencing_generation` |
| `automation.schedule_rule_outbox` | **T** append-only | `event_type IN ('schedule_rule.created','schedule_rule.revised')` |
| `automation.schedule_rule_command_idempotency` | **W** | `idempotency_key_hash` BYTEA(32) · `retention_period DEFAULT 24 hours` |

### 3.1 强制机制

| 机制 | 覆盖 | 证据 |
|---|---|---|
| `ENABLE + FORCE ROW LEVEL SECURITY` + `tenant_id` 策略 | **7/7** | `2026-10-02:400-443`、`2026-10-03:97-104,128-135` |
| M/T 表 `ON DELETE RESTRICT` + `BEFORE UPDATE OR DELETE` 拒绝触发器 | M/T 全覆盖 | 同上 |
| W 表 `retention_period` | W 全覆盖 | 同上 |

三个守卫函数把不变式压进数据库：

| 函数 | 守什么 |
|---|---|
| `guard_schedule_rule_scd2`（:133） | SCD2 不变性：已关闭版本不可再改 |
| `reject_schedule_history_mutation`（:270） | 历史不可变 |
| `guard_occurrence_dispatch`（:277） | fencing 代际单调连续 + 状态机白名单 |

### 3.2 为什么 SCD2 而非直接更新规则

规则被创建后不原地改，而是关闭旧版本 + 开新版本（`valid_from`/`valid_to`）。这样**已物化的 occurrence 仍能追溯到当时的规则内容**（parser 版本、tzdb 版本、策略全在版本里）。若原地改规则，历史 occurrence 就失去可解释性 —— 你无法回答"上周三那次执行当时用的什么时区策略"。

## 4. API：已是 Run-scoped

基路径 `/api/v1/projects/{project_id}/engineering-runs/{run_id}/automation/schedule-rules`（`schedule_rules.rs:275,279`）—— 注意它**从一开始就绑定 Engineering Run**，与 [Engineering-Run-and-Worktree](Engineering-Run-and-Worktree) 的四层导航同源。

| Method | Path | Handler | 状态 |
|---|---|---|---|
| GET | `…/schedule-rules` | `list_rules` `:286` | implemented，成功路径未测 |
| GET | `…/schedule-rules/{rule_id}` | `get_rule` `:339` | implemented，成功路径未测 |
| POST | `…/schedule-rules` | `create_rule` `:354` | implemented，成功路径未测 |
| PUT | `…/schedule-rules/{rule_id}` | `revise_rule` `:422` | implemented，成功路径未测 |

4 个 handler 均已挂载进生产 `build_group_router`（`group_api.rs:670`），每个都经 `begin_schedule_tx` + `authorize_run` + `require_schedule_writer`。

「成功路径未测」**不等于** design-only：9F4A 报告自述本阶段只覆盖 401/403/413 拒绝路径，成功授权与 DB ACL 覆盖仍 open。

## 5. 已实装 vs 未接线

这是本页最重要的一节。

```mermaid
flowchart TB
    subgraph DONE["✅ 已实装"]
        A["领域契约 + 有界物化<br/>9 内联测试"]
        B["7 表 schema + 3 守卫<br/>7/7 FORCE RLS"]
        C["4 handler + 认证授权幂等事务"]
        D["PG 租约适配器 7 方法"]
    end
    subgraph GAP["⚠️ 已写但未接线"]
        E["PgAutomationScheduleRepository<br/>唯一调用方 = 集成测试"]
        F["materialize_schedule_window 调用<br/>只在 validate_recurrence 内，只校验不落库"]
        G["schedule_rule_outbox 表已建<br/>但无任何 Rust 读/投递代码"]
    end
    subgraph TODO["❌ 仅设计 / not-found"]
        H["occurrence → TaskExecutionRun admission"]
        I["资源预留 · Outbox 消费者"]
        J["BI / Benchmark join"]
        K["pause / resume / cancel"]
    end
    A --> E
    B --> G
    C --> F
    D --> E
    E -.->|"无 worker / binary / handler 引用"| H
    F -.-> H
    G -.-> I
```

| 判定 | 证据 |
|---|---|
| ⚠️ **适配器无生产调用方** | 全 `crates/` grep 该类型名与 7 个方法名，命中仅自身定义与 `tests/schedule_postgres.rs`。**无 worker、无 binary、无 handler 引用** |
| ⚠️ 物化只校验不落库 | API 内 `materialize_schedule_window` 调用（`schedule_rules.rs:668`）位于 `validate_recurrence`，校验完即弃 |
| ⚠️ outbox 写入有、消费无 | `schedule_rule_outbox` 表已建，grep 该表名仅命中 SQL，**无 Rust 侧读/投递代码** |
| ❌ 仅设计 | occurrence → TaskExecutionRun admission、资源预留、Outbox 消费者、BI/Benchmark join、pause/resume/cancel |

结论：**规则 CRUD 与物化算法已实装，但"到点触发执行"这条链路尚未闭合**。这与 9F4A 报告 `:17` 自述一致（"No clock worker, occurrence producer, TaskExecutionRun admission, reservation, RunEvent consumer, or BI projection is enabled"）。

按 AGENTS.md「Agent/Task CLI 闭环验收」硬约束 —— 缺少 provider、sandbox、runtime 或持久化边界时应**显式禁用执行**并说明阻断条件，而不是降级为无约束执行。本子系统的做法符合该要求：它没有假装跑通，而是把断点暴露出来。

## 6. 测试证据

| 文件 | 测试数 | 覆盖 |
|---|---:|---|
| `domain-automation/src/schedule.rs` | 9 | 契约 / 键 / 快照 / fence / 物化 / DST fold / gap / misfire / 扫描上限 |
| `star-api-rest/src/group_api/schedule_rules.rs` | 6 | policy→列映射、权限不越界、私有响应、已挂载+需认证、先拒 scope 后访库、body 限 |
| `star-pg-adapter/tests/schedule_postgres.rs` | 4 | 幂等+RLS+append-only、并发 claim+fencing+heartbeat、retry+终态 TTL+过期租约回收、deadline+尝试耗尽 |
| **Schedule 专属合计** | **19** | |

交叉校验：`domain-automation/src` 共 **26** 个 `#[test]`（9 个在 schedule.rs），与 9F3 报告声称的 "26/26" 吻合。

其中两个测试体现了安全设计意图：

- `task_execution_rules_do_not_grant_agent_role_schedule_authority`（`:1127`）—— Task Execution 规则**不得**隐式获得 Agent role 的调度权限
- `schedule_rule_responses_are_private`（`:1134`）—— 规则响应标 private，不进共享缓存

## 7. 已知缺口

- **未执行任何测试**：本页为只读静态侦察，19 个测试的存在与源码逻辑已核对，**通过/失败状态未验证**
- PG 集成测试需真实 PostgreSQL（`connect_pools` 会创建非 superuser 租户角色），本轮未运行
- **目标环境 migration 未验证**：9F4A §3.2/3.3 明确 API 角色 DB grants 与目标库 migration「not installed or verified」
- **License/SBOM 门未闭合**：9F4A §3.7 记无 `cargo-deny` 策略文件，默认全 workspace 检查失败，本地 crate 缺 license 声明
- 未逐条对照 SRS/BD/DD 正文，「文档声称但代码没有」的完整差异清单尚未产出
- `dev` 领先 `dev` 198 commits，本子系统在 main 上**完全不存在** —— 以 main 为基线的任何文档都会漏掉它

---

相关页面：[Engineering-Run-and-Worktree](Engineering-Run-and-Worktree) · [DB-Tables](DB-Tables) · [Design-vs-Implemented](Design-vs-Implemented)
