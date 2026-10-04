# Crate Browser

> **EN** — The workspace has 105 crates and 244,199 lines of Rust. Every number comes from git ls-tree and git grep on origin/main.
> Every crate has at least one test.
> Group the tables by size or by test count. The diagrams show the namespace layout.
>
> **中文** — workspace 有 105 个 crate、244,199 行 Rust。本页所有数字来自 `origin/main` 的 `git ls-tree` 与 `git grep`。每个 crate 至少有一个测试。表格可按规模或测试数排序。

---

## 1. 取证方式

```bash
git -C D:/Star rev-parse --short origin/main      # ced02a5f
git -C D:/Star ls-tree -d --name-only origin/main -- crates/
git -C D:/Star grep -c -E -e '' origin/main -- crates
git -C D:/Star grep -c -E -e '#\[(tokio::)?test' origin/main -- crates
```

不读工作区。数字不受本地分支或未提交改动影响。

## 2. 总量

| 项 | 值 |
|---|---|
| crate 目录 | **105** |
| workspace member | **97** |
| Rust 文件 | **736** |
| Rust 行数 | **244,199** |
| 测试属性（`#[test]` + `#[tokio::test]`） | **3,656** |
| 零测试 crate | **0** |

## 3. 命名空间分布

```mermaid
flowchart LR
    subgraph NS["105 crates"]
        D["domain-*\n40"]
        S["star-*\n31"]
        O["其他\n26"]
        A["arg*\n3"]
        W["*-wasm\n3"]
        AG["agent-*\n2"]
    end
    D --> DOM["业务领域\nbounded context"]
    S --> SVC["服务能力\nmcp / cli / saga / cache"]
    O --> INFRA["接口层与引擎\napi / worktree / canvas / terminal"]
    A --> ARG["Agent Runtime Graph"]
    W --> WASM["浏览器侧引擎\nquery / layout / relationship"]
```

| 命名空间 | 数量 | 语义 |
|---|---|---|
| `domain-*` | 40 | 业务领域，bounded context |
| `star-*` | 31 | 服务能力：mcp、cli、saga、cache、telemetry、quota、scheduler、dispatcher、pg-adapter |
| 其他 | 26 | 接口层与引擎：`api`、`application`、`infrastructure`、`worktree-*`、`canvas-*`、`terminal-*`、`event-bus`、`graph-core`、`*-engine` |
| `arg*` | 3 | Agent Runtime Graph：`arg`、`arg-bridge`、`arg-effect` |
| `*-wasm` | 3 | 浏览器侧引擎：`layout-engine-wasm`、`query-engine-wasm`、`relationship-engine-wasm` |
| `agent-*` | 2 | `agent-domain`、`agent-bridge` |

## 4. 规模最大的 12 个 crate

| crate | 行数 | 文件 | 测试 | 命名空间 |
|---|---:|---:|---:|---|
| `star-api-rest` | 24,361 | 59 | 236 | star |
| `domain-local-runtime` | 12,385 | 24 | 196 | domain |
| `star-mcp` | 11,185 | 59 | 230 | star |
| `domain-agent` | 9,049 | 5 | 133 | domain |
| `api` | 7,343 | 22 | 107 | other |
| `star-ops` | 7,257 | 26 | 125 | star |
| `worktree-shared-dir` | 6,572 | 10 | 134 | other |
| `domain-llm` | 6,156 | 13 | 126 | domain |
| `worktree-service` | 5,460 | 13 | 72 | other |
| `arg` | 4,828 | 40 | 66 | arg |
| `terminal-stack` | 4,696 | 13 | 82 | other |
| `domain-report` | 4,435 | 31 | 68 | domain |

`star-api-rest` 一家占全仓 10% 的行数。它也是 Group API 15 个模块的所在地（见 [Engineering-Run-and-Worktree](Engineering-Run-and-Worktree)）。

## 5. 测试最多的 10 个 crate

