# S-ship-01: unspecified behaviour is added as a delta or removed

> Behaviour that is not in the specification is added as a delta or removed,
> never left in.

## Why it matters

Code that does more than the specification says is a second change riding
inside the first, with no hypothesis and nothing to settle it. It is also the
route by which a specification stops describing the system. This move requires
any such behaviour to be either removed or written up as an ADDED delta with
its own criteria. A criterion found first at Ship has its check written and run
red against the tree as it stands, and that output is kept, before the change
is made and the check run green.

## Without it

Builders, and agents especially, add helpful extras: an option nobody asked
for, a retry, a cache. Each one is untested against any stated behaviour and
undocumented in the specification. Over time the system does many things its
specification does not mention, nobody knows which of them users depend on, and
removing any of them is a risk.

## How it is measured

On each change the gate checks that nothing in the change implements behaviour
no requirement or contract states, and that anything which appeared is either
an ADDED delta with its own criteria or gone. A criterion found at Ship has a
recorded red run before its green one. It is read off the change against the
specification.

Across changes none of the eight measures lists this move as evidence. The gate
is the reading.

Source: [sloop-ship](../../../skills/sloop-ship/SKILL.md), principle 1.
