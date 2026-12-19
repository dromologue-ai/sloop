# S-ship-02: the enforced layer runs before release

> The enforced layer runs before release: the full suite and the coverage
> check, with no criterion unbound, no marker pointing at nothing, and no drift
> in the regenerated matrix.

## Why it matters

The S Loop has two layers of validation, and only one of them blocks. The
enforced layer is what a machine can check: the full test suite passes, every
criterion is bound to a test, no marker points at nothing, and the
traceability matrix regenerates identical to what is committed. It runs before
every release in every tier. The advisory layer, which covers judgements such
as whether the specification is complete and unambiguous, reports and blocks
nothing.

## Without it

Releases go out with failing tests marked as known failures, criteria that no
test checks, and a traceability matrix that was last accurate several releases
ago. The team stops trusting the suite, so a red build stops meaning anything.
Failures that the suite would have caught reach production.

## How it is measured

On each change the gate checks that the suite passes, the coverage check
passes, and `TRACEABILITY.md` regenerates identical to what is committed. It is
read off the suite's own output and the regenerated matrix.

Across changes three measures list this move as evidence. [Change failure
rate](../measures/change-failure-rate.md) and [rework
rate](../measures/rework-rate.md) rise when faults the suite would have caught
reach production. [Releases shipped past a failed
check](../measures/releases-past-failed-check.md) reads the lapse directly: the
share of deployments whose commit had a failed check.

Source: [sloop-ship](../../../skills/sloop-ship/SKILL.md), principle 3.
