# Time to version

The elapsed time from a change being committed to the first released version
that contains it. Read in hours. Dimension: throughput. Read against: releases
shipped past a failed check.

## Why it matters

A version is the first point at which a change exists as something other
people can take: a numbered build, a package, an image with a tag. Time to
version reads how long finished code waits before it is put into one. It is the
first of three stop points the measures keep apart. Time to version ends when a
version is cut, [change lead time](change-lead-time.md) ends when the change
runs in production with its full CI passed, and [time to
customer](time-to-customer.md) ends when customers have it. Read together, the
gaps between them show where a change waits.

Teams that ship libraries, mobile apps or installed software often version far
more often than they deploy, and some deploy without ever cutting a version.
Neither is wrong, but only a measure that names its stop point can show which
one a team runs.

## Without it

"Shipped" means different things to different people in the same room. The
engineer means the build is published; the operations lead means it is in
production; the product owner means customers can use it. A single lead time
blurs the three, so a long wait between building and releasing is invisible,
and so is a release train that holds finished versions back for weeks.

## How it is measured

**Start:** each commit's author date. **Stop:** the first released version
whose range, from the version before it, contains the commit. **Population,
exclusions and aggregates:** as change lead time, with versions in place of
deployments: merges, the measures script's own commits and the first version's
unbounded range are left out, and the median and 85th percentile are read in
hours. **Minimum evidence:** 5 commits. **Maximum age:** 7 days.

The team says what marks a version: a tag pattern such as `v*`, a step in the
build pipeline that records each version with `measures.py record-release
--stage version`, or a line in the release handover. Until it does, the measure
reads "no source" and affects nothing else.

By hand: for each version released in the period, list the commits since the
version before it, leaving out merges, subtract each commit's time from the
version's, and take the median and 85th percentile.

Time to version is evidence for [S-ship-06](../practices/S-ship-06.md), a
complete versioned bundle, and [S-method-05](../practices/S-method-05.md), one
change in flight. It is read against [releases shipped past a failed
check](releases-past-failed-check.md), because versions cut faster are worth
nothing if they go out past a red check.

Source: the time to version definition in the [measures
skill](../../../skills/sloop-measures/references/definitions.md).
