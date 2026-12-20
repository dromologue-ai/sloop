# Change failure rate

The percentage of production deployments in the period that led to a failure
needing remediation: a rollback, an unplanned fix, or an incident attributed to
the deployment. Dimension: instability.

## Why it matters

Change failure rate is how often what reaches users breaks something. It is the
counterweight to every speed measure: a team can deploy more often and faster
by testing less, and this is where that shows. In the S Loop it reads whether
the practices meant to stop faults reaching production are working: the
enforced layer before release, test first, and review by somebody who did not
build the change.

## Without it

Failures are remembered as anecdotes: the bad release in March, the outage
before the holiday. Nobody can say whether things are getting better or worse.
Teams pressed for speed cut testing and review, and the cost shows up weeks
later as incidents that nobody connects to the decision.

## How it is measured

**Denominator:** production deployments in the period. **Numerator:** those
with at least one failure attributed to them; a deployment with two failures
counts once. **Attribution,** within a window after the deployment, seven days
by default: a revert is attributed to the deployment that first shipped what it
reverts; a hotfix, a commit whose subject matches the configured pattern, to
the last deployment before it; an incident to the latest deployment that
shipped a work item it is linked to; a release shipped with a failed check to
itself; and a rollback recorded with the script to the deployment it names. **Minimum evidence:** 5 deployments. **Maximum age:** 7
days.

By hand: count the production deployments in the period, count how many were
followed within seven days by a revert, hotfix, rollback or linked incident,
or went out with a failed check,
divide, and multiply by 100.

It needs a deployment record and a record of failures, which git usually
provides in its reverts and hotfixes. Check results add releases shipped with
a failed check, and an incident tracker adds incidents.

Change failure rate is evidence for [S-ship-02](../practices/S-ship-02.md), the
enforced layer before release, [S-ship-07](../practices/S-ship-07.md), test
first, and [S-ship-09](../practices/S-ship-09.md), review by somebody who did not
build it. Three measures are read against it:
[deployment frequency](deployment-frequency.md), [cycle time](cycle-time.md) and
[failed deployment recovery time](failed-deployment-recovery-time.md).

Source: the change failure rate definition in the [measures
skill](../../../skills/sloop-measures/references/definitions.md).
