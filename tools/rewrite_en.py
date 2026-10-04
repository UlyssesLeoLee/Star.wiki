#!/usr/bin/env python3
"""按 ASD-STE100 重写每页顶部的 EN 摘要块。

只替换 `> **EN**` 到 `> **中文**` 之间的行。中文正文不动。
新摘要遵守：每句 <= 25 词、主动语态、无 "This page" 类弱指代、无填充词。
"""
import io
import re
from pathlib import Path

D = Path(__file__).resolve().parent.parent

EN = {
"Home.md": [
 "Star is a Rust workspace and a Next.js frontend for AI-first project management.",
 "The workspace has 105 crates, 244,199 lines, and 3,656 test attributes.",
 "The repository has 1,392 design documents. This wiki has 18 pages.",
 "Read Design-vs-Implemented first. It separates real code from design intent.",
 "All 40+ Mermaid diagrams zoom and pan in the browser.",
],
"Design-vs-Implemented.md": [
 "This page records one verdict for every architecture capability: implemented, design only, or unverified.",
 "Each row names the command or path that produced the verdict.",
 "Several capabilities read as built in the design documents. Those rows are marked design only.",
],
"Getting-Started.md": [
 "Setup takes five minutes: clone, verify the pinned Rust 1.98.1 toolchain, build, then run the four gates.",
 "The project has no Makefile. Every command is written out below.",
 "On Windows, every cargo command needs -j 4.",
 "Default parallelism crashes the host process. It does not produce a Rust error.",
],
"Architecture-Overview.md": [
 "Star has six layers: UI, orchestration, runtime, domain, persistence, and platform.",
 "Three architecture views stay parallel. No mapping joins a business subdomain to a bounded context.",
 "The Agent View shares data through the zustand store only.",
 "The master diagram shows the design intent. The delta against code is listed in Design-vs-Implemented.",
],
"Agent-View-and-UI.md": [
 "The Agent View is a derived view. Seven pure functions compute the canvas from three store collections.",
 "The view holds no authoritative facts. It never calls another view's actions.",
 "An annotation overlay sits on the canvas. It adds seven editing capabilities.",
 "Node layout stays derived. Annotation positions persist.",
],
"Orchestration-LangGraph.md": [
 "A two-level hierarchy drives orchestration. The L0 Top Agent fans work out to an L1 Sub-Agent Pool.",
 "Seven TMO nodes coordinate all cross-task operations. L1 to L1 calls are prohibited.",
 "The Python star-lg crate does not exist in the tree. Rust code touches LangGraph only in arg-bridge.",
],
"Agent-Runtime-ECS.md": [
 "The Rust Agent Runtime Core has three layers: L0 dispatch, L1 ECS, and L2 shared pools.",
 "A mode switch selects Lightweight below 10 resident agents. A hysteresis zone covers 10 to 11.",
 "ECS mode starts at 12 agents held for 30 seconds. The switch must lose no event and duplicate no tool call.",
 "L0 crates exist. The L1 ECS world does not exist in the tree.",
],
"Domain-Crates.md": [
 "The workspace has 40 domain crates and 31 star service crates.",
 "The design integrates domain crates in six dependency tiers. Each tier has a test and sign-off gate.",
 "The plan named 22 crates. More have landed. Nine planned runtime crates use star names instead.",
],
"Persistence-and-Checkpoint.md": [
 "Agent state uses a three-tier checkpoint: memory, SQLite, then PostgreSQL.",
 "The PostgreSQL tier has five tables. Each table follows the mandatory Work, Transaction, or Master class.",
 "All three tiers remain design. The five tables do not exist in db/migrations.",
],
"Engineering-Run-and-Worktree.md": [
 "The left navigation follows one chain: Project, then Cloud Branch, then Engineering Run, then Run Worktree.",
 "Selecting a Run Worktree opens that Run's app tabs. It also sets the focus, CLI, and Git target.",
 "The canonical deep link is an implemented page route. The backend has 15 Group API modules.",
 "Every request re-checks actor, scope, tenant, membership, and binding.",
],
"CLI.md": [
 "star-cli builds one star binary with 13 subcommands.",
 "The bar for an available CLI capability is high. It needs an authorized binding, real execution, cancel and resume, independent verification, bounded output, and write-back.",
 "UI only, mock, seed, and REST contracts do not qualify.",
 "Five CLI session routes exist in group_api/cli_sessions.rs.",
],
"Quality-Gates.md": [
 "Every change passes four cargo gates. On Windows, every command needs -j 4.",
 "Default parallelism crashes the host process. The output has zero Rust error lines.",
 "Clippy and cargo doc run advisory. Formatting stays enforced.",
 "The main CI runs cargo test on one crate only.",
],
"ADR-Index.md": [
 "Star keeps 28 ADR files under 27 numbers. Number 0034 is used twice.",
 "Numbers 0042 and 0048 do not exist.",
 "ADR files sit in 14 view directories under docs/architecture.",
 "The internal MOC lists 27 files and 5 views. Both counts are out of date.",
],
"ADR-Audit.md": [
 "Star keeps 28 ADR files under 27 numbers. Number 0034 is used twice.",
 "Numbers 0042 and 0048 do not exist. The internal MOC lists 27 files and 5 views.",
 "A script finds the collisions and the gaps. No manual reading is required.",
],
"Roadmap-and-Known-Gaps.md": [
 "This page separates three states: implemented, design only, and unverified.",
 "The main engineering line is the Engineering Run work.",
 "The largest honest gap: the LangGraph orchestration view and the L1 ECS runtime exist only in documents.",
 "Local k3s bring-up is not verified on the development machine.",
],
"Crate-Browser.md": [
 "The workspace has 105 crates and 244,199 lines of Rust. Every number comes from git ls-tree and git grep on origin/main.",
 "Every crate has at least one test.",
 "Group the tables by size or by test count. The diagrams show the namespace layout.",
],
"DB-Tables.md": [
 "The repository holds 93 table cards in 26 schemas. These cards are documentation.",
 "The migrations hold 39 SQL files.",
 "The checkpoint tables in the design do not exist in any migration. Keep the two sets separate.",
],
"Docs-Index.md": [
 "The repository holds 1,392 markdown files under docs.",
 "The IPA V-model documents are a small group inside a large corpus.",
 "This page shows the corpus structure and the entry points.",
],
"Glossary.md": [
 "Terms used across this wiki keep their English names in the Chinese text.",
 "The groups are navigation, runtime, orchestration, data, governance, and interface.",
],
}

changed = []
for name, lines in EN.items():
    p = D / name
    if not p.is_file():
        print(f"skip missing {name}")
        continue
    raw = p.read_text(encoding="utf-8")
    block = "\n".join(f"> {ln}" for ln in lines)
    pat = re.compile(r"(?m)^> \*\*EN\*\*.*?(?=^> \*\*中文\*\*)", re.S)
    if not pat.search(raw):
        print(f"no EN block: {name}")
        continue
    new = pat.sub(block + "\n>\n", raw, count=1)
    if new != raw:
        p.write_text(new, encoding="utf-8")
        changed.append(name)

print(f"rewrote EN blocks: {len(changed)}")
for c in changed:
    print("  ", c)
