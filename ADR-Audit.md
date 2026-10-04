# ADR Audit

> **EN** — Star keeps 28 ADR files under 27 numbers. Two files use number 0034.
> Numbers 0042 and 0048 do not exist. The internal MOC lists 27 files and 5 views.
> A script finds the collisions and the gaps. The script needs no manual reading.
>
> **中文** — Star 有 28 个 ADR 文件、27 个编号。编号 0034 被两篇占用，0042 与 0048 不存在。内部 MOC 只列 27 个文件与 5 个架构 view，已经过期。本页列出全部发现。

---

## 1. 审计方法

```bash
git -C D:/Star ls-tree -r --name-only origin/main -- docs \
  | grep -E '/adr-[0-9]+-.*\.md$'
```

编号取自文件名前缀 `adr-NNNN-`。重复编号与缺号由脚本比对得出，不靠人工看。

## 2. 结论

| 项 | 值 |
|---|---|
| ADR 文件数 | **28** |
| 唯一编号数 | **27** |
| 编号区间 | 0021 – 0049 |
| 重复编号 | **1 组**：`0034` |
| 缺号 | **2 个**：`0042`、`0048` |
| 架构 view 目录 | **14** |
| 内部 MOC 记录 | 27 个 ADR / 5 个 view（已过期） |

## 3. 编号轴

```mermaid
flowchart LR
    N21["0021"] --- N33["0033"]
    N34A["0034 ⚠️<br/>jira-ification"]
    N34B["0034 ⚠️<br/>phase-e-architecture"]
    N41["0041"]
    N42["0042 ✖<br/>缺号"]
    N43["0043"] --- N47["0047"]
    N48["0048 ✖<br/>缺号"]
    N49["0049"]
    N33 --> N34A
    N33 --> N34B
    N34A --> N41
    N34B --> N41
    N41 --> N43
    N47 --> N49
    N41 -.->|缺 42| N43
    N47 -.->|缺 48| N49
```

## 4. 重复编号 0034

| 文件 | 主题 |
|---|---|
| `docs/wiki/pgwiki/30-architecture/adr/adr-0034-jira-ification.md` | Jira 化 |
| `docs/wiki/pgwiki/30-architecture/adr/adr-0034-phase-e-architecture.md` | Phase E 架构 |

两篇主题无关。写「引用 ADR-0034」会产生歧义。

**规则**：引用时写完整文件名，不写编号。

## 5. 缺号

| 编号 | 说明 |
|---|---|
| 0042 | 原因未记录。0041 之后直接跳到 0043 |
| 0048 | 原因未记录。0047 之后直接跳到 0049 |

缺号不一定是错误。也可能是起草后撤销，或合并到相邻编号。两种情况都缺少记录。

## 6. 架构 view 分布

`docs/architecture/` 下 14 个目录：

| view | ADR 相关性 |
|---|---|
| `2026-08-26-upgrade` | 高。含 checkpointer Tier 3、跨域编排、阶段架构（37 篇文档） |
| `2026-09-03-agent-runtime` | 高。Agent Runtime 基本与详细设计 |
| `2026-09-03-langgraph` | 高。LangGraph 编排 view |
| `2026-09-03-arg` | 中。`arg*` crate 侧设计 |
| `2026-09-03-treesitter-worktree-graph` | 中。基于 tree-sitter 的 worktree 代码图 |
| `2026-09-02-upgrade` | 中。跨端扩展 |
| `2026-09-07-exclusion-idempotency` | 低 |
| `2026-09-09-subtask-binding` | 低 |
| `2026-09-22-aci-mock-interface` | 低 |
| `2026-09-22-mock-switches` | 低 |
| `2026-09-28-upgrade` | 低 |
| `2026-09-29-upgrade` | 低 |
| `2026-09-30-upgrade` | 低 |
| `2026-10-01-upgrade` | 低 |

<details>
<summary>内部索引的两处滞后</summary>

`docs/wiki/pgwiki/30-architecture/MOC.md` 记录：

1. 27 篇 ADR — 缺 `adr-0049-task-card-auto-worktree.md`
2. 5 个架构 view — 实际 14 个

MOC 由脚本生成，但生成后仓库继续演进，MOC 没有重跑。**任何自动生成的索引都有保质期**，读的时候要核对 ref。

</details>

## 7. ADR 决策主题分布

```mermaid
flowchart TB
    subgraph COOP["合作与集成 0021-0033"]
        C1["零厂商合作 0021"]
        C2["IDE 落位 0022"]
        C3["版本控制 provider 0023"]
        C4["IDE session 身份 0024"]
        C5["vendor adapter 防污染 0025"]
        C6["Star-AI 兼容 0026"]
        C7["Star-IDE gateway 0027"]
        C8["git 兼容 0028"]
        C9["通用提交 0029"]
        C10["agent 租约心跳续做 0030"]
        C11["context 图 0031"]
        C12["MCP stdio 传输 0032"]
        C13["agent 联签策略 0033"]
    end
    subgraph PHASE["阶段演进 0034-0041"]
        P1["jira 化 0034a"]
        P2["phase E 0034b"]
        P3["phase F 0035"]
        P4["phase G 0036"]
        P5["phase H 0037"]
        P6["phase I 0038"]
        P7["worktree 跨域编排 0039"]
        P8["domain 批处理 0040"]
        P9["agent 图查看器 0041"]
    end
    subgraph RT["运行时与持久化 0043-0049"]
        R1["审计 0043"]
        R2["agent runtime SRS 0044"]
        R3["agent runtime 设计 0045"]
        R4["LangGraph TMO 0046"]
        R5["PG checkpointer T3 0047"]
        R6["任务卡自动 worktree 0049"]
    end
    COOP --> PHASE --> RT
```

## 8. 引用纪律

| 规则 | 内容 |
|---|---|
| 禁回溯叙事 | 不写「per ADR-00XX 历史形态」这类无实证的追溯 |
| 引用必实证 | 引用前 `git log -p --follow <file>` 确认版本 |
| 写完整文件名 | 编号有重号，编号单独不足以定位 |
| 缺标优于错标 | 状态未更新时写「以文件当前内容为准」 |

## 已知缺口

- 0034 重号未解
- 0042、0048 缺号原因无记录
- MOC 未重跑，缺 0049、缺 9 个架构 view
- 部分 ADR 章节带 `[TBD]`，状态未收敛
- 脚本按文件名前缀判定编号，不读文件内容中的状态字段

---

相关页面：[ADR-Index](ADR-Index) · [Docs-Index](Docs-Index) · [Quality-Gates](Quality-Gates)
