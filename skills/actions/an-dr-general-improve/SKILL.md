---
name: an-dr-general-improve
description: Improve any input - a prompt, text, plan, request, code, or idea - by rating the confidence and impact of every fact, decision, and gap in it, then questioning the user in rounds from low-confidence high-impact to high-confidence low-impact until the user stops, returning the better version after each round. Use when the user asks to polish, improve, sharpen, or strengthen something they wrote.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "1.0.0"
  an-dr.type: action
  an-dr.dependencies: an-dr-ai-use-user-interface an-dr-concept-ai-slop an-dr-concept-evidence-grounding
---

# Improve

Defers: questions and answers to `an-dr-ai-use-user-interface`, what counts as padding to `an-dr-concept-ai-slop`, telling known from assumed to `an-dr-concept-evidence-grounding`.

## Analyse

1. Name what the input is, what it is for, and who receives it, from the input, the conversation, and files it refers to. A purpose or audience you cannot settle is itself an item.
2. List the items: every fact and decision the input states, and every gap - missing facts, vague or contradictory parts, unstated constraints or success criteria, wrong level of detail for the audience, padding, structure.
3. Rate each item: how confident you are that it is right or that your assumed answer fills it (`low`, `medium`, `high`), and its impact on the result (`high`, `medium`, `low`). Record the assumed answer or the fix you would make.
4. Drop only an item the conversation or a referenced source already settles.

## Ask

1. Order the items from low confidence with high impact to high confidence with low impact: impact first within each confidence level, lowest confidence first.
2. Ask in rounds of at most four through `an-dr-ai-use-user-interface`. Offer your assumed answer or fix as the first option, marked as the assumption, and state each item's confidence and impact in a few words.
3. Tell the user at the start that the questions continue until they say `stop`; offer `Stop` on each selectable question.
4. After each round, fold the answers into the input, show the current improved version, and re-rate: an answer can settle, add, or reorder items.
5. Never end the loop yourself. When every item has been asked, analyse the improved input again from step 1 and continue with the new items; the loop ends only when the user stops.

## Return

On `stop`:

- The improved input, whole, in its original form and format, ready to use.
- A short list of what changed and why, one line each.
- Open points: items not yet asked or answered, with the assumption used for each, or the gap left visible in the text.

## Rules

- Keep the user's meaning, voice, and decisions; improve how it says it, never what it decides, unless an answer changes it.
- Never invent a fact, number, name, or requirement; an unanswered gap stays an open point.
- A skipped question or `stop` is not agreement with an assumption: mark it as assumed.
- Change only the input; do not carry out the task it describes.
