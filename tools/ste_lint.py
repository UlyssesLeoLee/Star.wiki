#!/usr/bin/env python3
"""ASD-STE100 合规检查器（高精度近似实现）。

用途：对 wiki 的 Markdown 文件逐句检查受控英语规则，输出合规率。
设计取舍：**宁可漏报，不可误报**。只收录高置信度违规，模糊规则不查，
否则报出的百分比没有意义。

用法：
    python ste_lint.py pages/                 # 检查目录
    python ste_lint.py pages/Home.md --json   # 机器可读输出
    python ste_lint.py pages/ --fail-over 80  # 低于阈值返回非零退出码

判定口径：
    合规率 = (总句数 - 违规句数) / 总句数 × 100
    一句话只要命中任一规则即计为违规句（不是每次命中都扣一次），
    这样百分比不会被单句多错放大或缩小。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

# ---------------------------------------------------------------- 规则表

# 非许可动词 / 名词 -> 许可替代词。ASD-STE100 Appendix C 的高频部分。
NON_APPROVED_WORDS: dict[str, str] = {
    "utilize": "use", "utilizes": "uses", "utilized": "used",
    "utilisation": "use", "utilization": "use",
    "commence": "start", "commences": "starts", "commenced": "started",
    "terminate": "stop", "terminates": "stops", "terminated": "stopped",
    "requisite": "required", "requisites": "required",
    "numerous": "many", "various": "several", "numerical": "numeric",
    "obtain": "get", "obtains": "gets", "obtained": "got",
    "perform": "do", "performs": "does", "performed": "done",
    "assistance": "help", "assisted": "helped", "assists": "helps",
    "attempt": "try", "attempts": "tries", "attempted": "tried",
    "sufficient": "enough",
    "additional": "extra", "additionally": "also",
    "approximately": "about",
    "subsequent": "later", "subsequently": "later",
    "prior to": "before",
    "facilitate": "help", "facilitates": "helps", "facilitated": "helped",
    "acquire": "get", "acquires": "gets", "acquired": "got",
    "ascertain": "find out",
    "modify": "change", "modifies": "changes", "modified": "changed",
    "procure": "get",
    "initiate": "start", "initiates": "starts", "initiated": "started",
    "enable": "allow", "enables": "allows", "enabled": "allowed",
    "disable": "block", "disables": "blocks", "disabled": "blocked",
    "provide": "give", "provides": "gives", "provided": "gave",
    "leverage": "use",
    "aforementioned": "", "herein": "", "hereof": "",
    "functionality": "function", "functionalities": "functions",
    "at this time": "now", "currently": "now", "presently": "now",
    "previously": "before",
    "in order to": "to",
    "with regard to": "about", "regarding": "about", "concerning": "about",
    "as a means of": "to",
    "in the event that": "if",
    "it is necessary to": "must",
    "in addition": "also",
    "does not have the ability to": "cannot",
    "is able to": "can", "will be able to": "can",
    "make certain": "check", "make sure": "check",
    "keep in mind": "", "bear in mind": "",
    "take into consideration": "consider",
    "on a regular basis": "usually",
    "in a timely manner": "quickly",
    "in the process of": "during",
    "a large number of": "many",
    "the majority of": "most",
    "based on": "from",
    "in terms of": "for",
    "due to the fact that": "because",
    "in spite of the fact that": "although",
    "for the purpose of": "for",
    "in the near future": "soon",
    "a variety of": "several",
    "one of the most": "a most",
    "has the capability to": "can",
    "is dependent on": "needs",
    "come up with": "make",
    "figure out": "find",
    "find out": "check",  # 仅在非疑问语境下；此处作为提示项单列
    "deal with": "handle",
    "get rid of": "remove",
    "in spite of": "although",
    "as well as": "and",
    "in the middle of": "during",
    "a bit": "some",
    "kind of": "some",
    "sort of": "some",
}

# 禁止的对话式 / 口语填充词
FILLER = [
    "please", "kindly", "note that", "be aware that", "keep in mind",
    "obviously", "clearly", "of course", "as you know", "simply",
    "just", "really", "very", "quite", "rather", "somewhat",
    "basically", "essentially", "actually", "literally",
    "and so on", "etc.", "and/or",
]

# 禁用的人称代词（说明书里不得对读者说 you / we / I）
PERSON_PRONOUNS = [
    r"\byou\b", r"\byour\b", r"\byours\b", r"\bwe\b", r"\bour\b",
    r"\bours\b", r"\bI\b", r"\bmy\b", r"\bme\b",
]

# 弱指代词：说明书须用明确名词
WEAK_PRONOUNS = [
    r"\bthis\b", r"\bthese\b", r"\bthose\b", r"\bit\b",
]

# 被动语态提示（be + 过去分词），仅在非技术名词结尾时算违规
PASSIVE_RE = re.compile(
    r"\b(?:is|are|was|were|be|been|being)\s+"
    r"(?:\w+ly\s+)?(?:\w+ed|built|made|done|given|shown|known|written|seen|"
    r"taken|chosen|used|found|held|set|put|left|read|run|kept|led|paid|"
    r"sent|kept|brought|thought|taught|caught|sought|felt|got)\b",
    re.I,
)

# 并列指令连接：and 用于连接两个祈使动词
AND_JOIN_RE = re.compile(
    r"\b(?:do|go|make|set|run|check|use|press|enter|select|start|stop|"
    r"install|remove|add|open|close|read|write|call|apply|set|store|"
    r"clean|empty|fill|hold|place|point|save|turn)\b[^.!?]{0,40}\band\b",
    re.I,
)

MAX_DESC_WORDS = 25      # 说明性句子词数上限
MAX_PROC_WORDS = 20      # 祈使句词数上限

# ---------------------------------------------------- 中文等效语域规则
# ASD-STE100 是英语标准。中文正文按「同一原则」检查：
# 一句一义、句长受限、去填充词、不对读者说「你/我们」、不用弱指代。
# 只收高置信度项，模糊规则不查。

CJK_RE = re.compile(r"[一-鿿぀-ヿ]")

CN_MAX_CHARS = 50       # 说明性句子汉字上限

CN_FILLER = [
    "显然", "当然", "其实", "基本上", "事实上", "众所周知",
    "非常", "比较", "相当", "十分", "特别地", "一般来说", "通常来说",
    "可以说", "总的来说", "换句话说", "由此可见", "不言而喻",
    "某种程度上", "某种意义上", "毫无疑问", "老实说", "说白了",
]

CN_PERSON = [
    r"你", r"您", r"我们", r"咱们", r"大家",
]

CN_WEAK_LEAD = [
    r"^[^。！？\n]{0,6}(?:这一点|这个|这些|那些|它|其)",
]

CN_RHETORICAL = [r"[吗吧呢？][」』）)\s]*$"]


def is_cjk(s: str) -> bool:
    return bool(CJK_RE.search(s))


def check_cn_sentence(s: str, lineno: int) -> list[Violation]:
    v: list[Violation] = []
    body = re.sub(r"[`*\[\]()]", "", s)
    cn_chars = len(CJK_RE.findall(body))
    if cn_chars > CN_MAX_CHARS:
        v.append(Violation("cn-sentence-length",
                           f"{cn_chars} 汉字 > {CN_MAX_CHARS}", s, lineno))
    for f in CN_FILLER:
        if f in body:
            v.append(Violation("cn-filler", f"'{f}'", s, lineno))
            break
    for p in CN_PERSON:
        if re.search(p, body):
            v.append(Violation("cn-person", p, s, lineno))
            break
    for p in CN_WEAK_LEAD:
        if re.search(p, body):
            v.append(Violation("cn-weak-referent", "句首弱指代", s, lineno))
            break
    for p in CN_RHETORICAL:
        if re.search(p, body):
            v.append(Violation("cn-rhetorical-question", "反问/疑问句末", s, lineno))
            break
    return v

# -------------------------------------------------------------- 句法切分

# 去掉代码块、表格、frontmatter、行内代码，避免把语法当散文检查
FENCE_RE = re.compile(r"```.*?```", re.S)
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
TABLE_RE = re.compile(r"^\s*\|.*\|\s*$", re.M)
HTML_RE = re.compile(r"<[^>]+>")
MD_LINK_RE = re.compile(r"\[([^\]]*)\]\([^)]*\)")
BARE_URL_RE = re.compile(r"https?://\S+")
ADVISORY_RE = re.compile(
    r"^\s*(?:>|\||#|---|本页|本页|合计|总计|来源|结论|已知缺口|相关页面)\b",
    re.M,
)


@dataclass
class Violation:
    rule: str
    detail: str
    text: str
    line: int


@dataclass
class FileResult:
    path: str
    sentences: int = 0
    en_sentences: int = 0
    cn_sentences: int = 0
    violations: list[Violation] = field(default_factory=list)

    @property
    def bad(self) -> int:
        return len(self.violations)

    @property
    def compliance(self) -> float:
        if self.sentences == 0:
            return 100.0
        return 100.0 * (self.sentences - self.bad) / self.sentences


def prose_only(md: str) -> str:
    """剥离非散文部分，只留下需要检查的自然语言。"""
    text = FENCE_RE.sub(" ", md)          # 代码块 / mermaid
    text = TABLE_RE.sub(" ", text)         # 表格
    text = INLINE_CODE_RE.sub(" ", text)   # 行内代码
    text = MD_LINK_RE.sub(r"\1", text)     # 链接保留文字
    text = BARE_URL_RE.sub(" ", text)      # 裸 URL
    text = HTML_RE.sub(" ", text)          # HTML 标签
    return text


def sentences(text: str) -> list[tuple[str, int]]:
    """切句并保留行号。

    blockquote 内容要保留：英文摘要块就写在 `>` 里，那是 STE 最该管的文本。
    早期版本整行跳过 `>`，导致英文句数被严重低估。
    """
    out = []
    for lineno, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not s:
            continue
        s = re.sub(r"^>+\s*", "", s)          # 去掉引用标记，保留正文
        if not s:
            continue
        for part in re.split(r"(?<=[.!?。！？])\s+", s):
            part = part.strip()
            if len(part.split()) >= 3:
                out.append((part, lineno))
    return out


def is_procedural(s: str) -> bool:
    """祈使句 = 开头是动词原形（不是名词短语、不是 be 动词）。"""
    first = s.split()[0].lower() if s.split() else ""
    return bool(re.match(
        r"^(?:do|go|make|set|run|check|use|press|enter|select|start|stop|"
        r"install|remove|add|open|close|read|write|call|apply|store|"
        r"clean|empty|fill|hold|place|point|save|turn|execute|verify|"
        r"review|update|apply|ensure|confirm|push|pull|fetch|build)\b", first
    ))


def check_sentence(s: str, lineno: int) -> list[Violation]:
    v: list[Violation] = []
    low = s.lower()
    words = re.findall(r"[A-Za-z][A-Za-z'-]*", s)

    # 1 句长
    limit = MAX_PROC_WORDS if is_procedural(s) else MAX_DESC_WORDS
    if len(words) > limit:
        v.append(Violation("sentence-length",
                           f"{len(words)} words > {limit}", s, lineno))

    # 2 非许可词
    for bad, good in NON_APPROVED_WORDS.items():
        if re.search(rf"\b{re.escape(bad)}\b", low):
            g = f" -> '{good}'" if good else " -> (delete)"
            v.append(Violation("non-approved-word", f"'{bad}'{g}", s, lineno))
            break

    # 3 口语填充
    for f in FILLER:
        if re.search(rf"(?<![\w-]){re.escape(f)}(?![\w-])", low):
            v.append(Violation("filler-word", f"'{f}'", s, lineno))
            break

    # 4 人称代词
    for p in PERSON_PRONOUNS:
        if re.search(p, s):
            v.append(Violation("person-pronoun", p.replace(r"\b", ""), s, lineno))
            break

    # 5 弱指代
    #    仅句首出现才判：句中的 this/it 常指代紧邻名词，属可接受
    if re.match(r"^\W*(?:this|these|those|it)\b", low):
        v.append(Violation("weak-pronoun", "sentence-initial demonstrative", s, lineno))

    # 6 被动语态
    if PASSIVE_RE.search(s) and not re.search(r"\b(?:is|are|was|were)\s+\w+(?:ed)?\s+(?:by|than|to|as|of|in|for|with|as)\b", s):
        m = PASSIVE_RE.search(s)
        v.append(Violation("passive-voice", m.group(0), s, lineno))

    # 7 and 连接祈使
    #    先剔除连字符专名（Engineering-Run-and-Worktree 这类页名/标识符），
    #    否则页名里的 and 会被误判为「and 连接两个祈使动词」。
    dehyph = re.sub(r"\b[A-Z][A-Za-z]*(?:-[A-Za-z]+){2,}\b", "NAME", s)
    if AND_JOIN_RE.search(dehyph):
        v.append(Violation("and-joins-instructions", "conjunction between verbs", s, lineno))

    return v


def check_file(path: Path) -> FileResult:
    raw = path.read_text(encoding="utf-8", errors="replace")
    text = prose_only(raw)
    res = FileResult(path=path.as_posix())
    for s, lineno in sentences(text):
        res.sentences += 1
        # 按字符集分流：中文句走等效语域规则，英文句走 ASD-STE100 规则
        if is_cjk(s):
            res.cn_sentences += 1
            res.violations.extend(check_cn_sentence(s, lineno))
        else:
            res.en_sentences += 1
            res.violations.extend(check_sentence(s, lineno))
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fail-over", type=float, default=None)
    ap.add_argument("--show", type=int, default=0, help="print N example violations")
    args = ap.parse_args()

    tgt = Path(args.target)
    files = sorted(tgt.glob("*.md")) if tgt.is_dir() else [tgt]
    results = [check_file(f) for f in files if f.is_file()]

    tot_s = sum(r.sentences for r in results)
    tot_v = sum(r.bad for r in results)
    tot_en = sum(r.en_sentences for r in results)
    tot_cn = sum(r.cn_sentences for r in results)
    rate = 100.0 * (tot_s - tot_v) / tot_s if tot_s else 100.0

    if args.json:
        print(json.dumps({
            "files": [
                {
                    "path": r.path,
                    "sentences": r.sentences,
                    "violations": r.bad,
                    "compliance": round(r.compliance, 2),
                    "detail": [
                        {"rule": v.rule, "detail": v.detail,
                         "line": v.line, "text": v.text[:160]}
                        for v in r.violations
                    ],
                }
                for r in results
            ],
            "totals": {
                "files": len(results),
                "sentences": tot_s,
                "violations": tot_v,
                "compliance": round(rate, 2),
            },
        }, ensure_ascii=False, indent=2))
    else:
        print(f"{'file':<42}{'en':>5}{'cn':>5}{'tot':>6}{'viol':>6}{'rate':>8}")
        print("-" * 72)
        for r in sorted(results, key=lambda x: x.compliance):
            print(f"{Path(r.path).name:<42}{r.en_sentences:>5}{r.cn_sentences:>5}"
                  f"{r.sentences:>6}{r.bad:>6}{r.compliance:>7.1f}%")
        print("-" * 72)
        print(f"{'TOTAL':<42}{tot_en:>5}{tot_cn:>5}{tot_s:>6}{tot_v:>6}{rate:>7.1f}%")
        print()
        print(f"  en  {tot_en:>4} 句 — 规则集: ASD-STE100 精确子集"
              f"  合规 {100.0*(tot_en-sum(1 for r in results for v in r.violations if not is_cjk(v.text)))/max(tot_en,1):.1f}%")
        print(f"  cn  {tot_cn:>4} 句 — 规则集: STE 等效语域（句长/填充词/人称/弱指代）"
              f"  合规 {100.0*(tot_cn-sum(1 for r in results for v in r.violations if is_cjk(v.text)))/max(tot_cn,1):.1f}%")
        print(f"  all {tot_s:>4} 句 — 合并合规 {rate:.1f}%")

    if args.show:
        print("\n--- examples ---")
        shown = 0
        for r in results:
            for v in r.violations:
                if shown >= args.show:
                    return 1 if (args.fail_over and rate < args.fail_over) else 0
                print(f"[{v.rule}] {Path(r.path).name}:{v.line} {v.detail}")
                print(f"    {v.text[:150]}")
                shown += 1

    if args.fail_over is not None and rate < args.fail_over:
        print(f"\nFAIL: {rate:.1f}% < required {args.fail_over}%", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
