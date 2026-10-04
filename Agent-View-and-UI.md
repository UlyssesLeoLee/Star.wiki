# Agent View and UI

> **EN** — The Agent View is a derived view. Seven pure functions compute the canvas from three store collections.
> The view holds no authoritative facts. It never calls actions of another view.
> An annotation overlay sits on the canvas. It adds seven editing capabilities.
> Node layout stays derived. Annotation positions persist.
>
> **中文** — Agent View 是一个**派生**视图：zustand store 里的三个只读集合（agent session、worktree、work item）经七个纯函数计算出画布节点、连接线和视口。它不持有权威事实，也不调用其他视图的 action。本页记录三层结构、派生链、布局算法、路由表和已文档化的异常分支。

---

## 1. 三层结构

```mermaid
flowchart TB
    subgraph UIT["UI Tier"]
        PAGE["page.tsx — root"]
        HDR["PageHeader"]
        FIL["AgentFilter — 顶部下拉"]
        CV["AgentCanvasView — SVG 无限画布"]
        PAGE --> HDR
        PAGE --> FIL
        PAGE --> CV
    end
    subgraph DER["Derivation Tier — 纯函数"]
        SEL["selectors.ts — 5 个公开纯函数"]
        LAY["layout.ts — 2 个纯函数 + 1 helper"]
        TYP["types.ts — 派生类型（leaf）"]
        SEL --> TYP
        LAY --> TYP
    end
    subgraph DATA["Data Tier"]
        ST["zustand store<br/>localStorage 'star-store:v1'"]
        ST --> AS["agentSessions[]"]
        ST --> WS["worktrees[]"]
        ST --> WI["workItems[]"]
    end
    PAGE -->|useMemo| SEL
    PAGE -->|useMemo| LAY
    SEL -->|读| ST
    LAY -->|读| ST
```

依赖方向单向、无环。`types.ts` 是叶子模块，其余模块可依赖它。

## 2. 派生链：七个公开纯函数

| # | 函数 | 输入 | 输出 | 作用 |
|---|---|---|---|---|
| 1 | `isActiveAgent(a)` | agent | `boolean` | 判断是否为活跃 agent |
| 2 | `pickDefaultAgent(agents)` | agents | `Agent \| null` | 选默认 agent |
| 3 | `resolveCurrentAgent(agents, urlAgentId)` | agents + URL 参数 | `CurrentAgentResolution \| null` | URL state 可覆盖默认选择 |
| 4 | `pickAgentWorktree(worktrees, agent)` | worktrees + agent | `Worktree \| null` | 1:1 关联 |
| 5 | `pickAgentWorkItems(workItems, agent, wt)` | workItems + agent + wt | `WorkItem[]` | 1:N，经 `worktree_id` 关联 |
| 6 | `layoutAgentCanvas(input)` | agent + wt + workItems | `LayoutOutput` | 自由散开布局 |
| 7 | `fitToContentViewport(bbox, w, h, pad)` | 包围盒 + 视口尺寸 | `{ x, y, zoom }` | 自适应视口 |

调用链：`resolveCurrentAgent` → `pickAgentWorktree` → `pickAgentWorkItems` → `layoutAgentCanvas` → `fitToContentViewport`。所有函数都是纯函数，可单测（selectors 14 个测试、layout 11 个测试）。

## 3. 节点与连接线

| 节点类型 | 尺寸 | 内容 |
|---|---|---|
| `agent` | 220×110 | Bot 图标 + kind + id + 状态胶囊 + tokens + cost |
| `worktree` | 240×80 | GitBranch 图标 + `worktree` + 分支名 + 状态胶囊 |
| `work_item` | 180×64 | key + 标题 + 状态胶囊 + 优先级 |

连接线颜色按任务状态区分：`in_progress` 蓝 / `review` 琥珀 / `blocked` 红 / `todo` 灰 / `done` 绿 / `wontfix` 深灰。

## 4. 布局算法

