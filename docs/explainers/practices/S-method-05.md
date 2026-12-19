# S-method-05: one change in flight, starting in the specification

> One change is in flight per iteration, and it starts in the specification
> rather than in the code.

## Why it matters

A release can settle a hypothesis only if there is one hypothesis to settle.
With two changes in flight, any movement in the signal could belong to either,
and the verdict becomes an argument. Starting in the specification means the
hypothesis and the delta exist before any code does, so there is something for
the release to answer.

The rule holds for a one-line change. The exception is where the habit of
coding first takes hold, and a change that starts in code has nothing for the
release to settle.

## Without it

Work in progress piles up. Several changes ship together, the signal moves, and
nobody can say which change moved it. Changes that started in code arrive at
release with no hypothesis, so the team reads a green suite as success. Cycle
time grows because each change waits on the others, and the team learns less
from each release because no release tested anything in particular.

## How it is measured

On each change the gate checks that the iteration carries one hypothesis and
that the first artefact the change touched was the Scope hypothesis or the
delta. It is read off the change record and the order of the commits.

Across changes this practice is read by [cycle time](../measures/cycle-time.md),
whose definition lists it as evidence: changes waiting on each other lengthen
the clock from in progress to production. [Change lead
time](../measures/change-lead-time.md) and [deployment
frequency](../measures/deployment-frequency.md) read the same lapse from the
commit and release side: large batches mean longer lead times and fewer
releases. [Time to version](../measures/time-to-version.md) reads it at the
first stop point, when the change is put into a version.

Source: [sloop-method](../../../skills/sloop-method/SKILL.md), principle 4.
