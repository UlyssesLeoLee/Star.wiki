# ADR Index

> **EN** — Star records architecture decisions as numbered ADRs under `docs/**/adr-*.md`. There are 28 today, numbered 0021–0049 with two gaps: the number 0034 is used twice (`adr-0034-jira-ification` and `adr-0034-phase-e-architecture`) and 0042 is absent. The index below is a table of contents, not a summary — the ADR file is the authority for status and rationale.
>
> **中文** — Star 用编号 ADR 记录架构决策，路径 `docs/**/adr-*.md`，现有 28 篇，编号 0021–0049，中间有两处缺口：编号 0034 被两篇占用（`adr-0034-jira-ification` 与 `adr-0034-phase-e-architecture`），0042 缺号。下表是目录而非摘要，状态与理由以 ADR 原文为准。

---

## 1. 五大架构 view

ADR 分布在五个架构视图目录中：

| view | 说明 |
|---|---|
| `2026-08-26-upgrade` | 阶段性架构演进、checkpointer Tier 3、跨域编排 |
| `2026-09-02-upgrade` | 跨端（mobile-flutter-mvp）等扩展 |
| `2026-09-03-agent-runtime` | Agent Runtime 基本/详细设计 |
| `2026-09-03-langgraph` | LangGraph 编排 view 基本/详细设计 |
| `2026-09-03-treesitter-worktree-graph` | 基于 tree-sitter 的 worktree 代码图 |

## 2. ADR 目录

### 合作与集成基线（0021–0033）

| ADR | 主题 |
|---|---|
| 0021 | zero-vendor-cooperation |
| 0022 | ide-placement |
| 0023 | version-control-provider |
| 0024 | ide-session-identity |
| 0025 | vendor-adapter-anti-contamination |
| 0026 | star-ai-compat |
| 0027 | star-ide-gateway |
| 0028 | gitgit-compat |
| 0029 | universal-submit |
| 0030 | agent-lease-heartbeat-resume |
| 0031 | context-graph |
| 0032 | mcp-transport-stdio |
| 0033 | agent-co-signing-policy |

### 阶段演进与跨域（0034–0041）

| ADR | 主题 |
|---|---|
| 0034 | jira-ification ⚠️ 与下一行编号冲突 |
| 0034 | phase-e-architecture ⚠️ 与上一行编号冲突 |
| 0035 | phase-f-architecture |
| 0036 | phase-g-architecture |
| 0037 | phase-h-architecture |
| 0038 | phase-i-architecture |
| 0039 | worktree-orchestration-cross-domain |
| 0040 | domain-batch |
| 0041 | arch-agent-graph-viewer |

### 运行时与持久化（0043–0049）

| ADR | 主题 |
|---|---|
| 0043 | audit-onboarding-failed |
| 0044 | star-agent-runtime-srs |
| 0045 | star-agent-runtime-design |
| 0046 | langgraph-task-management-operations |
| 0047 | postgresql-checkpointer-tier3 |
| 0049 | task-card-auto-worktree |

## 3. 编号现状

| 问题 | 详情 |
|---|---|
| **重号** | 0034 被两篇占用：`adr-0034-jira-ification.md` 与 `adr-0034-phase-e-architecture.md` |
| **缺号** | 0042 不存在（0041 直接跳到 0043） |
| **索引滞后** | `docs/wiki/pgwiki/30-architecture/MOC.md` 列出 27 篇，缺 `adr-0049-task-card-auto-worktree.md` |

重号不影响内容可读性，但会让「引用 ADR-0034」这种写法产生歧义。**引用时必须写完整文件名**，不要只写编号。

## 4. 引用纪律

项目治理对 ADR 引用的要求：

- 引用某份设计/ADR 的**历史形态**前，必须 `git log -p --follow <file>` 实证，不允许凭印象描述「原本是……」
- 「某文件在某次升版前后如何」这类回溯叙事一律禁止
- ADR 缺标优于错标：状态未更新时，宁可写「以文件当前内容为准」

## 已知缺口

- ADR 0034 编号冲突未解
- 0042 缺号原因未记录
- pgwiki 的 Architecture MOC 未包含 `adr-0049`
- 部分 ADR 章节仍带 `[TBD]` 标记，对应项在各自文档的追踪矩阵中跟踪

---

相关页面：[Architecture-Overview](Architecture-Overview) · [Roadmap-and-Known-Gaps](Roadmap-and-Known-Gaps) · [Quality-Gates](Quality-Gates)
