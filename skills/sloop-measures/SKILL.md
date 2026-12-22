---
name: sloop-measures
description: >
  Measuring how well delivery runs across many changes, from records the
  team already keeps: cycle time, time to version, change lead time to
  production with full CI passed, time to customer, deployment frequency,
  change failure rate, rework rate, failed deployment recovery time, releases
  shipped past a failed check, and obligations discharged, tied together by a
  Skill-O ontology. A script computes every figure from dated events read
  out of git, release and deployment records, CI checks, the work tracker and
  incidents, into a JSON file in the repository updated on a schedule, and
  draws them as a self-contained dashboard with a trend for every item. Works in any repository, with or without the rest of
  the S Loop. States six moves, each with its gate. Load when a team
  asks how its delivery is going, when the measures are being set up in a
  repository, when the measures file is stale, failing or missing, when a
  measure is being defined or redefined, or when a reading is being taken into
  the next Scope of the way of working. The loop as a whole is in the method
  skill beside this one.
license: CC-BY-4.0
metadata:
  version: "2.20.0"
  kind: measure
  ontology: "https://dromologue.ai/ns/sloop#"
  ontology-version: "1.7.0"
  skill-o: "1.2"
---

# Measures: how well the loop runs, read from the team's own records

Runs beside the four steps rather than inside one of them. The loop as a whole,
and the change model a reading feeds, are in
[`../sloop-method/SKILL.md`](../sloop-method/SKILL.md). Ship's release record,
which this skill reads as a deployment, is in
[`../sloop-ship/SKILL.md`](../sloop-ship/SKILL.md).

## The measures

| Measure | Reads | Needs |
|---|---|---|
| Cycle time | days from work started to production | git, deployments, and the work items: Jira or GitHub Issues, chosen apart from where the code is hosted, or each pull request |
| Time to version | hours from commit to a released version | git and a version signal: tags, published releases, the build pipeline or handovers |
| Change lead time | hours from commit to production with full CI passed | git and deployments; check results where known |
| Time to customer | hours from commit to a release to customers | git and a customer release signal: tags, published releases, the release pipeline or handovers |
| Deployment frequency | production deployments per sprint | deployments |
| Change failure rate | share of deployments that failed | deployments; reverts and hotfixes from git, releases shipped with a failed check, incidents, or recorded failures |
| Rework rate | share of deployments that were unplanned: a revert, a fix, or the one that recovered a failure | deployments and git |
| Failed deployment recovery time | hours from a failed deployment to its recovery | deployments and failures |
| Releases shipped past a failed check | share of deployments whose commit had a failed check | CI check results |
| Obligations discharged | share of selected obligations whose check passed at release | the release handover's obligations line, the CI check that encodes each obligation, or recordings |

