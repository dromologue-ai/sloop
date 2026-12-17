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

## The seven skills

| Skill | What it does |
|---|---|
| [sloop-method](skills/sloop-method/SKILL.md) | The loop itself: its principles, its eight moves, the maturity dial, the two specification styles, the identifier conventions, the change model, and the index of the working disciplines each step carries. The course for the whole loop is in [PLAN.md](skills/sloop-method/PLAN.md) beside it |
| [sloop-scope](skills/sloop-scope/SKILL.md) | State the hypothesis the change tests, with an outcome that would show it wrong, against the standing constitution |
| [sloop-scaffold](skills/sloop-scaffold/SKILL.md) | Select the obligations that apply, plan the how, and stand up the oracle, each check shown to go red before it is trusted |
| [sloop-specify](skills/sloop-specify/SKILL.md) | Declare intent, clarify what two readers could read two ways, and bind every criterion to a check |
| [sloop-ship](skills/sloop-ship/SKILL.md) | Implement test first, validate, release instrumented, read the verdict, and draft the delta that opens the next Scope |
| [sloop-practices](skills/sloop-practices/SKILL.md) | Choose which working practices a change runs: inferred at Scope, validated at Scaffold |
| [sloop-measures](skills/sloop-measures/SKILL.md) | Measure how well the loop runs across many changes, cycle time and change failure rate first, computed from the team's own records into one shared file on the remote |

Each step carries its working disciplines in its own text, so a step copied
alone arrives with them. Scope reads before it asks and plays the hypothesis
back. Scaffold compares approaches and reviews its own plan. Specify asks one
question at a time and lists the inputs nobody wrote down. Ship builds test
first, fixes at the root cause, is reviewed by somebody who did not build it,
and makes no claim of done without fresh evidence.

The templates each step produces sit in `references/` beneath that step,
because a skill is the unit that travels. A full run of one change, from Scope
to verdict, is in the
[worked example](skills/sloop-method/references/worked-example.md).

## Using it

Each folder under `skills/` is a self-contained skill: a `SKILL.md` with a short
front matter block, and its references. Copy the seven folders into the skills
directory your agent reads, or point the agent at them, and say "run this
change through the S Loop". Nothing here depends on one model, vendor or agent
tool, and the skills read as plain documents for a team running the loop by
hand.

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

## Measures

The six method skills govern one change; the measures skill reads the loop
across many. It defines each measure once, in vendor-neutral terms, and a small
script computes every figure from dated events read out of git, the deployment
record, the work tracker and the incident record. The first adapter is Jira
Cloud, and a Confluence page can be generated from the result. A repository
has one set of measures, `measures/measures.json` and its monthly event files,
kept on the remote's default branch: every person, agent and scheduled job
fetches that copy and pushes updates straight back to it. A measurement never
blocks a change. The definitions, and the acceptance criteria the script is
tested against, are in
[definitions.md](skills/sloop-measures/references/definitions.md); setting up
is in [setup.md](skills/sloop-measures/references/setup.md).

## Version and source

This is S Loop 2.2.0. Dromologue maintains the S Loop in its own source and
publishes each release here. The version is in each skill's front matter.
Issues and pull requests are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md).
Every pull request needs the maintainer's approval before it merges.

## Acknowledgements

The working disciplines in each step adapt practices from Jesse Vincent's
[superpowers](https://github.com/obra/superpowers) skills and Shayan Rais's
[claude-code-best-practice](https://github.com/shanraisshan/claude-code-best-practice)
collection, both open source. No text is copied: the practices are rewritten here in the loop's own terms and free of any one tool.

## Licence

Copyright 2026 dromologue.ai. Licensed under the
[Creative Commons Attribution 4.0 International licence](LICENSE)
(CC BY 4.0). You may share and adapt the material for any purpose, including
commercially, provided you give appropriate credit, link to the licence and say
whether you made changes.

The one exception is the measures script and its tests, in
`skills/sloop-measures/scripts/`, which are software and are licensed under the
[MIT licence](skills/sloop-measures/scripts/LICENSE).
