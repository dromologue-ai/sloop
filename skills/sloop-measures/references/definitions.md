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
| `work_item.started` | The first time a work item entered an in-progress state | The work tracker's status history, read by status category |
| `work_item.done` | The last time a work item entered a done state, where it is still done | The same |
| `deployment.succeeded` | A production deployment, with the work item keys in the commits it shipped | Release tags, a recorded deployment step, or Ship's release handover |
| `failure.attributed` | A failure needing remediation, linked to the deployment it is attributed to | Reverts, hotfixes, recorded rollbacks, incidents |
| `incident.opened` | An incident, with the work items it is linked to | The incident record |

Every event holds an identifier, a time in UTC, its source, a reference such as
an issue key or a tag, and its links. It holds no summary, title, name or
description, and the schema refuses one.

## Cycle time

**Version 1.0.0, 2026-12-17.** The elapsed time from a work item first entering
an in-progress state to the first production deployment that carries it.

- **Start:** the first `work_item.started`. The in-progress state is read by
  status category, not status name, so a custom workflow needs no mapping. The
  clock does not restart when an item is reopened.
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
- **Periods:** each calendar month, and the rolling 30 and 90 days to the as-of
  date.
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

## Change failure rate

**Version 1.0.0, 2026-12-17.** The percentage of production deployments in the
period that led to a failure needing remediation: a rollback, an unplanned
fix, or an incident attributed to the deployment.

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
  - a **rollback** or other failure recorded with `measures.py record-failure`
    is attributed to the deployment it names.
- **Periods, minimum evidence and maximum age:** as cycle time, with the
  minimum counted in deployments.
- **Evidence for:** S-ship-02, the enforced layer before release; S-ship-07,
  test first; S-ship-09, review by somebody who did not build it.

**By hand.** Count the production deployments in the period. Count how many of
them were followed within seven days by a revert of something they shipped, a
hotfix, a rollback, or an incident linked to work they shipped. Divide the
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

## The sources and the file

- **AC-SRC-01.** Given a work item source that refuses its credentials, the
  source is recorded as `auth_failed`, its last cursor is kept, and every
  reading that needs it has status `source_failed` and no value.
- **AC-SRC-02.** Given release tags as the deployment source, each deployment
  is timed by its tag and linked to the work item keys in the commits since the
  previous tag.
- **AC-SRC-03.** Given release handovers as the deployment source, each
  filled release line for production is a deployment at its stated time, and a
  line left as the template's placeholder, or for another environment, is not.
- **AC-FILE-01.** The measures file and every event file validate against
  [measures.schema.json](measures.schema.json).
- **AC-FILE-02.** Given a second collection where nothing has changed, neither
  the measures file nor any event file is rewritten.
- **AC-FILE-03.** Given an event with a free-text field, validation fails.
- **AC-STORE-01.** Collecting in a clone with a remote updates the measures
  files on the remote's default branch, and leaves the clone's working tree and
  its list of worktrees as they were.
- **AC-STORE-02.** Given a second clone, its status reads the file the first
  clone pushed, and an event it records lands in that same file on the remote.
- **AC-STORE-03.** Given no remote, the command says so; with `--local` it
  works on the checkout.

## Measures to add later

Each is a definition and its fixtures; none needs a new adapter unless noted.

| Measure | Kind | Needs |
|---|---|---|
| Change lead time | time, commit to production | git and deployments, already read |
| Deployment frequency | count per week | deployments, already read |
| Rework rate | rate of unplanned deployments | a way to flag a deployment as unplanned |
| Failed deployment recovery time | time | a `failure.recovered` event |
| Releases shipped past a failed check | rate | CI results or the release handover |
| Obligations discharged | rate | `obligations.md` and the handover |

The DORA research programme added rework rate in 2024 and in 2025 stopped
grouping teams into low, medium, high and elite performers. This skill
compares a team with its own history and never prints a tier.
