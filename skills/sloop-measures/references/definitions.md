# The measure definitions

Each measure is defined once here, with its version, a worked calculation a
team can follow by hand, and the acceptance criteria the script is tested
against. The tests in `../scripts/tests/` carry these criteria as `SPEC:`
markers. A change to a definition raises its version, adds a dated line to its
history, and recomputes the history under the new version (S-measures-04).

Definitions name events, never tools. How each tool's records become events is
in [setup.md](setup.md).

## The events

| Event | What it records | Where it comes from |
|---|---|---|
| `work_item.started` | The first time a work item entered an in-progress state | The work tracker: Jira's status history, read by status category, or a GitHub issue's timeline; or, for a team with no tracker, a pull request's opening or first commit |
| `work_item.done` | The last time a work item entered a done state, where it is still done | The same; for a pull request, its merge |
| `change.committed` | A commit, timed when it was written, linked to the first deployment that shipped it | Git, between one deployment and the one before it |
| `deployment.succeeded` | A production deployment, with the work item keys in the commits it shipped | Release tags, a recorded deployment step, or Ship's release handover |
| `deployment.unplanned` | A deployment made to fix or undo something already in production | A revert, fix or hotfix among the commits it shipped, its handover, or its recording; and the deployment that recovered a failure, counted by the rework rate |
| `deployment.checked` | Whether the commit a deployment shipped had a failed check, as `kind` passed or failed | The CI platform's check results, the handover, or the recording |
| `failure.attributed` | A failure needing remediation, linked to the deployment it is attributed to | Reverts, hotfixes, releases shipped with a failed check, recorded rollbacks, incidents |
| `failure.recovered` | The failure of a deployment recovered, linked to that deployment | The deployment that shipped the revert or hotfix, the next deployment whose checks passed, a resolved incident, or a recording |
| `incident.opened` | An incident, with the work items it is linked to | The incident record |
| `incident.resolved` | The incident resolved | The incident record |
| `obligation.discharged` | A selected obligation whose check passed at a release, linked to the release | The handover's obligations line, the named CI check that encodes the obligation, or a recording |
| `obligation.outstanding` | A selected obligation whose check failed or did not run at a release | The same |
| `version.released` | A version released, such as a build published as a numbered version | Version tags, releases published on the code host, a recording from the build pipeline, or a handover line marked `"stage": "version"` |
| `loop.step` | One step of an S Loop run (`kind` is `scope`, `scaffold`, `specify`, `build`, `review`, `fix`, `release` or `verdict`), against the change it belongs to; a fix links the finding or failed check it answers | Recorded with `record-step` as each step ends |
| `event.withdrawn` | A recorded event withdrawn, `ref` naming it, with a short `reason`; the withdrawn event stays in the record and no reading counts it | Recorded with `record-step --withdraw` |
| `customer.released` | A release reaching customers, such as general availability or an app store release | Customer release tags, releases published on the code host, a recording from the release pipeline, or a handover line marked `"stage": "customer"` |

| `pull_request.merged` | A merged pull request: when it was opened and merged, its merge commit, the team it came from, the stories it names and the feature it belongs to | The code host's pull requests, read once merged (the ledger, below) |

The commits the measures script writes itself, those whose subject starts
`measures:`, are data rather than change, and no event is made from them.

## Three stop points

A change passes three points on its way out, and teams mean different ones when
they say it has shipped. The measures keep them apart, each with its own
signal:

| Stop point | What it means | Measure | Signalled by |
|---|---|---|---|
| Version | A numbered version containing the change has been released | time to version | `stages.version` |
| Production | The change is running in production and its full CI has passed | change lead time | `deployments` |
| Customer | The change has been released to customers | time to customer | `stages.customer` |

A team sets up each stop point with release tags of its own pattern, the
releases it publishes on its code host (drafts and pre-releases are left out),
a recording from its build or release pipeline, or the release handovers, or
leaves it off. A stop point nobody has set up reads "no source" and affects
nothing else. All three start from the same `change.committed` times, so the
gaps between them show where a change waits: before it is versioned, between a
version and production, or between production and customers.

Every event holds an identifier, a time in UTC, its source, a reference such as
an issue key or a tag, and its links. It holds no summary, title, name or
description, and the schema refuses one.

## Cycle time

**Version 1.0.0, 2026-12-17.** The elapsed time from a work item first entering
an in-progress state to the first production deployment that carries it.

- **Start:** the first `work_item.started`. In Jira the in-progress state is
  read by status category, not status name, so a custom workflow needs no
  mapping. In GitHub Issues, whose Project Status field keeps no history the
  API can read, it is the earliest of an in-progress label being added, a pull
  request being linked, and the first commit on a branch named for the issue.
  The clock does not restart when an item is reopened. A team that keeps no
  work tracker can treat each pull request as the work item
  (`work_items.source` is `pull_requests`): it starts at the earlier of the
  pull request being opened and its first commit being written, and is done
  when merged; one closed without merging is never done.
- **Stop:** the first `deployment.succeeded` at or after the start whose links
  include the item's key. "Done" in the tracker is not the stop: done is not in
  production.
- **Population:** work items in the configured projects, carried by a
  deployment in the period. The item belongs to the period of the deployment
  that carried it.
- **Exclusions:** issue types listed in `work_items.exclude_issue_types`
  (epics by default), and items never carried by a deployment.
- **Aggregates:** the median, which is the reading's value, and the 85th
  percentile, by linear interpolation between the closest ranks. Never the mean:
  cycle times are heavily skewed, and one stuck item moves a mean a long way.
- **Periods:** each calendar month, each sprint, and the rolling 30 and 90
  days to the as-of date. A sprint is two weeks unless `sprints.length_days`
  says otherwise, counted from `sprints.start`, which is the first day of any
  sprint (default 2024-01-01, a Monday), and is named by its first day, such
  as `sprint-2026-12-14`. The current month and sprint are read to the as-of
  date. Twelve months and thirteen sprints are kept, none before the first
  deployment in the record, so a young repository has a trend from its second
  sprint. When the configuration sets `measured_from` to a day, written
  YYYY-MM-DD, no reading counts an event dated before it, except the start of
  a clock (a commit written, an item started) whose clock stops on or after
  it; the events stay in the store, and the first deployment in the record is
  the first on or after that day.
