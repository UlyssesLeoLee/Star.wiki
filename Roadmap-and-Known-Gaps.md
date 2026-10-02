# Roadmap and Known Gaps

> **EN** — This page separates what is built from what is designed and what is not yet verified. The main engineering line is the **Engineering Run** work (`ERUN-*`): the canonical `Project → Branch → Run → Worktree` directory, authorized read APIs and Run context. The biggest honest gap is that the LangGraph orchestration view and the L1 ECS runtime are **design-only**, and local k3s bring-up is **not verified** on the development machine.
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

近期提交集中在 Engineering Run 目录与导航：

| 阶段 | 内容 | 状态 |
|---|---|---|
| P1 | Branch / Engineering Run 目录持久化、canonical 导航、授权只读 API、架构交付指南 | ✅ 已合入 |
| P2 | Task Card 内 CLI 打开、Hook 面板、Hook 深链 | 🚧 进行中（brief 已落档） |
| P3 | Run Apps 选型与接入 | 🚧 待启动 |

已完成的关键能力：主导航按 `Project → Cloud Branch → Engineering Run → Run Worktree` 展开；选中 Run 内 Worktree 才打开该 Run 的右侧 tabs 并设为 focus / CLI / Git 目标；Project Worktree Index 作为汇总视图存在，但不取代主导航。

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

| 探针 | 结果 |
|---|---|
| `docker ps` | FAIL —— Docker Desktop daemon 未运行 |
| `which k3s` / `k3d` / `kind` | NOT FOUND |
| `kubectl cluster-info` | TIMEOUT（kubeconfig 指向 `127.0.0.1:52551`，无监听） |
| `kubectl kustomize deploy/k3s-local/` | OK —— 产出 12 resource（1 Namespace + 1 ServiceAccount + 2 ConfigMap + 4 Service + 4 Deployment） |
| `helm template deploy/helm/star/` | FAIL —— `Chart.yaml` 第 3 行 description 含未加引号的冒号（column 70, mapping values not allowed） |
| 端到端 Playwright E2E | 近期 CI run 中 skipped |
| `cargo test --workspace` | `star-context` 源码存在既有 panic，CI 侧改跑单 crate 规避 |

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

- 本 wiki 描述的是 **2026-10-02** 的 `main`（`78adb5d5`）状态；仓库进展很快，数字会变
- 数字全部为工作树实测，未从文档转述（仓库 `README.md` 中的部分统计已滞后）
- 页面中「设计态」与「已实装」严格区分，不把设计意图写成已交付能力

---

相关页面：[Architecture-Overview](Architecture-Overview) · [Orchestration-LangGraph](Orchestration-LangGraph) · [Agent-Runtime-ECS](Agent-Runtime-ECS) · [Domain-Crates](Domain-Crates)
