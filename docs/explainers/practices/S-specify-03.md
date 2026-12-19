# S-specify-03: the specification is read for the six smells, and every answer written back

> The drafted specification is read for the six under-specification smells and
> every answer is written back into it.

## Why it matters

Ambiguity is cheapest to remove before the code exists. The draft is read for
six smells: a vague qualifier, an unspecified error or edge behaviour, a
missing actor or trigger, an undefined data shape, limit or default, an
unstated non-functional bound, and a leftover placeholder. Each is resolved by
asking a person, and each answer goes into the specification, not into a
conversation that will be lost.

## Without it

Words such as "fast", "secure" and "large" survive into the build, and each
builder supplies their own number. Error behaviour is invented at
implementation time. Answers given in a chat or a meeting are lost by the next
change, so the same question is asked again. When an agent builds from the
specification, every unresolved word is a guess made at machine speed.

## How it is measured

On each change the gate checks that the specification carries none of the six
smells and that every answer given is in the specification. It is read off the
specification and its dated clarifications.

Across changes none of the eight measures lists this move as evidence. An
ambiguity that survives often returns as an unplanned fix, which [rework
rate](../measures/rework-rate.md) counts, though it counts unplanned
deployments from any cause.

Source: [sloop-specify](../../../skills/sloop-specify/SKILL.md), principle 2.
