# S-specify-04: every criterion is bound to a check by marker

> Every criterion is bound by marker to a check the standing harness runs.

## Why it matters

A criterion with no check is a wish. Each criterion or contract has a test
carrying its `// SPEC:` or `// CONTRACT:` marker, and the coverage check reads
the markers: it fails where a criterion has no test, where a marker points at
nothing, or where the regenerated traceability matrix differs from the
committed one. The binding is what turns written intent into something a
release can be judged against.

## Without it

Specifications and tests drift apart. Criteria are added with no test; tests
remain for requirements that were removed. Coverage reports measure lines of
code executed, which says nothing about whether each stated behaviour is
checked. Nobody can answer the question "which test proves this requirement?"

## How it is measured

On each change the gate checks that every criterion or contract has a test
carrying its marker, and that the coverage check finds no criterion without one
and no marker pointing at nothing. It is read off the test files and the
regenerated coverage matrix.

Across changes none of the eight measures lists this move as evidence. Its
release-time counterpart, [S-ship-02](S-ship-02.md), is the evidence for
[change failure rate](../measures/change-failure-rate.md), [rework
rate](../measures/rework-rate.md) and [releases shipped past a failed
check](../measures/releases-past-failed-check.md).

Source: [sloop-specify](../../../skills/sloop-specify/SKILL.md), principle 1.
