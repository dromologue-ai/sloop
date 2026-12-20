# Deployment frequency

The number of production deployments in the period, per sprint. Dimension:
throughput. Read against: change failure rate.

## Why it matters

Deployment frequency is how often the team puts change in front of users. Each
deployment is a chance to learn whether the change was worth making, so a team
that deploys rarely learns rarely. Frequent deployment also means each one is
small, which makes it easier to review, to diagnose and to undo. In the S Loop
it reads whether one change at a time is flowing, and whether each
verdict is opening the next change rather than waiting on a backlog.

## Without it

Releases become events. Each carries weeks of change, needs a coordinated
window, and fails in ways that take days to untangle. Because releases are
painful, the team releases less often, and each release grows larger. Nobody
notices the drift until a quarter has passed with three releases in it.

## How it is measured

**Count:** production deployments in the period, divided by the number of
sprints of it the deployment record covers, a sprint being fourteen days unless
the team sets its own. The current month and sprint are measured to the as-of
date. **Coverage:** the reading is made from the first day the record covers,
so a new repository has a reading on its first day, and it is marked as to
date, with the days covered, until the record covers the whole period. A
covered period with no deployments reads 0.0, which is a finding. A period
before the first deployment in the record is not read, because a missing
record is not a quiet sprint. **Maximum age:** 7 days.

By hand: count the production deployments in the period and divide by the
number of days you have a record for, times the days in a sprint, and say how
many days that was when the record does not cover the whole period.

It needs only the deployment record.

Deployment frequency is evidence for [S-method-05](../practices/S-method-05.md),
one change in flight, and [S-method-06](../practices/S-method-06.md), the verdict
opening the next change. It is read against [change failure
rate](change-failure-rate.md): deploying more often is worth nothing if more of
what is deployed fails.

Source: the deployment frequency definition in the [measures
skill](../../../skills/sloop-measures/references/definitions.md).
