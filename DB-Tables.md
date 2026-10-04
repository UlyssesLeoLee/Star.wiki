# DB Tables

> **EN** — The repository holds 93 table cards in 26 schemas. These cards are documentation.
> The migrations hold 39 SQL files.
> The checkpoint tables in the design do not exist in any migration. Keep the two sets separate.
>
> **中文** — 仓库有 93 张表卡、26 个 schema。这些是文档。migration 有 39 个 SQL 文件。设计中的 checkpoint 表在任何 migration 里都不存在。两套东西要分清。

---

## 1. 两套数据，两回事

```mermaid
flowchart TB
    subgraph DOC["文档层 — 存在"]
        T1["93 张表卡<br/>docs/wiki/pgwiki/20-database/_table/"]
        T2["26 张 schema 卡<br/>_schema/"]
        T3["96 张 IPA 数据设计表<br/>docs/data-design/ipa-detail/tables/"]
    end
    subgraph MIG["迁移层 — 存在"]
        M1["39 个 .sql<br/>db/migrations/"]
        M2["RLS 策略<br/>2026-09-10-rls-*"]
        M3["tenant pools"]
        M4["worktree canvas 表"]
        M5["ops / oauth2 / diff"]
    end
    subgraph GAP["设计层 — 不存在"]
        C1["checkpoints"]
        C2["checkpoint_writes"]
        C3["checkpoint_summaries"]
        C4["checkpoint_metadata"]
        C5["audit_audit_event"]
    end
    T1 -.->|描述业务表| M4
    GAP -.->|无对应 migration| M1
```

## 2. 关键事实

| 探针 | 命令 | 结果 |
|---|---|---|
| 表卡数 | `git ls-tree` 于 `_table/` | **93** |
| schema 分组 | 同上 | **26** |
| migration 数 | `git ls-tree` 于 `db/migrations/` | **39** |
| checkpoint 建表 | `git grep -i checkpoint origin/main -- db/migrations/` | **0 命中** |

`checkpoints`、`checkpoint_writes`、`checkpoint_summaries`、`checkpoint_metadata`、`audit_audit_event` 五张表**在 migration 中不存在**。设计见 ADR-0047。这不是「接线未完成」，是表结构没进过仓库。

## 3. 26 个 schema 的表数分布

```mermaid
flowchart TB
    subgraph BIG["大 schema（4-9 表）"]
        A1["development 9"]
        A2["permission 9"]
        A3["scm 7"]
        A4["agent 5"]
        A5["identity 5"]
        A6["work 5"]
    end
    subgraph MID["中 schema（3-4 表）"]
        B1["comment 4"]
        B2["local 4"]
        B3["planning 4"]
        B4["validation 4"]
        B5["worktree 4"]
        B6["audit 3"]
        B7["board 3"]
        B8["context 3"]
        B9["feedback 3"]
        B10["notification 3"]
        B11["project 3"]
        B12["tenant 3"]
        B13["workflow 3"]
    end
    subgraph SMALL["小 schema（1-2 表）"]
        C1["collaboration 2"]
        C2["integration 2"]
        C3["relation 2"]
        C4["automation 1"]
        C5["search 1"]
        C6["workspace 1"]
    end
    BIG --> MID --> SMALL
```

| schema | 表数 | | schema | 表数 |
|---|---:|---|---|---:|
| development | 9 | | audit | 3 |
| permission | 9 | | board | 3 |
| scm | 7 | | context | 3 |
| agent | 5 | | feedback | 3 |
| identity | 5 | | notification | 3 |
| work | 5 | | project | 3 |
| comment | 4 | | tenant | 3 |
| local | 4 | | workflow | 3 |
| planning | 4 | | collaboration | 2 |
| validation | 4 | | integration | 2 |
| worktree | 4 | | relation | 2 |
| | | | automation | 1 |
| | | | search | 1 |
| | | | workspace | 1 |

## 4. W / T / M 三类强制分类

项目对所有数据库设计的硬性要求。派生自日本 IPA SEC 规则。

```mermaid
flowchart LR
    subgraph W["W — Work 临时"]
        W1["流程中临时数据"]
        W2["物理删除 / 定时失效"]
        W3["必须声明 retention"]
    end
    subgraph T["T — Transaction 事实"]
        T1["业务事实与审计"]
        T2["append-only"]
        T3["禁止物理删除"]
        T4["审计必须"]
        T5["RLS 必须"]
    end
    subgraph M["M — Master 参考"]
        M1["参考数据与配置"]
        M2["慢变"]
        M3["SCD Type 2"]
        M4["禁止物理删除"]
        M5["RLS 必须"]
    end
```

