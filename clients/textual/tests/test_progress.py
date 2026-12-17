"""Keep the repository progress index navigable as checkpoints accumulate."""
from pathlib import Path
import re
from unittest import TestCase


ROOT = Path(__file__).resolve().parents[3]
DOCS = ROOT / "docs"


class ProgressIndexTest(TestCase):
    def test_checkpoint_links(self):
        report = (DOCS / "PERFORMANCE.md").read_text(encoding="utf8")
        log = (DOCS / "PROGRESS.md").read_text(encoding="utf8")
        headings = re.findall(r"^## (Checkpoint .+)$", report, re.MULTILINE)
        self.assertTrue(headings)
        for heading in headings:
            anchor = re.sub(r"[^\w -]", "", heading.lower()).replace(" ", "-")
            self.assertIn(f"(PERFORMANCE.md#{anchor})", log)

    def test_local_links(self):
        log = (DOCS / "PROGRESS.md").read_text(encoding="utf8")
        for link in re.findall(r"\]\(([^)]+)\)", log):
            if not link.startswith("https://"):
                self.assertTrue((DOCS / link.split("#")[0]).exists(), link)
        for file in ("README.md", "ROADMAP.md", "CHANGELOG.md"):
            self.assertIn("(docs/PROGRESS.md)", (ROOT / file).read_text(encoding="utf8"))
