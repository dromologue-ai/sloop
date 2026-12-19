# Time to customer

The elapsed time from a change being committed to the first release to
customers that contains it. Read in hours. Dimension: throughput. Read against:
change failure rate.

## Why it matters

A change earns nothing until customers have it. Many teams deploy to
production well before customers see the change: behind a feature flag, in a
staged rollout, waiting for an app store review, or held for a launch date.
Time to customer reads the whole path, from code written to code in customers'
hands, and is the last of the three stop points the measures keep apart.

It is also the stop point that matters for learning. A hypothesis about
customer behaviour cannot be settled until customers have the change, so the
time to customer sets how quickly the loop can read a verdict from real signal.

## Without it

A team reports fast lead times to production and still learns slowly, because
finished, deployed changes sit dark for weeks. The delay belongs to nobody: it
is not in engineering's pipeline and not in the product team's backlog, so
nobody sees it. Experiments run late, verdicts arrive late, and the next change
is chosen before the last one has been read.

## How it is measured

**Start:** each commit's author date. **Stop:** the first release to customers
whose range, from the customer release before it, contains the commit. A
release recorded by the pipeline may name the version it released instead of a
commit, and is then timed against that version. **Population, exclusions and
aggregates:** as change lead time, with customer releases in place of
deployments, in hours. **Minimum evidence:** 5 commits. **Maximum age:** 7 days.

The team says what marks a customer release: a tag pattern such as `ga-*`, a
step in the release pipeline that records it with `measures.py record-release
--stage customer --of <version>`, or a handover line marked
`"stage": "customer"`. Until it does, the measure reads "no source".

By hand: as time to version, with the releases to customers.

Time to customer is evidence for [S-ship-04](../practices/S-ship-04.md), a
release instrumented so the hypothesis can be settled, and
[S-method-06](../practices/S-method-06.md), a verdict read from real signal. It
is read against [change failure rate](change-failure-rate.md), because reaching
customers sooner is no gain if more of what reaches them fails.

Source: the time to customer definition in the [measures
skill](../../../skills/sloop-measures/references/definitions.md).
