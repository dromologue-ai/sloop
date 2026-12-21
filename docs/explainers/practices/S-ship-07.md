# S-ship-07: every behaviour is written after a test seen to fail

> Every piece of behaviour is written after a test for it was run and seen to
> fail for the reason the task expects.

## Why it matters

A test written after the code passes at once, and a test that passes at once
may test the wrong thing, the implementation rather than the behaviour, or
nothing at all. Watching a test fail for the expected reason, the behaviour
missing rather than a typing error, is what shows it can catch the fault it is
for. This move is the record of [test first](https://github.com/obra/superpowers/tree/main/skills/test-driven-development),
one of the three practices no change may switch off.

## Without it

Test suites grow large and prove little. Tests assert what the code does, so
they pass whatever the code does. Refactoring breaks them for the wrong
reasons, and real faults pass through them. With agents writing both the code
and the tests, a suite written after the fact can be entirely circular.

## How it is measured

On each change the gate checks that for each task the record holds the failing
run, its message showing the behaviour missing, before the code that turns it
green, and that code found written before its test was set aside and rewritten
from the test. It is read off the task's record of runs and the order of the
commits.

Across changes [change failure rate](../measures/change-failure-rate.md) lists
this move as evidence. Tests that cannot fail let faults through to production,
and the share of deployments that lead to a rollback, hotfix or incident rises.

Source: [sloop-ship](../../../skills/sloop-ship/SKILL.md), principle 5.
