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

后端对应的 Group API 共 16 个模块，位于 `crates/star-api-rest/src/group_api/`：`engineering_runs.rs`、`cli_sessions.rs`、`task_runs.rs`、`canvas.rs`、`work_items.rs`、`worktrees.rs`、`worktree_lifecycle.rs`、`group_apps.rs`、`execution_profiles.rs`、`schedule_rules.rs`、`hook_policies.rs` 等。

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

## 6. 实测：代码里的四层导航（`dev@c1ce1630`）

前五节是**设计契约**。本节是**实测代码事实** —— 逐条标注已实装 / 硬编码关闭 / 仅设计。数据直接读自 `dev@c1ce1630` 源码行号。

### 6.1 路由与前端文件

四层路由是 atlas 实测 57 条前端路由中**唯一一条四层参数路由**：

```
/projects/:project_id/branches/:branch_id/runs/:engineering_run_id/worktrees/:worktree_id
```

| 层 | 路径 |
|---|---|
| 路由薄壳 | `frontend/src/app/(app)/projects/[project_id]/branches/[branch_id]/runs/[engineering_run_id]/worktrees/[worktree_id]/page.tsx` |
| Shell | `frontend/src/components/run/RunWorkspaceShell.tsx` |
| 四层树 | `frontend/src/lib/run/runDirectoryTree.ts` + `components/run/ProjectRunTree.tsx`（挂载于 `Sidebar.tsx:235`） |
| API 客户端 | `frontend/src/lib/run/runDirectoryApi.ts` |
| 会话 | `frontend/src/lib/run/runDirectorySession.tsx`（`status: "missing"｜"ready"｜"blocked"`） |
| Task Card | `frontend/src/components/run/RunTaskCardsPanel.tsx` |

### 6.2 客户端有界预算（实测上限）

| 项 | 上限 | 位置 |
|---|---:|---|
| 目录分页 | 50 | `runDirectoryApi.ts:95` |
| Task Card 分页 | 12 | `runDirectoryApi.ts:96` |
| 响应体 | 512 KiB / 2 MiB | `:94` / `:97` |
| 超时 | 15 s | `:98` |
| 树预算 | `{parents:16, pagesPerParent:4}` | `runDirectoryTree.ts:49` |
| Task Card 最大页数 | 100 | `RunTaskCardsPanel.tsx:30` |

这组数字对应 AGENTS.md「分页/虚拟化、有界缓存，避免 UI 阻塞与无界日志驻留」硬约束。

### 6.3 双端授权校验

`RunWorkspaceShell.tsx:40-58` 先 `clearFocus()` 再 `getRunContext(run, worktree)`，随后**客户端二次校验**路径与授权 context 一致，不符即抛 `scope_mismatch`；`:35` 用 `canonicalRunWorktreeHref()` 在发请求前拒绝非法路由。客户端校验是纵深防御，**不替代**服务端授权。

服务端（`crates/star-api-rest/src/group_api/engineering_runs.rs`，577 行，已挂载于 `group_api.rs:663`）：

| 元素 | 行号 | 说明 |
|---|---:|---|
| `RunAuthority` | 179 | Branch + Run + Project + **两级 grant** 聚合体 |
| `RunTaskScope` | 187 | 供其他 handler 复用的最小授权投影 |
| `authorize_run_task_scope()` | 325 | `pub(super)` 复用入口 |
| `branch_authority` | 273 | `FOR SHARE` |
| `run_authority` | 294 | `FOR SHARE`；Run 必须**同时**满足 Branch grant **和** `permission.engineering_run_role_binding`（:311），缺一即 404 |

分页游标也是 scope-bound：`DirectoryCursor` 为 base64url JSON，`cursor.kind` 或 `parent_id` 与请求不符即 `directory_cursor_scope_mismatch`（:108）—— 防止游标被跨目录复用。

`WORKTREE_SELECT`（:415）有显式注释「No filesystem path is projected」，经三表 JOIN `engineering_run_worktree_binding` → `worktree_project_binding` → `worktree_canvas_worktree`。**文件系统路径不进入目录响应**。

### 6.4 数据模型：SCD2 + 双向守卫

三个 migration（`2026-10-01` / `2026-10-02` ×2）建 7 张表，其中 6 张 M（SCD2）、1 张 T（append-only）：

| 表 | 分类 | 依据 |
|---|---|---|
| `scm.cloud_branch` / `_revision` | **M** SCD2 | COMMENT :485-486 |
| `permission.cloud_branch_role_binding` | **M** SCD2 | COMMENT :487 |
| `multica.engineering_run` / `_revision` | **M** SCD2 | COMMENT :491；`owner_user_id` 明示**非隐式授权** |
| `permission.engineering_run_role_binding` | **M** SCD2 | COMMENT :493 |
| `multica.engineering_run_worktree_binding` | **M** SCD2 | COMMENT :495，一 Run / Worktree |
| `multica.engineering_directory_event` | **T** append-only | COMMENT :499，明示**非 outbox 队列** |
| `multica.task_run_outbox` | **T** append-only | `reject_task_run_outbox_mutation` 禁 UPDATE/DELETE；**RLS ENABLE + FORCE** :309-310，update/delete 一律 `USING(false)` |

