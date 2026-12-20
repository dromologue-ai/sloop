# Cycle time

The elapsed time from a work item first entering an in-progress state to the
first production deployment that carries it. Read in days. Dimension:
throughput. Read against: change failure rate.

## Why it matters

Cycle time is how long work takes to reach the people it is for, once somebody
has started on it. It is the measure a business sponsor feels most directly:
the gap between deciding to do something and having it in use. In the S Loop
it is also a reading of batch size. Teams that keep one change in flight and cut
small tasks with their own checks move work from started to shipped quickly;
teams that start many things at once, or cut work by layer, see each item wait
on the others.

The clock stops at production, not at "done" in the tracker. Done is not in
production, and a measure that stops at done rewards closing tickets rather
than delivering.

## Without it

A team has no shared answer to "how long does it take us to deliver
something?" Estimates are made from memory, which is optimistic. Work in
progress grows without anyone noticing, because nothing shows items sitting in
progress for weeks. Improvements to the way of working cannot be shown to have
made any difference.

## How it is measured

**Start:** the first time the item entered an in-progress state. In Jira that
is read by status category, so a custom workflow needs no mapping. In GitHub
Issues, where a Project board's status keeps no readable history, it is the
earliest of an in-progress label being added, a pull request being linked, and
the first commit on a branch named for the issue. Reopening an item does not
restart the clock. **Stop:** the first production deployment at or after the
start whose linked work items include this one. **Population:** items in the
configured projects carried by a deployment in the period; epics are excluded
by default. **Aggregates:** the median, which is the reading, and the 85th
percentile. Never the mean: cycle times are heavily skewed, and one stuck item
moves a mean a long way. **Minimum evidence:** 5 items. **Maximum age:** 7 days.

By hand: list the items deployed in the period, subtract the date each first
moved to in progress from the date of the first release that included it, and
take the middle value.

It needs git, a deployment record (release tags, a recorded deployment step, or
Ship's release handovers) and a work tracker, either Jira or GitHub Issues,
chosen apart from where the code is hosted. A team with no tracker can read
each pull request as the work item, from its opening or first commit to
production. With no work items at all it reads "no source", and the other
measures are unaffected.

Cycle time is evidence for [S-method-05](../practices/S-method-05.md), one
change in flight, and [S-specify-05](../practices/S-specify-05.md), tasks small
enough to state their own check. It is read against [change failure
rate](change-failure-rate.md), so that speed is not bought by shipping things
that fail.

Source: the cycle time definition in the [measures
skill](../../../skills/sloop-measures/references/definitions.md).
