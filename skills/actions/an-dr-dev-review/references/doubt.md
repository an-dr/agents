# Doubt pass

Run only after the user accepts the offer.

1. Give a fresh-context subagent the decision stated as a claim, the diff hunks, and the files they touch; never the conversation or the author's reasoning.
2. Instruct it to disprove the claim: a failing input, a broken caller, a violated invariant, each with a path.
3. Record each counter-example it backs with evidence as a finding of its severity. Drop an unsupported doubt; a claim it cannot disprove stands, noted in the summary.