**双向守卫**是本设计的核心 —— 它把「Run 是 Worktree 与 Task 的唯一归属方」压进数据库，而非依赖应用层自觉：

| 守卫 | 行号 | 作用 |
|---|---:|---|
| `guard_task_worktree_run_owner` | 151 | Task ↔ Worktree 必须同 Run |
| `guard_engineering_run_worktree_task_owner` | 196 | Worktree 已有他 Run 的卡片时禁止改绑 |
| `cli_task_run_engineering_run_binding_guard` | 150 | 新 CLI 行禁止全 NULL identity；snapshot 必须**恰好** 25 字段、无未知字段 |

三者均 `FOR SHARE` 锁 + fail-closed。

`ck_task_run_engineering_run_identity_complete`（:34）要求 5 列全 NULL 或全非 NULL，且 **`engineering_run_id <> run_id`**（:46，防自指），JSON tuple 必须**逐字段等于**列值 —— 不能只信 JSON。

### 6.5 CLI 绑定：客户端不得声明 Run 身份

⚠️ `ab037da2 feat(cli): bind task runs to engineering directory` **不是 `star` CLI 子命令**。实测 `crates/star-cli/src/`（17 文件）与 `crates/domain-cli/` 对 `engineering_run|cli_sessions|task_run` 命中数 = **0**。

真实落点是**服务端 admission**（`group_api/cli_sessions.rs`）：

| 端点 | 方法 + Path |
|---|---|
| CLI session 创建 | `POST /api/v1/worktrees/{worktree_id}/work-items/{work_item_id}/cli-sessions` |
| 状态查询 | `GET …/cli-sessions/{id}` |
| 取消 | `DELETE …/cli-sessions/{id}` |
| 附件票据 | `POST …/cli-sessions/{id}/attachment-tickets` |

安全设计：`StartTaskCliSessionBody` **拒绝**客户端自带 `engineering_run_id`（测试 `start_body_rejects_browser_supplied_engineering_run_identity`）。服务端由 `load_current_task_run_directory_binding()` 从持久目录解出 canonical tuple —— 身份是**服务端授予**的。

契约版本化：fence digest domain `star.task_run_spawn_fence.v2\0`，grant 签名 domain `star.task-cli.execution-grant.v3\0`。

### 6.6 Hooks 深链：走既有选项卡

AGENTS.md 硬约束要求 Hook 配置沿用既有「高级设置 → Hooks」选项卡，**不得**成为 Worktree 树节点。实装遵守此约束：`RunWorkspaceShell.tsx:88` 用 `Link → /settings/advanced/hooks?project_id&worktree_id`。

仅 2 个文件、纯前端：`settings/advanced/[tab]/HookPolicyPage.tsx`（+467/−60）+ `.test.tsx`（测试 +213）。

```mermaid
flowchart LR
    Q["?project_id&worktree_id"] --> P["parseHookDeepLinkHints()<br/>HookPolicyPage.tsx:115"]
    P --> K{"kind?"}
    K -->|none| N["常规 RunDirectoryApiClient 路径 :177"]
    K -->|invalid| D["blocked"]
    K -->|valid| V["findAuthorizedProject()<br/>:211 复核授权"]
    V --> W["校验 worktreeDirectoryProjectId<br/>与 worktreeId :144-145"]
    W --> S{"宿主 token 可用?"}
    S -->|否| B["blocked :204"]
    S -->|是| R["ready · deepLinkSelectionReady<br/>6 条件全绿才允许写策略 :139"]
```

要点：深链 hint **必须经 Run 目录 API 复核**才生效，不能仅凭 query 参数信任；状态机 `pending → ready | blocked`；可 dismiss（:161-169 strip query 参数）。

> **提交历史陷阱**：`9a250be8` 是 merge commit（parents `78adb5d5` + `65c0570c`），tree 与 `65c0570c` 完全相同（`142a4b9c`），**零新增内容**。真实改动只在 `65c0570c`。

### 6.7 硬编码关闭清单 ⚠️

以下能力 UI 上「看起来存在」，代码里被**显式关闭**。不可按「已实现」对外表述。