| 类别 | 定义 | 强制要求 |
|---|---|---|
| W Work | 流程中临时数据 | 物理删除或定时失效。必须显式声明 retention |
| T Transaction | 业务事实、审计、流水 | 禁止物理删除。审计必须。RLS 必须 |
| M Master | 参考数据、配置、慢变 | 禁止物理删除。SCD Type 2。RLS 必须 |

**100% 表覆盖**。不允许混在一列。一张表只能有一个主分类。同时具备多种性质时，主分类单列，其余写进已知缺口。

同类横展（status / role / permission / policy / event / tag / category）按同一规则独立列举，不合并。

<details>
<summary>checkpoint 五张表的设计分类（未落地）</summary>

| 表 | 分类 | 禁止删除 | 审计 | 特性 |
|---|---|---|---|---|
| `checkpoints` | T | 是 | 必须 | append-only，`superseded_by` 软取代 |
| `checkpoint_writes` | T | 是 | 必须 | 按 `channel` 顺序追加 |
| `checkpoint_summaries` | T | 是 | 必须 | 每 thread 最新行 |
| `checkpoint_metadata` | M | 是 | 必须 | SCD Type 2：`valid_from` / `valid_to` / `version` |
| `audit_audit_event` | T | 是 | 自身即审计 | WORM，一次写入不可改 |

这五行的分类来自 ADR-0047 设计，不是从 migration 读出的。

</details>

## 5. 39 个 migration 按主题

```mermaid
flowchart TB
    subgraph M1["ops / 平台"]
        N1["2026-09-08-ops-cluster"]
        N2["2026-09-08-ops-log"]
        N3["2026-09-08-ops-metrics"]
    end
    subgraph M2["身份与权限"]
        N4["2026-09-09-oauth2-server"]
        N5["2026-09-10-platform-admin-role"]
        N6["2026-09-10-tenant-pools"]
    end
    subgraph M3["RLS"]
        N7["rls-7policy-all-tables"]
        N8["rls-7policy-p3d6"]
        N9["rls-policies-tenant-pools"]
    end
    subgraph M4["Worktree Canvas"]
        N10["2026-09-16-worktree-canvas-graph-node"]
        N11["2026-09-16-worktree-canvas-graph-edge"]
        N12["2026-09-16-worktree-canvas-graph-fingerprint"]
        N13["2026-09-16-worktree-canvas-worktree"]
        N14["2026-09-16-worktree-canvas-idempotency"]
    end
    subgraph M5["Worktree Group 分期"]
        N15["2026-09-29-worktree-group-phase-2b"]
        N16["2026-09-29-worktree-group-phase-2c"]
        N17["2026-09-29-worktree-group-phase-2d"]
        N18["2026-09-29-worktree-group-phase-3-canvas"]
        N19["2026-09-29-worktree-group-phase-3c-canvas-document"]
    end
    subgraph M6["其他"]
        N20["2026-09-10-p3d6-13-tables"]
        N21["2026-09-10-p3d6-15-more-tables"]
        N22["2026-09-10-p3d6-schema-template"]
        N23["2026-09-21-diff-annotation"]
        N24["2026-09-22-worktree-shared-dir"]
        N25["2026-09-25-ulys-195-worktree-pg-backed"]
    end
```

## 6. 完整清单如何取

93 行表格不印在 wiki 上。取法：

```bash
git -C D:/Star ls-tree -r --name-only origin/main -- docs/wiki/pgwiki/20-database/_table
```

单张表的分类与字段：

```bash
# 例：读一张表卡
git -C D:/Star show origin/main:docs/wiki/pgwiki/20-database/_table/tbl-worktree-worktree.md
```

## 已知缺口

- 93 张表卡的 W/T/M 分类与 retention 策略需逐表复核。表卡存在不等于分类已填
- checkpoint 五张表无 migration
- 96 张 IPA 数据设计表（`docs/data-design/ipa-detail/tables/`）与 93 张 pgwiki 表卡是**两套独立清单**，未做映射
- RLS 覆盖是否达 100% 未在脚本中校验
- migration 命名用日期前缀，同日多个迁移无序号，易冲突

---

相关页面：[Persistence-and-Checkpoint](Persistence-and-Checkpoint) · [Design-vs-Implemented](Design-vs-Implemented) · [ADR-Audit](ADR-Audit)