- **Minimum evidence:** 5 items. **Maximum age:** 7 days.
- **Evidence for:** S-specify-05, tasks small enough to state their own check;
  S-method-05, one change in flight.

**By hand.** List the items deployed in the period. For each, take the date it
first moved to an in-progress status and the date of the first production
release that included it, and subtract. Sort the durations; the middle one is
the median. For the 85th percentile of n durations, take position
(n − 1) × 0.85 counting from 0, and interpolate between the two durations
either side of it.

**Acceptance criteria.**

- **AC-CT-01.** Given five items deployed in the period with cycle times of 1,
  2, 4, 5 and 10 days, the reading is a median of 4.0 and an 85th percentile of
  7.0, with n of 5 and the definition's version recorded.
- **AC-CT-02.** Given an item that moved to in progress, to done, back to to do,
  to in progress again and to done, the start is the first move to in progress
  and the done time is the last move to done.
- **AC-CT-03.** Given an item started after one deployment that lists its key
  and before a second, the clock stops at the second.
- **AC-CT-04.** Given fewer items than the minimum evidence, the reading's
  status is `insufficient_evidence` and it carries no value, only n.
- **AC-CT-05.** Given no work item source, the reading's status is `no_source`.
- **AC-PER-01.** Given deployments from the middle of one month to the middle
  of the next, every measure has a reading for each sprint from the first
  deployment's sprint to the as-of date's, each sprint runs fourteen days from
  the default start, a sprint's reading names no event file, and every reading
  validates; given a configured start and length, the sprints follow them.
- **AC-PER-02.** Given `measured_from` set to a day, a deployment, a failure
  and a release before it are in no reading and no period starts before that
  day's sprint, while a commit written before it and shipped after it still
  gives a lead time; given a day not written YYYY-MM-DD, `validate` names the
  setting; and the dashboard counts no event dated before it.
- **AC-PR-01.** Given pull requests as the work items, a merged pull request
  started at the earlier of its opening and its first commit and was done at
  its merge; one closed without merging is never done; one outside the
  lookback is not read; no title, body or commit message reaches an event; and
  a squash merge's subject naming the pull request carries it.

## Change failure rate

**Version 1.1.0, 2026-12-20.** The percentage of production deployments in the
period that led to a failure needing remediation: a rollback, an unplanned
fix, an incident attributed to the deployment, or a release shipped with a
failed check.

- **Denominator:** `deployment.succeeded` events in the period.
- **Numerator:** those deployments with at least one `failure.attributed`
  linked to them. A deployment with two failures counts once.
- **Attribution,** within `failures.attribution_window_days` (7 by default)
  after the deployment:
  - a **revert** commit is attributed to the deployment that first shipped the
    commit it reverts;
  - a **hotfix**, a commit whose subject matches `failures.hotfix_pattern`, is
    attributed to the last deployment before it;
  - an **incident** is attributed to the latest deployment that shipped a work
    item the incident is linked to;
  - a **failed check**: a deployment whose commit had a failed check
    (`deployment.checked` of kind `failed`) is itself the failure, since what
    it shipped needs a further release to put right;
  - a **rollback** or other failure recorded with `measures.py record-failure`
    is attributed to the deployment it names.

  `failures.sources` chooses among `reverts`, `hotfixes`, `failed_checks` and
  `recorded`; all four are on by default.
- **Periods, minimum evidence and maximum age:** as cycle time, with the
  minimum counted in deployments.
- **Evidence for:** S-ship-02, the enforced layer before release; S-ship-07,
  test first; S-ship-09, review by somebody who did not build it.

**By hand.** Count the production deployments in the period. Count how many of
them were followed within seven days by a revert of something they shipped, a
hotfix, a rollback, or an incident linked to work they shipped, or shipped
with a check that had failed. Divide the
second count by the first and multiply by 100.

**Acceptance criteria.**

- **AC-CFR-01.** Given eight deployments, one with two failures attributed and
  another with one, the reading is 2 of 8, 25.0 per cent.
- **AC-CFR-02.** Given a revert two days after the deployment that shipped the
  reverted commit, the revert is attributed to that deployment; given a revert
  eleven days after, it is not attributed.
- **AC-CFR-03.** Given a hotfix commit after a deployment and within the
  window, it is attributed to the last deployment before it.
- **AC-CFR-04.** Given an incident linked to an item shipped by two
  deployments, it is attributed to the later of the two inside the window, and
  an incident outside the window is not attributed.
- **AC-CFR-05.** Given five deployments whose checks passed, failed, failed,
  passed and failed, the three that failed are failures, the reading is 3 of
  5, 60.0 per cent, and each event validates.

**History.** 1.1.0, 2026-12-20: a release shipped with a failed check is a
failure. 1.0.0, 2026-12-17: first definition.

## Change lead time

**Version 1.1.0, 2026-12-19.** The elapsed time from a change being committed
to the first production deployment that ships it with no failed check: the
change is in production and its full CI has passed.

- **Start:** each `change.committed`, timed when the commit was written, its
  author date, which survives a rebase.
- **Stop:** the `deployment.succeeded` that first shipped the commit, the first
  deployment whose range, from the deployment before it, contains it, unless
  that deployment's check result is failed. Then the clock runs on to the next
  deployment whose result is not failed. A deployment with no known result
  counts, and the quality block reports how many deployments had none.
  `deployments.require_passed_checks: false` stops the clock at the first
  deployment whatever its checks.
- **Population:** commits shipped by a deployment in the period. A commit
  belongs to the period of the deployment that shipped it.
- **Exclusions:** merge commits, which record a join rather than a change; the
  script's own `measures:` commits; and the commits shipped by the first
  deployment in the record, whose range has no lower bound and would otherwise
  reach back to the first commit in the repository.
- **Aggregates:** the median and the 85th percentile, as cycle time, in hours.
- **Periods:** as cycle time. **Minimum evidence:** 5 commits. **Maximum age:**
  7 days.
- **Evidence for:** S-method-05, one change in flight; S-specify-05, tasks small
  enough to state their own check.
- **Read against:** rework rate. Lead time can be cut by shipping changes that
  then need fixing.

