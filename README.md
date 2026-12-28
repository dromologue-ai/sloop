# The S Loop

Scope, Scaffold, Specify, Ship. A build loop run once per change and closed:
Ship's verdict opens the next Scope.

The S Loop belongs to the spec-driven family. A versioned specification is the
source of truth, and the running system is a projection you regenerate, not the
asset you hand-edit. It departs from linear spec-driven development in two
places, and they are the point of it.

The oracle comes first. The checks that will judge a change are stood up in
Scaffold, before the behaviour they judge is specified, and Scaffold's first act
is deciding which obligations have their checks fixed for the change. A check
that has never gone red is a check you have no evidence about, and "it looks
correct" is worth nothing when a model wrote the code.

The primitives run in every step rather than as a pipeline. Principles,
framing, specifying, designing, decomposing, implementing, evaluating and
releasing are weighted differently step by step, not owned one per step.

```text
   ┌──────────► SCOPE ──────► SCAFFOLD ──────► SPECIFY ──────► SHIP ──┐
   │        a hypothesis   the oracle before   executable      release,│
   │        and its kill   the behaviour       intent, bound   take the│
   │        condition      it will judge       to the checks   verdict │
   └───────────────  the verdict is the next change  ───────────────┘
```

## The nine skills

| Skill | What it does |
|---|---|
| [sloop-method](skills/sloop-method/SKILL.md) | The loop itself: its principles, its eight moves, the maturity dial, the two specification styles, the identifier conventions, the change model, and the index of the working disciplines and the superpowers skill that runs each. The course for the whole loop is in [PLAN.md](skills/sloop-method/PLAN.md) beside it |
| [sloop-scope](skills/sloop-scope/SKILL.md) | State the hypothesis the change tests, with an outcome that would show it wrong, against the standing constitution |
| [sloop-scaffold](skills/sloop-scaffold/SKILL.md) | Select the obligations that apply, plan the how, and stand up the oracle, each check shown to go red before it is trusted |
| [sloop-specify](skills/sloop-specify/SKILL.md) | Declare intent, clarify what two readers could read two ways, and bind every criterion to a check |
| [sloop-ship](skills/sloop-ship/SKILL.md) | Implement test first, validate, release instrumented, read the verdict, and draft the delta that opens the next Scope |
| [sloop-practices](skills/sloop-practices/SKILL.md) | Choose which working practices a change runs: inferred at Scope, validated at Scaffold |
| [sloop-measures](skills/sloop-measures/SKILL.md) | Measure how well delivery runs across many changes, ten measures computed from the team's own records into one shared file on the remote, including the time to a version, to production and to customers |
| [sloop-measures-install](skills/sloop-measures-install/SKILL.md) | Set the measures up in any repository in one step, with or without the rest of the S Loop |
| [sloop-setup](skills/sloop-setup/SKILL.md) | Set the whole S Loop up in a team's repository in one sitting: fourteen questions, each with a page to read first, then the skills, superpowers and the measures installed, and the security guidance explained |

## A wrapper around superpowers

