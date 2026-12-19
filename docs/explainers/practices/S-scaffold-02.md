# S-scaffold-02: the obligations are proposed by the builders and confirmed by somebody else

> The selected set is proposed by the pod building the change and confirmed by
> whoever is accountable for the obligations.

## Why it matters

A set of obligations the builder both proposes and confirms is self-marking.
The pod building the change knows what it touches and proposes the set; the
person accountable for those duties once the change is live confirms it. Two
names, two different people, and the difference between proposal and
confirmation recorded.

When the confirmer is not available, the gate is recorded as not passed, with
who owes the confirmation. It is never signed by the builder.

## Without it

Builders under time pressure select the obligations they can meet easily and
omit the rest, usually without intending to. Nobody accountable for security or
compliance sees the set until something fails in production. The record shows
a confirmation, but the confirmation was the builder's own.

## How it is measured

On each change the gate checks that `obligations.md` names a proposer and a
confirmer who are different people, or records the gate as not passed with who
is owed the confirmation. It is read off the obligations file.

Across changes none of the eight measures lists this move as evidence. The gate
is the reading.

Source: [sloop-scaffold](../../../skills/sloop-scaffold/SKILL.md), principle 2.