**By hand.** For each production deployment in the period, list the commits
since the deployment before it, leaving out merges. For each, subtract the time
it was written from the time of the deployment. Take the median and the 85th
percentile of all the durations, as for cycle time.

**Acceptance criteria.**

- **AC-LT-01.** Given five commits written 1, 2, 4, 5 and 10 hours before the
  deployment that shipped them, the reading is a median of 4.0 hours and an
  85th percentile of 7.0, with n of 5.
- **AC-LT-02.** Given a history whose first tag ships everything before it, a
  `measures:` commit and a merge commit, none of those is counted, and the
  commits written after the first tag and shipped by the second are.
- **AC-LT-03.** Given commits shipped by a deployment whose check failed and a
  deployment six hours later whose checks passed, the lead time stops at the
  second; with `require_passed_checks` off, it stops at the first.

**History.** 1.1.0, 2026-12-19: the stop requires no failed check, so the
measure reads time to production with full CI passed. 1.0.0, 2026-12-19: first
version.

## Time to version

**Version 1.0.0, 2026-12-19.** The elapsed time from a change being committed
to the first released version that contains it.

- **Start:** each `change.committed`, as change lead time.
- **Stop:** the `version.released` whose range, from the version before it,
  contains the commit.
- **Population, exclusions, aggregates and periods:** as change lead time, with
  versions in place of deployments. **Minimum evidence:** 5 commits.
  **Maximum age:** 7 days.
- **A change with no version of its own** (a small follow-up merged between
  two versions) records its `release` step at its merge commit, linking the
  pull request, and its commits count towards the next version: their time to
  version runs to that version, exactly as for any other commit in its range.
  A `release` step is never read as a version.
- **Signal:** `stages.version` in the configuration: `tags` with a
  `tag_pattern`, `recorded` from the build pipeline with
  `measures.py record-release --stage version --ref <version> --sha <commit>`,
  or `handovers`. Off (`none`) until set up.
- **Evidence for:** S-ship-06, a complete versioned bundle; S-method-05, one
  change in flight.
- **Read against:** releases shipped past a failed check. Versions cut faster
  are worth nothing if they go out past a red check.

**By hand.** For each version released in the period, list the commits since
the version before it, leaving out merges, and subtract each one's time from
the version's. Take the median and 85th percentile.

**Acceptance criteria.**

- **AC-TV-01.** Given version, production and customer tags of different
  patterns, each stop point is read from its own tags: six daily versions two
  hours after each commit read a median of 2.0 hours, and a customer release
  on 8 December of six changes committed on 1 to 6 December reads a median of
  108.0 hours.
- **AC-TV-03.** Given a change merged with no version of its own, its
  `release` step recorded at the merge, and a version tagged afterwards, the
  change's commit is counted in time to version up to that later version, and
  the reading is the same as with no `release` step recorded at all.
- **AC-TV-02.** Given no version or customer source, both measures read
  `no_source` with no value, and change lead time is unaffected.

## Time to customer

**Version 1.0.0, 2026-12-19.** The elapsed time from a change being committed
to the first release to customers that contains it.

- **Start:** each `change.committed`, as change lead time.
- **Stop:** the `customer.released` whose range, from the customer release
  before it, contains the commit. A recorded customer release may name the
  version it released with `--of`, and is then timed against that version's
  commit.
- **Population, exclusions, aggregates and periods:** as change lead time, with
  customer releases in place of deployments. **Minimum evidence:** 5 commits.
  **Maximum age:** 7 days.
- **Signal:** `stages.customer`: `tags`, `recorded` from the release pipeline
  with `measures.py record-release --stage customer --ref <release> --of
  <version>`, or `handovers` lines marked `"stage": "customer"`. Off until set
  up.
- **Evidence for:** S-ship-04, a release instrumented so the hypothesis can be
  settled; S-method-06, a verdict read from real signal, which needs customers
  to have the change.
- **Read against:** change failure rate. Reaching customers sooner is no gain if
  more of what reaches them fails.

**By hand.** As time to version, with the releases to customers.

**Acceptance criteria.**

- **AC-TC-01.** Given versions recorded by the build pipeline and a customer
  release recorded with the version it released, time to version reads from
  the recordings, and the customer release carries that version's commit and
  names it in its links.
- **AC-TC-02.** Given a handover with a production line and a line marked
  `"stage": "customer"`, the first is a production deployment only and the
  second a customer release only.

## Deployment frequency

**Version 3.0.0, 2026-12-20.** The number of production deployments in the
period, per sprint.

- **Count:** `deployment.succeeded` events in the period, divided by the
  number of sprints of it the deployment record covers, a sprint being
  `sprints.length_days` days (fourteen by default). The current month and
  sprint are measured to the as-of date.
- **Coverage:** the record covers a period from the first deployment it holds,
  or from the period's start if that is later, counted in whole days. The
  reading is made from the first day the record covers, and is marked as to
  date (`complete` false, with the days covered) until the record covers the
  whole period. A covered period with no deployments reads 0.0, which is a
  finding; a period before the first deployment in the record is not read,
  because a missing record is not a quiet sprint.
- **Periods:** as cycle time. **Minimum evidence:** the coverage above.
  **Maximum age:** 7 days.
- **Evidence for:** S-method-05, one change in flight; S-method-06, the verdict
  opening the next change.
- **Read against:** change failure rate. Deploying more often is worth nothing
  if more of what is deployed fails.

**By hand.** Count the production deployments in the period and divide by the
number of days in it you have a record for, times the days in a sprint. Say how
many days that was when the record does not cover the whole period.

**Acceptance criteria.**

- **AC-DF-01.** Given six deployments in the 30 days to the as-of date, and a
  record starting before them, the reading is 2.8 deployments a sprint, and
  1.4 when sprints are set to seven days.
- **AC-DF-02.** Given a month inside the record with no deployments, the
  reading is 0.0 and readable; given a month the record covers seventeen days
  of, it is read over those seventeen days; given a month or window the record
  covers four days of, it is read over those four days and is not complete.

**History.** 3.0.0, 2026-12-20: read from the first day the record covers,
marked as to date, rather than waiting for seven days. 2.0.0, 2026-12-20: per sprint rather than per week. 1.1.0,
2026-12-20: a period is read over the days the record
covers once it covers seven, so a young repository has a reading. 1.0.0,
2026-12-19: first definition.

