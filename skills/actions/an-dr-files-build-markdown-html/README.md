# an-dr-files-build-markdown-html

Turns a Markdown file into one self-contained HTML page in the repository report style: the same words in the same order, laid out to be easier to read.

## When it runs

When the user asks to convert a `.md` file into HTML, or to make a Markdown document readable as a page.

## How it works

```mermaid
flowchart LR
  S[Source .md] --> C[md-to-html.py]
  C --> K{Same words?}
  K -- no --> X[Nothing written, first difference named]
  K -- yes --> B[an-dr-files-build-report: brand, diagrams, visual check]
```

- Python standard library only; nothing loads from the network.
- Sections, a contents box, notes, and scrollable tables and code make the page simpler to read without adding or removing content.
- The page is written beside the source as `<name>.html` unless you name another path.
- A built-in word-for-word check refuses to write a page whose text differs from the source.

## What you get

The page path, the confirmed word count, and the visual check reported as complete, or blocked and why.

## Related skills

- [an-dr-files-build-report](../an-dr-files-build-report/README.md) — styling, diagrams, and the visual check.
