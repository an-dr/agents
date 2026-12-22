# Review: structure

**Question:** is each part in the right place and shape?

**Skip when** the change is prose only.

**Read:** `an-dr-concept-clean-dependencies`, `an-dr-concept-clean-components`, `an-dr-concept-coding-principles`, the Architecture section of `an-dr-convention-code`, and the layout check output.

## Findings

- dependencies pointing outward;
- a lifecycle held as scattered flags;
- a unit that gained a second responsibility;
- an implementation forced to stub members it does not use;
- one piece of knowledge implemented twice where the copies must change together, or unrelated code merged because it looked alike;
- an abstraction, extension point, or option with no present need behind it;
- coupling to another component's private internals;
- a boundary format built outside the shared codec;
- optional members every implementation provides;
- structure an experienced developer in that ecosystem would not expect.
