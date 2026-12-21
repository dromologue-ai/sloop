# S-ship-08: root cause before the fix, and a third failed fix returns to the plan

> A failure is reproduced and traced to its root cause before any fix, the fix
> starts with a failing test that reproduces it, and a third failed fix returns
> the change to the plan.

## Why it matters

A fix proposed before the failure is reproduced and traced treats a symptom,
and each guess that misses makes the next one harder to read. This move asks
for the failure to be reproduced, the root cause stated as "X causes this
because Y", a test that fails before the fix and passes after, and one change
per fix. Where three fixes in a row have failed, the fault is usually in the
design, and the plan is reopened with the confirmer rather than a fourth fix
attempted. This is the record of [root cause before the
fix](https://github.com/obra/superpowers/tree/main/skills/systematic-debugging), one of the three
practices no change may switch off.

## Without it

Fixes pile up. Each one changes several things at once, so nobody knows which
part worked. The same fault returns in a different form a few weeks later. A
design problem is patched repeatedly in the code rather than addressed in the
plan, and the patches make the next fault harder to diagnose.

## How it is measured

On each change the gate checks that each failure fixed records how it was
reproduced, the root cause in the "X causes this because Y" form, the test that
failed before and passes after, and one change per fix; and that three failed
fixes led to the plan being reopened. It is read off the change record and the
tests the fixes added.

Across changes two measures list this move as evidence. [Rework
rate](../measures/rework-rate.md) rises when symptom fixes need further
unplanned deployments. [Failed deployment recovery
time](../measures/failed-deployment-recovery-time.md) lengthens when the team
guesses at fixes instead of tracing the cause.

Source: [sloop-ship](../../../skills/sloop-ship/SKILL.md), principle 6.
