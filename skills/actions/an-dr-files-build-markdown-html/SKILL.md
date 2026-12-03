---
name: an-dr-files-build-markdown-html
description: Convert a Markdown file into one self-contained HTML page in the repository report style, with the same words as the source but easier to read - sections, contents, notes, scrollable tables and code, offline diagrams. Use when the user asks to turn a .md file into HTML, or to make a Markdown document readable as a page.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "1.0.0"
  an-dr.type: action
  an-dr.dependencies: an-dr-files-build-report
---

# Build an HTML page from Markdown

Defers: building, styling, diagrams, and the visual check to `an-dr-files-build-report`.

## Take a path

- Default: beside the source, same name with `.html`; the script does this when `--out` is left out.
- The user named another file or folder → pass it as `--out`.

## Convert

```sh
python <skill>/scripts/md-to-html.py <source>.md [--out <page>.html] [--title <title>]
```

- Converts headings, paragraphs, emphasis, links, reference links, images, lists, task lists, tables, block quotes, code blocks, HTML blocks, and front matter; a `mermaid` block becomes a diagram.
- Readability without new content: level-2 headings become sections, three or more sections get a contents box unless the document has its own, `> [!NOTE]` and `> **Note**` quotes become notes, and wide tables and code scroll on their own.
- The only added words are the source stamp, the contents box, and section anchors; they are marked as page chrome.
- Before writing, it compares the page's words with the source's, in order and ignoring punctuation and case, and writes nothing on a difference. Exit 1 names the first differing words: fix the source construct or the converter, never the check.

## Build

Run `an-dr-files-build-report`'s Build the page and Verify steps on the written page.

## Output

The page path, the word count the check confirmed, and the visual-check result: complete, or blocked and why.

## Rules

- Never edit the converted page's text by hand; change the Markdown and convert again.
- Never summarize, reorder, or drop source content to make the page simpler.
