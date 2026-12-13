"""Tests for the new-adr validator. All content is synthetic."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SKILL = REPO / ".claude" / "skills" / "new-adr"
SCRIPT = SKILL / "scripts" / "validate_adr.py"
VALID = (SKILL / "examples" / "synthetic-adr.md").read_text(encoding="utf-8")
NAME = "0001-queue-backed-thumbnails.md"
DECISION = "without waiting for resizing."


class ValidatorTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for folder in ("adr", "templates", "case-studies"):
            (self.root / folder).mkdir()
        shutil.copy(REPO / "templates" / "adr-template.md", self.root / "templates")

    def run_validator(self, text=VALID, *flags, name=NAME):
        path = self.root / "adr" / name
        path.write_text(text, encoding="utf-8")
        return subprocess.run([sys.executable, str(SCRIPT), *flags, str(path)],
                              capture_output=True, text=True)

    def assert_finding(self, result, level, code):
        self.assertIn(f"{level} {code} ", result.stdout)
        self.assertEqual(result.returncode, 1 if level == "ERROR" else 0, result.stdout)

    def changed(self, old, new):
        self.assertIn(old, VALID, "mutation target missing from the example")
        return VALID.replace(old, new, 1)

    def test_synthetic_example_passes_strict(self):
        result = self.run_validator(VALID, "--strict")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertNotIn("WARNING", result.stdout)

    def test_errors(self):
        cases = {
            "title": ("# ADR-0001: ", "# "),
            "number-mismatch": ("# ADR-0001", "# ADR-0007"),
            "metadata": ("**Deciders:** Application Architecture Lead\n", ""),
            "status": ("**Status:** Accepted", "**Status:** Proposed"),
            "date": ("**Date:** 2026", "**Date:** last spring"),
            "maturity": ("maturity:** Initial", "maturity:** Draft"),
            "section-missing": ("## Constraints", "## Limits"),
            "section-duplicate": ("## Constraints", "## Context"),
            "section-empty": ("Someone owns the dead-letter queue: reviewing failed "
                              "messages and replaying them after a fix.", ""),
            "no-pros": ("- Uploads no longer fail because resizing failed.\n", ""),
            "no-cons": ("**Cons / risks of the chosen route:**", "**Other notes:**"),
            "placeholder": ("**Project:** Sample Media Library", "**Project:** <Which one>"),
            "broken-link": (DECISION, "without waiting ([see](0099-absent.md))."),
        }
        for code, (old, new) in cases.items():
            with self.subTest(code):
                self.assert_finding(self.run_validator(self.changed(old, new)), "ERROR", code)

    def test_sections_out_of_order(self):
        start = VALID.index("## Constraints")
        middle = VALID.index("## Decision")
        end = VALID.index("## Alternatives")
        swapped = VALID[:start] + VALID[middle:end] + VALID[start:middle] + VALID[end:]
        self.assert_finding(self.run_validator(swapped), "ERROR", "section-order")

    def test_no_alternatives(self):
        text = self.changed("1. **Synchronous", "**Synchronous").replace("2. **A nightly", "**A nightly")
        self.assert_finding(self.run_validator(text), "ERROR", "no-alternatives")

    def test_unfilled_repo_template(self):
        template = (REPO / "templates" / "adr-template.md").read_text(encoding="utf-8")
        result = self.run_validator(template)
        self.assert_finding(result, "ERROR", "placeholder")

    def test_surviving_template_guidance(self):
        guidance = "The single sentence that states what was chosen, stated as a position — not a menu of things that were considered."
        text = self.changed("Generate thumbnails", f"{guidance}\n\nGenerate thumbnails")
        self.assert_finding(self.run_validator(text), "ERROR", "placeholder")

    def test_bad_filename(self):
        result = self.run_validator(name="0001_Thumbnails.md")
        self.assert_finding(result, "ERROR", "filename")

    def test_duplicate_number(self):
        (self.root / "adr" / "0001-other.md").write_text(VALID, encoding="utf-8")
        self.assert_finding(self.run_validator(), "ERROR", "duplicate-number")

    def test_number_gap_is_a_warning_even_when_strict(self):
        text = self.changed("# ADR-0001", "# ADR-0003")
        result = self.run_validator(text, "--strict", name="0003-thumbnails.md")
        self.assert_finding(result, "WARNING", "number-gap")

    def test_todo_is_a_warning_even_when_strict(self):
        text = self.changed(DECISION, DECISION + "\n\n<!-- TODO(Q1): confirm. -->")
        self.assert_finding(self.run_validator(text, "--strict"), "WARNING", "todo")

    def test_style_rules_warn_by_default_and_fail_when_strict(self):
        cases = {
            "decision-sentences": (DECISION, DECISION + " No batch job."),
            "maturity-missing": ("**Documentation maturity:** Initial\n", ""),
            "few-alternatives": ("2. **A nightly", "**A nightly"),
            "constraints-heading": ("## Constraints", "## Decision Drivers"),
        }
        for code, (old, new) in cases.items():
            with self.subTest(code):
                text = self.changed(old, new)
                self.assert_finding(self.run_validator(text), "WARNING", code)
                self.assert_finding(self.run_validator(text, "--strict"), "ERROR", code)

    def test_abbreviation_does_not_split_a_sentence(self):
        text = self.changed("a managed queue", "a managed queue, e.g. Cloud Tasks,")
        result = self.run_validator(text, "--strict")
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_fenced_and_commented_headings_do_not_count(self):
        for wrapper in ("```markdown\n{}\n```", "<!--\n{}\n-->"):
            with self.subTest(wrapper):
                text = self.changed("## Constraints", wrapper.format("## Constraints"))
                self.assert_finding(self.run_validator(text), "ERROR", "section-missing")

    def test_fenced_diagram_is_not_part_of_the_decision(self):
        text = self.changed(DECISION, DECISION + "\n\n```mermaid\nA[One. Two] --> B<br/>\n```")
        result = self.run_validator(text, "--strict")
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_check_index(self):
        result = self.run_validator(VALID, "--check-index")
        self.assert_finding(result, "ERROR", "index-readme")
        self.assert_finding(result, "ERROR", "index-case-study")
        (self.root / "README.md").write_text(f"| [0001](adr/{NAME}) | x | Initial |\n")
        (self.root / "case-studies" / "sample.md").write_text(f"[ADR](../adr/{NAME})\n")
        result = self.run_validator(VALID, "--check-index")
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_missing_file_is_a_usage_error(self):
        result = subprocess.run([sys.executable, str(SCRIPT), str(self.root / "no.md")],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)

    def test_existing_adrs_have_no_errors(self):
        files = sorted(str(path) for path in (REPO / "adr").glob("*.md"))
        self.assertTrue(files)
        result = subprocess.run([sys.executable, str(SCRIPT), "--check-index", *files],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout)


if __name__ == "__main__":
    unittest.main()
