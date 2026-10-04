#!/usr/bin/env python3
"""Star Atlas 数据提取器 —— 为 GitHub wiki 生成可复现的数据层。

设计原则（与 wiki 的「缺标比错标安全」一致）：
  1. 数字从 git 对象读取（ls-tree / grep / show <ref>），不读工作区，
     因此不受本地分支、未提交改动、落后 main 影响。
  2. 只在必要时读文件内容（105 个 Cargo.toml），其余全走 git 元数据。
  3. 提取不到就留 null，不用估算值填充。
  4. 每个数字附取证命令，写进 meta.provenance。

为什么不导出整棵树：Star 仓 .git 约 21 GB，`git archive` 实测超时 300 s。
git 原生 ls-tree / grep 只读需要的对象，实测 < 200 ms。

用法：
    python extract.py --repo D:/Star --ref origin/main --out data/atlas.json
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path


class Git:
    """极简 git 封装。所有查询都带显式 ref。"""

    def __init__(self, repo: Path):
        self.repo = repo

    def run(self, *args: str):
        r = subprocess.run(
            ["git", "-C", str(self.repo), *args],
            capture_output=True,
        )
        if r.returncode != 0:
            return None
        return r.stdout.decode("utf-8", "replace")

    def lines(self, *args: str) -> list[str]:
        out = self.run(*args) or ""
        return [x for x in out.splitlines() if x.strip()]


def tree_entries(g: Git, ref: str, path: str) -> list[tuple[str, str, int]]:
    """(path, kind, size)，kind ∈ {blob, tree}。"""
    out = []
    for ln in g.lines("ls-tree", "-r", "-l", ref, "--", path):
        m = re.match(r"^\d+\s+(\w+)\s+[0-9a-f]+\s+(\d+|-)\t(.+)$", ln)
        if m:
            out.append((m.group(3), m.group(1), int(m.group(2))))
    return out


def tree_dirs(g: Git, ref: str, path: str) -> list[str]:
    """列出 path 的直接子目录名。

    path 必须带尾斜杠：git ls-tree 把 `docs/architecture` 当作「该树本身」，
    少传斜杠只会回一行同名条目，而不是它的子目录。
    """
    if not path.endswith("/"):
        path += "/"
    out = []
    for ln in g.lines("ls-tree", "-d", "--name-only", ref, "--", path):
        name = ln.split("\t")[-1].rstrip("/").split("/")[-1]
        if name and name != path.rstrip("/").split("/")[-1]:
            out.append(name)
    return out


def grep_counts(g: Git, ref: str, pattern: str, path: str) -> dict[str, int]:
    """per-file 命中行数。空 pattern 表示「每行都匹配」，即行数。

    注意：git grep 默认 POSIX 基本正则（BRE），不识别 (a|b) 与 ?。
    统一用 -E（ERE），否则会静默返回 0 命中。
    """
    out: dict[str, int] = {}
    for ln in g.lines("grep", "-c", "-E", "-e", pattern, ref, "--", path):
        idx = ln.rfind(":")
        if idx <= 0:
            continue
        p, n = ln[:idx], ln[idx + 1:]
        if n.isdigit() and p.startswith(f"{ref}:"):
            out[p[len(ref) + 1:]] = int(n)
    return out


def show(g: Git, ref: str, path: str) -> str:
    return g.run("show", f"{ref}:{path}") or ""


# ---------------------------------------------------------------- 收集器


def collect_crates(g: Git, ref: str) -> dict:
    crate_dirs = tree_dirs(g, ref, "crates/")
    loc = grep_counts(g, ref, "", "crates")
    tests = grep_counts(g, ref, r"#\[(tokio::)?test", "crates")

    per: dict[str, dict] = defaultdict(
        lambda: {"rsFiles": 0, "loc": 0, "tests": 0}
    )
    for path, n in loc.items():
        parts = path.split("/")
        if len(parts) >= 3 and parts[0] == "crates" and path.endswith(".rs"):
            per[parts[1]]["rsFiles"] += 1
            per[parts[1]]["loc"] += n
    for path, n in tests.items():
        parts = path.split("/")
        if len(parts) >= 3 and parts[0] == "crates":
            per[parts[1]]["tests"] += n

    crates = []
    for name in crate_dirs:
        manifest = show(g, ref, f"crates/{name}/Cargo.toml")
        deps: list[str] = []
        if manifest:
            for m in re.finditer(
                r"^\[(?:[a-z-]+\.)?(?:dev-)?dependencies\.?([^\]]*)\]", manifest, re.M
            ):
                for line in manifest[m.end():].split("\n"):
                    if line.startswith("["):
                        break
                    dm = re.match(r"^([A-Za-z0-9_-]+)\s*=", line)
                    if dm:
                        deps.append(dm.group(1))
        bm = re.search(r'^\[\[bin\]\]\s*\nname\s*=\s*"([^"]+)"', manifest, re.M)
        wasm = bool(re.findall(r'^\[\[bin\]\]\s*\nname\s*=\s*"([^"]*-wasm)"', manifest, re.M))

        if name.startswith("domain-"):
            ns = "domain"
        elif name.startswith("star-"):
            ns = "star"
        elif name.startswith("arg"):
            ns = "arg"
        elif name.startswith("agent-"):
            ns = "agent"
        elif wasm or name.endswith("-wasm"):
            ns = "wasm"
        else:
            ns = "other"

        crates.append(
            {
                "name": name,
                "namespace": ns,
                **per.get(name, {"rsFiles": 0, "loc": 0, "tests": 0}),
                "deps": sorted(set(deps)),
                "binary": bm.group(1) if bm else None,
                "wasm": wasm,
            }
        )

    return {
        "count": len(crates),
        "byNamespace": dict(Counter(c["namespace"] for c in crates).most_common()),
        "totalLoc": sum(c["loc"] for c in crates),
        "totalRsFiles": sum(c["rsFiles"] for c in crates),
        "totalTests": sum(c["tests"] for c in crates),
        "crates": crates,
    }


def collect_docs(g: Git, ref: str) -> dict:
    files: list[dict] = []
    by_dir: Counter = Counter()
    by_type: Counter = Counter()
    for path, kind, size in tree_entries(g, ref, "docs"):
        if kind != "blob" or not path.endswith(".md"):
            continue
        parts = path.split("/")
        d = "/".join(parts[1:-1]) or "(root)"
        by_dir[d] += 1
        base = parts[-1]
        if re.match(r"^SRS-", base):
            t = "SRS"
        elif re.match(r"^BD-", base):
            t = "BD"
        elif re.match(r"^DD-", base):
            t = "DD"
        elif re.match(r"^adr-", base):
            t = "ADR"
        elif re.search(r"REPORT", base, re.I):
            t = "REPORT"
        elif re.match(r"^HANDOFF", base, re.I):
            t = "HANDOFF"
        else:
            t = "other"
        by_type[t] += 1
        files.append({"path": path, "dir": d, "type": t, "bytes": size, "name": base})
    return {
        "total": len(files),
        "byDir": [{"dir": k, "count": v} for k, v in by_dir.most_common()],
        "byType": dict(by_type.most_common()),
        "files": files,
    }


def _view_of(path: str) -> str:
    parts = path.split("/")
    if "architecture" in parts:
        i = parts.index("architecture")
        if i + 1 < len(parts):
            return parts[i + 1]
    return "other"


def collect_adrs(g: Git, ref: str) -> dict:
    seen: dict[int, list[str]] = defaultdict(list)
    for path, kind, _ in tree_entries(g, ref, "docs"):
        base = path.split("/")[-1]
        m = re.match(r"^adr-(\d+)-", base)
        if kind == "blob" and m:
            seen[int(m.group(1))].append(path)
    numbers = sorted(seen)
    return {
        "count": len(numbers),
        "range": [numbers[0], numbers[-1]] if numbers else None,
        "adrs": [
            {
                "num": n,
                "files": sorted(seen[n]),
                "primary": sorted(seen[n])[0].split("/")[-1],
                "view": _view_of(sorted(seen[n])[0]),
            }
            for n in numbers
        ],
        "duplicates": [
            {"num": n, "files": sorted(seen[n])}
            for n in numbers if len(seen[n]) > 1
        ],
        "gaps": [n for n in range(numbers[0], numbers[-1] + 1) if n not in seen]
        if numbers else [],
    }


def collect_arch_views(g: Git, ref: str) -> dict:
    return {"views": sorted(tree_dirs(g, ref, "docs/architecture"))}


def collect_tables(g: Git, ref: str) -> dict:
    prefix = "docs/wiki/pgwiki/20-database/_table/"
    tables = []
    for path, kind, size in tree_entries(g, ref, prefix):
        if kind != "blob" or not path.endswith(".md"):
            continue
        base = path.split("/")[-1]
        m = re.match(r"^tbl-([a-z_]+)-(.+)\.md$", base)
        if m:
            tables.append({
                "schema": m.group(1),
                "table": m.group(2),
                "file": base,
                "bytes": size,
            })
        else:
            tables.append({"schema": "?", "table": "?", "file": base, "bytes": size})
    schemas: dict[str, int] = {}
    for t in tables:
        schemas[t["schema"]] = schemas.get(t["schema"], 0) + 1
    return {
        "count": len(tables),
        "schemas": dict(sorted(schemas.items(), key=lambda kv: -kv[1])),
        "tables": sorted(tables, key=lambda t: (t["schema"], t["table"])),
    }


def collect_migrations(g: Git, ref: str) -> dict:
    prefix = "db/migrations"
    files = [
        {"file": p.split("/")[-1], "bytes": s}
        for p, k, s in tree_entries(g, ref, prefix)
        if k == "blob" and p.endswith(".sql")
    ]
    hits = grep_counts(g, ref, "checkpoint", prefix)
    return {
        "count": len(files),
        "files": sorted(files, key=lambda x: x["file"]),
        "checkpointHits": sorted(hits.keys()),
    }


def collect_routes(g: Git, ref: str) -> dict:
    routes = []
    for path, kind, _ in tree_entries(g, ref, "frontend/src/app"):
        if kind != "blob" or not path.endswith("page.tsx"):
            continue
        segs = [
            s for s in path.split("/")[3:-1]
            if not (s.startswith("(") and s.endswith(")"))
        ]
        segs = [re.sub(r"\[(\w+)\]", r":\1", s) for s in segs]
        routes.append("/" + "/".join(segs) if segs else "/")
    return {"count": len(routes), "routes": sorted(set(routes))}


def collect_api(g: Git, ref: str) -> dict:
    prefix = "crates/star-api-rest/src/group_api"
    modules = sorted(
        p.split("/")[-1][:-3] for p, k, _ in tree_entries(g, ref, prefix)
        if k == "blob" and p.endswith(".rs") and not p.endswith("/mod.rs")
    )
    routes: set[str] = set()
    for p, k, _ in tree_entries(g, ref, "crates/star-api-rest/src"):
        if k != "blob" or not p.endswith(".rs"):
            continue
        for m in re.finditer(r'"(/api/v[0-9][^"]*)"', show(g, ref, p)):
            routes.add(m.group(1))
    return {
        "count": len(modules),
        "modules": modules,
        "routeCount": len(routes),
        "routes": sorted(routes),
    }


def collect_cli(g: Git, ref: str) -> dict:
    main = show(g, ref, "crates/star-cli/src/main.rs")
    # 只取「名字(模块::类型)」形态的枚举变体，避开 Ok(()) / Err(e) 等表达式
    subs = re.findall(r"^\s+([A-Z][A-Za-z]*)\([a-z_][A-Za-z0-9_]*::", main, re.M)
    return {
        "count": len(set(subs)),
        "subcommands": sorted(set(subs)),
        "note": "只计 enum 变体，形如 Name(module::Type)；排除 Ok/Err 等表达式",
    }


def collect_ci(g: Git, ref: str) -> dict:
    wfs = []
    for path, kind, _ in tree_entries(g, ref, ".github/workflows"):
        if kind != "blob" or not path.endswith((".yml", ".yaml")):
            continue
        txt = show(g, ref, path)
        node = re.search(r'node-version:\s*"?(\d+)"?', txt)
        wfs.append({
            "name": path.split("/")[-1],
            "jobs": re.findall(r"^  ([a-z0-9][a-z0-9-]*):\s*$", txt, re.M),
            "node": node.group(1) if node else None,
            "advisoryCount": txt.count("continue-on-error"),
        })
    return {"count": len(wfs), "workflows": sorted(wfs, key=lambda w: w["name"])}


def collect_workspace(g: Git, ref: str) -> dict:
    txt = show(g, ref, "Cargo.toml")
    members = re.findall(r'^\s*"([^"]+)"', txt, re.M)
    return {"count": len(members), "members": members}


def collect_lang(g: Git, ref: str) -> dict:
    def n(path: str, *exts: str) -> int:
        return sum(
            1 for p, k, _ in tree_entries(g, ref, path)
            if k == "blob" and p.endswith(exts)
        )
    return {
        "rs": n("crates", ".rs"),
        "tsTsx": n("frontend/src", ".ts", ".tsx"),
        "sql": n("db", ".sql"),
        "py": n("scripts", ".py"),
        "mdRepo": n("", ".md"),
    }


# ---------------------------------------------------------------- main


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="D:/Star")
    ap.add_argument("--ref", default="origin/main")
    ap.add_argument("--out", default="data/atlas.json")
    args = ap.parse_args()

    g = Git(Path(args.repo))
    ref = args.ref
    rev = (g.run("rev-parse", "--short", ref) or "").strip()
    ts = (g.run("log", "-1", "--format=%cI", ref) or "").strip()
    if not rev:
        print(f"[atlas] ref {ref} not resolvable", file=sys.stderr)
        return 1

    data = {
        "meta": {
            "repo": "UlyssesLeoLee/Star",
            "ref": ref,
            "rev": rev,
            "refCommittedAt": ts,
            "generatedAt": datetime.now(timezone.utc).isoformat(),
            "method": "git ls-tree / grep / show <ref>；不读工作区",
            "provenance": [
                "crates:  git ls-tree -d origin/main -- crates/",
                "loc:     git grep -c -e '' origin/main -- crates",
                "tests:   git grep -c -e '#[(tokio::)?test' origin/main -- crates",
                "docs:    git ls-tree -r -l origin/main -- docs",
                "adrs:    git ls-tree -r origin/main -- docs  (adr-NNN-*)",
                "tables:  git ls-tree -r origin/main -- docs/wiki/pgwiki/20-database/_table",
                "sql:     git ls-tree -r origin/main -- db/migrations",
                "routes:  git ls-tree -r origin/main -- frontend/src/app  (*/page.tsx)",
                "api:     git ls-tree + git show origin/main:crates/star-api-rest/src/**",
            ],
        },
        "workspace": collect_workspace(g, ref),
        "crates": collect_crates(g, ref),
        "docs": collect_docs(g, ref),
        "adrs": collect_adrs(g, ref),
        "archViews": collect_arch_views(g, ref),
        "tables": collect_tables(g, ref),
        "migrations": collect_migrations(g, ref),
        "routes": collect_routes(g, ref),
        "api": collect_api(g, ref),
        "cli": collect_cli(g, ref),
        "ci": collect_ci(g, ref),
        "lang": collect_lang(g, ref),
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    c = data["crates"]
    print(
        f"[atlas] {ref}@{rev}\n"
        f"        crates={c['count']} {c['byNamespace']}\n"
        f"        loc={c['totalLoc']} rsFiles={c['totalRsFiles']} tests={c['totalTests']}\n"
        f"        docs={data['docs']['total']} {data['docs']['byType']}\n"
        f"        adrs={data['adrs']['count']} dups={len(data['adrs']['duplicates'])} "
        f"gaps={data['adrs']['gaps']}\n"
        f"        archViews={len(data['archViews']['views'])} tables={data['tables']['count']}\n"
        f"        sql={data['migrations']['count']} ckptHits={len(data['migrations']['checkpointHits'])}\n"
        f"        routes={data['routes']['count']} apiModules={data['api']['count']} "
        f"apiRoutes={data['api']['routeCount']} cli={data['cli']['count']} ci={data['ci']['count']}\n"
        f"        -> {out}",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
