---
name: sloop-measures-install
description: >
  Setting up the S Loop delivery measures in any git repository in one step,
  with or without the rest of the S Loop. Reads the repository first (its
  release tags, handovers, deployment workflows, CI and the work item keys in
  its commits), copies the measures skill to where the team's agent reads
  skills, writes the measures configuration and a nightly job, and shows the
  first readings without saving them. Load when someone asks to install, add,
  set up or turn on delivery measures, DORA-style metrics, cycle time or lead
  time for a repository.
license: CC-BY-4.0
metadata:
  version: "1.12.0"
  kind: install
  ontology: "https://dromologue.ai/ns/sloop#"
  ontology-version: "1.7.0"
  skill-o: "1.2"
---

# Install the measures: one step, any repository

This skill puts the measures skill,
[`../sloop-measures/SKILL.md`](../sloop-measures/SKILL.md), into a repository
and gets it reading. It works on its own. A team that uses none of the other
S Loop skills still gets every measure its records can support, and a measure
whose source is missing says so rather than showing a number it cannot stand
behind.

The work is done by one script, `scripts/install.py`, which needs Python 3.10
or later and git, and nothing else. It changes files in the working tree only.
It commits nothing and pushes nothing, so everything it writes goes through the
team's usual review.

## What the agent does

1. **Read before asking.** Run
   `python3 scripts/install.py --target <repository> --plan`. It prints what it
   found and what it would do, and changes nothing. It finds the release tags
   and the narrowest pattern that covers them, any S Loop handovers, deployment
   workflows, whether the remote is on GitHub, and the work item keys that
   commits mention most.
2. **Ask only what the plan could not settle.** Ask about the three stop points
   a change passes, because teams mean different ones by "shipped" and the
   repository cannot say which is which:
   - when a **version** is released (for example a `v*` tag, or the build
     pipeline publishing a numbered build);
   - when the change is **in production with its full CI passed** (the
     deployment record);
   - when it is **released to customers** (for example a `ga-*` tag, a store
     release, or a flag turned on for everyone by the release pipeline).

   For each, the answer is a tag pattern, "the releases we publish", "the
   pipeline will record it", "the handovers", or "we don't mark that"; offer
   the tag families the plan found.
   Then ask where the team keeps its stories, which is a separate question
   from where the code is hosted: Jira (and which project keys, offering any
   the plan found, such as `SHOP`), GitHub Issues (in this repository or
   another), or nowhere, in which case each pull request is the work item on
   GitHub. A repository on GitHub may well keep its stories in Jira. Where the
   stories are kept anywhere but GitHub, and not nowhere, ask: "Where does a
   person open a ticket? Give the address with {key} where the ticket key
   goes, for example https://yourteam.atlassian.net/browse/{key}. Leave it
   blank to keep tickets as plain keys." For GitHub Issues and pull requests
   the plan shows the address it derived; offer the team the chance to
   override it. Ask which
   CI checks, if any, encode the team's obligations. Do not ask about anything
   the plan already shows.

   Ask which teams work in the repository and how a pull request says which
   team it is from: a `team:<name>` label, the CODEOWNERS owner of the files it
   changes (offer this where the plan found a CODEOWNERS file), a branch prefix
   or a title prefix. On GitHub the installer records every merged pull
   request by team, story and feature and reconciles it with the release that
   carried it; the answer is `--team` (repeated) and `--team-marker`. Ask
   whether anyone wants a page of their own pull requests, which needs each
   author's login kept (`--ledger-authors`); leave it off unless they do.

   Always ask about sprints, because the dashboard draws every trend by
   sprint and the repository cannot say when the team's sprints run: the date
   of the first day of one sprint, past or future, and the cadence, how many
   weeks each sprint lasts. A team that does not work in sprints picks a date
   to count from and two weeks.

   Ask where each change's record is kept, and give the path with {change}
   where its identifier goes. With it, the nightly job also finds a change that
   reached the default branch with no step of its run recorded, which would
   otherwise never be asked for its verdict.

   Ask before putting the measures on the default branch. The plan keeps them
   on a branch of their own, `measures`, in the same repository, because the
   nightly job pushes every day and most default branches are protected. Only
   where the team says the job may push to the default branch, add
   `--store-on-default-branch`.
