# Writing English that carries the argument

A useful short sentence gives readers a foothold. A longer sentence can show how two estimates differ or why an exception matters. Decide what the reader must understand before choosing where to stop.

## Read for the target journal

Before drafting, verify current instructions for the article type, including required headings, limits and reporting details. For a named journal, read 3–5 comparable full articles published in the preceding six months. Use an authorized local collection, the journal or an accessible full-text archive. Keep a brief working record of the titles, dates and links. Never send private prose to a search service.

Compare the same sections across papers. Where do authors state the uncertainty? How soon do they name the comparison group? Do they present absolute risks before relative estimates? Does the Discussion first give a number or interpret it? Notice when one short sentence brings a long paragraph into focus. Adopt patterns that suit this study. Preserve the author's terminology and voice.

If the sample is sparse, document the shortfall, then use the closest accessible examples. With no target, use the requested discipline and genre. Do not invent journal requirements or borrow another paper's language, data or claims.

## Edit for meaning

**Abstract.** Focus the opening on the question the data can answer. In a structured abstract, let each heading do its work. Avoid repeating “the objective of this study” beneath Objective. Separate the population and design from the principal estimate. State whose outcome changed, relative to whom and over what period. Keep each effect, scale and interval together. If a sentence contains several outcomes, give the main comparison room first. Retain required results and uncertainty within the word budget.

**Introduction.** Name the practice, observation or estimate at issue. Put the relevant evidence beside its citation. Explain why that evidence still permits two interpretations or leaves a particular comparison open. Let the last sentence specify what the study asks. A reader should be able to anticipate the main comparison before reading the Methods.

**Discussion.** Answer that question in ordinary terms. Use a number again if it changes the interpretation. When studies disagree, identify a concrete difference in measurement, population or timing and indicate whether it could explain the discrepancy. Separate observations from possible mechanisms. Explain how a limitation affects this estimate. If its direction is unknown, leave it open.

**Research in Context and cover letters.** Follow the journal's actual headings. Distinguish what earlier evidence showed, what changed here and what that permits readers to conclude. In a letter, state the reason for editorial interest before giving technical details. Keep submission declarations intact.

## Decide where to split or join

1. Find the grammatical subject and finite verb. Move a long eligibility clause or method description into a separate sentence when it delays the comparison. Keep conditions that determine who enters the denominator explicit.
2. Mark the point where the reader moves from a result to a possible explanation. Start there. Replace a vague “this” with the specific difference or observation.
3. Keep both sides of a comparison in one sentence when splitting would obscure the reference group. Preserve a short dependent clause when it explains why the conclusion is uncertain.
4. Read the paragraph aloud. If three short statements repeat the same subject, connect the ones that express a single relation. Avoid a fixed long–short pattern. Check that adjacent paragraphs do different work.
5. Compare the revised text with the source. A shared “may” or “only” can disappear when clauses separate. Restore its intended scope. Check each citation again, particularly after moving a clause.

For example, “Only 18 events occurred. The interval was wide. A modest difference remained possible.” can become “With only 18 events, the confidence interval remained wide enough to include a modest difference.” Preserve the actual interval if the source reports it.

See the [worked three-section example](../examples/english-rhythm/README.md) for a numerical contrast and two competing explanations.

## Measure the final text

Run from the skill directory. For a full paper, check section detection first. For a heading-free excerpt, supply the section explicitly.

```sh
python3 scripts/sentence_rhythm.py manuscript.docx --strict
python3 scripts/sentence_rhythm.py abstract.txt --section abstract --excerpts
python3 scripts/sentence_rhythm.py letter.md --section cover-letter --format json --strict
```

| Scope | Project editing targets |
|---|---|
| Body, including Introduction and Discussion | Mean 16–22 words, median 16–20. Aim for at most 5% over 30 words, with an 8% ceiling. Avoid sentences over 35. |
| Cover letter | Apply the body targets independently. Exclude addresses, greeting, signature and boilerplate by supplying the letter prose alone. |
| Abstract and Research in Context | Aim for 25 words or fewer per sentence. Review 26–28. Revise anything longer. |

These defaults describe the project's preferred clarity and pace. Actual journals differ. Follow explicit user constraints and required formats. If a protected quotation or required wording prevents compliance, preserve it and state the exception. When a small sample misses a target, inspect the actual sentences. Do not add filler, remove an estimate or change punctuation to improve a statistic.

- The report gives group totals and section details. Strict mode uses pooled body prose, the letter, the abstract and Research in Context as separate groups. Exit 1 means a group missed a target, 2 means input or extraction failed. Short samples still count. Without strict mode, inspect the report even on exit 0.
- Flags show the extracted prose paragraph and sentence, counting from one. Two consecutive sentences above 25 words, three below 10, or nested parentheses prompt review. These signals alone do not fail strict mode. Use `--excerpts` only when the first ten words may be displayed locally.
- Words include alphanumeric terms, decimals, numeric ranges and hyphenated compounds. Numeric bracket citations are excluded. English prose is estimated heuristically. Lines that read like headings, table rows, captions, and text after a reference heading may be excluded. Sentences containing Chinese characters are skipped. Verify ambiguous abbreviations, inline labels, superscripts, equations and mixed-language passages manually.
- In a structured abstract, Methods and Results may be labels. Check boundaries in unusual formats and run isolated sections if needed. Supply an editable text extract for complex layouts. PDF requires Poppler. The tool reads files locally and does not edit them.
- Rerun after changing the prose. If no interpreter is available, inspect the sentences manually and identify any unmeasured requirement. A passing count cannot establish scientific accuracy or readability.