The working disciplines inside each step are run by Jesse Vincent's
[superpowers](https://github.com/obra/superpowers) skills. S Loop keeps no copy
of them and does not rewrite them. It decides which disciplines a change runs,
at which step, and which gate reads the result; superpowers says how the work
is done.

| Step | Discipline | Run by |
|---|---|---|
| Scope | The conversation before the hypothesis | `superpowers:brainstorming` |
| Scaffold | Approaches compared, and the plan written | `superpowers:brainstorming`, `superpowers:writing-plans` |
| Ship | Working in isolation | `superpowers:using-git-worktrees` |
| Ship | Test first | `superpowers:test-driven-development` |
| Ship | Root cause before the fix | `superpowers:systematic-debugging` |
| Ship | Fresh context, and starting again | `superpowers:subagent-driven-development`, `superpowers:executing-plans`, `superpowers:dispatching-parallel-agents` |
| Ship | Review by somebody who did not build it | `superpowers:requesting-code-review`, `superpowers:receiving-code-review` |
| Ship | Finishing | `superpowers:finishing-a-development-branch` |
| every step | Evidence before claims | `superpowers:verification-before-completion` |
| all four | A change to a skill | `superpowers:writing-skills` |

superpowers is pinned to its latest release. [`superpowers.lock.json`](superpowers.lock.json)
records the release the S Loop was last checked against and the skills it
holds, CI fails while a newer release is out or while a step names a skill that
release does not hold, and every install takes the latest release:

```sh
python3 tools/superpowers.py --install path/to/skills   # the latest superpowers skills
python3 tools/superpowers.py --update                   # move the lock to the latest release
```

In Claude Code the repository's `.claude/settings.json` enables the superpowers
plugin instead, and Claude Code keeps it current. Where a superpowers skill
names a file to write or a skill to run next, the S Loop step's own artefact
and the loop's order win: Scope's conversation ends in the Scope artefact, and
the plan is `plan.md`, written at Scaffold.

The templates each step produces sit in `references/` beneath that step,
because a skill is the unit that travels. A full run of one change, from Scope
to verdict, is in the
[worked example](skills/sloop-method/references/worked-example.md). Plain
explainers of every practice and measure, written for people new to them, are
in [docs/explainers](docs/explainers/README.md).

## The ontology builder skills

Beside the nine S Loop skills, [`ontology-skills/`](ontology-skills/README.md)
carries the six skills Dromologue publishes for building and keeping an
ontology: create one from a blank start or from documents, extend one, test
one, map one to data, and package a bounded context as an agent skill. The
S Loop ontology is extended and tested with them, and a team can use them to
model its own domain. They are always the latest published set: the copy is
pinned by a lock of every file's SHA-256, `python3 tools/ontology_skills.py`
brings it up to date, and CI fails while a newer set is published than the
copy holds.

## Setting up the S Loop

The quickest route is to hand the setup skill to your agent. Open your
repository in the agent and say:

> Clone https://github.com/dromologue-ai/sloop and run its sloop-setup skill on this repository.

The [setup skill](skills/sloop-setup/SKILL.md) reads the repository, asks
fourteen questions about how the team works, each with a page to read before
answering, then installs the nine skills where your agent reads them, brings in
superpowers at its latest release, writes the answers to `sloop.json` and sets
up the measures. It explains the security guidance in full, with links, both
before and after installing: where secrets are kept, which tokens to replace,
and what only the repository's owner can set. It commits nothing, so everything it writes goes through your
usual review. Without an agent, the same thing in two commands:

```sh
git clone https://github.com/dromologue-ai/sloop
python3 sloop/skills/sloop-setup/scripts/setup.py --target path/to/repo --plan
python3 sloop/skills/sloop-setup/scripts/setup.py --target path/to/repo --confirmer "Who confirms obligations"
```

The first prints what the repository shows and the questions; the second
installs. Running it again later upgrades the S Loop and superpowers and keeps
your answers. After setup, recording is done by the repository's own pipeline
on every merge, release and deployment and every night, so the figures do not
depend on anybody's agent being open; the agent runs the steps and makes the
judgement calls inside them. Then say "run this change through the S Loop".

Each folder under `skills/` is a self-contained skill: a `SKILL.md` with a short
front matter block, its references, and its `ontology/`. To install by hand,
copy the folders into the skills directory your agent reads (where that is for
each tool is set out below) and install superpowers beside them. The skills
read as plain documents for a team running the loop by hand.

The loop asks for a tier before it starts. **Guided** runs every phase and suits
a first change; **Standard** is the default; **Lean** keeps the spine and drops
the teaching for a practised team making a small change. The spine never
relaxes: the change starts in the specification, the oracle stands before the
behaviour, the coverage check fails the build, and every step ends in an
artefact.

A run writes its artefacts into your repository: the constitution and its
principle documents, `SPEC.md`, `obligations.md`, `plan.md`, a
machine-generated `TRACEABILITY.md`, the tests carrying their markers, a dated
handover for each release, and `lessons.md`. Where each one lives is in
[files.md](skills/sloop-method/references/files.md), and the phrases that run
each step are in [commands.md](skills/sloop-method/references/commands.md).

## Setting up the measures

The six method skills govern one change; the measures read delivery across
many. They work in any git repository, whether or not the team runs the S Loop.
Ten measures are defined once, in vendor-neutral terms: cycle time, time to
version, change lead time, time to customer, deployment frequency, change
failure rate, rework rate, failed deployment recovery time, releases shipped
past a failed check, and obligations discharged. A small Python script, using
only the standard library, computes every figure from dated events read out of
git, the release and deployment records, the CI check results, the work
tracker and the incident record. A measure whose source is missing reads "no
source" rather than a number nobody can stand behind, and a measurement never
blocks a change.

"Shipped" means different things to different people, so the measures keep
three stop points apart, each with its own signal that the team sets up: a
version is released (time to version), the change is in production with its
full CI passed (change lead time), and it is released to customers (time to
customer). Each can be read from tags of its own pattern, from the releases
published on the code host, recorded by a step in the build or release
pipeline, or written in the release handover, and the installer asks which.
The gaps between the three show where a change waits.

Every measure is read for each calendar month, each sprint of two weeks (its
start and length set in the configuration) and the rolling 30 and 90 days, so a
repository has a trend from its second sprint. A team that adopted the loop part
way through a repository's life sets `measured_from` to that day, and the
readings and the dashboard count nothing before it. Until a period is
complete its readings are marked as to date, and a measure with too little
evidence to read still shows what is known so far, marked the same way.
`measures.py dashboard` draws them as one self-contained page with a trend for
every item: the five stages, where a change waits, the ten measures, the
S Loop runs and the runs still waiting for a verdict, and it says how old its
readings are. It needs no server, and the nightly job writes it into the store
beside the readings, so a team can open or publish it with nothing else running,
and [dashboard.md](skills/sloop-measures/references/dashboard.md) specifies it
for a team that would rather build its own.

A repository usually carries several teams, so beneath the measures the script
keeps a ledger: every merged pull request with its team, its stories and its
feature, reconciled with the release that carried it. The page shows what each
release bundled and what is merged and still awaiting release, and it is kept
three ways, each a static HTML file any browser or agent can open: one page for
everyone who uses the repository, one for each team, and, on request, one of a
person's own pull requests that is never stored. The recording is done by the
repository's pipeline on every merge, every published release and every night,
never by a person's agent.

The quickest route is the install skill. Install the two measures skills where
your agent reads skills, open the repository you want measured, and ask the
agent to "set up the delivery measures for this repository". It reads the
repository first (release tags, handovers, deployment workflows, CI and the
work item keys in commits), asks only what it could not find, copies the
measures skill in, writes `measures/config.json` and a job that collects on
every push and every night, and shows
the first readings. Without an agent, run the installer directly from a clone
of this repository:

```sh
python3 skills/sloop-measures-install/scripts/install.py --target path/to/repo --plan
python3 skills/sloop-measures-install/scripts/install.py --target path/to/repo
```

The first command changes nothing and says what the second will do. Neither
commits or pushes: review and merge the files it writes as you would any
change. Once merged, the measures job keeps one shared measures file,
`measures/measures.json`, in the repository it measures, on a branch of its own
(`measures`, so a protected default branch never refuses it), and every person,
agent, job and dashboard reads and updates that copy. The steps of each run are
recorded as they end: the `scope` step claims the change's numbers so two runs
in parallel cannot take the same ones, a step recorded late is marked as a
backfill, and a wrong one is withdrawn, never edited. Every artefact of a run, and each step of it as it ends,
fixes included, is kept in the repository the change is made in, so the loop
and its measures work the same in any repository. Every skill that commits
updates the measures straight after the commit (`measures.py collect
--on-commit`), so each measure has a value to date at any point in a sprint.

No adapter assumes the others' platform. Stories can be read from Jira Cloud
or GitHub Issues, chosen apart from where the code is hosted, so a GitHub
repository can keep its stories in Jira, or, with no tracker, each pull request
is read as the work item; check results come from GitHub, and a
Confluence page can be generated from the readings. The installer asks where
the stories are kept.

The definitions, and the acceptance criteria the script is tested against, are
in [definitions.md](skills/sloop-measures/references/definitions.md); the full
manual setup, for anything the installer does not cover, is in
[setup.md](skills/sloop-measures/references/setup.md).

## Deploying the skills in your AI tool

The skills follow the open [Agent Skills](https://agentskills.io) format, so the
same folders work across tools; only where they go differs. Copy the folder of
each skill you want, whole, including its `references/`, `scripts/` and
`ontology/`. Project folders are committed with the repository, so everyone
working in it gets the skills; user folders apply to every repository on one
machine.

| Tool | Project folder | User folder | Notes |
|---|---|---|---|
| Claude Code | `.claude/skills/` | `~/.claude/skills/` | Or package them as a plugin. [Docs](https://code.claude.com/docs/en/skills) |
| Claude apps (claude.ai, desktop) | | | Zip each skill folder and upload it under Customize, with code execution turned on. [Docs](https://support.claude.com/en/articles/12512180-use-skills-in-claude) |
| Claude API and Agent SDK | | | Upload each folder with `POST /v1/skills`. [Docs](https://platform.claude.com/docs/en/build-with-claude/skills-guide) |
| OpenAI Codex | `.agents/skills/` | `~/.agents/skills/` | [Docs](https://learn.chatgpt.com/docs/build-skills) |
| GitHub Copilot | `.github/skills/` or `.agents/skills/` | `~/.agents/skills/` | Also reads `.claude/skills/`. [Docs](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills) |
| Gemini CLI | `.gemini/skills/` or `.agents/skills/` | `~/.gemini/skills/` or `~/.agents/skills/` | Or `gemini skills install`. [Docs](https://geminicli.com/docs/cli/skills/) |
| Cursor | `.agents/skills/` | `~/.agents/skills/` | |
| Windsurf and Devin | `.agents/skills/` | `~/.agents/skills/` | [Docs](https://docs.devin.ai/desktop/cascade/skills) |
| Goose | `.agents/skills/` | `~/.agents/skills/` | [Docs](https://goose-docs.ai/docs/guides/context-engineering/using-skills) |
| OpenCode | `.opencode/skills/` or `.agents/skills/` | `~/.agents/skills/` | [Docs](https://opencode.ai/docs/skills) |
| Amp | `.agents/skills/` | `~/.agents/skills/` | Or `amp skill add`. [Docs](https://ampcode.com/manual/agent-skills) |

These locations were checked in December 2026 and tools move them; the linked
documentation is the authority. The measures run their script, so they need a
tool that can execute Python 3.10 or later; in the Claude apps that means code
execution must be on. The installer puts the measures skill in `.claude/skills/`
when the repository already uses Claude Code and in `.agents/skills/` otherwise;
pass `--skills-dir` to choose another.

## The ontology: one practice across the skills

Every skill is written to [Skill-O](https://skill-ontology.ai/) 1.2, the open
standard for declaring what a skill is about in a formal ontology, and checked
with the validator for its latest version, 1.4. All
nine carry the same ontology, the S Loop ontology
(`https://dromologue.ai/ns/sloop#`, version 1.7.0), and because they share its
IRI and major version, Skill-O treats them as one practice: a set of skills
that agree on what the things they talk about are.

The ontology names the things the loop works with: the change, the hypothesis
and its kill condition, the obligations and their checks, the criteria and the
specification, the release and its verdict, the working practices, the moves
each skill states, and the measures with the events they are computed from and
the moves their readings are evidence for. It is modelled in colour
archetypes, the method in the ProntoView ontology kit, with each archetype's
usual rules attached as warnings, and its shapes state the loop's own rules as
checkable constraints: an obligation is not confirmed by the person who
selected it, a check has been seen to fail, a criterion is bound to a check, a
time measure has a clock. Worked examples that keep and break each rule are in
[`ontology/examples/`](ontology/examples/), and the design is explained in
[`ontology/README.md`](ontology/README.md).

The measures write their readings as records of that ontology with
`measures.py rdf`, so the figures can be checked against the same rules
(`skill-o check skills/sloop-measures readings.ttl`) and joined to anything else
described in its terms. The ontology's name stays the same everywhere, but
the address it is served from is specific to whoever hosts it: publish the
`ontology/` folder wherever suits you, as
[setup.md](skills/sloop-measures/references/setup.md#hosting-the-ontology)
explains. To validate the skills yourself:

```sh
pip install skill-o==1.4.0
skill-o validate skills --strict
```

## Version and source

This is S Loop 3.6.2. Each release is tagged here, and each skill's version is
in its front matter. A merge to main that raises the version on this line is
published as a release by the `release` workflow, with the merge's message as
its notes.
What the S Loop holds to on security, and how to report a fault, is in
[SECURITY.md](SECURITY.md).
Issues and pull requests are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md).
Every pull request needs the maintainer's approval before it merges.

## Acknowledgements

The working disciplines are Jesse Vincent's
[superpowers](https://github.com/obra/superpowers) skills, MIT licensed, used
as published and never copied into this repository. Some of the loop's own
disciplines draw on Shayan Rais's
[claude-code-best-practice](https://github.com/shanraisshan/claude-code-best-practice)
collection.

## Licence

Copyright 2026 dromologue.ai. Licensed under the
[Creative Commons Attribution 4.0 International licence](LICENSE)
(CC BY 4.0). You may share and adapt the material for any purpose, including
commercially, provided you give appropriate credit, link to the licence and say
whether you made changes.

The exceptions are the code: the measures script, the installer, the setup
script and their tests, in `skills/sloop-measures/scripts/`,
`skills/sloop-measures-install/scripts/` and `skills/sloop-setup/scripts/`, and
the tools in `tools/`.
These are software and are licensed under the
[MIT licence](skills/sloop-measures/scripts/LICENSE). The archetype terms in
`ontology/imports/archetypes.ttl` come from the ProntoView ontology kit under
CC BY 4.0.
