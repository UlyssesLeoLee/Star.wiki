# Roadmap and Known Gaps

> **EN** — This page separates three states: implemented, design only, and unverified.
> The main engineering line is the Engineering Run work.
> The largest honest gap: the LangGraph orchestration view and the L1 ECS runtime exist only in documents.
> Local k3s bring-up is not verified on the development machine.
>
> **中文** — 本页把「已建成」「仅有设计」「尚未验证」三类严格分开。当前主线是 **Engineering Run**（`ERUN-*`）：canonical 的 `Project → Branch → Run → Worktree` 目录、授权只读 API 与 Run context。最大的诚实缺口是：LangGraph 编排 view 与 L1 ECS 运行时**仅有设计**，本地 k3s 起集群**未经验证**。

---

## 1. 状态三分类

| 状态 | 含义 | 本项目中的例子 |
|---|---|---|
| ✅ **已实装** | 代码在树上、编译通过、有测试 | 105 crate workspace、Next.js 前端、REST API、CLI 十三个子命令、Engineering Run 目录与授权只读 API |
| 🟡 **设计态** | 设计文档完整，代码未落地 | LangGraph 编排 view（`star-lg`）、L1 ECS（12 Components / 13 Systems）、TMO 七节点、3-tier Checkpoint Tier 3 |
| ⬜ **未验证** | 资产存在但本机未跑通 | 本地 k3s 起集群、Helm chart 渲染、Dockerfile 构建、端到端 E2E |

## 2. 当前主线：Engineering Run

```mermaid
gantt
    dateFormat YYYY-MM-DD
    axisFormat %m-%d
    title ERUN 主线推进（截至 2026-10-02）
    section P1 已合入
    目录持久化 + canonical 导航          :done, p1a, 2026-09-28, 5d
    授权只读 API（engineering_runs）      :done, p1b, 2026-09-30, 4d
    架构交付指南                        :done, p1c, 2026-10-01, 2d
    section P2 进行中
    Task Card 内 CLI 打开               :active, p2a, 2026-10-01, 7d
    Hook 面板 + 深链                    :p2b, after p2a, 7d
    section P3 待启动
    Run Apps 选型与接入                 :p3a, after p2b, 14d
```

近期提交集中在 Engineering Run 目录与导航：

| 阶段 | 内容 | 状态 |
|---|---|---|
| P1 | Branch / Engineering Run 目录持久化、canonical 导航、授权只读 API、架构交付指南 | ✅ 已合入（6 份 `docs/briefs/ERUN-P1-*` 已在仓库中跟踪） |
| P2 | Task Card 内 CLI 打开、Hook 面板、Hook 深链 | 🚧 进行中 —— 设计 brief 存在于本地工作区但**尚未进入版本库**，不构成可追溯交付 |
| P3 | Run Apps 选型与接入 | 🚧 待启动 |

已完成的关键能力：主导航按 `Project → Cloud Branch → Engineering Run → Run Worktree` 展开；canonical 深链已是**实装页面路由** `frontend/src/app/(app)/projects/[project_id]/branches/[branch_id]/runs/[engineering_run_id]/worktrees/[worktree_id]/page.tsx`；后端对应 `crates/star-api-rest/src/group_api/engineering_runs.rs`（该目录下共 15 个 Group API 模块，含 `cli_sessions.rs`、`task_runs.rs`、`canvas.rs`、`work_items.rs`）。

**尚未关闭**：Run Apps ownership、SCM ingest、授权 provisioning、目标 DB 与运行验收。目录实现**不等于**生产协作闭环。

## 3. 已知缺口总表

### 3.1 设计已定、代码未落地

