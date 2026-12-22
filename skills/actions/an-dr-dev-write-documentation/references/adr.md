# Record an ADR

Format and lifecycle: `an-dr-convention-adr`. Only for a lasting architectural decision.

1. Create the file with the next free number and the section skeleton; it prints the path. Fill every section briefly.

   ```powershell
   python <an-dr-convention-adr>/scripts/adr-new.py --title '<title>'
   ```

2. Changing an integrated decision → new superseding ADR, which decides the whole subject again, even when only a part changes. In the same commit, add the single "Superseded by" line to the old one, move it to `archived/`, and fix the links to and in it. A cancelled decision or a rejected proposal is archived the same way, with a `Cancelled:` or `Rejected:` line that gives the reason.
3. Feature branch changes its mind about an ADR it added → edit it, or collapse several into the decision reached.
4. Before integrating, list the branch's added ADRs:

   ```powershell
   git diff --diff-filter=A --name-only <base>..HEAD -- ':(glob)docs/**/ADR-*.md'
   ```

   Merge any that supersede, contradict, or rename another from the same branch; renumber to keep numbers contiguous (only in-branch links reference them).
