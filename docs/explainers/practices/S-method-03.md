# S-method-03: identifiers are never renumbered

> Identifiers are banded by concern, decomposed with letters, and never
> renumbered.

## Why it matters

Every test in the S Loop carries a marker naming the requirement or contract
it proves. Those markers are how the coverage check knows that every criterion
has a test. An identifier is therefore a reference that other files hold, and
it has to outlive the change that wrote it.

Banding by concern (`001` to `019` tools, `070` to `089` security) lets an
identifier locate its area. Decomposing with letters (`REQ-001a`) lets a
requirement split without disturbing its neighbours. A retired requirement is
superseded with a dated note and leaves its gap, so anything still pointing at
it can be found.

## Without it

Somebody tidies the specification and closes the gaps. Every marker pointing at
an old number now points at a different requirement, or at nothing. If the
coverage check is lucky it fails; if not, a test now claims to prove a
requirement it was never written for, and the traceability matrix reports
coverage that does not exist. The break is found by a machine at release, or by
a reader months later, never by the person who renumbered.

## How it is measured

On each change the gate checks that no identifier has moved from the number it
carried before the change, and that every retired requirement carries a dated
supersession note, and that every new number was claimed at Scope, before it
was used, so two runs in parallel could not both take it. It is read off the
specification, its version history and the claims on the run's scope step.

Across changes none of the ten measures lists this move as evidence. Its
lapse shows as coverage check failures at release, and reaches [releases shipped
past a failed check](../measures/releases-past-failed-check.md) only where a team
released over them.

Source: [sloop-method](../../../skills/sloop-method/SKILL.md), principle 3.