| crate | 测试 | 行数 | 行/测试 |
|---|---:|---:|---:|
| `star-api-rest` | 236 | 24,361 | 103 |
| `star-mcp` | 230 | 11,185 | 49 |
| `domain-local-runtime` | 196 | 12,385 | 63 |
| `worktree-shared-dir` | 134 | 6,572 | 49 |
| `domain-agent` | 133 | 9,049 | 68 |
| `domain-llm` | 126 | 6,156 | 49 |
| `star-ops` | 125 | 7,257 | 58 |
| `api` | 107 | 7,343 | 69 |
| `domain-cli` | 103 | 4,343 | 42 |
| `agent-domain` | 101 | 2,552 | 25 |

## 6. 26 个「其他」命名空间 crate

这一组容易被忽略，但承载了大量实际能力。

| crate | 行数 | 职责 |
|---|---:|---|
| `api` | 7,343 | HTTP 接口层 |
| `worktree-shared-dir` | 6,572 | Worktree 共享目录 |
| `worktree-service` | 5,460 | Worktree 服务 |
| `terminal-stack` | 4,696 | 终端协议栈 |
| `graph-core` | 2,692 | 图核心 |
| `action-engine` | 2,106 | 动作引擎 |
| `terminal-protocol` | 2,068 | 终端协议 |
| `git-adapter` | 1,865 | Git 适配 |
| `infrastructure` | 1,796 | 基础设施 |
| `application` | 1,619 | 应用层 |
| `event-bus` | 1,523 | 事件总线 |
| `canvas-renderer` | 1,427 | 画布渲染 |
| `git-observer` | 1,398 | Git 观察 |
| `query-engine` | 1,255 | 查询引擎 |
| `risk-engine` | 1,070 | 风险引擎 |
| `relationship-engine` | 1,003 | 关系引擎 |
| `health-engine` | 850 | 健康检查 |
| `layout-engine` | 838 | 布局引擎 |
| `ai-vault` | 586 | AI 保险库 |
| `leads` | 506 | 治理 Lead 结构 |
| `canvas-game` | 477 | 画布游戏 |
| `canvas-collab` | 372 | 画布协作 |
| `canvas-engine` | 314 | 画布引擎 |
| `canvas-realtime` | 250 | 画布实时 |
| `shared-task` | 242 | 共享任务 |
| `worktree-canvas` | 96 | Worktree 画布（占位体量） |

<details>
<summary>命名空间规则的已知问题</summary>

`domain-*` 与 `star-*` 之间存在能力重叠。设计文档列出 9 个「待新建」运行时 `domain-*` crate，实际 0 个以该名存在。相关能力被 `star-*` 承接。详见 [Domain-Crates](Domain-Crates) 第 6 节。

</details>

## 7. 三种 namespace 的依赖方向

```mermaid
flowchart TB
    UI["frontend/src<br/>496 ts/tsx"]
    API["api · star-api-rest<br/>24,361 + 7,343 行"]
    ARG["arg*<br/>Agent Runtime Graph"]
    STAR["star-*<br/>服务能力 31 个"]
    DOM["domain-*<br/>40 个"]
    INF["api · application · infrastructure<br/>git-adapter · event-bus"]
    API --> STAR
    API --> DOM
    ARG --> STAR
    STAR --> INF
    DOM --> INF
    UI -->|HTTP| API
```

`star-*` 与 `domain-*` 都不直接依赖对方的接口层。两者共享最底层的 `infrastructure`。

## 8. 完整清单如何取

105 行表格不印在 wiki 上。用脚本取：

```bash
python D:/Star-wiki/tools/extract.py --repo D:/Star --ref origin/main --out atlas.json
python D:/Star-wiki/tools/summary.py atlas.json
```

理由：105 行手抄必错。脚本每次从 git 对象重取，可复现。

## 已知缺口

- 行数统计只覆盖 `crates/**` 下的 `.rs` 文件，不含 `bff/`、`scripts/`、`tests/`
- 依赖列表从 `Cargo.toml` 文本解析，不解 workspace 继承与 target 特定依赖，可能略有出入
- `workspace member` 97 小于 `crates/` 目录 105：8 个目录不是 workspace member，原因未在脚本中区分
- 测试数为**属性**计数，不等于通过的测试数。实际通过数受 CI 单 crate 策略影响

---

相关页面：[Design-vs-Implemented](Design-vs-Implemented) · [Domain-Crates](Domain-Crates) · [Architecture-Overview](Architecture-Overview) · [Quality-Gates](Quality-Gates)
