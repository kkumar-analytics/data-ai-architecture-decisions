#!/usr/bin/env python3
"""Deterministic structural validation for ADR files.

Checks structure only. Sanitization and honesty remain human review.

Usage: validate_adr.py [--strict] [--check-index] FILE...
Exit codes: 0 passed (warnings allowed), 1 errors found, 2 usage error.

The repository root is taken to be the parent of the ADR's directory.
"""
import argparse
import re
import sys
from pathlib import Path

SECTIONS = (
    "Context",
    "Constraints",
    "Decision",
    "Alternatives Considered",
    "Trade-offs",
    "Operational Consequences",
)
METADATA = ("Status", "Date", "Project", "Deciders")
STATUSES = ("Accepted", "Superseded", "Deprecated")
MATURITY = ("Initial", "Flagship")
FILENAME = re.compile(r"^(\d{4})-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
SENTENCE_BREAK = re.compile(r"""[.!?]["')\]*_]*\s+(?=["'(\[*_`]*[A-Z])""")
LINK = re.compile(r"\]\(([^)\s]+)\)")


def blank(match):
    """Replace a span with its newlines only, so line numbers stay correct."""
    return "\n" * match.group(0).count("\n")


def strip_fences(text):
    out, fence = [], None
    for line in text.split("\n"):
        marker = re.match(r"\s*(`{3,}|~{3,})", line)
        if fence:
            if marker and marker.group(1).startswith(fence):
                fence = None
            out.append("")
        elif marker:
            fence = marker.group(1)
            out.append("")
        else:
            out.append(line)
    return "\n".join(out)


class Report:
    def __init__(self, path, strict):
        self.path, self.strict, self.errors, self.items = path, strict, 0, []

    def add(self, line, level, code, message):
        self.errors += level == "ERROR"
        self.items.append(f"{self.path}:{line}: {level} {code} {message}")

    def error(self, line, code, message):
        self.add(line, "ERROR", code, message)

    def warn(self, line, code, message):
        self.add(line, "WARNING", code, message)

    def strictable(self, line, code, message):
        self.add(line, "ERROR" if self.strict else "WARNING", code, message)


def split_sections(lines):
    """Return [(name, heading_line_number, body_lines)] for each H2."""
    found = []
    for number, line in enumerate(lines, 1):
        if line.startswith("## "):
            found.append((line[3:].strip(), number, []))
        elif found:
            found[-1][2].append(line)
    return found


def check_name_and_number(path, lines, report):
    name = FILENAME.match(path.name)
    if not name:
        report.error(1, "filename", "expected NNNN-kebab-title.md")
    title = next(((n, l) for n, l in enumerate(lines, 1) if l.startswith("# ")), None)
    heading = title and re.match(r"# ADR-(\d{4}): \S", title[1])
    if not heading:
        report.error(title[0] if title else 1, "title", "expected '# ADR-NNNN: Title'")
    if not name:
        return
    number = name.group(1)
    if heading and heading.group(1) != number:
        report.error(title[0], "number-mismatch",
                     f"title says {heading.group(1)}, filename says {number}")
    others = {}
    for sibling in path.parent.glob("*.md"):
        match = FILENAME.match(sibling.name)
        if match and sibling.name != path.name:
            others[int(match.group(1))] = sibling.name
    if int(number) in others:
        report.error(1, "duplicate-number", f"{number} also used by {others[int(number)]}")
    if int(number) > 1 and int(number) - 1 not in others:
        report.warn(1, "number-gap", f"no ADR numbered {int(number) - 1:04d}")


def check_metadata(lines, report):
    fields = {}
    for number, line in enumerate(lines, 1):
        if line.startswith("## "):
            break
        match = re.match(r"\*\*([^*]+):\*\*\s*(.*)", line)
        if match:
            fields[match.group(1)] = (number, match.group(2).strip())
    for key in METADATA:
        if not fields.get(key, (0, ""))[1]:
            report.error(fields.get(key, (1, ""))[0], "metadata", f"missing **{key}:**")
    number, status = fields.get("Status", (1, ""))
    if status and ("|" in status or status.split()[0] not in STATUSES):
        report.error(number, "status", f"expected one of {', '.join(STATUSES)}")
    number, date = fields.get("Date", (1, ""))
    if date and not re.fullmatch(r"\d{4}(-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01]))?", date):
        report.error(number, "date", "expected YYYY or YYYY-MM-DD")
    number, maturity = fields.get("Documentation maturity", (1, ""))
    if not maturity:
        report.strictable(number, "maturity-missing", "no **Documentation maturity:** line")
    elif maturity not in MATURITY:
        report.error(number, "maturity", f"expected one of {', '.join(MATURITY)}")


def check_decision(line, body, report):
    text = " ".join(part.strip() for part in body if part.strip())
    if not text:
        return
    text = re.sub(r"\b(e\.g|i\.e|vs|etc)\.", r"\1", text)
    count = len(SENTENCE_BREAK.split(text))
    if count > 1:
        report.strictable(line, "decision-sentences",
                          f"Decision should be one sentence, found {count}")


def check_alternatives(line, body, report):
    count = sum(bool(re.match(r"(\d+\.|[-*]|###)\s+\S", item)) for item in body)
    if count == 0:
        report.error(line, "no-alternatives", "list at least one alternative")
    elif count == 1:
        report.strictable(line, "few-alternatives", "only one alternative listed")


def check_tradeoffs(line, body, report):
    bullets, label = {"Pros": 0, "Cons": 0}, None
    for item in body:
        heading = re.match(r"(?:\*\*|###\s+)(Pros|Cons)\b", item)
        if heading:
            label = heading.group(1)
        elif item.startswith(("**", "###")):
            label = None
        elif label and re.match(r"\s*[-*]\s+\S", item):
            bullets[label] += 1
    for name, count in bullets.items():
        if not count:
            report.error(line, f"no-{name.lower()}", f"Trade-offs needs bullets under {name}")


def check_sections(lines, report):
    sections = split_sections(lines)
    if all(name != "Constraints" for name, _, _ in sections):
        for index, (name, number, body) in enumerate(sections):
            if name == "Decision Drivers":
                report.strictable(number, "constraints-heading",
                                  "use '## Constraints', not '## Decision Drivers'")
                sections[index] = ("Constraints", number, body)
                break
    names = [name for name, _, _ in sections]
    present = [name for name in names if name in SECTIONS]
    for name in SECTIONS:
        if name not in present:
            report.error(1, "section-missing", f"missing '## {name}'")
        elif present.count(name) > 1:
            report.error(1, "section-duplicate", f"'## {name}' appears more than once")
    if present != sorted(present, key=SECTIONS.index):
        report.error(1, "section-order", f"required order: {', '.join(SECTIONS)}")
    checks = {
        "Decision": check_decision,
        "Alternatives Considered": check_alternatives,
        "Trade-offs": check_tradeoffs,
    }
    for name, number, body in sections:
        if name not in SECTIONS:
            continue
        if not any(item.strip() for item in body):
            report.error(number, "section-empty", f"'## {name}' has no content")
        elif name in checks:
            checks[name](number, body, report)


def template_lines(root):
    """Guidance lines from the repo template that must not survive into an ADR."""
    template = root / "templates" / "adr-template.md"
    if not template.is_file():
        return set()
    return {
        line.strip()
        for line in template.read_text(encoding="utf-8").split("\n")
        if len(line.strip()) >= 30
        and not line.startswith("#")
        and not line.strip().endswith(":**")
    }


def check_placeholders_and_links(path, lines, report):
    guidance = template_lines(path.parent.parent)
    for number, line in enumerate(lines, 1):
        prose = re.sub(r"`[^`]*`", "", line)
        if (line.strip() in guidance
                or re.search(r"<[A-Z][^<>]*>|XXXX|YYYY-MM-DD", prose)
                or re.search(r"^\s*(\d+\.|[-*])\s+(.*—\s*)?\.\.\.\s*$", prose)):
            report.error(number, "placeholder", "unfilled template text")
        for target in LINK.findall(prose):
            if re.match(r"[a-z][a-z0-9+.-]*:|#", target):
                continue
            if not (path.parent / target.split("#")[0]).exists():
                report.error(number, "broken-link", f"no such file: {target}")


def check_index(path, report):
    root = path.parent.parent
    link = f"(adr/{path.name})"
    readme = root / "README.md"
    rows = readme.read_text(encoding="utf-8").split("\n") if readme.is_file() else []
    if not any(row.startswith("|") and link in row for row in rows):
        report.error(1, "index-readme", "no README.md table row links this ADR")
    if not any(f"adr/{path.name})" in study.read_text(encoding="utf-8")
               for study in (root / "case-studies").glob("*.md")):
        report.error(1, "index-case-study", "no case study links this ADR")


def validate(path, strict=False, index=False):
    report = Report(path, strict)
    full = path.resolve()
    unfenced = strip_fences(full.read_text(encoding="utf-8"))
    for number, line in enumerate(unfenced.split("\n"), 1):
        if re.search(r"\bTODO\b", line):
            report.warn(number, "todo", "open TODO")
    lines = re.sub(r"<!--.*?-->", blank, unfenced, flags=re.S).split("\n")
    check_name_and_number(full, lines, report)
    check_metadata(lines, report)
    check_sections(lines, report)
    check_placeholders_and_links(full, lines, report)
    if index:
        check_index(full, report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--strict", action="store_true",
                        help="treat style warnings as errors (use for new ADRs)")
    parser.add_argument("--check-index", action="store_true",
                        help="require README.md and case-study links")
    args = parser.parse_args(argv)
    missing = [str(path) for path in args.files if not path.is_file()]
    if missing:
        parser.error(f"no such file: {', '.join(missing)}")
    errors = 0
    for path in args.files:
        report = validate(path, args.strict, args.check_index)
        errors += report.errors
        print("\n".join(report.items) if report.items else f"{path}: OK")
    print(f"{'FAILED' if errors else 'PASSED'}: {errors} error(s) in {len(args.files)} file(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
