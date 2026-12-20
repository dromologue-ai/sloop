# S-ship-09: reviewed by somebody who did not build it

> The change is reviewed before release by somebody who did not build it, and
> every finding is answered with a fix or a reason.

## Why it matters

The builder is the worst reader of their own work. A reviewer who did not build
the change, a person or a separate agent working from a fresh start, sees what
the author cannot. The reviewer is given the specification, the plan and the
change, never the builder's working notes, so they read the work rather than
the reasoning behind it. Every finding is answered with a fix or with evidence
that it is wrong. The highest-severity findings are fixed before release, or
the record says who accepted them and why.

## Without it

Review becomes approval. The reviewer reads the builder's explanation, agrees,
and signs. Findings are accepted politely without being checked, or dismissed
without evidence. When an agent both builds and reviews in the same context, the
review repeats the build's own blind spots.

## How it is measured

On each change the gate checks that the release record names a reviewer who is
not the builder, states what they were given, and lists each finding with its
severity and its answer, and that the reviewer checked the oracle's list of
inputs for each check against what the check reads. It is read off the release
record.

Across changes [change failure rate](../measures/change-failure-rate.md) lists
this move as evidence. Faults an independent reviewer would have caught reach
production and lead to rollbacks, hotfixes or incidents.

Source: [sloop-ship](../../../skills/sloop-ship/SKILL.md), principle 7.
