# Failed deployment recovery time

The elapsed time from a production deployment that failed to the first
recovery recorded against it. Read in hours. Dimension: throughput. Read
against: change failure rate.

## Why it matters

Every team ships failures sometimes. What decides the cost to users is how
long a failure stays in production. Recovery time reads that: from the
deployment that failed to the moment service was restored, by a fix, a
rollback or a resolved incident. A team that can recover in an hour can afford
to deploy often; a team that takes days cannot.

In the S Loop it reads whether releases are instrumented well enough to show
their own failures, and whether failures are traced to their cause rather than
guessed at.

## Without it

Outages are measured by how bad they felt. The team cannot tell whether its
investment in monitoring, rollback or on-call has made any difference. Fear of
long recoveries slows deployment, which makes each deployment larger, which
makes recovery harder.

## How it is measured

**Start:** a production deployment with at least one failure attributed to it,
by the same rules as [change failure rate](change-failure-rate.md). **Stop:** the
earliest recovery linked to that deployment. For a revert or hotfix, the first
deployment that shipped the fixing commit; for a release shipped with a
failed check, the next release whose checks passed; for an incident, the time it was
resolved; for a rollback or anything else, the time recorded with the script.
**Population:** failed deployments recovered in the period. A failed deployment
not yet recovered is left out of the reading and counted separately in the
quality block, so it is visible. **Aggregates:** the median and the 85th
percentile, in hours. **Minimum evidence:** 3 recovered deployments, since
failures are rare. **Maximum age:** 7 days.

By hand: for each failed deployment recovered in the period, subtract the time
of the deployment from the time service was restored, and take the median and
85th percentile.

It needs the deployment record and a record of failures and recoveries.

Recovery time is evidence for [S-ship-04](../practices/S-ship-04.md), the release
instrumented, and [S-ship-08](../practices/S-ship-08.md), root cause before the
fix. It is read against [change failure rate](change-failure-rate.md).

Source: the failed deployment recovery time definition in the [measures
skill](../../../skills/sloop-measures/references/definitions.md).
