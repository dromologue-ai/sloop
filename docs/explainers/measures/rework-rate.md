# Rework rate

The percentage of production deployments in the period that were unplanned:
made to fix or undo something already in production. Dimension: instability.
Read against: change lead time.

## Why it matters

Change failure rate asks how often a deployment fails. Rework rate asks how
much of the deployment work is spent putting things right. A team can have a
modest failure rate and still spend a large share of its releases on
follow-up fixes, patches to patches, and reversals of changes that worked as
built but not as needed. That share is capacity not spent on new work. The DORA
research programme added rework rate to its measures in 2024.

In the S Loop it reads whether faults are being fixed at their root, whether
the inputs nobody anticipated were found before release, and whether the
enforced layer is catching what it should.

## Without it

Unplanned work hides inside planned work. Sprints are "nearly" delivered every
time because a third of the capacity went on fixes nobody scheduled. Root-cause
problems are patched repeatedly, and each patch counts as delivery.

## How it is measured

**Denominator:** production deployments in the period. **Numerator:** those that
were unplanned. A deployment is unplanned when it ships a revert, or a commit
whose subject names a fix ("Fix ...", "fix(api): ...", "hotfix: ...", by a
pattern the team can narrow), or when it recovered an earlier failure, such as
the deployment that fixed an incident, or when its handover line marks it
unplanned, or when it was recorded with the script as unplanned.
**Minimum evidence:** 5 deployments. **Maximum age:** 7 days.

By hand: count the production deployments in the period, count those that
carried a revert or a fix, recovered a failure, or were made only to put
something right, divide,
and multiply by 100.

It needs git and the deployment record.

Rework rate is evidence for [S-ship-08](../practices/S-ship-08.md), root cause
before any fix, [S-specify-06](../practices/S-specify-06.md), the failure modes
given tests, and [S-ship-02](../practices/S-ship-02.md), the enforced layer. It
is the measure [change lead time](change-lead-time.md) is read against, so that
a shorter lead time is not bought with more fixes.

Source: the rework rate definition in the [measures
skill](../../../skills/sloop-measures/references/definitions.md).
