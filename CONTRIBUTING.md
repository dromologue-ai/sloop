# Contributing to the S Loop

Issues and pull requests are welcome. A report of where the loop failed you in a
real change is as useful as a patch, and often more so.

## How a change is accepted

Every pull request needs the maintainer's approval before it can merge into
`main`; nothing merges without it. Open the pull request from a fork, fill in
the template, and expect questions before a decision.

A change to a skill is held to the loop's own rule (S-method-07): say what
scenario goes wrong without the change, and how the change would show itself
wrong. A pull request that only rewords a passage is easier to accept when it
names the reader who misread it.

## What a good change looks like

Keep each pull request to one change. Raise the `metadata.version` of every
skill whose files you touch: the patch number for a correction, the minor
number for a new move or discipline, the major number for anything that renames
or removes a move. Move identifiers such as `S-scope-03` are never renumbered; a
retired move keeps its number with a dated note.

Each skill must stand on its own: a step copied alone has to arrive with its
templates, so put a template in the `references/` of the step that produces
it. The working disciplines are the exception, because they are not ours: a
step names the superpowers skill that runs each one and adds only what the
loop needs around it. Do not write a superpowers discipline out in a skill, and
do not copy superpowers text into this repository.

Three skills carry code. The measures script lives in
`skills/sloop-measures/scripts/`, the installer in
`skills/sloop-measures-install/scripts/` and the setup script in
`skills/sloop-setup/scripts/`. A change to any of them keeps to the
Python standard library, adds or changes a test bound by a `SPEC:` marker to an
acceptance criterion (in `references/definitions.md` for the measures, and in
the installer's and the setup skill's `SKILL.md`), and passes its tests:

```sh
python3 -m unittest discover -s skills/sloop-measures/scripts/tests
python3 -m unittest discover -s skills/sloop-measures-install/scripts/tests
python3 -m unittest discover -s skills/sloop-setup/scripts/tests
```

The repository's CI runs all three on every pull request. A change to a measure's
definition raises that definition's version as well as the skill's.

## When a check fails on GitHub

Read the failed job's log and find the cause before pushing again. Fix it, then
pass the same checks on your own machine with the commands the workflow runs.
Where a check cannot run there, say so in the pull request and push once with
the cause stated. Start a run again unchanged only when its log shows a fault
outside the repository, and only once.

## superpowers

The S Loop wraps the [superpowers](https://github.com/obra/superpowers) skills
and holds no copy of them. `superpowers.lock.json` records the release the
S Loop was last checked against and the skills that release holds. A skill is
named in the S Loop's text as `superpowers:<skill>`. CI fails if any name is not
in the locked release (`python3 tools/superpowers.py --check`) or if a newer
release is out (`--latest`). When it is, run

```sh
python3 tools/superpowers.py --update
```

read the release's notes for anything that changes how a step wraps a skill,
and commit the lock with whatever the steps need. A change superpowers needs is
asked of its maintainers, not worked around here.

## The ontology builder skills

The folders in `ontology-skills/` are a copy of the ontology builder skills
published at <https://ontology.dromologue.ai/downloads/>, and are never edited
here. Before starting a change, bring them up to date:

```sh
python3 tools/ontology_skills.py
```

Commit whatever it changes with your change. CI fails if the copy differs from
`ontology-skills/skills.lock.json` or if a newer set has been published. In
Claude Code the command runs by itself when a session starts here. A change
the skills need is asked of their publisher, not made in the copy.

## The ontology

Every skill carries the same Skill-O ontology, the S Loop ontology, in its own
`ontology/` folder, so that a skill copied alone still declares its part of the
practice. Edit only the copy at the top of the repository, in `ontology/`, and
never the copies inside the skills. Then run

```sh
python3 tools/sloop_ontology.py
```

which writes the skills and their moves into the generated region of
`ontology/ontology.ttl` from each `SKILL.md`, and copies the folder into every
skill. CI fails if any copy differs (`python3 tools/sloop_ontology.py --check`)
or if any skill fails `skill-o validate skills --strict`. A new measure, step,
practice or event type is added to the ontology in the same pull request as the
skill text that introduces it; raise `ontology-version` in every skill's front
matter, and in `ontology/ontology.ttl`, when the ontology changes, the major
number for anything that renames or removes a term.

Write in plain British English, in the simplest language that carries the
point. Leave out client names, company details, personal data and secrets,
including in examples, which should be clearly fictional.

## Licence

The repository is licensed under CC BY 4.0, except the code: the measures
script, the installer, their tests and `tools/`, which are licensed under MIT. By opening a pull request you agree that
your contribution is licensed the same way as the files it changes.