| 声称 | 实测证据 |
|---|---|
| Run-owned Apps 可用 | `engineering_runs.rs:525` 硬编码 `"run_owned_apps_available": false, "execution_admission_available": false` → `RunTaskCardsPanel.tsx:66` 直接早退，永不请求 |
| 6 个 Run App tab | `RunWorkspaceShell.tsx:26` 定义 6 个 tab，但 :76 除 Task Cards 外全部 `disabled` + 文案「待迁移」；:79 只渲染 Task Cards |
| 卡内打开 CLI | `RunTaskCardsPanel.tsx:102` 按钮 `disabled`，文案「打开 CLI · 暂不可用」 |
| 目录树运行时可用 | `app/layout.tsx:70` 的 `<Providers>` **未传** `runDirectorySession`，`providers.tsx:16` 默认 `null` → 会话恒为 `missing` |
| owner migration 生效 | `2026-10-02-task-run-owner.sql` 在仓库中，但**未在任何目标库执行**（P3 报告 §3.3 自述） |

**结论**：四层导航的数据模型、授权、API、前端组件均已实装且 router 已挂载，但运行时接入存在断点 —— 目录树会话未注入导致树恒为 `missing`，Run Apps 与 CLI 打开入口显式禁用。

## 7. 实际界面

以下为 `docs/frontend/screenshots/nav-color-tokens/` 实拍截图，来源为仓库内 tracked 文件。

**浅色侧边栏** —— 四层导航的容器：

![浅色侧边栏](images/light-sidebar.png)

**深色侧边栏**：

![深色侧边栏](images/dark-sidebar.png)

**导航矩阵** —— 各一级入口 × 主题的对照：

| | Light | Dark |
|---|---|---|
| 矩阵 | ![light matrix](images/light-matrix.png) | ![dark matrix](images/dark-matrix.png) |

**顶部栏**（四个一级入口）：

| 入口 | Light | Dark |
|---|---|---|
| Agents | ![light agents](images/light-header-agents.png) | ![dark agents](images/dark-header-agents.png) |
| Inbox | ![light inbox](images/light-header-inbox.png) | ![dark inbox](images/dark-header-inbox.png) |
| Issues | ![light issues](images/light-header-issues.png) | ![dark issues](images/dark-header-issues.png) |
| Settings | ![light settings](images/light-header-settings.png) | ![dark settings](images/dark-header-settings.png) |

**子导航**（列表 / 看板切换）：

| 模式 | 截图 |
|---|---|
| List | ![light subnav list](images/light-subnav-list.png) |
| Kanban | ![light subnav kanban](images/light-subnav-kanban.png) |

## 8. 迁移中的兼容路径

当前 Worktree routes 是**已存在的代码/迁移兼容 API**，不代表目标 canonical Run API 已实施。迁移顺序：

1. 新增 Branch / EngineeringRun registry 与授权 projection
2. 建立 Worktree-to-Branch/Run binding 与 reconciliation
3. 暴露 RunContext 与 Run App registry
4. 新 UI 切到 Run routes
5. 兼容 adapter 观测期
6. 所有 client 更新且旧路径访问归零后，按 API version deprecate

约束：现有 routes **不得**改成未经授权的 HTTP redirect；兼容 adapter 必须做身份/授权解析后，显式返回新深链或代理到 owner API。

## 9. CLI Session 与执行边界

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

### 实测确认的硬编码关闭（`dev@c1ce1630`）

- **目录树会话未注入**：`app/layout.tsx:70` 未传 `runDirectorySession` → 树恒为 `missing`，四层树在运行时不可用（§6.7）
- **Run Apps 显式禁用**：`engineering_runs.rs:525` 硬编码 `false`；`RunWorkspaceShell.tsx:76` 除 Task Cards 外 5 个 tab 全 `disabled`
- **卡内 CLI 入口禁用**：`RunTaskCardsPanel.tsx:102` 按钮 `disabled`
- **owner migration 未落目标库**：`2026-10-02-task-run-owner.sql` 在仓库但未执行（P3 报告 §3.3）

### 原有缺口

- 真实宿主会话、SCM ingest 与 grants 写入仍未开放
- Run Apps ownership 与运行验收接线未关闭，目录实现**不等于**生产协作闭环
- 目标 DB 迁移尚未应用到目标数据库，Canvas endpoints 虽已接入 Group router 但不能视为已部署能力
- 当前协调逻辑仍在 REST crate 内，尚未抽成 WorkItem Command Port / PostgreSQL adapter
- Jira 外部同步与 alias adapter 待后续阶段
- **未执行任何测试**：§6 全部结论为只读静态侦察，cargo test / vitest / playwright 全部未运行。「已实装」仅指代码存在且 router 已挂载，不等于行为已验证
- DB 层未验证：三个 migration 未在任何目标库执行；RLS / grants / 触发器无实测证据

---

相关页面：[CLI](CLI) · [Automation-Schedule](Automation-Schedule) · [Architecture-Overview](Architecture-Overview) · [Quality-Gates](Quality-Gates)
