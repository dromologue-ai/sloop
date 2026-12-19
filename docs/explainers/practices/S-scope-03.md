# S-scope-03: every constraint cites the principle that holds it

> Every constraint the build inherits cites the principle that holds it, and a
> constraint no principle holds is added to the constitution.

## Why it matters

A team's design principles live in one place, the constitution, and every
change is checked against it. A constraint written into a change document
without a citation is a second copy of a principle, free to drift from the
first. Citing the principle keeps the constitution as the single home, and
adding a missing principle there, with an owner, means the next change inherits
it rather than rediscovering it.

## Without it

Constraints multiply in change documents, each worded a little differently,
and none of them is checked by any build. A security rule that matters is held
in one engineer's memory and one old document. When the principle changes, the
copies do not, and the team argues over which version is current. The
constitution falls out of date because nothing ever writes back to it.

## How it is measured

On each change the gate checks that each constraint in the Scope artefact
states the constitution principle that holds it, or the amendment written for
it. It is read off the Scope artefact against the constitution.

Across changes none of the eight measures lists this move as evidence. Its
downstream effect is read by [obligations
discharged](../measures/obligations-discharged.md): obligations are selected
from the constitution's principles at Scaffold, so a constitution kept current
here is what that measure counts against.

Source: [sloop-scope](../../../skills/sloop-scope/SKILL.md), principle 2.
