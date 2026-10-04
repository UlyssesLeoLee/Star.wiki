# CLI

> **EN** — star-cli builds one star binary with 13 subcommands.
> The bar for an available CLI capability is high. It needs an authorized binding, real execution, cancel and resume, independent verification, bounded output, and write-back.
> UI only, mock, seed, and REST contracts do not qualify.
> Five CLI session routes exist in group_api/cli_sessions.rs.
>
> **中文** — `star-cli` 产出单一 `star` 二进制，十三个顶层子命令覆盖 agent、任务、提交、项目、issue、context、代码、workspace、worktree、MR、测试与 pipeline，另有 skill registry。把一个 CLI 能力标为「可用」的门槛被刻意设得很高：已授权的 Run/Worktree/Task 绑定、真实执行与可控工具调用、取消/恢复、独立验证、有限且可审计的输出，以及结果回写。只有 UI、mock、seed、预览适配器或 REST 契约的，不算闭环。

---

## 1. 顶层子命令

| 子命令 | 模块 | 职责 |
|---|---|---|
| `star agent` | `agent.rs` | Agent 会话与操作 |
| `star task` | `task.rs` | 任务 / 任务卡操作 |
| `star submit` | `submit.rs` | 提交改动 |
| `star project` | `project.rs` | Project 级操作 |
| `star issue` | `issue.rs` | Issue 操作 |
| `star context` | `context.rs` | 上下文管理 |
| `star code` | `code.rs` | 代码操作 |
| `star workspace` | `workspace.rs` | Workspace 操作 |
| `star worktree` | `worktree.rs` | Worktree 操作 |
| `star mr` | `mr.rs` | Merge Request |
| `star test` | `test.rs` | 测试执行 |
| `star pipeline` | `pipeline.rs` | Pipeline |
| `star skill` | `skill_registry.rs` | Skill 注册表 |

全局开关：`--json` 输出结构化结果。入口：`crates/star-cli/src/main.rs`，产物名 `star`。

## 2. CLI 闭环验收标准

任何标为可用的 CLI / Agent 能力，必须贯通以下链路：

| 环节 | 要求 |
|---|---|
| 绑定 | 已授权的 Run / Worktree / Task 绑定，且 canonical ID 一致 |
| 执行 | 真实执行 + 可控工具调用，不是预览或 mock |
| 生命周期 | 支持取消与恢复 |
| 验证 | 独立验证，不复用执行方的自证 |
| 输出 | 有限且可审计，不无界输出日志 |
| 回写 | 结果回写到权威事实（domain owner） |
| 前置校验 | 执行时校验当前权限、策略版本与资源预算 |

**缺 provider、sandbox、runtime 或持久化边界时，必须显式禁用执行并说明阻断条件**，不得降级为无约束的任意 Shell。

## 3. Task CLI Session API

CLI 在 Task Card 内运行，对应的 API 契约（路径见 [Engineering-Run-and-Worktree](Engineering-Run-and-Worktree)）。以下五条路由与 `no-store` 语义均已核实存在于 `crates/star-api-rest/src/group_api/cli_sessions.rs`：

| 方法与路径 | 作用 | 关键约束 |
|---|---|---|
| `POST .../work-items/{id}/cli-sessions` | 启动 CLI Session | 需 `agent_session:start` + writer membership；只有**实际运行并签发 single-use ticket** 后才返回成功 |
| `GET .../cli-sessions?limit=N` | 列出最近 session（供刷新后恢复发现） | limit 默认 20、范围 1–50；只返回 session ID、有限状态、exit code、updated_at |
| `GET .../cli-sessions/{id}` | 查询状态 | 不含 PTY 数据或 ticket |
| `DELETE .../cli-sessions/{id}` | 请求取消 | 按完整 binding 幂等取消并写关联 TaskRun 审计 |
| `POST .../cli-sessions/{id}/attachment-tickets` | 浏览器断线恢复 | 重新签发**新鲜**的单次 ticket，旧 ticket 不复用 |

所有响应带 `Cache-Control: no-store`；无 provisioner 时经 `map_provision_error` 映射为 `service_unavailable`（503）。

> ticket「≤60 秒」与 grant「≤5 分钟」两个时限来自详细设计 `DD-WORKTREE-GROUP-001`；代码中可见 `attachment_ticket_expires_at` 字段与 `validate_receipt`，但具体秒数常量本次未逐行核对。

## 4. 执行环境的安全边界

```mermaid
flowchart TB
    REQ["请求携带签名 envelope"] --> V1["验证 issuer 签名 + nonce 未消费"]
    V1 --> V2["context 与 RuntimeWorktreeBinding 完全一致<br/>tenant/project/repository/worktree/runtime"]
    V2 --> V3["profile ID 匹配 + grant ≤5 分钟"]
    V3 --> V4["mount path canonicalize == canonical checkout"]
    V4 --> V5["executable 为 profile 固定绝对路径"]
    V5 --> V6["拒绝敏感环境名<br/>token/secret/password/credential/private key"]
    V6 --> OK["受控执行器内执行"]
```

命令文本**不从浏览器传入**：固定 args 与非敏感静态环境由服务端配置复制。

## 5. 常用命令

```bash
cargo run -p star-cli -- --help
cargo run -p star-cli -- worktree --help
cargo run -p star-cli -- --json task list
```

## 已知缺口

- CLI Session 的五条路由已实装，但 provisioner 与 Runtime 的端到端链路仍需真实运行验证；无 provisioner 时按设计返回 503
- 附件 ticket 的断线恢复路径缺少压测实证
- 已知 TOCTOU 边界：路径字符串校验无法防御「检查后替换目录」，依赖受控执行器维持绑定
- `star skill` 注册表与主导航 Run context 的联动尚未打通

---

相关页面：[Engineering-Run-and-Worktree](Engineering-Run-and-Worktree) · [Getting-Started](Getting-Started) · [Quality-Gates](Quality-Gates)
