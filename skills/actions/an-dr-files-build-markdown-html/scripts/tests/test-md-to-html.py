"""Check conversion of each Markdown construct and the word-for-word guard."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "md-to-html.py"
SPEC = importlib.util.spec_from_file_location("md_to_html", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

SAMPLE = """---
title: Sample
---
# Sample doc

Intro with **bold**, *em*, `code [x](y)`, a [link](https://example.com "t") and <https://auto.example>.

## First

- one
- [x] done
  - nested
1. step

> [!WARNING]
> Careful here.

## Second

| A | B |
| :- | -: |
| 1 \\| 2 | [ref][r] |

```python
print("hi")
```

## Third

```mermaid
flowchart LR
  A --> B
```

[r]: https://ref.example
"""


def run(source: Path, out: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(SCRIPT), str(source), "--out", str(out)], capture_output=True, text=True, check=False)


class MdToHtmlTests(unittest.TestCase):
    def test_constructs_and_check(self) -> None:
        with tempfile.TemporaryDirectory(prefix="md-to-html-") as temporary:
            source, out = Path(temporary) / "doc.md", Path(temporary) / "doc.html"
            source.write_text(SAMPLE, encoding="utf-8")
            result = run(source, out)
            self.assertEqual(result.returncode, 0, result.stderr)
            page = out.read_text(encoding="utf-8")
            for fragment in ("<title>Sample doc</title>", '<h2 id="first" class="brand-section">', "<strong>bold</strong>", "<em>em</em>",
                             "<code>code [x](y)</code>", 'href="https://example.com" title="t"', 'href="https://auto.example"',
                             '<input type="checkbox" disabled checked>', "<ol>", 'class="brand-note brand-strong"', 'style="text-align:right"',
                             "1 | 2", 'href="https://ref.example"', 'class="language-python"', '<pre class="mermaid">', "md-toc", "Front matter"):
                self.assertIn(fragment, page)
            self.assertLess(page.index("Intro with"), page.index("brand-card md-toc"))

    def test_underlined_headings(self) -> None:
        with tempfile.TemporaryDirectory(prefix="md-to-html-") as temporary:
            source, out = Path(temporary) / "doc.md", Path(temporary) / "doc.html"
            source.write_text("Title\n===\n\nPart\n---\n\n> quoted\n===\n", encoding="utf-8")
            self.assertEqual(run(source, out).returncode, 0)
            page = out.read_text(encoding="utf-8")
            self.assertIn('<h2 id="part"', page)
            self.assertIn("<blockquote>", page)
            self.assertNotIn("&gt; quoted", page)

    def test_own_contents_suppresses_generated_one(self) -> None:
        with tempfile.TemporaryDirectory(prefix="md-to-html-") as temporary:
            source, out = Path(temporary) / "doc.md", Path(temporary) / "doc.html"
            source.write_text("# T\n\n## Contents\n\n- [A](#a)\n\n## A\n\n## B\n", encoding="utf-8")
            self.assertEqual(run(source, out).returncode, 0)
            self.assertNotIn("brand-card md-toc", out.read_text(encoding="utf-8"))

    def test_check_detects_lost_words(self) -> None:
        self.assertIsNone(MODULE.compare(["a", "b"], ["A", "b"]))
        self.assertIn("extra words", MODULE.compare(["a", "b"], ["a"]))
        self.assertIn("word 2", MODULE.compare(["a", "b"], ["a", "c"]))

    def test_default_output_beside_source(self) -> None:
        with tempfile.TemporaryDirectory(prefix="md-to-html-") as temporary:
            source = Path(temporary) / "guide.md"
            source.write_text("# Guide\n\nText.\n", encoding="utf-8")
            result = subprocess.run([sys.executable, str(SCRIPT), str(source)], capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((Path(temporary) / "guide.html").is_file())

    def test_missing_source_fails(self) -> None:
        with tempfile.TemporaryDirectory(prefix="md-to-html-") as temporary:
            result = run(Path(temporary) / "none.md", Path(temporary) / "x.html")
            self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
