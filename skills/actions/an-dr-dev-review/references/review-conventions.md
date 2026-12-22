# Review: conventions

**Question:** does it follow this repository's rules and current idioms?

**Read:** the host's instructions, `an-dr-convention-code`, and `an-dr-convention-commit`.

## Findings

- a rule of the host repository the change breaks; host conventions override general preferences;
- names an experienced developer in that ecosystem would not expect;
- an outdated pattern where the language or library has a current one;
- formatting-only or mechanical changes mixed into behaviour changes;
- a commit over the size of `an-dr-convention-commit`, or with more than one purpose, naming how to split it;
- a whole branch whose commits cannot each be reviewed and bisected as one concern → `high`.
