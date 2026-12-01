"""Check representative valid and broken changelogs."""

from __future__ import annotations

import runpy
import unittest
from pathlib import Path


CHECK = runpy.run_path(str(Path(__file__).resolve().parents[1] / "check-changelog.py"))["check"]
REF = "([`abc1234`](https://example.invalid/commit/abc1234))"
VALID = f"""# Changelog

## [1.1.0] - 2026-11-29

### Changed

- **Breaking:** rename the option {REF}

### Added

- Add a check {REF}

## [1.0.0] - 2026-11-15

*First release.*

[1.1.0]: https://example.invalid/v1.1.0
[1.0.0]: https://example.invalid/v1.0.0
"""


UNRELEASED = VALID.replace("# Changelog\n", f"# Changelog\n\n## [Unreleased]\n\n### Fixed\n\n- Fix a crash {REF}\n", 1) + "[Unreleased]: https://example.invalid/compare/v1.1.0...HEAD\n"


class ChangelogTests(unittest.TestCase):
    def problems(self, text: str) -> list[str]:
        return [problem for _, problem in CHECK(text)]

    def test_valid(self) -> None:
        self.assertEqual(self.problems(VALID), [])

    def test_unreleased(self) -> None:
        self.assertEqual(self.problems(UNRELEASED), [])

    def test_unreleased_breaks(self) -> None:
        cases = (
            (UNRELEASED.replace("[Unreleased]: https://example.invalid/compare/v1.1.0...HEAD\n", ""), "no '[Unreleased]: <url>'"),
            (UNRELEASED.replace("## [1.0.0] - 2026-11-15", "## [Unreleased]\n\n## [1.0.0] - 2026-11-15"), "comes once, before every release"),
        )
        for text, expected in cases:
            with self.subTest(expected=expected):
                self.assertTrue(any(expected in problem for problem in self.problems(text)), self.problems(text))

    def test_breaks(self) -> None:
        cases = (
            (VALID.replace("# Changelog", "# Changes", 1), "must start with '# Changelog'"),
            (VALID.replace("## [1.1.0] - 2026-11-29", "## 1.1.0"), "release heading"),
            (VALID.replace("# Changelog\n", "# Changelog\n\nIntro text.\n", 1), "no introduction"),
            (VALID.replace("### Added", "### Security"), "is not one of"),
            (VALID.replace("### Changed", "### Fixed"), "out of order"),
            (VALID.replace(f"- Add a check {REF}", "- Add a check"), "linked commit"),
            (VALID.replace("[1.0.0]: https://example.invalid/v1.0.0\n", ""), "no '[1.0.0]: <url>'"),
            (VALID.replace("## [1.0.0] - 2026-11-15", "## [1.2.0] - 2026-11-15").replace("[1.0.0]:", "[1.2.0]:"), "latest version first"),
            (VALID.replace("*First release.*", "First release, as prose."), "only one notice"),
        )
        for text, expected in cases:
            with self.subTest(expected=expected):
                self.assertTrue(any(expected in problem for problem in self.problems(text)), self.problems(text))


if __name__ == "__main__":
    unittest.main()
