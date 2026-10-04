# Engineering Run and Worktree

> **EN** — The left navigation follows one chain: Project, then Cloud Branch, then Engineering Run, then Run Worktree.
> Selecting a Run Worktree opens that Run's app tabs. It also sets the focus, CLI, and Git target.
> The canonical deep link is an implemented page route. The backend has 15 Group API modules.
> Every request re-checks actor, scope, tenant, membership, and binding.
>
> **中文** — Star 左侧主导航固定为一条链：**Project → Cloud Branch → Engineering Run → Run Worktree**。Project 是第一级，Branch 是远端合并目标，Engineering Run 是跨 App 的 canonical 协作工作区，Worktree 是绑定到该 Run 与 Branch 的本地 checkout。选中 Run 内 Worktree 后才打开该 Run 的 App tabs，并将其设为 focus / CLI / Git 目标。本页记录导航契约、深链、各领域的归属划分，以及每个请求都必须重新校验的授权规则。

---

## 1. 为什么是这条链

多 Agent 并行协作真正的问题不是「怎么并行跑」，而是归属与绑定：worktree 归谁、branch 跟谁 checkout、Agent 生命周期在哪、锁和冲突信号在哪可见、内部变更如何可控。这条链把四件事各交给一个明确主体：

| 层级 | 回答的问题 | 身份 |
|---|---|---|
| Project | 这批工作属于哪个项目 | 容器，授权根 |
| Cloud Branch | 合并到哪里 | 远端分支身份 |
| Engineering Run | 谁在协作、任务与画布在哪 | canonical 协作工作区 |
| Run Worktree | 本地在哪里改代码 | 绑定 Branch 的本地 checkout |

Project Worktree Index 可以**汇总**该 Project 跨 Branch / Run / Worktree 的状态，但**不得取代** Branch → Run 主导航，也不得用通用任务列表或本地 seed 冒充生产管理。

## 2. 导航与深链

| 路由 | 用途 | 状态 |
|---|---|---|
| `/projects/{project_id}/branches/{branch_id}/runs/{engineering_run_id}/worktrees/{worktree_id}?tab={app_id}` | canonical Run shell 深链。每次解析并授权 Project/Branch/Run，确认 Worktree 当前 binding 后设置 focus；`tab` 只选择同级 Run App，不授予 capability | ✅ 页面路由已实装：`frontend/src/app/(app)/projects/[project_id]/branches/[branch_id]/runs/[engineering_run_id]/worktrees/[worktree_id]/page.tsx` |
| `/worktree?project_id={project_id}` | 兼容 Project Worktree Index 路由。`project_id` 只是目标引用，服务端仍须校验 Project membership | ✅ 实装：`app/worktree/AuthorizedProjectSelector.tsx` |

后端对应的 Group API 共 15 个模块，位于 `crates/star-api-rest/src/group_api/`：`engineering_runs.rs`、`cli_sessions.rs`、`task_runs.rs`、`canvas.rs`、`work_items.rs`、`worktrees.rs`、`worktree_lifecycle.rs`、`group_apps.rs`、`execution_profiles.rs` 等。

选择 Run 内 Worktree 后才显示右侧 tabs；Worktree 本身只作为 focus / checkout target。

## 3. 领域归属

```mermaid
flowchart TB
    subgraph NAV["导航层"]
        N1["Project<br/>第一级 · 授权根"]
        N2["Cloud Branch<br/>远端合并目标"]
        N3["Engineering Run<br/>canonical 协作工作区"]
        N4["Run Worktree<br/>本地 checkout · focus / CLI / Git 目标"]
        N1 --> N2 --> N3 --> N4
    end
    subgraph OWN["事实归属"]
        O1["Engineering Run Domain<br/>Run membership · App context"]
        O2["Worktree Domain<br/>checkout 生命周期 · binding"]
        O3["Work Item Domain<br/>task / plan / relation"]
        O4["Canvas Domain<br/>Run 范围 Canvas"]
        O5["Agent / Runtime Domain<br/>TaskExecutionRun · 执行 · 终端"]
        O6["Workflow / Plugin / BI / Audit"]
    end
    subgraph IDX["汇总视图，不取代主导航"]
        I1["Project Worktree Index<br/>只读 · 非授权依据"]
    end
    N3 --> O1
    N4 --> O2
    N3 --> O3
    N3 --> O4
    N4 --> O5
    N1 --> I1
```

