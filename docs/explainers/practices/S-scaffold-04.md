# S-scaffold-04: the plan states the how and is checked against the constitution first

> The plan states the how and is checked against the constitution before any
> behaviour is specified.

## Why it matters

In the S Loop the plan comes before the detailed specification. The plan
states the stack and why, the components and their boundaries, the interfaces
the harness will pin, the data model, the sequencing and the risks. Checking it
against the constitution before any behaviour is specified means a design that
presses against a principle is caught while it is still cheap to change.

A plan written after the specification is a rationalisation, and the
specification then carries technology decisions nobody argued.

## Without it

Design decisions are made inside the specification or inside the code, where
nobody reviews them as design. A plan, if written, describes what was built
rather than what was intended. Violations of the constitution are discovered in
review, or in production, when the cost of changing the design is highest.

## How it is measured

On each change the gate checks that `plan.md` exists and records a constitution
check, and that any violation of a non-negotiable is either justified in
writing or the plan changed. It is read off the plan and its constitution-check
record.

Across changes none of the eight measures lists this move as evidence. The gate
is the reading.

Source: [sloop-scaffold](../../../skills/sloop-scaffold/SKILL.md), principle 5.
