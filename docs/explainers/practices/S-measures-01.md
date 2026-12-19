# S-measures-01: every measure has a written, versioned definition

> Every measure in use has a written, versioned definition naming its start and
> stop events or its numerator and denominator, its population and its
> exclusions.

## Why it matters

"Cycle time" means at least three different clocks in common use. Unless the
start, the stop, the population and the exclusions are written down, two people
reading the same number are reading two different things. A written,
versioned definition is a contract with everybody who reads the measure. It
also keeps the tool out of the meaning: a definition names events, and an
adapter says how one tool's records become those events, so changing tracker
does not change the measure.

## Without it

Delivery figures become arguments about method. The engineering lead's cycle
time and the product lead's cycle time differ by a factor of three, and both are
right by their own reckoning. A change of tool or of workflow states silently
changes the measure, and the change shows up as a change in the team.

## How it is measured

This move is about the measures themselves, so it is read on the measures, not
on a change. The gate checks that each measure in the measures file has a
definition with an identifier and a version, stating what starts and stops the
clock or what is counted over what, which records are in, and which are left
out. It is read off the `definitions` block of `measures/measures.json`, the
skill's `references/definitions.md`, and the measures in the Skill-O ontology
the skill carries.

All eight measures meet this gate as shipped; the [index](../README.md#the-measures)
lists them.

Source: [sloop-measures](../../../skills/sloop-measures/SKILL.md), principles 3
and 6.