They are tied together by the S Loop ontology in
[`ontology/`](ontology/ontology.ttl), written to the
[Skill-O](https://skill-ontology.ai/) open standard and carried unchanged by
every S Loop skill, so the skills form one practice: each measure names the
events it is computed from, the dimension it reads (throughput, instability or
assurance), the moves it is evidence for, and the measure it is read against. When this skill writes or reads records about the measures, it
uses that ontology's terms: `measures.py rdf` writes the readings in them, and
`skill-o check` checks them against the shapes in `ontology/shapes.ttl` where
the validator is installed. Where it is not, say that the records were not
checked.

**Used alone.** None of this needs the other S Loop skills. A repository that
keeps no obligations reads that measure as "no source", and a repository with
no work items reads cycle time the same way; every other measure is read from
git and the deployment record. A repository with no work tracker can read each
pull request as the work item. Time to version and time to customer read
"no source" until the team says how each is signalled. Where a move such as `S-ship-02` is named, read
it as the practice it describes, in the ontology's label for it. The install
skill, [`../sloop-measures-install/SKILL.md`](../sloop-measures-install/SKILL.md),
sets all of it up in one step.

## Purpose

Ship reads a verdict on one change: whether the hypothesis it tested was right.
That says nothing about whether the loop itself is running well, which only
shows across many changes. This skill measures that: how long work takes to
reach the people it is for, and how often what reaches them fails.

Its unit is one measure, defined once and read every period. It does not judge
a change, a release or a person.

The outcome is that every measure the team reads has a written definition, so
two people reading it mean the same thing. Every figure is computed from dated
records and can be reproduced by anybody with the repository. No measure stops
a change. A definition can change without corrupting the history read under the
old one. A measure with too little evidence says so rather than printing a
number. And each reading is taken into the next change to the way of working,
rather than read and filed.

## How to invoke

**Say:** "Take the measures." Other ways of asking: "measures status", "how is
our cycle time?", "initialise the measures", "define a measure", "why did the
change failure rate move?". It runs the status check without being asked
whenever it loads in a repository.

**It needs:** a git repository with its full history, and a record of
production deployments: release tags, a deployment step that records each one,
or Ship's release handovers. Cycle time also needs work items: Jira Cloud or
GitHub Issues, chosen apart from where the code and checks live, so a GitHub
repository can keep its stories in Jira, or each pull request where there is no
tracker. Change failure rate and recovery time also need a record of failures:
reverts, hotfixes, releases shipped with a failed check, recorded rollbacks or
incidents. Releases shipped past a failed check needs the CI platform's check
results; the first adapter is GitHub. Obligations discharged needs the release
handovers' obligations lines, the CI checks that encode the obligations, or
recordings. [`references/setup.md`](references/setup.md) says, measure by
measure, what to set up so that every one reads.

**It produces:** `measures/measures.json`, the readings, with the definitions
they were read under, the state of each source, the quality of the data and,
where the team set one or the tracker is on GitHub, the address at which a
ticket is opened (`tracker`), so any reader can turn a key into a link;
and `measures/events/`, the dated events behind every reading, one file a
month, including each S Loop step recorded with `record-step`, so a run can
be read back step by step with its fixes. Every measure is read for each
calendar month, each sprint of two weeks (set by `sprints` in the
configuration) and the rolling 30 and 90 days, so a young repository has a
trend from its second sprint. A team that adopted the loop part way through a
repository's life sets `measured_from` to that day, and nothing before it is
read. Every reading says which days of its period it covers and whether it is
complete; one with too little evidence still carries what is known so far,
such as 22 deployments in the 4 days measured, marked as to date and never
compared or trended. `measures.py
dashboard --store` draws all of it as one self-contained page, to the
specification in [`references/dashboard.md`](references/dashboard.md), and
keeps it in the store as `measures/dashboard.html`, beside the readings; the
page and `status` both say when the store was last collected, and flag
readings more than two days old. Optionally, a generated Confluence page for
readers who do not read repositories.

**The step record is guarded, because it is the one source written by hand.**
The `scope` step claims the change number and the requirement, task and
version numbers the run will use, and a claim already held by an open run is
refused with that run named. Every step keeps when it was recorded, and one
recorded more than five minutes after it ended is marked as backfilled, with
its reason. A wrong event is withdrawn with `record-step --withdraw`, never
edited or deleted, and `validate` fails on a duplicate identifier or two runs
that clash. Nobody edits the store by hand.

**A run does not end at its release.** Its verdict is due a day after the
`release` step, or by the day the release names with `--verdict-due` when its
signal can only be read later. `verdicts` lists every run still waiting and
exits 1 once one is overdue; the scheduled job runs it after collecting, so a
run left open stops the job instead of passing in silence. Set `runs.records`
to where the team keeps its change records, and a change that reached the
default branch with no step recorded at all is found the same way.

**One shared file, in the repository it measures.** A repository has one set
of measures, kept in that repository on its remote, on a branch of its own,
`measures`, so that a protected default branch never refuses the nightly job
(`init --store-on-default-branch` keeps it on the default branch where a team
asks for that, and `move-store` moves such a store to its own branch). Every person, agent session and scheduled job reads and
updates that copy, and a dashboard reads it from there. No other repository,
service or dashboard keeps a copy of its own, so the measures work the same in
any repository. The script fetches it into a temporary
worktree, so nobody's working tree is touched, and pushes each update straight
back, retrying from the newer copy when somebody else got there first. Nobody
keeps a private set of measures that disagrees with everybody else's. How it
works, and what to do where the branch is protected, is in
[`references/setup.md`](references/setup.md).

**No stored secret within reach of a branch.** A push to any branch runs that
branch's copy of the job and of the script, so a tracker's credential is
handed only to the job on the default branch, from an environment restricted
to that branch, and never kept as a repository secret. Every other ref
collects with `collect --no-secrets`. Never add a secret to the branch job,
and never weaken this to make a run pass: setup.md, "Secrets", has the rule
and the commands.

**Where things are kept.** `measures/config.json` holds which sources the
repository uses. The definitions are in
[`references/definitions.md`](references/definitions.md), with the acceptance
criteria the script is tested against. The file's shape is
[`references/measures.schema.json`](references/measures.schema.json). Setting
up, secrets and the scheduled job are in [`references/setup.md`](references/setup.md).
The script is [`scripts/measures.py`](scripts/measures.py), with the dashboard in
[`scripts/dashboard.py`](scripts/dashboard.py), Python 3.10 or later with
nothing to install, under the MIT licence in
[`scripts/LICENSE`](scripts/LICENSE).

**The script computes and the agent explains.** An agent running this skill
sets the measures up, runs the script, reads the file and explains what moved
and why. It never computes or edits a figure itself: a number nobody can
reproduce is not evidence. The same holds for a team running the skill by hand,
which takes the measures from the worked calculations in the definitions.

## Principles

**1. A figure nobody can reproduce is not evidence.** A cycle time typed into a
slide, or worked out by an agent in a conversation, cannot be checked, and a
measure that cannot be checked will be argued with rather than acted on. Every
figure is computed from dated events by code anybody can run, and cites the
records behind it.

**2. A measurement never blocks.** Ship's third principle, carried here whole.
A measure reports on the loop across many changes; a gate decides one change.
A measure turned into a gate is gamed within a quarter, and the gate it became
stops meaning anything.

**3. A definition is a contract with everybody who reads the measure.** "Cycle
time" means at least three different clocks in common use. Unless the start, the
stop, the population and the exclusions are written down, two readers of the
same number are reading two different things, and a change of definition shows
up as a change in the team.

**4. Too little evidence is a finding, not a zero.** A month with two
deployments has no meaningful failure rate, and a source that failed to answer
has not reported a good month. Saying "cannot be read" is more useful than a
precise number built on nothing.

**5. Measures describe a team's system, never its people.** Delivery measures
used to rank people or teams are bent to the ranking: work is split, relabelled
or held back to move the number. The records hold keys, timestamps and counts,
never names, and every reading is compared with the team's own history, never
with a tier.

**6. The tool is an adapter, not the definition.** Trackers, deployment
platforms and their interfaces change; the meaning of a measure should not. A
definition names events, and an adapter says how one tool's records become
those events.

## Practices

*Six moves of measuring the loop. Each is either made or it is not, and the
gate beneath it decides which. They are identified `S-measures-NN`.*

**S-measures-01. Every measure in use has a written, versioned definition
naming its start and stop events or its numerator and denominator, its
population and its exclusions.**
- *Gate:* each measure in the measures file has a definition with an
  identifier and a version, and that definition states what starts and stops
  the clock or what is counted over what, which records are in, and which are
  left out.
- *Read off:* the `definitions` block of `measures/measures.json`,
  [`references/definitions.md`](references/definitions.md) and the measures in
  [`ontology/ontology.ttl`](ontology/ontology.ttl).
- *Rests on:* principles 3 and 6.
- If two people read this number, would they say the same thing about what it
  counts?
- What does this measure leave out, and who decided?

**S-measures-02. Every figure is computed from recorded events, never typed
in, and cites the records behind it.**
- *Gate:* every reading in the measures file was written by the script, carries
  the number of records it was read from, and names the event file behind it;
  no reading was edited by hand.
- *Read off:* the measures file, its history in version control, and the event
  files.
- *Rests on:* principle 1.
- Could somebody else, with only the repository, get this number?
- Which events is this figure made of?

**S-measures-03. A measure reports and blocks nothing.**
- *Gate:* no build, release or merge is stopped by a measure's value, and the
  script's collection and status commands succeed whatever the readings are;
  only an invalid measures file fails its own validation.
- *Read off:* the pipeline configuration and the release record.
- *Rests on:* principle 2.
- Is any release waiting on this number?
- Who would be tempted to move this number rather than the work?

**S-measures-04. A change of definition raises that definition's version and
recomputes the history under it; two definitions are never spliced into one
series.**
- *Gate:* every reading carries the version of the definition it was read
  under, a changed definition carries a raised version and the date of the
  change, and readings under different versions are never compared as one
  series.
- *Read off:* the `definition_version` of each reading, and the definitions
  reference.
- *Rests on:* principle 3.
- Did the team change, or did the definition?
- Was the history recomputed, or only the new months read the new way?

**S-measures-05. A measure with less evidence than its stated minimum, or a
source older than its stated maximum age, reports that it cannot be read rather
than reporting a number.**
- *Gate:* each definition states its minimum evidence and maximum age, and any
  reading below the minimum is marked `insufficient_evidence` and any reading
  from a stale or failed source is marked `stale` or `source_failed`, with no
  value presented as current.
- *Read off:* the `status` of each reading, the `sources` block and the
  `quality` block.
- *Rests on:* principle 4.
- How many records is this figure made of?
- When did each source last answer?

**S-measures-06. Each measure names the moves whose lapse it would show, and
its reading is taken into the next Scope of the way of working.**
- *Gate:* each definition lists the moves it is evidence for, and a reading
  that moved against the team's own baseline is cited in a Scope artefact for a
  change to the way of working, or in the answer to Scaffold's question about
  lapsed practices (S-scaffold-07), within the next period.
- *Read off:* the definitions' `proves` lists, and the Scope artefacts of
  changes to the method.
- *Rests on:* principles 2 and 5.
- Which practice would explain this movement if it had lapsed?
- Where was this reading used, and what changed because of it?

## The status check

Whenever this skill loads in a repository it runs
`python3 <skill>/scripts/measures.py status`, which fetches the shared file
from the remote, and reports, in plain language:
which measures are current, which cannot be read and why, which sources failed
on the last run, when each last answered, and what share of deployments could
not be joined to work items. Where there is no measures file it offers to
initialise one. The status check reads the remote's copy and never writes, so any
session can run it.

## Initialising

"Initialise the measures" reads the repository before asking anything, as Scope
does (S-scope-05). It finds the default branch, the release tag pattern, any
deployment workflow and any release handovers, and reads recent commit messages
for work item keys to propose the tracker's project keys. It asks only what it
could not find, then runs `measures.py init` with those answers, which writes
`measures/config.json` for the team to commit through its usual review, adds
the scheduled job from [`references/workflow-example.yml`](references/workflow-example.yml),
and runs `measures.py collect --dry-run` so the team sees the first readings
and the data-quality figures before anything is committed. It then reads the
`sources` block and names every measure still reading "no source", with the
source that would feed it, from "Making every measure readable" in setup.md,
so that the team decides which to leave off rather than finding out from an
empty dashboard. The steps, and how
the secrets are kept, are in [`references/setup.md`](references/setup.md).

## Several teams, one repository

A repository usually carries several teams, each merging its own pull requests,
and a release bundles whatever merged since the last. Beneath the ten measures
the script keeps a ledger: every merged pull request with the team it came
from, the stories it names and the feature it belongs to, reconciled with the
release that carried it at each stop point. It lists what each release
carried, counts merged, released and awaiting release for each team, feature
and story, and never ranks one team against another. The dashboard is kept as
one shared page and one page for each team, and a person can draw a page of
their own pull requests. The ledger is recorded by the repository's pipeline,
on every merge, every published release and every night, never by a person's
agent. Its definition is in
[`references/definitions.md`](references/definitions.md) under "The ledger",
and its setup in [`references/setup.md`](references/setup.md).

## When the measures are updated

Every update goes to the one shared file on the remote, and the measures are
updated with every commit, so each measure has a value to date at any point in
the sprint. Every S Loop skill that commits runs the light collection straight
after the commit:

```text
python3 <skills>/sloop-measures/scripts/measures.py collect --on-commit
```

It reads the repository's own records (git, tags, handovers and recorded
events), asks no outside service and needs no credentials, so it runs on any
machine; the work tracker, the check results and releases published on the
code host keep what the last full collection read. It never blocks the work:
if it fails, say so and carry on. The scheduled job runs the full collection
on every push and every night, and pushes only when a reading or a source's
state has changed. A step after each production
deployment records it the moment it finishes, where the repository records
deployments that way. Ship's release handover becomes a deployment event when
it carries its release line. And "take the measures" collects on demand and
shows the result with `--dry-run`, pushing to the shared file only when the
person asks. Every update is a commit starting `measures:`, and the scheduled
job and the deployment step share one concurrency group so they never race.

