"""Check bilingual documentation and user-facing script help offline."""

import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "pdf-finder"


class LanguageTests(unittest.TestCase):
    def test_paired_documents(self):
        refs = SKILL / "references"
        pairs = [
            (ROOT / "README.zh-CN.md", ROOT / "README.en.md"),
            (ROOT / "tests/search-cases.md", ROOT / "tests/search-cases.en.md"),
            (ROOT / "docs/通用PDF检索设计方案.html", ROOT / "docs/demo.en.html"),
            (SKILL / "assets/THIRD_PARTY.zh-CN.md", SKILL / "assets/THIRD_PARTY.md"),
        ]
        pairs.extend((path, refs / "en" / path.name) for path in refs.glob("*.md"))
        homepage = (ROOT / "README.md").read_text("utf-8")
        for zh, en in pairs:
            with self.subTest(guide=zh.name):
                for path in (zh, en):
                    self.assertIn(path.relative_to(ROOT).as_posix(), homepage)
                left, right = (path.read_text("utf-8") for path in (zh, en))
                self.assertEqual(left.count("\n| "), right.count("\n| "))
                for pattern in (r'https?://[^)\s"\x60]+', r"scripts/[\w-]+\.py"):
                    self.assertEqual(set(re.findall(pattern, left)), set(re.findall(pattern, right)))

    def test_markdown_links(self):
        for file in [*ROOT.glob("README*.md"), *SKILL.rglob("*.md"), *ROOT.glob("tests/*.md")]:
            for link in re.findall(r"\]\(([^)]+)\)", file.read_text("utf-8")):
                if link.startswith(("https://", "http://")):
                    continue
                target, _, fragment = link.partition("#")
                document = file.parent / target if target else file
                self.assertTrue(document.is_file(), (file, link))
                if fragment:
                    headings = re.findall(r"^#+ (.+)$", document.read_text("utf-8"), re.M)
                    anchors = [re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings]
                    self.assertIn(fragment, anchors, (file, link))

    def test_cli_help_in_both_languages(self):
        for command in ("pdf_check", "bdrc_pages", "bdrc_outline", "library",
                        "library add", "library search", "library passage"):
            script, *args = command.split()
            with self.subTest(command=command):
                result = subprocess.run(
                    [sys.executable, "-B", "-S", str(SKILL / "scripts" / (script + ".py")), *args, "--help"],
                    check=True, capture_output=True, encoding="utf-8", timeout=15,
                )
                self.assertRegex(result.stdout, r"[\u4e00-\u9fff]")
                self.assertIn(" / ", result.stdout)
