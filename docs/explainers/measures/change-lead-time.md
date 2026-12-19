# Change lead time

The elapsed time from a change being committed to the first production
deployment that ships it with its full CI passed. Read in hours. Dimension: throughput. Read against:
rework rate.

## Why it matters

Change lead time reads the path from a finished piece of code to production:
review, integration, the pipeline and the release process. Where cycle time
starts when somebody begins work, lead time starts when the code is written,
so it isolates the delivery path from the time spent building. A long lead time
means finished work is waiting, in a review queue, a release train or a
manual approval, and waiting work is work nobody is learning from.

It needs nothing but git and the deployment record, so it can be read in any
repository from the first day, including one with no work tracker.

It is the middle of three stop points the measures keep apart. [Time to
version](time-to-version.md) stops earlier, when a version containing the
change is released, and [time to customer](time-to-customer.md) stops later,
when customers have it.

## Without it

Code sits finished for days or weeks without anyone seeing the queue. Releases
batch up, so each one carries more change and is harder to diagnose when it
fails. The team believes the delay is in building when it is in shipping,
and invests in the wrong fix.

## How it is measured

**Start:** each commit's author date, which survives a rebase. **Stop:** the
first production deployment whose range, from the deployment before it,
contains the commit, unless that deployment's checks failed. Then the clock
runs on to the next deployment whose checks did not fail, because a change is
not in production with its full CI passed until then. A team can switch this
off and stop at the first deployment whatever its checks. **Population:** commits shipped by a deployment in the
period. **Exclusions:** merge commits, which record a join rather than a change;
the measures script's own commits; and the commits shipped by the first
deployment in the record, whose range would otherwise reach back to the start
of the repository. **Aggregates:** the median and the 85th percentile, in hours.
**Minimum evidence:** 5 commits. **Maximum age:** 7 days.

By hand: for each deployment in the period, list the commits since the previous
one, leaving out merges, subtract each commit's time from the deployment's, and
take the median and 85th percentile.

Change lead time is evidence for [S-method-05](../practices/S-method-05.md), one
change in flight, and [S-specify-05](../practices/S-specify-05.md), tasks small
enough to state their own check. It is read against [rework
rate](rework-rate.md), because lead time can be cut by shipping changes that
then need fixing.

Source: the change lead time definition in the [measures
skill](../../../skills/sloop-measures/references/definitions.md).