| 项 | 设计位置 | 状态 |
|---|---|---|
| LangGraph 编排 view（L0 七节点 + TMO 七节点 + 9+1 SA） | `docs/architecture/2026-09-03-langgraph/` | Python `star-lg` 不在树中；Rust 侧仅 `crates/arg-bridge` 少量引用 |
| L1 ECS Runtime（9 Archetype / 12 Components / 13 Systems） | `docs/architecture/2026-09-03-agent-runtime/` | 无 ECS world crate |
| 3-tier Checkpoint Tier 3（PostgreSQL 五表） | ADR-0047 | 设计完成，接线未完成 |
| 9 个 `domain-*` 运行时 crate | Agent Runtime 详细设计 §1.1 | 0/9 以该名存在，能力被 `star-*` 承接 |
| `domain-flow` / `domain-lease` / `domain-resume` / `domain-policy` / `domain-decision` | 22 domain 接入 spec | 未落地 |
| Postgres checkpointer 跨 session 续做 | ADR-0047 | 未验证 |

### 3.2 本机未验证的部署资产

> 探针于 2026-10-02 在开发机上重跑。**注意：仓库 `README.md` 里的这组数据记录于 2026-09-14，已部分过期**（`helm` 当时可用，现在没有了），以本表为准。

| 探针 | 结果 |
|---|---|
| `docker ps` | FAIL —— Docker Desktop daemon 未运行（`npipe:////./pipe/dockerDesktopLinuxEngine` 无法连接） |
| `k3s` / `k3d` / `kind` | NOT FOUND |
| `helm` | **NOT FOUND**（2026-09-14 时为 v4.2.4，现已不在 PATH） |
| `kubectl` | FOUND |
| `kubectl kustomize deploy/k3s-local/` | OK —— 产出 **14** 个 resource（README 记的 12 已过期） |
| `deploy/helm/star/Chart.yaml` | **存在缺陷**：第 3 行 description 含未加引号的冒号（`8 services: cli/mcp/...`）。YAML 解析会在 column 70 失败。缺陷本身可从文件直接确认，但本机无 `helm`，**当前无法复现 `helm template` 失败** |
| 端到端 Playwright E2E | 近期 CI run 中 skipped |
| `cargo test --workspace` | `star-context` 源码存在既有 panic，CI 侧改跑单 crate 规避（见 [Quality-Gates](Quality-Gates)） |

### 3.3 文档与编号

| 项 | 状态 |
|---|---|
| ADR 0034 重号（两篇占用） | 未解 |
| ADR 0042 缺号 | 原因未记录 |
| pgwiki Architecture MOC 缺 `adr-0049` | 待补 |
| 「22 core + 1 跨域」与实测 40 个 `domain-*` 的收敛说明 | 缺 |
| 部分 ADR 章节 `[TBD]` | 在各自追踪矩阵中 |

## 4. 下一步的自然顺序

1. 把 P2（Task Card 内 CLI、Hook 面板、Hook 深链）接完，走完 [CLI](CLI) 的闭环验收
2. 为 LangGraph 编排层定归属：继续走 Python `star-lg`，还是把设计收敛到 Rust `arg*` 侧 —— 这是当前最大的未决架构问题
3. 修 `Chart.yaml` 引号（一行改动，恢复 Helm 部署路径）
4. 打通 Target DB 迁移，让 Canvas / Task endpoints 从「已编译」变成「已部署」
5. 补 `cargo test --workspace` 的既有 panic，而不是长期靠单 crate 规避

## 5. 本 wiki 的诚实边界

- 本 wiki 描述的是 **2026-10-02** 的 **`origin/main`（`ced02a5f`）** 状态。全部计数用 `git ls-tree` / `git grep` 直接统计 git 对象，不受本地分支或未提交改动影响
- 仓库进展很快，数字会变；`main` 在本次统计当天已从 `78adb5d5` 推进到 `ced02a5f`
- 页面中「设计态」与「已实装」严格区分，不把设计意图写成已交付能力。凡是本次未能用代码或 git 对象证实的断言，已就地标注来源与证伪状态

---

相关页面：[Architecture-Overview](Architecture-Overview) · [Orchestration-LangGraph](Orchestration-LangGraph) · [Agent-Runtime-ECS](Agent-Runtime-ECS) · [Domain-Crates](Domain-Crates)
