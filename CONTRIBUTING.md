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
templates and working disciplines, so put a template in the `references/` of
the step that produces it. Nothing in a skill should depend on one model,
vendor or agent tool.

Two skills carry code. The measures script lives in
`skills/sloop-measures/scripts/` and the installer in
`skills/sloop-measures-install/scripts/`. A change to either keeps to the
Python standard library, adds or changes a test bound by a `SPEC:` marker to an
acceptance criterion (in `references/definitions.md` for the measures, and in
the installer's `SKILL.md`), and passes its tests:

```sh
python3 -m unittest discover -s skills/sloop-measures/scripts/tests
python3 -m unittest discover -s skills/sloop-measures-install/scripts/tests
```

The repository's CI runs both on every pull request. A change to a measure's
definition raises that definition's version as well as the skill's.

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
