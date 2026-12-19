# Test first

Runs in Ship, for any behaviour. One of the three practices of the spine. The
exceptions, a throwaway spike, generated code and configuration, are agreed
with the person who confirmed the obligations.

## Why it matters

For each step of a task: write one small test of one behaviour, run it and
watch it fail because the behaviour is missing, write the least code that makes
it pass, run it and the whole suite, then tidy without adding behaviour. A test
that passes the first time it runs may test the wrong thing or nothing at all.
Watching it fail for the expected reason is what shows it can catch the fault it
is for. Code written before its test is set aside and written again from the
test, not kept as a reference.

## Without it

Tests are written to describe code that already exists, so they assert what the
code does rather than what it should do. They pass whatever happens, and they
break on harmless refactoring. When an agent writes both code and tests after
the fact, the suite can be entirely circular: green, large, and blind.

## How it is measured

On each change the practice selection marks it on for any behaviour. Its gate
is [S-ship-07](../practices/S-ship-07.md): the record holds the failing run for
each task, with its message, before the code that turns it green, and the
commit order agrees.

Across changes [change failure rate](../measures/change-failure-rate.md) lists
S-ship-07 as evidence. Tests that cannot fail let faults through, and more
deployments lead to a rollback, a hotfix or an incident.

Source: [sloop-ship](../../../skills/sloop-ship/SKILL.md), the working
disciplines of implementation.
