---
name: an-dr-general-improve
description: Improve any input - a prompt, text, plan, request, code, or idea - by analysing its purpose and context, asking the user the questions that matter most first, ordered by impact and the agent's confidence, and returning the better version with what changed. Use when the user asks to polish, improve, sharpen, or strengthen something they wrote.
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

1. Name what the input is, what it is for, and who receives it, from the input, the conversation, and files it refers to. A purpose or audience you cannot settle becomes a candidate question.
2. List candidate improvements: missing facts, vague or contradictory parts, unstated constraints or success criteria, wrong level of detail for the audience, padding, structure.
3. For each, write the answer you would assume, a confidence that it is right (`high`, `medium`, `low`), and its impact on the result (`high`, `medium`, `low`).
4. Drop a candidate the input or its context already answers, and apply a `high`-confidence fix without asking.

## Ask

1. Order the rest by impact, then by lowest confidence: a high-impact guess you doubt comes first, a low-impact one you trust comes last or not at all.
2. Ask in rounds of at most four through `an-dr-ai-use-user-interface`. Offer your assumed answer as the first option, marked as the assumption, and say each question's impact and confidence in a few words.
3. Tell the user at the start that `stop` ends the questions at any time; offer `Stop` on each selectable question.
4. After each round, fold the answers in and re-rank: an answer can settle, add, or reorder candidates. Stop when no candidate of more than low impact remains, or the user stops.

## Return

- The improved input, whole, in its original form and format, ready to use.
- A short list of what changed and why, one line each.
- Open points: what stays unknown, the assumption used for each, or the gap left visible in the text.

## Rules

- Keep the user's meaning, voice, and decisions; improve how it says it, never what it decides, unless an answer changes it.
- Never invent a fact, number, name, or requirement; an unanswered gap stays an open point.
- A skipped question or `stop` is not agreement with an assumption: mark it as assumed.
- Change only the input; do not carry out the task it describes.
