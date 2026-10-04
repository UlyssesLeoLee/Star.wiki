#!/usr/bin/env python3
"""把 atlas.json 压成写页面用的紧凑摘要。只读，不改数据。"""
import json
import sys
from pathlib import Path

d = json.loads(Path(sys.argv[1] if len(sys.argv) > 1 else "data/atlas.json").read_text(encoding="utf-8"))
c = d["crates"]["crates"]

print("=== TOP12 LOC ===")
for x in sorted(c, key=lambda y: -y["loc"])[:12]:
    print(f"{x['name']:<28} loc={x['loc']:>7} files={x['rsFiles']:>3} tests={x['tests']:>4} {x['namespace']}")

print("\n=== TOP10 TESTS ===")
for x in sorted(c, key=lambda y: -y["tests"])[:10]:
    print(f"{x['name']:<28} tests={x['tests']:>4} loc={x['loc']:>7}")

print("\n=== crates with 0 tests ===", sum(1 for x in c if x["tests"] == 0))
print("=== other-namespace crates ===")
for x in sorted(c, key=lambda y: y["name"]):
    if x["namespace"] == "other":
        print(f"  {x['name']:<28} loc={x['loc']:>6}")

print("\n=== archViews ===", len(d["archViews"]["views"]))
for v in d["archViews"]["views"]:
    print("  ", v)

print("\n=== adr ===")
print("files:", d["adrs"]["count"], "range:", d["adrs"]["range"])
print("dups:", [(x["num"], x["files"]) for x in d["adrs"]["duplicates"]])
print("gaps:", d["adrs"]["gaps"])

print("\n=== table schemas ===", d["tables"]["count"])
for k, v in d["tables"]["schemas"].items():
    print(f"  {k:<20} {v}")

print("\n=== docs byType ===", d["docs"]["byType"])
print("=== docs top dirs ===")
for x in d["docs"]["byDir"][:18]:
    print(f"  {x['dir']:<46} {x['count']}")

print("\n=== ci ===", d["ci"]["count"])
for w in d["ci"]["workflows"]:
    print(f"  {w['name']:<38} jobs={len(w['jobs'])} node={w['node']} adv={w['advisoryCount']}")

print("\n=== api modules ===", d["api"]["count"], "routes:", d["api"]["routeCount"])
print("  ", ", ".join(d["api"]["modules"]))
print("\n=== cli ===", d["cli"]["count"], d["cli"]["subcommands"])
print("\n=== routes ===", d["routes"]["count"])
for r in d["routes"]["routes"]:
    print("  ", r)
print("\n=== workspace members ===", d["workspace"]["count"])
print("=== lang ===", d["lang"])
print("=== migrations ===", d["migrations"]["count"], "ckpt:", d["migrations"]["checkpointHits"])
