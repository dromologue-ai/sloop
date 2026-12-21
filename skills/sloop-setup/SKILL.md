---
name: sloop-setup
description: >
  Setting the S Loop up in a team's own repository in one sitting: reads the
  repository, asks fourteen questions about how the team works (its agents, code
  host, merge rules, CI, tracker, teams, release route, incidents, sprints,
  default ceremony, superpowers, the measures, the page that shows them and its security settings), each with a page to read
  before answering, then installs the S Loop skills, puts superpowers in at its
  latest release, writes the answers to sloop.json and hands the measures to
  their installer, and explains every piece of security guidance to the person
  before it ends. Load when someone asks to install, set up, adopt, start with
  or integrate the S Loop, or to add it to a repository or an agent.
license: CC-BY-4.0
metadata:
  version: "1.3.0"
  kind: install
  ontology: "https://dromologue.ai/ns/sloop#"
  ontology-version: "1.7.0"
  skill-o: "1.2"
---

# Set the S Loop up: one sitting, any repository

This skill takes a repository from nothing to a team that can run its first
change through the loop. It installs the S Loop skills, brings in
[superpowers](https://github.com/obra/superpowers), which runs the working
disciplines inside each step, records how this team works in one file, and
hands the measures to
[`../sloop-measures-install/SKILL.md`](../sloop-measures-install/SKILL.md).

The work is done by one script, `scripts/setup.py`, which needs Python 3.10 or
later and git, and nothing else. It changes files in the working tree only. It
commits nothing and pushes nothing, so everything it writes goes through the
team's usual review.

## The quickest route

Give the agent this skill and say "set up the S Loop here". Without an agent,
from a clone of the S Loop:

```sh
python3 skills/sloop-setup/scripts/setup.py --target path/to/repo --plan
python3 skills/sloop-setup/scripts/setup.py --target path/to/repo --confirmer "Priya Shah"
```

## What the agent does

1. **Read before asking.** Run
   `python3 scripts/setup.py --target <repository> --plan`. It prints what the
   repository shows (its host and default branch, the CI systems, the agents
   already configured, any constitution and CODEOWNERS file, whether the
   measures are installed), the fourteen questions, each with the pages to
   read first, and the security guidance. It changes nothing.
2. **Ask the questions, one at a time.** Offer what the plan found as a
   proposal the person can correct, and ask open only what it could not find.
   Give the links with each question, as links the person can open, so the
   answer is an informed one. Do not ask what the plan already settled beyond
   a confirmation.
3. **Install.** Run the script again without `--plan`, with the answers as
   flags. It copies every S Loop skill to where the agent reads skills,
   installs superpowers, writes `sloop.json`, and prints the measures
   installer's command.
4. **Set up the measures.** Unless the team left them out, continue in
   [`../sloop-measures-install/SKILL.md`](../sloop-measures-install/SKILL.md)
   with the answers already given (tracker, ticket address, stop points,
   sprints, obligation checks, store). Do not ask them again.
5. **Explain the security guidance.** The script prints it, numbered, with
   the plan and again after installing. Say every item to the person in
   plain words, with its link as a link they can open, and ask who will do
   each of the ones only an owner can do: the environment that holds the
   secrets, the token to replace, the job to write again, the protection on
   the default branch. Do not summarise it to a line, leave it for the
   report's last sentence, or skip an item because it seems not to apply; say
   why it does not apply instead. Where the script prints a warning that the
   measures job here predates S Loop 3.4.0, say so first and stop for an
   answer before going on.
6. **Report.** Name the files to commit, say which answer each later step
   reads, and say what the first change is: where the team has no
   constitution, the first run of Scope writes one
   ([`../sloop-scope/SKILL.md`](../sloop-scope/SKILL.md)).

## The questions

1. **Which agents does the team build with (Claude Code, Codex, Gemini CLI, Cursor, others)?** Decides where the skills are copied and how superpowers arrives: as a plugin for Claude Code, as copied skills for anything else. `--runtime` (repeat), `--skills-dir`.
   Read first: [Where each agent reads skills](https://github.com/dromologue-ai/sloop/blob/main/README.md#deploying-the-skills-in-your-ai-tool).
2. **Where is the code hosted, and what is the default branch?** Read from the remote; confirm it. `--host`, `--default-branch`.
   Read first: [The files the loop keeps, and where](https://github.com/dromologue-ai/sloop/blob/main/skills/sloop-method/references/files.md).
3. **Who may merge to the default branch, and which checks must pass first?** S Loop requires a review by somebody who did not build the change, and a release only after the enforced checks pass. The answer is written down so every run reads the same rule. Give each check by the name the commit shows, which on GitHub is the job's name and not the workflow's; the measures then count only those, so an advisory check that fails does not hold a release back. `--merger`, `--required-check` (repeat).
   Read first: [Review by somebody who did not build it](https://github.com/dromologue-ai/sloop/blob/main/docs/explainers/practices/S-ship-09.md); [The enforced layer runs before release](https://github.com/dromologue-ai/sloop/blob/main/docs/explainers/practices/S-ship-02.md).
4. **Which CI system runs the checks, and which of its checks encode the team's obligations?** The checks named here are the ones the obligations measure reads. `--ci`, `--obligation-check` (repeat).
   Read first: [Obligation checks run from the first commit](https://github.com/dromologue-ai/sloop/blob/main/docs/explainers/practices/S-scaffold-06.md); [Obligations discharged](https://github.com/dromologue-ai/sloop/blob/main/docs/explainers/measures/obligations-discharged.md).
5. **Where are the stories and features kept, and what address opens one ({key} for its key)?** Chosen apart from the code host: a repository on GitHub may keep its stories in Jira. The address is what turns a key into a link on the dashboard. `--tracker`, `--browse-url`.
   Read first: [Cycle time, and where its clock starts](https://github.com/dromologue-ai/sloop/blob/main/docs/explainers/measures/cycle-time.md); [Setting up the tracker](https://github.com/dromologue-ai/sloop/blob/main/skills/sloop-measures/references/setup.md).
6. **Which teams work in this repository, and how does a pull request say which team it is from?** Assume several teams share the repository. Each pull request is recorded against its team, story and feature, so the answer is the team names and the marker a pull request carries: a label, the CODEOWNERS entry for the files it touches, a branch prefix or a title prefix. `--team` (repeat), `--team-marker`.
   Read first: [The ledger: pull requests by team, story and feature](https://github.com/dromologue-ai/sloop/blob/main/skills/sloop-measures/references/definitions.md#the-ledger-pull-requests-by-team-story-and-feature); [Choosing the team marker](https://github.com/dromologue-ai/sloop/blob/main/skills/sloop-measures/references/setup.md#several-teams-one-repository-the-ledger).
7. **How does a change reach production, and what marks a version, a production deployment and a release to customers?** Teams mean different things by "shipped", and the repository cannot say which is which. The three stop points are passed to the measures installer. `--release-route`.
   Read first: [Time to version](https://github.com/dromologue-ai/sloop/blob/main/docs/explainers/measures/time-to-version.md); [Change lead time](https://github.com/dromologue-ai/sloop/blob/main/docs/explainers/measures/change-lead-time.md); [Time to customer](https://github.com/dromologue-ai/sloop/blob/main/docs/explainers/measures/time-to-customer.md).
8. **Where is a failed deployment or an incident recorded?** Without a source, change failure rate and recovery time can only be read from hotfixes. `--incidents`.
   Read first: [Change failure rate](https://github.com/dromologue-ai/sloop/blob/main/docs/explainers/measures/change-failure-rate.md); [Failed deployment recovery time](https://github.com/dromologue-ai/sloop/blob/main/docs/explainers/measures/failed-deployment-recovery-time.md).
9. **When does a sprint start, and how many weeks does it last?** Every trend on the dashboard is drawn by sprint. A team with no sprints picks a date to count from and two weeks. Passed to the measures installer.
   Read first: [Deployment frequency](https://github.com/dromologue-ai/sloop/blob/main/docs/explainers/measures/deployment-frequency.md).
10. **Which tier should a change run at by default (Guided, Standard, Lean), in which specification style (A requirements, B contracts), and who confirms obligations that the builders propose?** The tier sets the floor for the working practices; each change may still state its own. The confirmer is required: S Loop never lets the builder confirm their own obligations. `--tier`, `--style`, `--constitution`, `--confirmer`.
   Read first: [Choosing the tier](https://github.com/dromologue-ai/sloop/blob/main/docs/explainers/practices/S-method-01.md); [Choosing the specification style](https://github.com/dromologue-ai/sloop/blob/main/docs/explainers/practices/S-method-02.md); [Why somebody else confirms the obligations](https://github.com/dromologue-ai/sloop/blob/main/docs/explainers/practices/S-scaffold-02.md); [The working practices a change runs](https://github.com/dromologue-ai/sloop/blob/main/skills/sloop-practices/SKILL.md).
11. **Install superpowers (needed for the working disciplines) and the ontology builder skills?** superpowers runs the working disciplines, so leaving it out leaves the steps naming skills nobody has. The ontology builder skills are only needed by a team that models its domain. `--superpowers plugin|copy|none`, `--ontology-skills`.
   Read first: [superpowers, and what each of its skills does](https://github.com/obra/superpowers#readme); [Which S Loop discipline each superpowers skill runs](https://github.com/dromologue-ai/sloop/blob/main/docs/explainers/README.md#the-working-practices); [The ontology builder skills](https://github.com/dromologue-ai/sloop/blob/main/ontology-skills/README.md).
12. **Turn the measures on, keep them on their own branch or the default branch, and who reads them?** On by default, kept on a branch of their own because the recording job pushes on every merge and most default branches are protected. `--no-measures`, `--store-on-default-branch`, `--reader` (repeat).
   Read first: [The ten measures](https://github.com/dromologue-ai/sloop/blob/main/docs/explainers/README.md#the-measures); [The measures skill](https://github.com/dromologue-ai/sloop/blob/main/skills/sloop-measures/SKILL.md); [The measures on a commit and on a schedule](https://github.com/dromologue-ai/sloop/blob/main/skills/sloop-measures/references/setup.md#the-scheduled-job-and-every-commit).
13. **Create the page that shows the measures: one for everyone who uses the repository, one for each team, and one of your own pull requests?** On by default with the measures. The shared page and the team pages are written by the measures job into the store, so anyone with the repository can open them. A page of one person's own pull requests is drawn on request and never stored; it needs each author's login kept, so it is off unless somebody asks. Every page is one static HTML file with no script, so it works in a browser, in Claude as an artifact, and in any other agent. `--no-page`, `--personal-page`.
   Read first: [What the page shows](https://github.com/dromologue-ai/sloop/blob/main/skills/sloop-measures/references/dashboard.md); [The three pages, and who each is for](https://github.com/dromologue-ai/sloop/blob/main/skills/sloop-measures/references/dashboard.md#the-ledger-on-the-page); [What is kept about a person, and what is not](https://github.com/dromologue-ai/sloop/blob/main/skills/sloop-measures/references/setup.md#privacy).
14. **Who owns the repository's security settings, is the default branch protected by review, and where will stored credentials be kept?** The S Loop keeps secrets away from branches by itself, but three things are settings of the repository that only an owner can make: the environment that holds the secrets, review on the default branch, and replacing a token. The answer names who does them. `--security-owner`.
   Read first: [What the S Loop holds to on security, and what it relies on](https://github.com/dromologue-ai/sloop/blob/main/SECURITY.md); [No stored secret within reach of a branch](https://github.com/dromologue-ai/sloop/blob/main/skills/sloop-measures/references/setup.md#no-stored-secret-within-reach-of-a-branch); [The secrets the measures read](https://github.com/dromologue-ai/sloop/blob/main/skills/sloop-measures/references/setup.md#secrets).

## Security, explained at every setup

Security guidance that a person has to go and find is guidance most teams
never read, so setup says all of it, every time, with the plan and again with
the report. Eight things are said, each with the page behind it:

1. **Secrets live in an environment, not the repository.** Every stored
   credential is a secret of the GitHub environment `sloop-measures`,
   restricted to the default branch, and never a repository or organisation
   secret, because a push to any branch runs that branch's copy of a workflow
   and can read a repository secret.
   [The two commands](https://github.com/dromologue-ai/sloop/blob/main/skills/sloop-measures/references/setup.md#no-stored-secret-within-reach-of-a-branch).
2. **A token that was a repository secret is replaced.** Where the measures
   job from S Loop 3.3.0 or earlier was installed with a tracker's token as a
   repository secret, the token is treated as read.
3. **An older measures job is written again.** The measures installer run
   with `--force` replaces a job written before S Loop 3.4.0; setup warns when
   it finds one.
4. **The default branch is protected.** A review by somebody who did not
   build the change, and the enforced checks, before a merge: the job handed
   the secrets runs the script as that branch holds it.
   [Review by somebody who did not build it](https://github.com/dromologue-ai/sloop/blob/main/docs/explainers/practices/S-ship-09.md).
5. **The tracker is read by a read-only service account**, its token replaced
   on a schedule, and the publishing credential kept apart.
   [The secrets the measures read](https://github.com/dromologue-ai/sloop/blob/main/skills/sloop-measures/references/setup.md#secrets).
6. **The workflow is not weakened.** No secret in the job that runs on
   branches, no `pull_request_target`, every action pinned to a commit.
   [What the S Loop holds to](https://github.com/dromologue-ai/sloop/blob/main/SECURITY.md).
7. **Everything setup wrote is reviewed before it runs.** Setup commits and
   pushes nothing.
8. **A fault in the S Loop is reported privately.**
   [How to report](https://github.com/dromologue-ai/sloop/blob/main/SECURITY.md#reporting-a-fault).

## Who does what afterwards

Setup is the only part that needs a person and an agent in the same sitting.
After it, recording is done by the repository's own pipeline: the measures job
runs on every merge to the default branch, on every release and deployment, and
every night, so the figures do not depend on any one person's agent being
there. The agent runs the loop's steps and makes the judgement calls inside
them.

## superpowers, always at its latest release

S Loop wraps superpowers and keeps no copy of it. For Claude Code, setup adds
the superpowers marketplace and plugin to the project's `.claude/settings.json`,
keeping everything else in that file, and Claude Code keeps the plugin current.
For any other agent, setup reads the highest `vX.Y.Z` tag of the superpowers
repository, copies that release's skills beside the S Loop skills, each with
its MIT licence, and records the version in `sloop.json`; running setup again
takes a newer release. `--superpowers none` leaves it out, and the report says
what will not run.

## Where the S Loop skills come from

When this skill sits in a clone of the S Loop, the script copies from that
clone. Otherwise it downloads the S Loop from GitHub at `--ref` (a release tag
or `main`), unpacks it with path checks, and copies the skills without their
tests. `--source <folder>` installs from a clone already on disk, which suits a
network that cannot reach GitHub.

## What it writes

| Path | What it is |
|---|---|
| `<skills dir>/sloop-*/` | the nine S Loop skills |
| `<skills dir>/<superpowers skill>/` | superpowers, for an agent other than Claude Code |
| `.claude/settings.json` | the superpowers marketplace and plugin, for Claude Code |
| `<skills dir>/<ontology builder skill>/` | the six ontology builder skills, where asked for |
| `sloop.json` | the team's answers: agents, host, merge rule, CI, tracker, teams, release route, incidents, default tier and style, the constitution, the confirmer, superpowers, the measures, the pages chosen, and who owns the security settings |

A second run replaces the skills, which is how the S Loop and superpowers are
upgraded, and keeps `sloop.json` as it is. `--force` replaces `sloop.json` as
well.

## The ontology

This skill carries the S Loop ontology, in [`ontology/`](ontology/), written to
the [Skill-O](https://skill-ontology.ai/) open standard, as every S Loop skill
does, so the skills form one practice.

## Acceptance criteria

**AC-SETUP-01.** With `--plan`, setup prints the host, the default branch, the
CI systems and the agents the repository shows, and leaves the working tree
unchanged.

**AC-SETUP-02.** The plan lists every question numbered, each with at least one
page to read first, given as a link with a full `https://` address, and every
linked page of the S Loop exists.

**AC-SETUP-03.** Setup copies every S Loop skill into the folder the agent
reads skills from, without the skills' tests.

**AC-SETUP-04.** For an agent other than Claude Code, setup copies the skills
of the highest released version of superpowers, each with its licence, and
records that version in `sloop.json`.

**AC-SETUP-05.** For Claude Code alone, setup enables the superpowers plugin in
`.claude/settings.json`, keeps every other setting in that file, and copies no
superpowers skill.

**AC-SETUP-06.** Setup writes the answers it was given to `sloop.json`, with
the host and default branch it read; a second run keeps that file unless
`--force` is given.

**AC-SETUP-07.** Setup refuses, with status 1 and nothing written, when no
confirmer is named, when the tier or style is not one the method defines, or
when the target is not a git repository.

**AC-SETUP-08.** Unless the measures are left out, setup prints the measures
installer's command with the answers that bear on it; with `--ontology-skills`
it also copies the ontology builder skills.

**AC-SETUP-09.** Setup commits nothing.

**AC-SETUP-10.** Unless the page is left out, setup says where the measures
page for everyone and for each team is kept and how to open it now, passes the
teams and their marker to the measures installer, and with `--personal-page`
also says how a person draws a page of their own pull requests and asks the
installer to keep authors; `sloop.json` records which pages were chosen.

**AC-SETUP-11.** The measures installer's command carries every answer that
bears on it: the skills folder, the tracker where one was named, each required
check as a check that must pass, the CI system, the teams and their marker,
and no ledger where the host is not GitHub.

**AC-SETUP-12.** Where the team builds with Claude Code and another agent,
setup copies the skills, superpowers included, into `.claude/skills` and
`.agents/skills`, and `sloop.json` lists both as `skills_dirs`; with
`--skills-dir`, only that folder is used.

**AC-SETUP-13.** The plan and the report after installing both give the
security guidance in full, numbered: secrets kept in an environment
restricted to the default branch and never as repository secrets, a token
that was a repository secret replaced, an older measures job written again
with `--force`, the default branch protected by review, a read-only service
account, the workflow not weakened, everything reviewed before it runs, and
how to report a fault. Each of the first six and the last carries a link
with a full `https://` address to a page that exists. Where the measures job
in the repository predates S Loop 3.4.0, setup warns of it. `sloop.json`
records who owns the security settings.

## References

- [`scripts/setup.py`](scripts/setup.py), the setup script, MIT licensed.
- [`../sloop-method/SKILL.md`](../sloop-method/SKILL.md), the loop the setup
  prepares for.
- [`../sloop-measures-install/SKILL.md`](../sloop-measures-install/SKILL.md),
  the measures installer setup hands over to.