3. **Install.** Run the same command without `--plan`, adding any answers as
   flags: `--version-source tags --version-tag-pattern 'v*'`,
   `--customer-source recorded` or `--customer-source releases`,
   `--tag-pattern 'deploy-*'` for production, `--obligation-check policy`
   (repeated), `--work-items jira --jira-project SHOP`, `--work-items github`
   or `--work-items pull_requests`
   (with `--work-items-repository owner/name` if the issues live elsewhere),
   `--browse-url 'https://yourteam.atlassian.net/browse/{key}'` with the
   ticket address the team gave,
   `--deployments recorded`, `--handover-glob`,
   `--sprint-start 2026-01-05 --sprint-weeks 2` (or `--sprint-days` where a
   sprint is not whole weeks),
   `--run-records 'changes/{change}-*.md'` with the path the team gave for its
   change records, `--checks none` or `--ci none`. Where a stop point is recorded, show the
   team the `measures.py record-release` step to add to that pipeline, from
   the measures skill's `references/workflow-example.yml`. Pass `--skills-dir` only
   when the team's agent reads skills from somewhere other than
   `.claude/skills` (Claude Code) or `.agents/skills` (most other agents).
4. **Report.** Give the person the first readings the script printed, say
   which measures cannot be read yet and why, with the source that would feed
   each (the measures skill's `references/setup.md`, "Making every measure
   readable"), and name the files to commit.
   Then explain the security guidance the script printed, every line of it,
   in plain words and with its links: it is printed with the plan and with
   the report so that nobody has to go looking. Where it warns that the job
   in the repository predates S Loop 3.4.0, say so first: the job is written
   again with `--force`, the secrets move to the environment, and the
   tracker's token is replaced.
   When Jira was chosen, tell them to create the `sloop-measures` environment,
   restricted to the default branch, and to add `JIRA_BASE_URL`, `JIRA_EMAIL`
   and `JIRA_API_TOKEN` there for a read-only account, with the commands the
   script printed. They are never repository or organisation secrets: those
   are given to a workflow on any branch, so anyone who can push a branch
   could read them.

A second run keeps the team's configuration and nightly job as they are, and
replaces only the copy of the measures skill, which is how the measures are
upgraded. `--force` replaces the configuration and the job as well.

## Where the measures skill comes from

When this skill sits in the S Loop repository, or beside the measures skill,
the script copies that copy. Otherwise it downloads the measures skill from the
S Loop repository on GitHub at `--ref` (a release tag or `main`), unpacks it
with path checks, and copies only the skill folder, without its tests.
`--source <folder>` installs from a copy already on disk, which suits a
network that cannot reach GitHub.

## What it writes

| Path | What it is |
|---|---|
| `<skills dir>/sloop-measures/` | the measures skill and its script |
| `measures/config.json` | where deployments, work items and check results are read from |
| `.gitignore` | one line, `.env`, so local credentials stay out of commits |
| `.github/workflows/measures.yml` | the collection on every push and every night, on GitHub only |

The measures file itself, `measures/measures.json`, and the dashboard page,
`measures/dashboard.html`, are written by the first nightly run on the
`measures` branch (or the default branch, where the team asked for that), not
by the installer.

## The ontology

The measures and this skill share one Skill-O ontology, the S Loop ontology,
in [`ontology/`](ontology/). Installing the measures alone still installs the
measures' part of that practice: each measure, the events it is computed from,
and the S Loop practices its readings are evidence for. `measures.py rdf`
writes the readings as records of that ontology.

## Acceptance criteria

**AC-INST-01.** Run in a git repository with release tags and a GitHub remote,
the installer copies the measures skill into the skills folder, writes
`measures/config.json` and `.github/workflows/measures.yml`, and points the job
at the installed script.

**AC-INST-02.** Before writing anything, the installer reads the deployment
source, the tag pattern, whether the remote is on GitHub and the work item
projects that commits mention, so it asks nothing the repository already shows.

**AC-INST-03.** A second run leaves the team's configuration and nightly job as
they are unless `--force` is given.

**AC-INST-04.** With `--plan`, the installer prints its plan and leaves the
working tree unchanged.

**AC-INST-05.** The installed measures skill runs with no other S Loop skill
beside it.

**AC-INST-06.** Run outside a git repository, the installer refuses, says why,
and exits with status 1.

**AC-INST-07.** The installer reports the tag families the repository keeps,
writes each stop point's signal (version, production and customer) into the
configuration as given, and refuses a tag source for a stop point with no tag
pattern.

**AC-INST-08.** The installer chooses the work tracker apart from the code
host: it points out GitHub issue numbers in the commits, writes GitHub Issues
or Jira as the team says while keeping GitHub as the source of check results,
and refuses Jira with no project key.

**AC-INST-09.** On a GitHub remote whose commits name no tracker's keys, with
no tracker given, the installer reads each pull request as the work item; it
writes published releases as a stop point's source, the named obligation
checks and the sprints' start into the configuration when given them.

**AC-INST-10.** Given no sprint start, the plan asks for the first day of a
sprint and the cadence in weeks; given `--sprint-start` and `--sprint-weeks`,
the configuration holds that start and that many weeks in days, and a start
that is not a date, or a length given twice, is refused before anything is
written.

**AC-INST-11.** The plan asks where a person opens a ticket only for a work
tracker that is neither GitHub-hosted nor none; for GitHub Issues and pull
requests it shows the derived address instead. Given `--browse-url`, the
configuration holds it as `work_items.browse_url`, and one without `https://`
or exactly one placeholder is refused before anything is written.

**AC-INST-12.** The plan says the measures will be kept on a branch of their
own, `measures`, in the same repository, and asks before using the default
branch instead; the configuration names `measures` as `store.branch`, or the
default branch when given `--store-on-default-branch`, and the next steps say
where the nightly job keeps the readings and the page.

**AC-INST-13.** On a GitHub remote the plan says each merged pull request will
be recorded by team, story and feature and how a pull request names its team;
given `--team`, `--team-marker` and `--ledger-authors`, the configuration's
ledger holds the teams as keys, the marker and that authors are kept. Off
GitHub no ledger is set up, and asking for one is refused.

**AC-INST-14.** Run from the copy the setup skill installed, beside the
measures skill it would install, the installer keeps that skill and goes on to
write the configuration and the job.

**AC-INST-15.** The S Loop's own worked examples, in the agents' skill folders,
are not read as the team's release handovers.

**AC-INST-16.** The plan says that every check on a released commit counts
unless the required ones are named; given `--check-name`, repeated, the
configuration holds them as `checks.names`, and the job it writes is named
`sloop-measures`, which the measures leave out of the checks a release must
pass.

**AC-INST-17.** The job it writes is hardened, so a repository's own rules
for workflows pass it unchanged: the workflow starts with read access to the
contents and nothing else, and each job is given the write it needs; each
action is pinned to a commit; the checkout leaves no token on disk; and no
value is written into a shell script.

**AC-INST-19.** No stored secret is within reach of a branch. The job it
writes names a secret in one job only: the one that runs on the repository's
default branch, by name, and takes its secrets from the `sloop-measures`
environment. The job for every other ref is handed none and collects with
`--no-secrets`. Where Jira is the tracker, the report gives the commands that
create the environment restricted to the default branch, and says the
credentials are never repository secrets.

**AC-INST-18.** Given `--release-workflow`, repeated, the job it writes also
runs when each named workflow finishes, because a release that a workflow
publishes with its own token starts no run; without it the plan says so.

**AC-INST-20.** The plan and the report both end with the security guidance:
which job is handed a secret, review on the default branch, pinned actions,
and links with full addresses to the rule and to the security policy. Where
the repository holds a measures job written before S Loop 3.4.0, both warn
that it hands secrets to any branch and say to run again with `--force`,
move the secrets and replace the token.

**AC-INST-21.** The plan asks where each change's record is kept until
`--run-records` says; the configuration then holds the path as `runs.records`,
and a path without `{change}` once is refused before anything is written.

## References

- [`scripts/install.py`](scripts/install.py), the installer, MIT licensed.
- [`../sloop-measures/references/setup.md`](../sloop-measures/references/setup.md),
  the full setup the installer automates, for anything it does not cover.
- [`../sloop-measures/references/definitions.md`](../sloop-measures/references/definitions.md),
  what each measure means and when it can be read.