*Tier note:* Lean, the status check and the scheduled job are enough, and a
reading is taken into Scope only when it moves. Guided, the definitions are
read through with the team before the first reading is shown, and every reading
is walked through at the period's close.

## Lessons from earlier runs

**Lessons.** Every failure a run of this skill meets is a lesson: a check that refused the work, a correction from a person, a direction that overrode the skill, or a defect in what it produced. The team keeps them in `lessons.md` beside the plan, one failure and the rule it teaches a row, written by the person who met it and read at the start of every run. Each rule in force is followed until a later lesson retires it.

## Training

The course is one course for the whole loop, in `PLAN.md` beside
[`../sloop-method/SKILL.md`](../sloop-method/SKILL.md).

| Move | Objective where it is not made |
|---|---|
| S-measures-01 | O42. Defining a measure two readers read the same way |
| S-measures-02 | O43. Figures computed from records, never typed |
| S-measures-03 | O44. Keeping a measure out of the gate |
| S-measures-04 | O45. Changing a definition without corrupting the history |
| S-measures-05 | O46. Saying a measure cannot be read |
| S-measures-06 | O47. Taking a reading into the next change to the way of working |

## Proof

| Purpose clause | Made true by |
|---|---|
| every measure the team reads has a written definition, so two people reading it mean the same thing | S-measures-01 |
| every figure is computed from dated records and can be reproduced by anybody with the repository | S-measures-02 |
| no measure stops a change | S-measures-03 |
| a definition can change without corrupting the history read under the old one | S-measures-04 |
| a measure with too little evidence says so rather than printing a number | S-measures-05 |
| each reading is taken into the next change to the way of working, rather than read and filed | S-measures-06 |

## References

[`references/definitions.md`](references/definitions.md), each measure's
definition, its worked calculation by hand, and the acceptance criteria the
script is tested against.
[`references/measures.schema.json`](references/measures.schema.json), the shape
of the measures file.
[`references/setup.md`](references/setup.md), installing the skill, the
configuration, what each measure needs to be read, the secrets, the scheduled
job, the dashboard and the Confluence page.
[`references/dashboard.md`](references/dashboard.md), what the dashboard shows,
the rules that keep it honest, and the acceptance criteria it is tested
against.
[`references/config-example.json`](references/config-example.json), a complete
configuration.
[`references/workflow-example.yml`](references/workflow-example.yml), the
scheduled job for GitHub Actions.
[`ontology/ontology.ttl`](ontology/ontology.ttl) and
[`ontology/shapes.ttl`](ontology/shapes.ttl), the measures ontology and its
rules, with valid and invalid examples in `ontology/examples/`.
