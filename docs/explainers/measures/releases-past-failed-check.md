# Releases shipped past a failed check

The percentage of production deployments, among those whose check result is
known, whose deployed commit had a failed check. Dimension: assurance. Read
against: deployment frequency.

## Why it matters

A test suite and its pipeline checks are the team's statement of what must be
true before something ships. This measure reads how often that statement was
overridden: a deployment went out even though a check on the exact commit
deployed had failed, timed out or been cancelled. Some of those overrides are
deliberate and reasonable, such as a policy finding with an owner and a due
date, which Ship allows. The measure does not block them. It reports how often
they happen, so the team can see whether an exception is becoming a habit.

## Without it

Red builds become normal. A flaky test is ignored once, then always. Releases
go out over failed checks because "that one always fails", and the day it fails
for a real reason, nobody looks. Claims that "the tests passed" are made about a
commit other than the one deployed.

## How it is measured

**Denominator:** deployments in the period whose check result is known.
**Numerator:** those whose result is failed. **Result:** read from the CI
platform for the commit each deployment shipped (the first adapter reads
GitHub's check runs and commit statuses), from the handover line, or from a
recording. A check that failed, timed out, was cancelled or needed action counts
as failed; a commit whose checks have not all finished has no result yet. The
team can narrow the checks read to those it treats as required.
**Exclusions:** deployments with no known result, which are counted in the
quality block. **Minimum evidence:** 5 deployments. **Maximum age:** 7 days.

By hand: for each production deployment in the period, look up whether every
check on the deployed commit had passed, count those with a failure, divide by
those you could look up, and multiply by 100.

It needs the CI platform's check results, or the release handovers.

The measure is evidence for [S-ship-02](../practices/S-ship-02.md), the enforced
layer before release, and [S-ship-10](../practices/S-ship-10.md), no claim of
done without fresh evidence. It is read against [deployment
frequency](deployment-frequency.md), so that releasing more often is not bought
by releasing over failures.

Source: the releases shipped past a failed check definition in the [measures
skill](../../../skills/sloop-measures/references/definitions.md).
