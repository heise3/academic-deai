"""Regression tests for the English prose check, including exact cutoffs."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import sentence_rhythm as sr
from text_io import SourceText, W_NS, read_source


def prose(n):
    return "One" + " word" * (n - 1) + "."


def report(text, section="auto", suffix=".md", excerpts=False):
    return sr.measure(SourceText(text, suffix, "text"), section, excerpts)


class RhythmTests(unittest.TestCase):
    def test_abstract_cutoffs(self):
        for part in ("abstract", "research-in-context"):
            for n in (25, 26, 28, 29, 36):
                data = report(prose(n), part)
                self.assertEqual(bool(data["flags"]), n > 25)
                self.assertEqual(data["outside_targets"], n > 28)
                self.assertEqual(data["groups"][part]["over_28"], int(n > 28))

    def test_distribution_and_maximum_boundaries(self):
        for n in (16, 20):
            self.assertEqual(sr.summarize([n])["outside_targets"], [])
        self.assertEqual(sr.summarize([15, 21])["outside_targets"], [])
        self.assertEqual(sr.summarize([20, 20, 26])["outside_targets"], [])
        self.assertEqual(sr.summarize([20, 20, 27])["outside_targets"], ["mean"])
        self.assertEqual(sr.summarize([21])["outside_targets"], ["median"])
        self.assertEqual(sr.summarize([12])["outside_targets"], ["mean", "median"])
        a = sr.summarize([18]*23 + [31, 35])
        self.assertEqual(a["over_30_pct"], 8)
        self.assertEqual(a["outside_targets"], [])
        self.assertEqual(sr.summarize([18]*22 + [31, 35])["outside_targets"], ["over_30_share"])
        self.assertEqual(sr.summarize([18]*20 + [36])["outside_targets"], ["over_35"])
        self.assertEqual(sr.summarize([30])["over_30"], 0)

    def test_soft_limit_and_small_sample(self):
        result = report(" ".join([prose(18)]*14+[prose(31)]))
        self.assertFalse(result["outside_targets"])
        self.assertIn("5%", result["warnings"][0])
        self.assertTrue(report(prose(16))["warnings"])

    def test_statistics_abbreviations_and_breaks(self):
        line = "Dr. Stone et al. reported a 2.5% difference (95% CI, 1.0–4.0) [2, 4–6]. See Fig. 2. Why?"
        self.assertEqual(len(list(sr.sentences(line))), 3)
        self.assertEqual(report(line)["groups"]["body"]["maximum"], 11)
        self.assertEqual(len(sr.WORD.findall("U.S. adults aged 60–69 reported 1,200 follow-up visits (5·7%).")), 9)
        self.assertEqual(report("The answer was “yes.” Then we checked.")["groups"]["body"]["sentences"], 2)

    def test_structured_abstract_and_body(self):
        data = report("# Trial name\nAuthor A\n\n## Abstract\nBackground\n"+prose(18)+
                      "\n**Methods:** "+prose(24)+"\nResults\n"+prose(28)+
                      "\nConclusions: "+prose(19)+"\nKeywords: test\n## Background\n"+
                      prose(18)+"\n2. Methods\n"+prose(17)+"\n3 Results\n"+prose(19)+
                      "\n## 4. Discussion\n"+prose(20)+"\n## References\n"+prose(55))
        self.assertEqual(data["groups"]["abstract"]["sentences"], 4)
        self.assertEqual(data["groups"]["body"]["sentences"], 4)
        self.assertEqual(data["sections"]["discussion"]["mean"], 20)
        self.assertFalse(data["outside_targets"])

    def test_structured_labels_on_one_line(self):
        d = report("Abstract: Background: "+prose(22)+" Results: "+prose(28)+" Conclusions: "+prose(22))
        self.assertEqual(d["groups"]["abstract"]["mean"], 24)
        self.assertFalse(d["outside_targets"])

    def test_context_and_letter_separate(self):
        d = report("Summary\n"+prose(27)+"\nResearch in context\nEvidence before this study\n"+
                   prose(29)+"\nIntroduction\n"+prose(16)+"\nCover Letter\n"+prose(18))
        self.assertEqual(list(d["groups"]), ["abstract","research-in-context","body","cover-letter"])
        self.assertTrue(d["outside_targets"])
        self.assertFalse(d["groups"]["body"]["outside_targets"])
        self.assertEqual(d["flags"][1]["section"], "research-in-context")

    def test_runs_locations_and_privacy(self):
        text = "Introduction\n" + " ".join([prose(8)]*3) + "\n\n" + prose(26) + " " + prose(27)
        d = report(text)
        self.assertEqual([x["reasons"][0] for x in d["flags"]], ["short_run"]*3 + ["long_run"]*2)
        self.assertNotIn("One word", json.dumps(d))
        item = report(text, excerpts=True)["flags"][-1]
        self.assertEqual((item["paragraph"], item["sentence"], item["words"]), (2, 2, 27))
        self.assertEqual(len(item["opening"].split()), 10)
        self.assertFalse(report(prose(26)+"\n\n"+prose(26))["flags"])
        self.assertIn("nested_parentheses",report("We measured scores (age (years) and sex).")["flags"][0]["reasons"])

    def test_embedded_abstract_and_nonprose(self):
        d = report("摘要\n这里是中文。\nAbstract: "+prose(27)+"\n\n| A | B |\n\n```py\n"+prose(46)+
                   "\n```\n\nFigure 2. "+prose(50)+"\n\n讨论\n中文主体包含 English。")
        self.assertEqual(d["groups"]["abstract"]["sentences"], 1)
        self.assertEqual(d["groups"]["abstract"]["maximum"], 27)

    def test_latex(self):
        text = r"\begin{abstract}"+prose(26)+r"\end{abstract}\section{Introduction}"+prose(18)+r"\begin{thebibliography}"+prose(55)
        d = report(text, suffix=".tex")
        self.assertEqual(d["sections"]["abstract"]["maximum"], 26)
        self.assertEqual(d["sections"]["introduction"]["maximum"], 18)

    def test_docx_excludes_caption_table_and_references(self):
        def p(t):
            return f"<w:p><w:r><w:t>{t}</w:t></w:r></w:p>"
        xml = (f'<w:document xmlns:w="{W_NS}"><w:body>'+p("Abstract")+p(prose(25))+
               p("1 Introduction")+p(prose(18))+p("Figure 1. "+prose(48))+
               "<w:tbl><w:tr><w:tc>"+p(prose(51))+"</w:tc></w:tr></w:tbl>"+
               p("Discussion")+p(prose(16))+p("References")+p(prose(55))+"</w:body></w:document>")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"draft.docx"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("word/document.xml", xml)
            d = sr.measure(read_source(str(path)))
        self.assertEqual(d["groups"]["body"]["sentences"], 2)
        self.assertEqual(d["sections"]["abstract"]["maximum"], 25)
        self.assertFalse(d["outside_targets"])

    def test_cli(self):
        for text, args, status in [(prose(29), [], 0),(prose(29), ["--strict"], 1),
                                   (prose(28), ["--strict"], 0),("只有中文。", [], 2)]:
            cmd = [sys.executable, "-B", str(ROOT/"scripts/sentence_rhythm.py"),
                   "--section", "abstract", "--format", "json", *args]
            p = subprocess.run(cmd, input=text, capture_output=True, text=True)
            self.assertEqual(p.returncode, status, p.stderr)
            if status == 2:
                self.assertIn("No English prose", p.stderr)
            else:
                self.assertEqual(json.loads(p.stdout)["outside_targets"], text == prose(29))

    def test_worked_example(self):
        for name, maxima, outside in [("source",[52,57,47],True),("revised",[19,19,23],False)]:
            src = read_source(str(ROOT/"examples"/"english-rhythm"/(name+".md")))
            d = sr.measure(src)
            self.assertEqual([s["maximum"] for s in d["sections"].values()], maxima)
            self.assertEqual(d["outside_targets"], outside)
