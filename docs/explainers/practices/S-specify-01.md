# S-specify-01: requirements state observable behaviour, with criteria of their own

> Every requirement states observable behaviour and carries acceptance criteria
> with their own identifiers.

## Why it matters

A requirement in the S Loop describes what somebody would observe if it were
true, and each carries at least one acceptance criterion with its own
identifier. The identifier is what a test's marker names, so it is what the
coverage check reads. Keeping requirements free of frameworks, libraries and
stores keeps the what apart from the how: a well-written specification could be
implemented in two stacks without a word changing.

## Without it

Requirements describe implementation ("use a queue", "store in Postgres"), so
design decisions are taken in a document nobody reviews as design. Requirements
without their own criteria cannot be bound to tests, so the coverage check has
nothing to count. The specification reads well and cannot tell anybody whether
the system meets it.

## How it is measured

On each change the gate checks that each requirement carries a banded
identifier, observable behaviour and at least one criterion with its own
identifier, and that no requirement names a framework, library or store. It is
read off `SPEC.md` or the files under `specs/`.

Across changes none of the eight measures lists this move as evidence. Its
effect reaches release through the coverage check, which fails on a criterion
with no test.

Source: [sloop-specify](../../../skills/sloop-specify/SKILL.md), principle 3.
