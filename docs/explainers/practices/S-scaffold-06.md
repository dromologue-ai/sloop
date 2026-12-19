# S-scaffold-06: obligation checks run from the first commit and may fail

> The obligation checks run from the first commit and are permitted to fail
> through development; what gates the step is the harness proven able to fail.

## Why it matters

A step gate and a policy check are different things. A step gate is the step's
own artefact, and the loop refuses to advance past a failing one. A policy
check runs from the first commit and is allowed to fail through development,
with the failing profile published and dated. A failed policy check does not
stop release on its own; Ship records each result and the finding that answers
it, with an owner and a due date.

Keeping the two apart means policy checks are visible from the start, rather
than switched on at the end when they would block everything at once.

## Without it

Either policy checks block every commit, so teams switch them off or delay
writing them until the end, or they are never run until release, when a wall of
failures arrives at once and is waived in bulk. In both cases the team learns
about its compliance position late and all at once.

## How it is measured

On each change the gate checks that no obligation check blocks a step, that
each runs from the first commit, that each failing check carries the date it
began failing, and that the failure profile is published within the period. It
is read off the suite's own record and the failure profile.

Across changes [obligations discharged](../measures/obligations-discharged.md)
lists this move as evidence: checks that run from the first commit are the
checks whose results the handover records at each release.

Source: [sloop-scaffold](../../../skills/sloop-scaffold/SKILL.md), principle 4.
