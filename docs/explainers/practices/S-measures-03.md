# S-measures-03: a measure reports and blocks nothing

> A measure reports and blocks nothing.

## Why it matters

A measure reports on the loop across many changes; a gate decides one change.
The two must not be confused. A measure turned into a gate is gamed within a
quarter, and the gate it became stops meaning anything. So no build, release or
merge is stopped by a measure's value, and the script's collection and status
commands succeed whatever the readings are.

## Without it

Somebody sets a threshold: no release if change failure rate is above 15 per
cent. Within weeks, failures are reclassified, hotfixes are renamed, and small
releases are batched to dilute the rate. The number improves and the system
does not. Worse, the team now has an incentive to hide the records the
measure reads.

## How it is measured

The gate checks that no build, release or merge is stopped by a measure's
value, and that the script's collection and status commands succeed whatever
the readings are; only an invalid measures file fails its own validation. It is
read off the pipeline configuration and the release record.

Source: [sloop-measures](../../../skills/sloop-measures/SKILL.md), principle 2.
