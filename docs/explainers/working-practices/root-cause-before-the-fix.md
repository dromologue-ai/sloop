# Root cause before the fix

Runs in Ship, for any failure met. One of the three practices of the spine.

## Why it matters

When something fails, the work goes in four phases, each finished before the
next. Reproduce the failure reliably and trace the bad value back to where it
came from. Find similar code that works and list the differences. State one
hypothesis, "X causes this because Y", and test it with the smallest change.
Then write a failing test that reproduces the fault and make one change at the
root cause. Where three fixes have failed, or each fix exposes a new problem,
the design is in question and the plan is reopened before a fourth attempt.

## Without it

Fixes are guesses. Several things are changed at once, so nobody knows which
one worked, or whether any did. The fault returns in a new form. A design flaw
is patched in the code again and again, and every patch makes the next
diagnosis harder.

## How it is measured

On each change the practice selection marks it on for any failure met. Its gate
is [S-ship-08](../practices/S-ship-08.md): each fix records its reproduction,
root cause, failing-then-passing test and single change, and three failed fixes
reopen the plan.

Across changes [rework rate](../measures/rework-rate.md) and [failed deployment
recovery time](../measures/failed-deployment-recovery-time.md) both list S-ship-08
as evidence. Symptom fixes produce more unplanned deployments, and guessing
lengthens the time from a failed deployment to its recovery.

Source: [sloop-ship](../../../skills/sloop-ship/SKILL.md), the working
disciplines of implementation.
