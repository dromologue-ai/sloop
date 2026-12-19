# S-measures-05: too little evidence reports that it cannot be read

> A measure with less evidence than its stated minimum, or a source older than
> its stated maximum age, reports that it cannot be read rather than reporting a
> number.

## Why it matters

A month with two deployments has no meaningful failure rate, and a source that
failed to answer has not reported a good month. Each definition states a
minimum evidence and a maximum age. A reading below the minimum is marked
`insufficient_evidence`; a reading from a stale or failed source is marked
`stale` or `source_failed`; none of them presents a value as current. Saying
"cannot be read" is more useful than a precise number built on nothing.

## Without it

A quiet month shows a change failure rate of zero and is celebrated. A tracker
whose credentials expired reports no in-progress work, and cycle time appears to
fall. Decisions are taken on figures built from two records, or from none, and
the precision of the number hides how little is behind it.

## How it is measured

The gate checks that each definition states its minimum evidence and maximum
age, and that any reading below the minimum or from a stale or failed source
carries the corresponding status with no value presented as current. It is read
off the `status` of each reading and the `sources` and `quality` blocks of the
measures file. The Skill-O ontology's shapes refuse a reading that cannot be
read but carries a value.

Source: [sloop-measures](../../../skills/sloop-measures/SKILL.md), principle 4.
