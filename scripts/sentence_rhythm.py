#!/usr/bin/env python3
"""Measure English prose by section. Local editorial checks only, with no rewriting."""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from itertools import groupby

from style_metrics import clean_latex
from text_io import SourceText, read_source

COMPACT = {"abstract", "research-in-context"}
HEADINGS = {
    "abstract": "abstract", "summary": "abstract", "research in context": "research-in-context",
    "introduction": "introduction", "background": "introduction",
    "methods": "methods", "materials and methods": "methods", "patients and methods": "methods",
    "results": "results", "results and discussion": "discussion",
    "discussion": "discussion", "discussion and conclusions": "discussion",
    "conclusion": "conclusion", "conclusions": "conclusion", "cover letter": "cover-letter",
}
SECTIONS = ["auto", "body", *dict.fromkeys(HEADINGS.values())]
LABELS = (
    "importance|objective[s]?|aim[s]?|background|purpose|design,? setting,? and participants|"
    "setting|participants|design|exposures?|interventions?|main outcomes? and measures|"
    "methods|results|findings|interpretation|conclusions?(?: and relevance)?|"
    "evidence before this study|added value of this study|implications of all the available evidence"
)
LABEL = re.compile(rf"^(?:{LABELS})(?:\s*[:：]\s*|$)", re.I)
FRONT = re.compile(r"^(?:key ?words?|key points|abbreviations|funding|registration)(?:\s*[:：]|$)", re.I)
END = re.compile(
    r"^(?:references?|bibliography|works cited|acknowledg[e]?ments?|declarations|"
    r"author contributions|data availability(?: statement)?|supplementary (?:material|information))[:：]?$", re.I
)
# Hyphenated terms, decimals and numeric ranges each count as one. A spaced dash is punctuation.
WORD = re.compile(r"(?:[A-Za-z]\.){2,}|[A-Za-z0-9]+(?:[.,·]\d+|['’‐‑-][A-Za-z0-9]+|(?<=\d)–\d+)*")
CITE = re.compile(r"\[\s*\d+(?:\s*[,;–—-]\s*\d+)*\s*\]")
ABBR = re.compile(
    r"\b(?:e\.g|i\.e|et al|figs?|eqs?|refs?|dr|prof|mr|mrs|ms|vs|nos?|cf|approx)\.$", re.I
)
BOUNDARY = re.compile(r"""[.!?]+[)"'’”\]]*(?=\s+|$)""")
NUMBERING = re.compile(r"^\d+(?:\.\d+)*[.)]?\s+")
CAPTION = re.compile(r"^(?:fig(?:ure)?\.?|table)\s+S?\d+[.:](?:\s|$)", re.I)


def sentences(paragraph: str):
    """Split at terminal punctuation, retaining decimals and common medical abbreviations."""
    text = " ".join(CITE.sub(" ", paragraph).split())
    text = re.sub(r" +([.,!?])", r"\1", text)
    start = 0
    for m in BOUNDARY.finditer(text):
        end = m.end()
        if m.group() == "." and end < len(text):
            left = text[max(start, end - 24):end]
            if ABBR.search(left) or re.search(r"\b(?:[A-Z]\.){2,}$", left):
                continue
        yield text[start:end].strip()
        start = end
    if text[start:].strip():
        yield text[start:].strip()


def lines(source: SourceText):
    """Keep heading boundaries while discarding non-prose blocks."""
    if source.blocks:
        for block in source.blocks:
            if block.kind == "reference":
                break
            if block.kind not in {"caption", "table_row"}:
                for line in block.text.splitlines():
                    yield line.strip(), block.kind == "heading"
            yield "", False
        return
    text = source.text
    if source.suffix == ".tex":
        text = text.replace(r"\begin{abstract}", "\nAbstract\n")
        text = re.sub(r"\\begin\{(?:thebibliography|references)\}.*", "", text, flags=re.S)
        text = clean_latex(text)
    text = re.sub(r"(?ms)^\s*(```|~~~).*?^\s*\1\s*$", "\n", text)
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("|") or CAPTION.match(line):
            yield "", False
            continue
        line = re.sub(r"!?\[([^\]]+)\]\([^)]*\)", r"\1", line)
        line = line.replace("**", "").replace("__", "")
        yield re.sub(r"^#{1,6}\s+", "", line), line.startswith("#")


def paragraphs(source: SourceText, mode: str):
    """Explicit mode labels an isolated extract. Auto mode follows manuscript headings."""
    current = "body" if mode == "auto" else mode
    buffer = []
    items = list(lines(source))
    if mode == "auto":
        # Omit title, author list and affiliations before a labelled abstract.
        for idx, (line, _) in enumerate(items):
            if re.match(r"^(abstract|summary)(?:$|\s*[:：])", line, re.I):
                items = items[idx:]
                break
            if NUMBERING.sub("", line).lower() in HEADINGS:
                break
    abstract_closed = False
    for line, heading in items:
        key = NUMBERING.sub("", line).strip().rstrip(":：").lower()
        name = HEADINGS.get(key)
        inline = re.match(r"^(abstract|summary|research in context|introduction|discussion|cover letter)\s*[:：]\s*(.+)", line, re.I)
        if inline:
            name = HEADINGS[inline[1].lower()]
        # A structured abstract can have standalone Methods, Results and Conclusions labels.
        label = LABEL.match(line) if current in COMPACT else None
        if current == "research-in-context" and name:
            label = None
        if label and name and abstract_closed:
            label = None
        if label:
            name = None
            if re.match(r"^(conclusions?|interpretation)\b", line, re.I):
                abstract_closed = True
        end = END.fullmatch(key)
        skip = FRONT.match(line)
        if skip and current == "abstract":
            abstract_closed = True
        if not line or heading or name or label or end or skip:
            if buffer:
                yield current, " ".join(buffer)
                buffer = []
            if end:
                return
            if name and mode == "auto":
                current = name
                abstract_closed = False
            if inline:
                line = inline[2]
            elif label:
                line = line[label.end():]
            else:
                continue
        if current in COMPACT:
            if re.search(r"\b(?:conclusions?(?: and relevance)?|interpretation)[:：]", line, re.I):
                abstract_closed = True
            line = LABEL.sub("", line, count=1)
            line = re.sub(rf"(?<=[.?!])\s+(?:{LABELS})[:：]\s+", " ", line, flags=re.I)
        if line:
            buffer.append(line)
    if buffer:
        yield current, " ".join(buffer)


