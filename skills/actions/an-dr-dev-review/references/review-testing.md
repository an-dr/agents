# Review: testing

**Question:** would a test notice if it broke?

**Skip when** the change alters nothing that runs.

**Read:** the critical behaviours of `an-dr-dev-test`, the weakening check output, and a coverage report when the project already produces one.

## Method

1. List each behaviour the change adds, alters, or removes, with its failure cases.
2. For each, find the test that would fail if it broke, and read what that test asserts.
3. A coverage report shows changed lines that no test runs. A line that runs is not yet checked: step 2 still applies.

## Findings

- a critical behaviour without a test that would fail → `high`;
- a bug fix without a test that fails when the fix is removed → `high`;
- another changed behaviour or failure case without a test;
- a test that cannot catch the fault: it repeats the code, asserts only that nothing was thrown, or replaces the part it should test;
- a test the change made wrong, or an unjustified row of the weakening check;
- a test whose result depends on timing, order, the network, or the machine.

## Not findings

- Trivial code without a test, or a fault the compiler or type checker already refuses.
- A coverage percentage, unless the project sets one.
