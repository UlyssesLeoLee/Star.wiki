# Getting Started

> **EN** — Setup takes five minutes: clone, verify the pinned Rust 1.98.1 toolchain, build, then run the four gates.
> The project has no Makefile. Every command is written out below.
> On Windows, every cargo command needs -j 4.
> Default parallelism crashes the host process. It does not produce a Rust error.
>
> **中文** — Star 五分钟上手：克隆仓库、确认锁定的 Rust 1.98.1 工具链、构建 workspace，并在提 PR 前跑完四道质量门。项目没有 Makefile，所有命令都在下文逐条列出。Windows 上 `cargo` 必须带 `-j 4`，默认并行度会让宿主进程直接崩溃而不是报 Rust 编译错误。

---

## 1. 前置条件

| 依赖 | 版本要求 | 说明 |
|---|---|---|
| Rust | **1.98.1**（`rust-toolchain.toml` 锁定） | 锁死原因：Rust 1.98.0 存在 vtable miscompilation UB（issue #161441），1.98.1 修复 |
| rustfmt + clippy | 随工具链安装 | `profile = "minimal"` + `components = ["rustfmt", "clippy"]` |
| Node.js | **22 LTS** | 20 已 EOL，CI 已升到 22 |
| 包管理器 | pnpm | 前端 499 个 `.ts/.tsx` 源文件 |
| PostgreSQL | 可选 | 仅 Tier 3 Checkpoint 需要 |
| k3s / Docker / WSL | 可选 | 仅本地集群部署需要 |

## 2. 克隆与构建

```bash
git clone git@github.com:UlyssesLeoLee/Star.git
cd Star

# 依赖 + 构建（务必 -j 4）
cargo build -j 4

# 前端
cd frontend
pnpm install
pnpm dev        # http://localhost:3000
```

## 3. 四道质量门

**Windows / 资源受限主机上所有 cargo 命令都必须带 `-j 4`。** 详见 [Quality-Gates](Quality-Gates) 的实证。

```bash
# 门 1：类型检查（含 tests / benches / examples）
cargo check --workspace --all-targets -j 4

# 门 2：格式
cargo fmt --all -- --check

# 门 3：lint（advisory，不阻断）
cargo clippy --workspace --all-targets -j 4

# 门 4：测试
cargo test --workspace --lib -j 4
```

前端：

```bash
cd frontend
pnpm typecheck    # tsc --noEmit
pnpm lint         # next lint
pnpm test         # vitest run
pnpm test:e2e     # playwright test
```

## 4. 仓库地图

```mermaid
flowchart LR
    subgraph BE["后端 · Rust"]
        CR["crates/ · 105<br/>domain-* 40 · star-* 31"]
    end
    subgraph FE["前端 · TypeScript"]
        NXT["frontend/ · Next.js 14<br/>499 ts/tsx · 57 路由"]
        BFF2["bff/"]
    end
    subgraph DATA["数据"]
        MIG["db/migrations/ · 39 sql"]
    end
    subgraph OPS["运维"]
        DEP["deploy/<br/>kustomize 14 resource + Helm"]
        SCR["scripts/ · 310 py"]
    end
    subgraph DOC["文档"]
        DOCS["docs/ · 1416 md"]
    end
    NXT -->|HTTP| CR
    BFF2 --> CR
    CR --> MIG
    DEP -.-> MIG
    SCR -.-> DOCS
```

```
Star/
├── crates/            105 个 crate 目录
│   ├── domain-*       40 个领域 crate（bounded context）
│   ├── star-*         31 个服务 crate（mcp / cli / saga / cache / telemetry ...）
│   ├── arg*           Agent Runtime Graph 相关
│   ├── api/ application/ infrastructure/   接口层与基础设施
│   └── *-wasm         query / layout / relationship 引擎的 WASM 版本
├── frontend/          Next.js 14 App Router（499 个 ts/tsx）
├── bff/               Backend for Frontend
├── db/migrations/     39 个 PostgreSQL 迁移 .sql
├── deploy/            kustomize (k3s-local，14 resource) + Helm chart
├── scripts/           自动化脚本（automation/ 下 119 个 Python 文件）
├── tests/             集成与 e2e
└── docs/              1416 篇设计文档
```

## 5. 常用命令速查

| 目的 | 命令 |
|---|---|
| 单 crate 测试（最快反馈） | `cargo test -p star-context --lib -j 4` |
| CLI 帮助 | `cargo run -p star-cli -- --help` |
| 数据库迁移 | `db/migrations/` + `scripts/sql/` |
| 本地 k3s | `deploy/k3s-local/`（kustomize，14 resource） |
| 调试控制台 | `scripts/automation/console_server.py`（Python，8080 端口） |

## 6. 第一次改动建议

1. 先读 `AGENTS.md` —— 它是所有 AI agent 与新工程师的硬约束入口
2. 挑一个 `docs/briefs/` 下的任务卡（`ERUN-*` 系列是当前主线）
3. 改动前确认你在哪个 Engineering Run / Worktree 上 —— 见 [Engineering-Run-and-Worktree](Engineering-Run-and-Worktree)
4. 跑完四道门再提 PR

## 已知缺口

- 本机 k3s 集群未整体跑通：Docker Desktop daemon 未运行，`k3s`/`k3d`/`kind` 均未安装，`deploy/k3s-local/build-and-deploy.sh` 的运行前提在开发机上不成立
- `deploy/helm/star/Chart.yaml` 第 3 行 description 含未加引号的冒号，YAML 解析会在 column 70 失败 —— 该缺陷可从文件直接确认，但本机 `helm` 未安装，**当前无法实测 `helm template`**
- 端到端 Playwright E2E 在近期 CI run 中为 skipped 状态
- 前端 `npx tsc --noEmit` 存在 4 个既有错误（`FeatureToggles.tsx`、refactor state machine、tailwind-merge），CI 侧按 advisory 处理
- `gh` CLI 的 keyring token 可能失效，优先用 SSH remote

---

相关页面：[Architecture-Overview](Architecture-Overview) · [Quality-Gates](Quality-Gates) · [CLI](CLI)
