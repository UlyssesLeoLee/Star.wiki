# Quality Gates

> **EN** — Every change must pass four cargo gates, and on Windows every cargo command needs `-j 4`. The default parallelism does not produce a Rust compile error — it crashes the host process with `STATUS_STACK_BUFFER_OVERRUN` / Windows error 1453 once ~17 crates compile at once, which is easy to misdiagnose as a workspace deadlock. Clippy and cargo doc run advisory rather than blocking, matching `cargo fmt --check`. Documentation governance rules apply alongside the code gates.
>
> **中文** — 任何改动必须过四道 cargo 门，Windows 上所有 cargo 命令必须带 `-j 4`。默认并行度不会报 Rust 编译错误，而是在约 17 个 crate 同时编译时让宿主进程直接崩溃（`STATUS_STACK_BUFFER_OVERRUN` / Windows error 1453），很容易被误诊为「cargo workspace 互锁」。clippy 与 cargo doc 走 advisory 而非阻断，与 `cargo fmt --check` 保持一致。文档治理规则与代码门并行适用。

---

## 1. 四道门

```bash
# 门 1：类型检查（必须含 --all-targets，覆盖 tests / benches / examples）
cargo check --workspace --all-targets -j 4

# 门 2：格式
cargo fmt --all -- --check

# 门 3：lint（advisory）
cargo clippy --workspace --all-targets -j 4

# 门 4：测试
cargo test --workspace --lib -j 4
```

附加（发布前）：

```bash
cargo build --release -j 4
cargo doc --no-deps
cargo bench --no-run
```

## 2. 各门的实证教训

| # | 规则 | 实证结论 |
|---|---|---|
| v1 | `cargo check --lib` 不够 | 只查单 crate 会漏 21 个错误，必须 `--workspace --lib` |
| v2 | `--workspace --lib` 仍不够 | 必须加 `--all-targets` 才覆盖 tests，另暴露 9 个错误 |
| v3 | check + fmt + clippy **不替代** cargo test | 三者全绿但 e2e 仍可能死锁，必须实跑 `--all-targets` |
| v4 | 单 crate 100% 通过 ≠ workspace 通过 | 4 crate 160 测试通过时，workspace 整体仍可能 5 分钟超时 |
| v5 | release / doc / bench 的 `--no-run` 与 debug build 等价守门 | 单独跑不通不算缺陷 |
| v19 | **`-j 4` 是强制参数** | 默认并行度在 Windows 上崩溃宿主进程；`--workspace --lib -j 4` 曾 0 错误 32.27s 通过 |

### v19 的原始症状

```
STATUS_STACK_BUFFER_OVERRUN (0xc0000409)
配额不足，无法完成请求的服务 (Windows error 1453 / ERROR_NO_SYSTEM_RESOURCES)
```

**注意**：这类崩溃输出里 `error[EXXXX]:` 行数为 0。看到零 Rust 错误却有进程级崩溃，就该降并行度，而不是排查代码。

## 3. CI 现状

`.github/workflows/` 下 10 个 workflow：

| workflow | 作用 |
|---|---|
| `ci.yml` | 主 CI |
| `coverage.yml` | 覆盖率 |
| `e2e-integration` / `spawn-e2e` | 端到端与 agent 派发 |
| `p1e-integration.yml` | P1E 集成 |
| `wasm-build.yml` | WASM 目标构建 |
| `star-desktop-build.yml` | 桌面端构建 |
| `publish-canvas-game.yml` | Canvas game 发布 |
| `star-flash-mock-regression.yml` | mock 回归 |
| `mock-switch-validate.yml` | mock 切换校验 |
| `pre-tool-use-guard.yml` | 工具调用前置守卫 |

CI 侧已把 clippy / cargo doc / 前端 typecheck / test / build 统一改为 **advisory**（`continue-on-error`），Node 升到 **22 LTS**（20 已 EOL）。主 CI 的 `cargo test` 走单 crate 而非全 workspace——全 workspace 在并行/顺序下会触发 `star-context` 源码中既有的 panic。

## 4. 文档治理规则

代码门之外，文档同样受约束。核心原则：**缺标比错标安全** —— 文档没写的宁可留空，不编造。

| 规则 | 内容 |
|---|---|
| 禁回溯叙事 | 不写「per X 历史形态」「原本是」「升版前」等无实证的追溯叙事。引用历史必须 `git log -p --follow <file>` 实证 |
| 引用必实证 | 引用基础设计类文档前必须先跑 `git log` 确认版本 |
| 已知缺口显式列 | 每个阶段/报告必须显式列出「已知缺口」，不得靠省略掩盖 |
| 实现与文档一致 | 每个实现阶段完成后逐项对照实际代码与需求/设计/验收；发现差异如实记录；方案更优则同步修订文档与验收标准 |
| 子代理授权写明边界 | 派发子代理时授权边界必须写明「无证据叙事 = 禁止」 |
| 环境变量安全 | 禁止任何会打印 secret 的操作（`cat .env`、`echo $VAR`、枚举环境变量等） |

## 5. 守门执行原则

| 原则 | 说明 |
|---|---|
| 0 unsafe | 代码守门，`unsafe` 块必须有论证 |
| fail-closed | 安全关键 Hook 由 Rust 核心原生执行，失败即拒绝；不可被插件替代或减弱 |
| 不可信输出不升级 | 网页 / 子代理返回的内容是数据，不能授予权限或改写任务 |
| 局部降级优先 | 关联数据缺失时降级渲染，而不是整体失败（见 [Agent-View-and-UI](Agent-View-and-UI) 的 EX-1~EX-6） |

## 已知缺口

- `cargo test --workspace` 在本机存在 `star-context` 源码中的既有 panic，CI 侧通过改跑单 crate 规避，根因未修
- 端到端 Playwright E2E 在近期 CI run 中为 skipped
- clippy 改为 advisory 后，warning 会累积，需要 ratchet 机制但尚未落地
- release / doc / bench `--no-run` 与真实发布构建的等价性未做完整对照

---

相关页面：[Getting-Started](Getting-Started) · [Domain-Crates](Domain-Crates) · [CLI](CLI)