## Rework rate

**Version 2.0.0, 2026-12-20.** The percentage of production deployments in the
period that were unplanned: made to fix or undo something already in
production.

- **Denominator:** `deployment.succeeded` events in the period.
- **Numerator:** those that were unplanned. A deployment is unplanned when it
  ships a revert, or a commit whose subject matches `rework.fix_pattern` (by
  default a fix, a bug fix or a hotfix: "Fix ...", "Fixes ...", "fix(api):
  ...", "hotfix: ..."), or when its handover line carries `"unplanned": true`,
  or when it was recorded with `record-deployment --unplanned`. The deployment
  that recovered a failure is unplanned too: the last deployment after the
  failed one and at or before its `failure.recovered`, which for a revert, a
  fix or a passing check is the deployment that shipped it, and for a resolved
  incident the last one before it was resolved. A fix commit marks its own
  deployment as rework; only the narrower `failures.hotfix_pattern` marks the
  deployment before it as failed, so ordinary fixes do not raise the change
  failure rate.
- **Periods, minimum evidence and maximum age:** as change failure rate.
- **Evidence for:** S-ship-08, root cause before any fix; S-specify-06, the
  failure modes given tests; S-ship-02, the enforced layer.
- **Read against:** change lead time.

The DORA research programme added rework rate in 2024. Change failure rate asks
how often a deployment fails; rework rate asks how much of the deployment work
is spent putting things right.

**By hand.** Count the production deployments in the period. Count how many of
them carried a revert or a hotfix, or were made only to put something right.
Divide the second count by the first and multiply by 100.

**Acceptance criteria.**

- **AC-RW-01.** Given eight deployments, one shipping a revert and one shipping
  a hotfix, those two are unplanned and the reading is 2 of 8, 25.0 per cent.
- **AC-RW-02.** Given a handover line with `"unplanned": true`, or a deployment
  recorded with `--unplanned`, that deployment is unplanned.
- **AC-RW-03.** Given nine deployments whose commits are named "Fix ...",
  "fix(api): ...", "Fixes ...", "Bugfix: ..." and "Fixed ..." on five of them,
  and "Prefix ..." on another, the five are unplanned, the reading is 5 of 9,
  and the change failure rate counts none of them; a `rework.fix_pattern` that
  is not a regular expression is named by `validate`.
- **AC-RW-04.** Given incidents recovered on later days, the last deployment
  at or before each recovery and after the failed one is unplanned, and an
  incident resolved with no such deployment adds none.

**History.** 2.0.0, 2026-12-20: a deployment shipping a fix of any name, and
the deployment that recovered a failure, are unplanned, so a young product's
fixes are counted. 1.0.0, 2026-12-19: first definition.

## Failed deployment recovery time

**Version 1.1.0, 2026-12-20.** The elapsed time from a production deployment
that failed to the first recovery recorded against it.

- **Start:** a `deployment.succeeded` with at least one `failure.attributed`.
- **Stop:** the earliest `failure.recovered` linked to that deployment, at or
  after it: for a revert or a hotfix, the first deployment that shipped the
  fixing commit; for a release shipped with a failed check, the next
  deployment whose checks all passed; for an incident, the time the incident
  was resolved; for a
  rollback or anything else, the time given to
  `measures.py record-recovery`.
- **Population:** failed deployments recovered in the period. A deployment
  belongs to the period of its recovery. A failed deployment with no recovery
  yet is left out of the reading and counted in the quality block as
  `failures_unrecovered`.
- **Aggregates:** the median and the 85th percentile, in hours.
- **Minimum evidence:** 3 recovered deployments, since failures are rare.
  **Maximum age:** 7 days.
- **Evidence for:** S-ship-04, the release instrumented; S-ship-08, root cause.
- **Read against:** change failure rate.

**By hand.** For each failed deployment recovered in the period, subtract the
time of the deployment from the time service was restored: when the fix was
deployed, the rollback finished or the incident was resolved. Take the median
and the 85th percentile.

**Acceptance criteria.**

- **AC-RT-01.** Given a deployment at 12:00 whose commit is reverted at 14:00
  and the revert deployed at 18:00, the deployment recovered at 18:00, 6.0
  hours after it.
- **AC-RT-02.** Given a failed deployment with two recoveries, the earlier is
  used; given a failed deployment with none, it is left out and counted in
  `failures_unrecovered`.
- **AC-RT-03.** Given an incident attributed to a deployment and resolved, the
  deployment recovered when the incident was resolved.
- **AC-RT-04.** Given two releases in a row shipped with a failed check, both
  recovered at the next release whose checks passed; a failed one with no
  passing release after it is counted in `failures_unrecovered`; and fewer
  than three recoveries read `insufficient_evidence`.

**History.** 1.1.0, 2026-12-20: a release shipped with a failed check recovers
at the next release whose checks passed. 1.0.0, 2026-12-19: first definition.

## Releases shipped past a failed check

**Version 1.0.0, 2026-12-19.** The percentage of production deployments, among
those whose check result is known, whose deployed commit had a failed check.

- **Denominator:** deployments in the period with a `deployment.checked`.
- **Numerator:** those whose result is `failed`.
- **Result:** read from the CI platform for the commit each deployment shipped
  (the GitHub adapter reads check runs and commit statuses), from the handover
  line's `"checks"` field, or from `record-deployment --checks`. A check that
  failed, timed out, was cancelled or needed action is failed; a commit whose
  checks have not all finished has no result yet. `checks.names` narrows the
  checks read to those the team treats as required; empty reads them all.
- **Exclusions:** deployments with no known result, reported in the quality
  block as `deployments_without_check_result`.
- **Periods, minimum evidence and maximum age:** as change failure rate.
- **Evidence for:** S-ship-02, the enforced layer before release; S-ship-10, no
  claim of done without fresh evidence.
- **Read against:** deployment frequency.

A measure never blocks (S-measures-03), and this one reports releases that
went out past a check; it does not stop one. Where a team ships past a failed
check on purpose, as Ship allows for a policy finding with an owner, the
reading is how often that happened.

**By hand.** List the production deployments in the period. For each, look up
whether every check on the deployed commit had passed. Count those with a
failed check, divide by those you could look up, and multiply by 100.

**Acceptance criteria.**

- **AC-CHK-01.** Given six deployments, five with a known result of which one
  failed, the reading is 1 of 5, 20.0 per cent, and one in six deployments has
  no check result.
- **AC-CHK-02.** Given a commit with a failed check run, or a commit status in
  error, the result is failed; one with a check still running has no result;
  one whose checks all succeeded has passed; and with `checks.names` set, a
  failure in a check not named is ignored.
- **AC-CHK-03.** Given no check source and no recorded results, the status is
  `no_source`.
- **AC-CHK-04.** With no checks named, the measures job's own check on the
  commit, `sloop-measures`, is left out: it measures the release and is no
  part of it, and it fails on purpose while a verdict is overdue. Named in
  `checks.names`, it counts like any other.
- **AC-CHK-05.** A result is a judgement of the checks that counted when it
  was read, and the checks source records them as `counting`. When the team
  names different ones, every result read from the code host is read again;
  while they stay the same, a result is asked for once.

## Obligations discharged

**Version 1.0.0, 2026-12-19.** The percentage of selected obligations whose
check passed at the release that carried them.

- **Denominator:** the `obligation.discharged` and `obligation.outstanding`
  events in the period: one per obligation in the selected set (S-scaffold-01)
  per release.
- **Numerator:** the discharged ones.
- **Source:** each release handover carries one line naming the selected
  obligations whose policy check passed and those whose check failed or was not
  evaluated:

  ```markdown
  <!-- sloop-obligations: {"release": "2026.12.1", "discharged": ["OB-01", "OB-02"], "outstanding": ["OB-03"]} -->
  ```

  Where each selected obligation is encoded as a named check in CI, as
  S-scaffold-05 asks, the obligations can be read from the checks instead:
  `obligations.source` is `checks` and `obligations.names` lists the checks.
  At each release, a named check that passed on the released commit is
  discharged, and one that failed or did not run is outstanding; while any is
  still running the release is read again next time. A check's name becomes
  the obligation's identifier with each run of other characters replaced by a
  hyphen, so `analyse (python)` is `analyse-python`. A team not using the S
  Loop records the same with `measures.py record-obligations`. An obligation is placed at the time of the
  release it names, or at the line's `"at"` where the release is not in the
  deployment record.
- **Without obligations:** a repository that keeps no obligations reads
  `no_source`, never a zero, and every other measure is unaffected.
- **Periods, minimum evidence and maximum age:** as change failure rate, with
  the minimum counted in obligations.
- **Evidence for:** S-scaffold-01, obligations selected from the constitution;
  S-scaffold-05 and S-scaffold-06, their checks standing and running from the
  first commit.
- **Read against:** change lead time.

**By hand.** For each release in the period, take its handover's list of
selected obligations and count those whose check passed. Add up across the
releases, divide by the total selected, and multiply by 100.

**Acceptance criteria.**

- **AC-OB-01.** Given one release discharging three obligations with one
  outstanding, and another discharging two, the reading is 5 of 6, 83.3 per
  cent; a line left as the template's placeholder is not read.
- **AC-OB-02.** Given a repository with no obligations recorded, the status is
  `no_source`.
- **AC-OB-03.** Given four named obligation checks at a release, of which two
  passed, one failed and one did not run, two are discharged and two
  outstanding; given one still running, nothing is read for that release; and
  given obligation checks with no check source, the obligations source reads
  `not_configured`.

## Readings to date

A team that has just started measuring has no complete period: the current
sprint, the month and both rolling windows hold only the days measured so far.
Since schema 1.8.0 every reading says what it covers, and a reading with too
little evidence carries what is known so far, marked as to date.

- **Covered:** `covered.from` is the later of the period's start and the start
  of the record, which is `measured_from` or, when that is unset, the first
  event that is not the start of a clock. `covered.to` is the earlier of the
  period's last day and the as-of date. Both are days, `to` inclusive, and
  `covered.days` counts the days between them, the as-of date counting as a
  whole day, so a reading does not move with the hour it is taken.
- **Complete:** `complete` is true only when the period has ended by the as-of
  date and the record covers it from its first day. A rolling window is
  complete when the record starts on or before its first day. A reading that
  is not complete is read to date; its value, n and status are unchanged.
- **To date:** a reading whose status is `insufficient_evidence` carries a
  `to_date` block when there is anything to report: the median of the times
  so far ("median of N so far"); for a time measure with none finished, the
  median age, at the start of the as-of day, of the clocks started and not yet
  stopped, with `open` ("median age of N still open"); and for a rate, the
  percentage so far with its `numerator` and `denominator` ("X of Y so far").
  Deployment frequency needs none: it is read from the first day the record
  covers and marked as not complete until it covers the whole period. A blocked reading never
  carries one, and the reading's own value stays empty.
- **Never compared:** no trend, comparison of the 30 and 90 days, gate or
  status reads a to-date value as a reading. Readers show it marked as to date
  and keep it apart from the trend.

**Acceptance criteria.**

- **AC-TODATE-01.** Given `measured_from` 2026-12-17 and an as-of date of
  2026-12-20, the sprint starting 2026-12-17 has `complete` false and covers
  2026-12-17 to 2026-12-20, four days, at any hour of the as-of date, and the
  rolling 30 days is not complete.
- **AC-TODATE-02.** Given a month that ended before the as-of date and that
  the record covers from its first day, `complete` is true and it covers every
  day of the month.
- **AC-TODATE-03.** Given 22 deployments over four days measured, deployment
  frequency is read as 77.0 a sprint over those four days, with `complete`
  false and no to-date block.
- **AC-TODATE-04.** Given two failed deployments not recovered, 30 and 10
  hours before the start of the as-of day, failed deployment recovery time
  carries a to-date value of 20 hours with two open; given one recovery of six
  hours below the minimum, the to-date value is its median.
- **AC-TODATE-05.** Given 2 of 3 deployments failed against a minimum of 5,
  change failure rate carries a to-date value of 66.7 with numerator 2 and
  denominator 3.
- **AC-TODATE-06.** A readable reading never carries a to-date value, nor does
  a blocked one, nor one with nothing to report.
- **AC-TODATE-07.** No comparison, trend or gate reads a to-date value: the
  dashboard shows it marked as to date and draws nothing on the trend from it,
  and says it is too soon to compare when both rolling windows hold the same
  days.
- **AC-TODATE-08.** `validate` accepts files of schema 1.7.0 and 1.8.0, and
  rejects a to-date value on a reading whose status is not
  `insufficient_evidence`; the readings written as RDF carry what they cover
  and their to-date values.

## The ledger: pull requests by team, story and feature

Several teams work in one repository, each merging its own pull requests, and a
release bundles whatever has merged since the one before it. The ten measures
read the repository as one system. The ledger keeps the record underneath
them: every merged pull request, whose it was, what it was for, and which
release carried it.

Each merged pull request is one `pull_request.merged` event. Its **team** is
read from the marker the team chose in `ledger.team.marked_by`: a label
(`team:payments`), the CODEOWNERS owner of most of the files it changed, a
branch prefix (`payments/…`) or a title prefix (`payments: …`). Its **stories**
are the work item keys in its title, body and branch name, read the way commit
messages are. Its **feature** is a label (`feature:month-end`). Titles and
bodies are read for keys and never stored. The author's login is kept only
where `ledger.authors` is on.

**Reconciliation.** A pull request is carried by the first release that shipped
its merge commit, at each of the three stop points: the production deployment,
the version and the customer release. This holds for a merge commit, a squash
and a rebase alike, because each leaves the commit the code host names on the
default branch. A pull request no release has shipped is *awaiting release*.
The reconciliation is worked out again on every collection, from the events
and the repository's own tags and records, so a release tagged after the last
full collection is reconciled by the next commit's collection with no
credentials.

The measures file's `ledger` block lists the pull requests in the lookback,
what each release carried (its pull requests, teams, stories and features), and
a count for each team, feature and story: merged, released, awaiting release,
and the median hours from merge to production and from opening to production.
`unassigned` counts the pull requests with no team, no story and no feature,
because a ledger with holes should say how large they are. A team's figures
are read beside its own history. Nothing in the ledger ranks one team against
another, and no measure's reading is computed from it.

**What the lab showed (schema 1.10.0).** Run with five teams in one
repository, four things in the record needed saying. A pull request merged
into another's branch ships when that one does. A pull request can belong to
more than one team. A team missing from the configuration is a different hole
from a forgotten label. And a bot's pull request has no team to give, so it is
counted apart rather than as a hole. Each has a criterion below.

**Who records it.** The repository's pipeline, never a person's agent: the
measures job runs on every merge to the default branch, on every published
release and every night. A pull request is read once it has merged, because a
workflow run for a pull request from a fork has a read-only token and cannot
write to the store.

### Acceptance criteria

- **AC-LEDGER-01.** Given a merged pull request with a team label, a feature
  label and work item keys in its title and body, one `pull_request.merged`
  event holds its number, when it was opened and merged, its team, feature and
  stories as keys, and nothing of its title or body; a pull request closed
  without merging makes no event.
- **AC-LEDGER-02.** The team is read from the marker the configuration names:
  a label, a branch prefix, a title prefix, or the CODEOWNERS owner of most of
  the files changed, where the last matching rule owns a file; where
  `ledger.team.names` is given, a team outside it is not recorded.
- **AC-LEDGER-03.** The author's login is kept only where `ledger.authors` is
  true.
- **AC-LEDGER-04.** Given pull requests merged between two releases, each is
  reconciled with the release that shipped its merge commit, with the hours
  from merge and from opening to that release; one merged after the last
  release has no release and is counted as awaiting release.
- **AC-LEDGER-05.** The ledger lists what each release carried (pull requests,
  teams, stories, features) and, for each team, feature and story, the count
  merged, released and awaiting release with the median hours to production;
  `unassigned` counts the pull requests with no team, story or feature.
- **AC-LEDGER-06.** A measures file with a ledger validates, and a collection
  made on a commit, with no credentials, keeps the ledger and its source's
  state.
- **AC-LEDGER-07.** With no ledger source set, the measures file has no
  `ledger` block.
- **AC-LEDGER-08.** A pull request merged into a branch other than the default
  one keeps that branch as `into`. Where the branch is another pull request's,
  merged at the same time or later, it names that one as `via` and is carried
  by whatever release carried it, at every stop point it has none of its own,
  so a stack whose outer pull request was squashed does not wait for a release
  for ever. One merged into a release branch is carried only by a release
  made from that branch.
- **AC-LEDGER-09.** A pull request that names several teams keeps them all as
  `teams`, the first as `team`, and is counted once for each in the teams'
  figures and in what a release carried.
- **AC-LEDGER-10.** A pull request naming only a team that `ledger.team.names`
  does not list has no team, keeps the name as `unlisted_teams`, and
  `unassigned` counts it as `team_not_listed` and names the teams, so a team
  left out of the configuration shows as that and not as a forgotten label.
- **AC-LEDGER-11.** A pull request opened by a bot is marked `automated` and
  counted in `unassigned.automated`, apart from those with no team, story or
  feature. Its body is not read for stories. In any body, folded sections,
  code, comments, quoted lines and addresses are not read for stories, so the
  release notes a dependency update quotes do not become this repository's
  stories.

## How the measures fit together

The measures are tied together by the S Loop ontology, in
[`../ontology/ontology.ttl`](../ontology/ontology.ttl), written to the
[Skill-O](https://skill-ontology.ai/) open standard. It names each measure, the
event types it is computed from, the dimension of delivery it reads, the moves
it is evidence for, and the measure it is read against, so that no measure is
improved at another's cost:

| Dimension | Measures |
|---|---|
| Throughput | cycle time, time to version, change lead time, time to customer, deployment frequency, failed deployment recovery time |
| Instability | change failure rate, rework rate |
| Assurance | releases shipped past a failed check, obligations discharged |

| Measure | Read against |
|---|---|
| Deployment frequency | change failure rate |
| Cycle time | change failure rate |
| Failed deployment recovery time | change failure rate |
| Change lead time | rework rate |
| Time to version | releases shipped past a failed check |
| Time to customer | change failure rate |
| Releases shipped past a failed check | deployment frequency |
| Obligations discharged | change lead time |

The ontology's shapes state the gates a record can show: every measure names
its kind, its events, its minimum and its moves, and a reading that cannot be
read carries no value. `measures.py rdf` writes the readings in the ontology's
terms, and `skill-o check` checks them.

- **AC-ONT-01.** Every definition in the script has a measure in the ontology
  with the same identifier, version, kind, unit, minimum evidence, maximum age
  and moves.
- **AC-RDF-01.** The readings written as RDF name the measure each reads in the
  ontology's terms and its status, and a reading that cannot be read carries no
  value.

The DORA research programme added rework rate in 2024 and in 2025 stopped
grouping teams into low, medium, high and elite performers. This skill
compares a team with its own history and never prints a tier.

## The sources and the file

- **AC-GH-01.** Given a GitHub issue with a branch named for it, a linked pull
  request and an in-progress label, it started at the earliest of the three,
  its start carries the pull request's number, it was done at its last close as
  completed, and an issue closed as not planned is never done. No title or body
  reaches an event.
- **AC-GH-02.** Given a deployment whose commit names only the pull request
  number, as a squash merge does, the issue linked to that pull request is
  carried by it, and a reference to another repository is not read.
- **AC-GH-03.** Given an issue labelled `incident`, it is an incident opened
  when the issue was opened, resolved when it was closed, and linked to the
  issues its body names.
- **AC-GH-04.** The work tracker is chosen apart from where the code and checks
  live: Jira keys are read for a Jira tracker and GitHub numbers for GitHub
  Issues, from the same commit, and a repository on GitHub can keep its stories
  in Jira.
- **AC-GH-05.** A number in a commit may be an issue or a pull request, and a
  squash merge ends every subject with its pull request's number. Only a
  number the tracker has shown to be an issue, by its start or its finish, is
  counted in `work_items_without_start`.
- **AC-SRC-01.** Given a work item source that refuses its credentials, the
  source is recorded as `auth_failed`, its last cursor is kept, and every
  reading that needs it has status `source_failed` and no value.
- **AC-SRC-02.** Given release tags as the deployment source, each deployment
  is timed by its tag and linked to the work item keys in the commits since the
  previous tag.
- **AC-SRC-04.** Given published releases as a stop point's source, each
  release is timed when it was published and carries its tag's commit, and a
  draft or a pre-release is not read.
- **AC-SRC-03.** Given release handovers as the deployment source, each
  filled release line for production is a deployment at its stated time, and a
  line left as the template's placeholder, or for another environment, is not.
- **AC-FILE-01.** The measures file and every event file validate against
  [measures.schema.json](measures.schema.json).
- **AC-FILE-02.** Given a second collection where nothing has changed, neither
  the measures file nor any event file is rewritten.
- **AC-FILE-03.** Given an event with a free-text field, validation fails.
- **AC-FILE-04.** Given the same event identifier on two lines of the event
  files, two live steps of the same kind for one change recorded from
  different branches, or one claim held by two open runs, `validate` fails and
  names what clashes. The store is never edited by hand, so a clash is read
  from the files exactly as they stand.
- **AC-COMMIT-01.** Given a work tracker and check results on GitHub as
  sources and no credentials, `collect --on-commit` reads the deployments from
  the repository, keeps the tracker's events and the tracker's and the checks'
  source states exactly as the last full collection left them, and marks no
  source as failed; a full collection with no credentials says the tracker is
  not configured.
- **AC-COMMIT-02.** The example job collects on every push except to the
  store's own branch, as well as nightly, and every S Loop skill that commits
  says to run `measures.py collect --on-commit` after each commit.
- **AC-TRACK-01.** Given a Jira source and `work_items.browse_url` set, the
  measures file carries `tracker.source` as `jira` and `tracker.browse_url`
  exactly as configured, beside `sources`.
- **AC-TRACK-02.** Given a Jira source and no `browse_url`, the file carries
  `tracker.source` and no `browse_url`, even when `JIRA_BASE_URL` is set.
- **AC-TRACK-03.** Given GitHub Issues or pull requests and no setting, the
  derived address names the repository and ends `/issues/{number}` or
  `/pull/{number}`, on `GITHUB_SERVER_URL` where that is set; a setting wins
  over the derived address.
- **AC-TRACK-04.** A `browse_url` without `https://`, or without exactly one
  `{key}` or `{number}`, fails configuration validation with a message naming
  `work_items.browse_url`, and is never written to the measures file.
- **AC-TRACK-05.** Given no work item source, the file has no `tracker`.
- **AC-TRACK-06.** `validate` accepts a 1.5.0 file and 1.6.0 files with and
  without `tracker`, and rejects a malformed `browse_url`.
- **AC-TRACK-07.** No event written by any work item adapter holds an
  address.
- **AC-STORE-01.** Collecting in a clone with a remote updates the measures
  files on the remote's default branch, and leaves the clone's working tree and
  its list of worktrees as they were.
- **AC-STORE-02.** Given a second clone, its status reads the file the first
  clone pushed, and an event it records lands in that same file on the remote.
- **AC-STORE-03.** Given no remote, the command says so; with `--local` it
  works on the checkout.
- **AC-STORE-04.** Given `--branch measures` on a repository without that
  branch, `init` starts it in the same repository with only `measures/` in it
  and the default branch unchanged, and `collect` still reads reverts and
  hotfixes from the default branch.
- **AC-STORE-05.** `init` with no store flags keeps the measures on a branch
  of their own, `measures`, in the same repository, and pushes nothing to the
  default branch; every later command finds that branch with no flag. The
  default branch is used only when `init` is given
  `--store-on-default-branch`, and an existing store on the default branch is
  still found as before.
- **AC-STORE-06.** `dashboard --store` writes the page to
  `measures/dashboard.html` in the store, beside `measures.json`, and pushes
  it, so a team can open or publish it with nothing else running.
- **AC-STORE-07.** `move-store` copies a store kept on the default branch to
  a branch of its own, sets `store.branch` there, leaves the default branch
  unchanged, and refuses when the target branch already holds a store.
- **AC-STORE-08.** Where the store is on a branch of its own and the default
  branch carries `measures/config.json`, the default branch's copy is the
  configuration: a change merged there is taken into the store by the next
  command that opens it, from any clone. Where the default branch carries
  none, the store's own copy stands.
- **AC-STORE-09.** In a pipeline, the job's own token is handed to git for
  each fetch and push and stored nowhere, so the job can push the store from
  a checkout that leaves no token on disk; a header an earlier checkout left
  is cleared first, since the code host refuses a request carrying two.
  The token travels in the command's environment and is never put on a
  command line, where any process on the runner could read it. Outside a
  pipeline git is left as it is.
- **AC-SEC-01.** `collect --no-secrets` is the collection a branch is
  allowed. It reads what the run's own token reaches, asks nothing of a
  tracker that needs a stored secret, and keeps that tracker's events and
  state as the default branch's run left them, so a branch's run neither
  needs the secret nor marks the tracker as failed.
- **AC-SEC-02.** A credential is sent only to an `https://` address that
  names a host and nothing else; `http://` is taken for this machine alone. A
  redirect is refused, so a credential is never repeated to an address the
  team did not name.
- **AC-SEC-03.** git is never started with a tracker's credentials in its
  environment, so nothing git starts can read them.
- **AC-SEC-04.** In a pipeline, a tracker's token handed to a run that is not
  on the default branch is put down unused: the collection carries on as
  `--no-secrets`, nothing is published, and the run warns that the token is
  within reach of a branch and must be moved and replaced.
- **AC-SEC-05.** Both of the workflow's jobs are the measures' own checks,
  left out of the checks a release must pass.
- **AC-LOOP-01.** Each step recorded with `record-step` is kept in the
  repository's measures store whatever order it is recorded in, a fix keeps
  the finding it answers, two fixes recorded at the same time for different
  findings are both kept, and `status` reports the run's steps, its fixes and
  whether its verdict closed it.
- **AC-LOOP-02.** A step outside the loop's eight, a change identifier with
  spaces, or a step event carrying free text is refused.

## The record of each run

The step record is the one source a person or agent writes by hand, so the
script guards it in four ways.

**Identifiers are claimed at Scope.** The `scope` step claims the change
number and, with `--claim`, the requirement and task numbers and the planned
version the change will use, before any other work. The step records the
branch it was run from (`--from-branch` where git cannot tell). A second run
that takes the same change number from another branch, or any claim already
held by an open run, is refused, and the refusal names the run that holds it.
A run is open from its `scope` step until its `verdict` step.

**Steps are recorded live.** Every step keeps the time it was recorded,
`recorded_at`, as well as the time it ended, `at`. Where `--at` is more than
five minutes before the recording, the step is marked `backfilled` and needs
`--reason`, a short reference with no spaces such as `missed-at-merge` or a
finding's identifier; a time more than five minutes ahead is refused.
`status` and the dashboard show backfilled steps apart from live ones.

**A wrong event is withdrawn, never edited.** `record-step --withdraw <event
id> --reason <reason>` appends an `event.withdrawn` event. Both stay in the
record; no reading, run or page counts the withdrawn event. Only a recorded
event can be withdrawn: one read from a source is corrected at its source and
collected again.

**A run that is released and not closed is shown.** `status` and the
dashboard say when the store was last collected, flag readings more than two
days old, and list each run past its `release` step with no `verdict`, with
how long it has waited.

**A run does not end at its release.** Its verdict is due a day after the
`release` step. Where the signal that settles the hypothesis can only be read
later, the `release` step names that day with `--verdict-due YYYY-MM-DD`, and
the verdict is due by the end of it. `record-step --step release` says when the
verdict is due. `verdicts` lists every run released with no verdict and when
each is due, and exits 1 once any is overdue, so a scheduled job or a check can
stop on a run that was left open rather than only report it.

**A change that recorded nothing is found too.** The step record can only show
runs somebody recorded. With `runs.records` set to where the team keeps its
change records, such as `changes/{change}-*.md`, `verdicts` also reads the
default branch: a change whose record landed there with no step recorded has a
verdict due a day after it landed, as a release would give it.

- **AC-CLAIM-01.** Given an open run whose `scope` step claimed its change
  number, a requirement number and a version, a second `scope` for the same
  change from another branch is refused naming the first run's branch, a
  `scope` for another change claiming the same requirement number is refused
  naming the run that holds it, and the same claim is accepted once the first
  run's verdict is recorded.
- **AC-LIVE-01.** A step recorded with no `--at` keeps its recording time; a
  step whose `--at` is more than five minutes earlier is refused without
  `--reason` and with one is marked `backfilled`, carrying both times; a
  step's reason with spaces, or a time more than five minutes ahead, is
  refused; and `status` counts the backfilled steps of each run.
- **AC-WD-01.** Withdrawing a recorded step appends an `event.withdrawn` event
  and keeps the step in the files, and the run, the readings and `status`
  read as if the step had never been recorded; withdrawing an unknown event, a
  withdrawal, or an event read from a source is refused.
- **AC-AGE-01.** `status` says when the store was last collected, flags a
  store collected more than two days ago as stale, and lists each run released
  with no verdict and how long it has waited. A collection on a new day
  rewrites the measures file even when no reading changed, so its time is the
  time of the last collection.
- **AC-VERDICT-01.** A `release` step makes its run's verdict due a day later,
  or by the end of the day it names with `--verdict-due`; a named day before
  the release, one that is not a day, or one named on another step is refused.
  `verdicts` lists each run released with no verdict and when it is due, exits
  0 while none is overdue and 1 once one is, and drops a run once its verdict
  is recorded; `status` says which runs are overdue.
- **AC-VERDICT-02.** Where `runs.records` says where change records are kept, a
  change whose record landed on the default branch with no step recorded has a
  verdict due a day after it landed; `verdicts` and `status` list it, and
  `verdicts` exits 1 once it is overdue and drops it once its release and
  verdict are recorded. A landed change whose run has steps but no `release`
  is listed and is not overdue.
- **AC-VERDICT-03.** Only records that first landed on or after `runs.from`,
  or `measured_from` where it is empty, are looked at. With no `runs.records`
  nothing is; one that is not a path with `{change}` in it once fails
  configuration validation.
