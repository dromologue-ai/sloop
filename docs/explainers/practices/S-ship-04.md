# S-ship-04: the release is instrumented before it goes

> The release is instrumented so the hypothesis can be settled against real
> signal.

## Why it matters

A green suite says the change does what it was told to. Only signal from real
use says whether that was worth doing. Before the release, the signal that will
settle the hypothesis is identified; after it, that signal is being collected.
Instrumenting before the release means the verdict can be read, and it means
the team will see a failure in production when it happens rather than when a
customer reports it.

## Without it

Releases go out with no way to read whether they worked. The verdict is a
matter of opinion, or of the loudest anecdote. Failures are found by users and
reported days later, and the investigation starts with no data from the moment
the fault began.

## How it is measured

On each change the gate checks that the signal that will settle the hypothesis
was identified before the release and is being collected after it. It is read
off the release record.

Across changes [failed deployment recovery
time](../measures/failed-deployment-recovery-time.md) lists this move as
evidence. A release instrumented in advance shows its own failure quickly, and
the time from a failed deployment to its recovery is shorter when the team can
see what went wrong. Recovery time is read against [change failure
rate](../measures/change-failure-rate.md). [Time to
customer](../measures/time-to-customer.md) lists this move too: the signal an
instrumented release collects only arrives once customers have the change.

Source: [sloop-ship](../../../skills/sloop-ship/SKILL.md), principle 2.