| 领域 | 持有的事实 |
|---|---|
| Engineering Run Domain | Run membership 与 App context |
| Worktree Domain | checkout 生命周期 / binding / Git 操作 |
| Work Item Domain | Run 范围的 task / plan / relation 事实 |
| Canvas Domain | Run 范围的 Canvas |
| Agent / Runtime Domain | `TaskExecutionRun`、执行与终端会话 |
| Workflow Domain | 流程状态 |
| Plugin Registry | Run App manifest / binding |
| BI / Benchmark | 自身指标定义、cohort、replay receipt |
| Audit | 不可变审计事实 |

**关键区分**：`EngineeringRun`（跨 session 的协作工作区）与 `TaskExecutionRun`（单次执行尝试）**绝不能混用**。Task Card 是 Task Card，`task_card_id` 等于 canonical `work_item_id`，不是 Run ID。

## 4. Run Shell 组成

- Task Card 与 Canvas 是 Engineering Run tabs 的**同级**入口
- CLI 是 Task Card 内的执行面板
- 底栏 Chat 固定在 Run Shell，scope 为 `WORKTREE` 或 `GLOBAL`
- Run BI / Benchmark 显示当前 Run；Project Quality & Improvement 汇总跨 Run 指标，并保留 `Task → TaskExecutionRun → Evidence` 下钻

## 5. 授权规则

**Project Worktree Index 不是授权依据。** 任何请求都要重新验证：

1. Bearer actor 有效
2. scope 权限（`work-item:read` / `work-item:write` / `canvas:write` / `agent_session:start` 等）
3. tenant 一致
4. 当前 Project membership（且角色为 writer / reviewer / admin 之一）
5. Worktree 当前 binding 有效
6. WorkItem canonical 关联成立
7. 路径上的 Run 确实属于该 WorkItem/Worktree

另外三条硬性约束：

| 约束 | 说明 |
|---|---|
| 无隐式 seed 补数据 | 认证 provider 缺失、请求失败或身份切换时，**不以 seed 数据兜底**，而是明确禁用 |
| 幂等键 | 所有写操作带 `Idempotency-Key`；并发更新带 `expected_version` |
| 响应不外泄 | 响应 `no-store`，不返回任意 Event details、artifact locator 或 raw output；不返回 attachment ticket 与 PTY 数据 |

## 6. 迁移中的兼容路径

当前 Worktree routes 是**已存在的代码/迁移兼容 API**，不代表目标 canonical Run API 已实施。迁移顺序：

1. 新增 Branch / EngineeringRun registry 与授权 projection
2. 建立 Worktree-to-Branch/Run binding 与 reconciliation
3. 暴露 RunContext 与 Run App registry
4. 新 UI 切到 Run routes
5. 兼容 adapter 观测期
6. 所有 client 更新且旧路径访问归零后，按 API version deprecate

约束：现有 routes **不得**改成未经授权的 HTTP redirect；兼容 adapter 必须做身份/授权解析后，显式返回新深链或代理到 owner API。

## 7. CLI Session 与执行边界

Task CLI Session 是 Task Card 内的执行面板，其安全边界已设计到具体校验：

- 执行准备必须校验已认证 context 字段与 scope
- 签名 envelope 在准备与 nonce 消费前验证 issuer 签名
- context 必须与 Runtime Worktree Binding 的 tenant / project / repository / worktree / runtime 完全一致
- profile ID 必须匹配；grant 生命周期不超过 5 分钟
- Runtime 上报的 mount path 经 `canonicalize` 后必须等于 Worktree/Git 服务解析出的 canonical checkout
- executable 必须是 profile 固定的绝对文件路径；固定 args 与非敏感静态环境从服务端配置复制，**不接收浏览器命令文本**
- 敏感环境名（token / secret / password / credential / private key 等）一律拒绝，秘密值必须由独立、可审计的 secret capability 提供
- 已知边界：路径字符串校验本身无法防御「检查后替换目录」的 TOCTOU，实际 runner 必须在受控执行器中维持 Runtime mount 与 Worktree 身份的绑定

## 已知缺口

- 真实宿主会话、SCM ingest 与 grants 写入仍未开放
- Run Apps ownership 与运行验收接线未关闭，目录实现**不等于**生产协作闭环
- 目标 DB 迁移尚未应用到目标数据库，Canvas endpoints 虽已接入 Group router 但不能视为已部署能力
- 当前协调逻辑仍在 REST crate 内，尚未抽成 WorkItem Command Port / PostgreSQL adapter
- Jira 外部同步与 alias adapter 待后续阶段

---

相关页面：[CLI](CLI) · [Architecture-Overview](Architecture-Overview) · [Quality-Gates](Quality-Gates)
