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

The measures skill is the one skill that carries code. A change to
`skills/sloop-measures/scripts/` keeps to the standard library, adds or changes
a test bound by a `SPEC:` marker to an acceptance criterion in that skill's
`references/definitions.md`, and passes
`python3 -m unittest discover -s skills/sloop-measures/scripts/tests`, which
the repository's CI runs on every pull request. A change to a measure's
definition raises that definition's version as well as the skill's.

Write in plain British English, in the simplest language that carries the
point. Leave out client names, company details, personal data and secrets,
including in examples, which should be clearly fictional.

## How this repository is maintained

Dromologue maintains the S Loop in its own source and publishes each release
here. A contribution merged here is carried back into that source and appears
in the next published version.

## Licence

The repository is licensed under CC BY 4.0, except the measures script and its
tests, which are licensed under MIT. By opening a pull request you agree that
your contribution is licensed the same way as the files it changes.
