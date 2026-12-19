# S-measures-04: a changed definition raises its version and recomputes the history

> A change of definition raises that definition's version and recomputes the
> history under it; two definitions are never spliced into one series.

## Why it matters

Definitions improve. When one changes, the readings taken under the old
definition and those under the new one measure different things, and a chart
that joins them shows a step that is not a change in the team. Raising the
definition's version, dating the change, and recomputing the history under the
new version keeps every series consistent with itself.

## Without it

A team changes how cycle time is counted, the figure halves, and the change is
reported as an improvement. Months later somebody notices, and every
comparison made in between is suspect. Alternatively, nobody dares improve a
flawed definition because it would break the trend line.

## How it is measured

The gate checks that every reading carries the version of the definition it was
read under, that a changed definition carries a raised version and the date of
the change, and that readings under different versions are never compared as
one series. It is read off the `definition_version` of each reading and the
definitions reference.

Source: [sloop-measures](../../../skills/sloop-measures/SKILL.md), principle 3.