def summarize(lengths: list[int], compact: bool = False):
    n = len(lengths)
    mean, median = statistics.fmean(lengths), statistics.median(lengths)
    long = sum(w > 30 for w in lengths)
    issues = []
    if max(lengths) > (28 if compact else 35):
        issues.append("over_28" if compact else "over_35")
    if not compact:
        if 100 * long > 8 * n:
            issues.append("over_30_share")
        if not 16 <= mean <= 22:
            issues.append("mean")
        if not 16 <= median <= 20:
            issues.append("median")
    return dict(sentences=n, mean=round(mean, 2), median=median, maximum=max(lengths),
                over_30=long, over_30_pct=round(100 * long / n, 2),
                over_35=sum(w > 35 for w in lengths), over_28=sum(w > 28 for w in lengths),
                outside_targets=issues)


def measure(source: SourceText, section: str = "auto", excerpts: bool = False):
    lengths, groups, flags = {}, {}, []
    for p, (part, paragraph) in enumerate(paragraphs(source, section), 1):
        group = part if part in COMPACT or part == "cover-letter" else "body"
        rows = []
        for i, sentence in enumerate(sentences(paragraph), 1):
            if not re.search("[a-zA-Z]", sentence) or re.search("[\u3400-\u9fff]", sentence):
                continue
            words = len(WORD.findall(sentence))
            lengths.setdefault(part, []).append(words)
            groups.setdefault(group, []).append(words)
            reasons = []
            if part in COMPACT and words > 25:
                reasons.append("over_28" if words > 28 else "review_26_to_28")
            elif words > 30:
                reasons.append("over_35" if words > 35 else "over_30")
            if re.search(r"\([^()]*\(", sentence):
                reasons.append("nested_parentheses")
            row = dict(section=part, paragraph=p, sentence=i, words=words, reasons=reasons)
            if excerpts:
                row["opening"] = " ".join(sentence.split()[:10])
            rows.append(row)
        for key, run in groupby(rows, lambda r: "short" if r["words"] < 10 else
                                "long" if r["words"] > 25 else "other"):
            run = list(run)
            if (key == "short" and len(run) >= 3) or (key == "long" and len(run) >= 2):
                for row in run:
                    row["reasons"].append(key + "_run")
        flags.extend(row for row in rows if row["reasons"])
    if not groups:
        raise ValueError("No English prose found. Check the extraction or select an English passage.")
    totals = {k: summarize(v, k in COMPACT) for k, v in groups.items()}
    warnings = list(source.warnings)
    for group, v in totals.items():
        if group not in COMPACT:
            if 5 * v["sentences"] < 100 * v["over_30"] <= 8 * v["sentences"]:
                warnings.append(f"{group} exceeds the preferred 5% of sentences over 30 words.")
            if v["sentences"] < 10:
                warnings.append(f"{group} has fewer than ten sentences. Review the actual sentences before acting on averages.")
    return {
        "groups": totals,
        "sections": {k: summarize(v, k in COMPACT) for k, v in lengths.items()},
        "flags": flags,
        "outside_targets": any(v["outside_targets"] for v in totals.values()),
        "warnings": warnings,
    }


def render(report):
    print("English sentence length (words) | editorial targets")
    for level in ("groups", "sections"):
        if level == "sections" and report[level] == report["groups"]:
            continue
        print(level.upper())
        for name, v in report[level].items():
            print(f"{name}  n={v['sentences']}  mean={v['mean']}  median={v['median']}  "
                  f"max={v['maximum']}  >28={v['over_28']}  >30={v['over_30']} "
                  f"({v['over_30_pct']}%)  >35={v['over_35']}  "
                  f"outside={','.join(v['outside_targets']) or 'none'}")
    for f in report["flags"]:
        print(f"{f['section']} P{f['paragraph']}.S{f['sentence']}  {f['words']} words  "
              f"{','.join(f['reasons'])}  {f.get('opening', '')}".rstrip())
    for warning in report["warnings"]:
        print(warning)
    print("Check the comparison, estimates, citations and qualifications in context.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", default="-", help="Local manuscript or - for stdin")
    parser.add_argument("--section", choices=SECTIONS, default="auto", help="Use a named section for an isolated passage")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    parser.add_argument("--excerpts", action="store_true", help="Include the first ten words of flagged sentences")
    parser.add_argument("--strict", action="store_true", help="Exit 1 outside group targets, including for short extracts")
    args = parser.parse_args(argv)
    try:
        report = measure(read_source(args.path), args.section, args.excerpts)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        render(report)
    return int(args.strict and report["outside_targets"])


if __name__ == "__main__":
    raise SystemExit(main())