```mermaid
flowchart TD
    IN["LayoutInput: agent + worktree + workItems"] --> A["1. agent 节点置于中心 (0,0)"]
    A --> B{"有 worktree?"}
    B -->|是| C["2. worktree 节点置于右侧 80px 间隔"]
    B -->|否| E["5. work item 节点"]
    C --> D["3. agent→worktree 连接线"]
    D --> F["4. workItems 排序<br/>status_order ASC, due_date ASC, id ASC"]
    F --> G["5a. 内圈 Ring1：8 槽，R=280px"]
    F --> H["5b. 外圈 Ring2：12 槽，R=460px"]
    G --> E
    H --> E
    E --> I["6. worktree→workItem 连接线"]
```

排序键固定为 `[status_order ASC, due_date ASC, id ASC]`，保证同一输入产生同一布局（可重放）。

## 5. 画布状态机

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> PANNING: 中键 / pan tool / shift + mousedown
    PANNING --> IDLE: mouseup / mouseleave
    IDLE --> ZOOMING: wheel
    ZOOMING --> IDLE: wheel 结束
    IDLE --> SELECTING: select tool + 悬停节点
    SELECTING --> IDLE: 点击空白 / 切换 tool
```

## 6. 路由表

| 路径 | 用途 |
|---|---|
| `/agent-view` | 主入口 |
| `/agent-view?agent=ag-XXX` | URL state 覆盖当前 agent |
| `/agent?selected=ag-XXX` | 双击 agent 跳详情 |
| `/worktree?selected=wt-XXX` | 双击 worktree 跳详情 |
| `/work-item?selected=wi-XXX` | 双击 work item 跳详情 |
| `/board?worktree_id=wt-XXX` | 从 header Kanban 跳入 |
| `/agents` | 空状态跳转目标 |

## 7. 异常处理

| # | 异常 | 行为 |
|---|---|---|
| EX-1 | `agentSessions` 为空 | 渲染空状态，引导到 `/agents` |
| EX-2 | `resolveCurrentAgent` 返回 null | 提示 "No resolvable agent" |
| EX-3 | agent 没有 worktree | 跳过 worktree 节点，只画 agent |
| EX-4 | workItems 为空 | 只画 agent + worktree + 一条连接线 |
| EX-5 | URL 里的 agent id 不存在 | 回退默认选择并标记 `auto=true` |
| EX-6 | `worktree_id` 引用失效 | 渲染时跳过该 work item 节点 |

设计原则：局部降级优先于整体失败 —— 关联数据缺失时画部分画布，不抛错。

## 8. Annotation 覆盖层（已实装）

在派生画布之上，Agent View 另有一层**可编辑 annotation 覆盖层**（Miro-like），按顺序落地为 7 个 commit：

| 能力 | 说明 | 代码位置 |
|---|---|---|
| localStorage 持久化 | annotation 落 `localStorage`，刷新后保留 | `lib/agent-view/annotationApi.ts` |
| 文本编辑模式 | 进入 annotation 文本编辑 | `annotationApi.ts` |
| 拖拽移动 | 拖动 annotation 改变位置 | `annotationApi.ts` |
| 多选 / marquee 框选 / 批量删除 | 框选多个 annotation 后统一删除 | `components/agent-view/AgentCanvasView.tsx` |
| undo / redo 历史栈 | 编辑历史回退 | `annotationHistory.ts` |
| eraser 橡皮擦工具 | 橡皮擦模式擦除 | `AgentCanvasView.tsx` |
| minimap annotation 信标 | minimap 上显示 annotation 位置标记 | `AgentCanvasView.tsx` |

关键区分：**节点的布局是派生的（不持久化，每次由 7 个纯函数重算）；annotation 是用户显式创作的内容（持久化）**。两者生命周期不同，不要混为一谈。

## 已知缺口

- **节点位置不持久化**：画布上的 agent / worktree / work_item 节点坐标每次由纯函数重算，用户拖动节点不会保留（annotation 层的位置则会保留）
- agent / worktree 状态的 i18n 字典未落地
- Agent View 是纯前端 in-memory 视图，不接后端 MCP / Star-LG
- 节点视觉规格（颜色 / 尺寸）当前硬编码在 `layout.ts` 常量中，未抽为设计 token

---

相关页面：[Architecture-Overview](Architecture-Overview) · [Engineering-Run-and-Worktree](Engineering-Run-and-Worktree)
