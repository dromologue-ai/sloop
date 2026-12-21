---
name: sloop-method
description: >
  The S Loop itself, the four-step build loop Scope, Scaffold, Specify, Ship,
  run once per change to a system, a skill or a way of working. States eight moves, each with the gate that decides it, the maturity
  dial, the two specification styles, the identifier conventions, the delta
  change model and the working disciplines each step carries. Load first on any S Loop work, whenever a change is being run
  through the loop, when choosing a ceremony tier or a specification style, when
  deciding how to number requirements, or when a delta is being drafted against
  the living specification. The four step files beside this one run the steps;
  this one governs all four, and the course for the whole loop is in PLAN.md here.
license: CC-BY-4.0
metadata:
  version: "3.0.0"
  kind: method
  ontology: "https://dromologue.ai/ns/sloop#"
  ontology-version: "1.6.0"
  skill-o: "1.2"
---

# The S Loop

## Purpose

The S Loop is a build loop for changing something people depend on: an
application, a skill an agent runs, or the way a team works. A change is scoped
as a hypothesis about what the people it serves need. It is gated by an oracle stood up before the behaviour exists, specified against
that oracle, and shipped. It settles on a verdict that becomes the next change.

Its unit is one change, to an application, to a skill, or to the way a piece of
work is done. A team with its own method can run the loop around it, and the
loop nests: a change to the method itself runs the same four steps.

The outcome is that the ceremony around a change is chosen rather than
inherited. The change is written in one specification style from end to end. An
identifier outlives the change that wrote it. Every change is a delta the
specification absorbs so the specification describes the system as it now is.
One change is in flight and it starts in the specification. The verdict a
release reads is what the next change is written from. The method is run on
itself rather than recommended. And each step is worked through the working
disciplines it carries, so that no claim of done stands without fresh evidence.

## How to invoke

**Say:** "Run this change through the S Loop." Other ways of asking for the
same thing: "coach me through the loop", "which step are we in?", "what tier
should this run at?", "draft the delta against the specification". Load this
file first on any S Loop work; the four step files run the steps.

**It needs:** the change, and whether a constitution already exists. It asks
for the maturity tier and the specification style where neither is settled, and
proceeds on Standard and Style A rather than stalling on a preference. Where the
team ran [`../sloop-setup/SKILL.md`](../sloop-setup/SKILL.md), its answers are in
`sloop.json` and are read from there: the default tier and style, the
constitution's path, who confirms obligations and who merges.

**It produces:** no artefact of its own. The step files produce the artefacts;
this file decides how much ceremony they carry, how identifiers are numbered,
and what shape the delta takes when Ship's verdict opens the next Scope.

**Where things are kept.** The plan holds the tasks and the undertakings, the
handover holds each verdict, the constitution holds the principles every change
is checked against, and the output of the tests the team runs holds the
results.

**Everything stays in the repository it belongs to.** Every artefact a run
produces (the Scope artefact, the obligations, the plan, the specification, the
handover and its verdict) is a file committed in the repository the change is
made in, and so are the measures and the record of each step. Nothing a run
depends on is kept only in a chat, a document service, a dashboard or another
repository, so the loop works the same in any repository and anyone with a
clone can read the whole run back. A dashboard or a page is a view drawn from
those files, never the place they are kept.

**Each step is recorded as it ends.** When a step ends, the agent records it
against the change with the measures script, which keeps it in the
repository's own measures store:

```text
python3 <skills>/sloop-measures/scripts/measures.py record-step --change <id> --step <step> [--link <finding or check>] [--sha <commit>]
```

The steps are `scope`, `scaffold`, `specify`, `build`, `review`, `fix`,
`release` and `verdict`. Each fix is a step of its own, linked to the review
finding or failed check it answers, so a run's fixes can be counted and read in
order. The store is kept on a branch of its own, `measures`, in the same
repository, so a protected default branch never refuses it.

The record is kept honest in three ways. The `scope` step claims the
identifiers the run will use (`--claim`, below), so two runs in flight at once
cannot take the same ones. A step is recorded as it ends: one recorded later
gives `--at` and `--reason` and is marked as backfilled, so nobody reads a
remembered time as a live one. And a step recorded wrongly is withdrawn with
`record-step --withdraw <event id> --reason <reason>` and recorded again;
nobody edits the store by hand.

**Every commit updates the measures.** Straight after any commit a step makes,
the agent runs the light collection, so every measure has a value to date at
any point in a sprint rather than only after the nightly job:

```text
python3 <skills>/sloop-measures/scripts/measures.py collect --on-commit
```

It reads the repository's own records, asks no outside service and needs no
credentials; the work tracker's and the check results' last state is kept as
the full collection left it. Like every measurement it never blocks the work:
if it fails, the agent says so and carries on.

## The loop

```text
   ┌──────────► SCOPE ──────► SCAFFOLD ──────► SPECIFY ──────► SHIP ──┐
   │        a hypothesis   the oracle before   executable      release,│
   │        and its kill   the behaviour       intent, bound   take the│
   │        condition      it will judge       to the checks   verdict │
   └───────────────  the verdict is the next change  ───────────────┘
```

- [`../sloop-scope/SKILL.md`](../sloop-scope/SKILL.md), step 1, state the
  hypothesis the change tests.
- [`../sloop-scaffold/SKILL.md`](../sloop-scaffold/SKILL.md), step 2, decide
  what must hold, then stand up the oracle that holds it.
- [`../sloop-specify/SKILL.md`](../sloop-specify/SKILL.md), step 3, declare
  intent, bound to the standing checks.
- [`../sloop-ship/SKILL.md`](../sloop-ship/SKILL.md), step 4, implement,
  validate, release, take the verdict, close.
- [`../sloop-practices/SKILL.md`](../sloop-practices/SKILL.md), inside steps 1
  and 2, choose the working practices the change runs.
- [`../sloop-measures/SKILL.md`](../sloop-measures/SKILL.md), beside the loop,
  measure how well it runs across many changes, from the team's own records.

**The arrow out of Ship goes to Scope and never back to Scaffold.** The release
settles the hypothesis the iteration was framed on, and the verdict is what the
next Scope is written from. What the iteration built is not re-entered as a
step; it is inherited, and it shows up one stage later. After the first pass
nothing is stood up from nothing: what a change scaffolds on is the system the
last iteration left standing, together with whatever the platform has gained
since. The obligations are selected again every time; the structure underneath
is not rebuilt.

**Two departures from linear specification-driven development, and they are the
point of the method.** The oracle comes first and it is not only functional: the
executable checks are stood up in Scaffold, before the behavioural specification
is written, and Scaffold's first act is deciding which applying obligations have their checks fixed for the change. And the primitives run
in every step rather than as a pipeline: the eight of them, from principles and
framing through specifying, designing, decomposing and implementing to
evaluation and release, are weighted differently step by step rather than owned
one per step, which is in
[`references/primitive-weighting.md`](references/primitive-weighting.md).

**The same loop runs at two levels.** The outer loop turns over a piece of
work: each iteration ships a change and settles a hypothesis. Inside it, each
skill or method the work relies on runs its own loop: a gap an iteration exposes
sends that skill back through the same four steps, with the same evidence
gate.

## Principles

**1. The specification is the source of truth, and the running system is a
projection.** A system edited past its specification cannot be regenerated from
it, and the specification is then a description of something that used to be
true. Every change is a delta against one authoritative specification, merged
back so the specification describes the system as it now is.

**2. Ceremony is variable and the spine is not.** A method that asks a practised
pod for the scaffolding a new one needs is a method that gets dropped, and one
that gives a new pod the latitude a practised one has earned is a method that
teaches nothing. The four steps, the specification as truth, the oracle first
and the enforced coverage check hold in every tier; how much is written down
around them is chosen.

**3. A stable identifier outlives a tidy one.** Renumbering to close a gap
silently breaks every marker pointing at the old number, and the break is found
by a coverage check rather than by a reader. Bands locate, gaps stay, and a
retired requirement is superseded with a dated note rather than deleted. An
identifier is claimed before it is used: two runs that both take "the next
number" before either merges have made a renumbering certain.

**4. One change at a time, and it starts in the specification.** A change that
starts in code has no hypothesis for the release to settle, so nothing it
produces can be read as a result. The rule holds for a one-line delta, because
the exception is where the habit goes. One change at a time is per run: where a
team runs two changes in parallel, each is its own run with its own claimed
identifiers, and they leave in order: the second merges only once the first's
release has published.

**5. A loop that does not close is a line with ceremony.** A release with no
readable verdict settles nothing, and an iteration whose verdict nobody writes
down is one the next cannot learn from. Ship reads the verdict from real signal
and writes it as the next Scope.

**6. A method that does not run on itself is advice.** If the skills that run
this loop were maintained by editing them whenever somebody noticed something,
the loop would be a discipline its own authors do not hold. Each skill is a
living artefact on its own loop.

**7. Each step carries its own working disciplines, and evidence comes before
any claim.** The moves say what a step must produce; the working disciplines
say how the work inside it is done: the conversation before a hypothesis, the
plan an engineer new to the code could follow, the test watched failing before
the code, the root cause found before the fix, the review by somebody who did
not build it, and the command run before anything is called done. S Loop does
not write these out itself. It wraps Jesse Vincent's
[superpowers](https://github.com/obra/superpowers) skills, always at their
latest release, and each step names the superpowers skill that runs each of its
disciplines. S Loop decides which disciplines a change runs, at which step, and
which gate reads the result; superpowers says how the work is done. Where a
superpowers skill names a file to write or a skill to run next, the step's own
artefact and the loop's order win. The one rule under all of them is that
"should pass", "looks right" and "the agent said it worked" are not evidence: a
claim of done cites the output of a check run after the last change.

## Practices

*Eight moves of the method. Each is either made on a change or it is not, and
the gate beneath it decides which. They are identified `S-method-NN`, and the
step skills number theirs the same way. The questions beneath each move are what
the step asks.*

**S-method-01. Every change states its tier before Scope runs, and the tier is
read off the work and the pod rather than off a seniority nobody registers.**
- *Gate:* the change record identifies one of Guided, Standard or Lean, and says in
  one clause why.
- *Read off:* the change record, or the commit message in Lean.
- *Rests on:* principle 2.
- Is this the pod's first change through the loop, or its tenth?
- Would a reader six months from now need the plan written out, or is the
  commit enough?

**S-method-02. Every change states the specification style it is written in,
and the style holds from end to end.**
- *Gate:* the change states Style A or Style B, and every requirement or
  contract it writes carries that style's identifier form.
- *Read off:* `SPEC.md`, or the specification files under `specs/`.
- *Rests on:* principle 1.
- Is this surface defined by behaviour a user sees, or by a contract per
  operation?
- Where the change touches both, which style does each file carry?

**S-method-03. Identifiers are banded by concern, decomposed with letters, and
never renumbered.**
- *Gate:* no identifier in the change's specification has moved from the number
  it carried before the change, every retired requirement carries a dated
  supersession note and leaves its gap, and the change number and every new
  requirement and task number and planned version were claimed at Scope before
  any of them was used.
- *Read off:* the specification and its history.
- *Rests on:* principle 3.
- Which band does this requirement belong in, and what gap was left for it?
- What is pointing at the identifier being retired, and does it know?

**S-method-04. Every change is written as a delta against the living
specification and merged back at the close.**
- *Gate:* the change carries an ADDED, MODIFIED or REMOVED delta, and after the
  merge the specification describes the system as it now behaves.
- *Read off:* the delta block, or `changes/<change-id>/` in Guided and Standard.
- *Rests on:* principle 1.
- What is this change adding, what is it altering, and what is it superseding?
- After this merges, is there a sentence in the specification that is no longer
  true?

**S-method-05. One change is in flight per iteration, and it starts in the
specification rather than in the code.**
- *Gate:* the iteration carries one hypothesis, and the first artefact the
  change touched is the Scope hypothesis or the delta.
- *Read off:* the change record and the order of the commits.
- *Rests on:* principle 4.
- What is the one thing this iteration is testing?
- If this started in the code, what hypothesis is the release going to settle?

**S-method-06. Ship's verdict is written as the next Scope, and the loop
re-enters at Scope.**
- *Gate:* the release records a verdict read from real signal, and the next
  change's hypothesis cites it.
- *Read off:* the release record defined by Ship and the next change's Scope artefact.
- *Rests on:* principle 5.
- What did the release actually settle, and what is still open?
- What is the next change, in the words the verdict put it in?

**S-method-07. A change to a skill runs the same four steps as a change to an
application, with the same evidence gate.**
- *Gate:* every change to a shipped skill carries a hypothesis, an oracle, a
  specification and a verdict, and is released through the loop rather than by
  an edit. The oracle for a skill is a scenario run
  without the change, its failure recorded in the words the reader used, before
  the skill is edited; the same scenario is run again after the edit.
- *Read off:* the skill's change record and its history.
- *Rests on:* principle 6.
- What did the increment expose that this skill did not say?
- What evidence would show that the change to the skill was wrong?
- What did a reader do wrong without this change, and did anybody watch them do
  it?

**S-method-08. Each step runs through the working disciplines it carries, and
the change record says where one was set aside and why.**
- *Gate:* the change record carries the practice selection, inferred at Scope
  and validated at Scaffold, states for each step that the practices selected
  for it ran, names any practice set aside with the reason and who agreed, and
  cites the fresh output behind every claim that something passes.
- *Read off:* the change record, or the commit message in Lean.
- *Rests on:* principle 7.
- Which claim in this record of something passing has no output behind it?
- Which discipline was skipped because it felt unnecessary, and who agreed?

## The maturity dial

The spine is fixed and the ceremony is chosen. State the tier; when unsure,
default to Standard.

| Tier | Fits | What runs | What relaxes |
|---|---|---|---|
| **Guided** | A pod running the loop for the first time, or a change with no application landscape under it | All four steps and every phase. Clarify is mandatory, the plan is written out, the checklist is generated, the constitution check is explicit | Nothing, by design |
| **Standard** | Most pods and most changes; the default | Scope, Scaffold, Specify with Clarify recommended, Ship. The enforced coverage check is always on | The checklist is optional and the plan may be brief |
| **Lean** | A practised pod making a small, well-understood change to a system it knows | The moves rather than the phases: delta, checks, implement, ship, in that order | Clarify and a separate plan document are optional; the teaching stops |

Lean means the applying set is short and the confirmation is a sentence rather
than a review. It never means the oracle stood up after the behaviour, the
obligations chosen after the oracle, or the code touched before the
specification.

## The working disciplines, and what runs each

Each discipline is run by a superpowers skill, named below in the form Claude
Code uses (`superpowers:<skill>`; other agents load the skill by its bare name).
The disciplines S Loop adds of its own are written in the step that uses them.
Which disciplines a change runs, and at what weight, is inferred at Scope and
validated at Scaffold through
[`../sloop-practices/SKILL.md`](../sloop-practices/SKILL.md). Installing
superpowers is covered in [`../sloop-setup/SKILL.md`](../sloop-setup/SKILL.md).

| Discipline | Step | Run by | What it refuses |
|---|---|---|---|
| The conversation before the hypothesis | Scope | `superpowers:brainstorming` | A question the repository or its history already answers, and options offered before the requester has described what they want |
| Approaches compared, and the plan written | Scaffold | `superpowers:brainstorming`, `superpowers:writing-plans` | A plan with one option in it, a placeholder line, or a name that changes between tasks |
| Second reader of the plan | Scaffold | `superpowers:requesting-code-review`, on the plan | A costly plan no second reader has seen |
| Questions one at a time, vertical slices, and the review focus | Specify | S Loop's own, in the Specify skill | A batch of questions where one would do, a decomposition by layer, and an input the specification implies that no criterion exercises |
| Working in isolation | Ship | `superpowers:using-git-worktrees` | Work on a change mixed into another change's workspace |
| Test first | Ship | `superpowers:test-driven-development` | Code written before a test was seen to fail for the right reason |
| Root cause before the fix | Ship | `superpowers:systematic-debugging` | A fix proposed before the failure is reproduced and traced, and a fourth fix where three have failed |
| Calls recorded, not stalls | Ship | S Loop's own, in the Ship skill | Work parked on a question it could have decided, and a deviation from the plan nobody wrote down |
| Fresh context, and starting again | Ship | `superpowers:subagent-driven-development`, `superpowers:executing-plans`, `superpowers:dispatching-parallel-agents` | Corrections piled on a failed attempt, and a long investigation kept in the context that has to build |
| Review by somebody who did not build it | Ship | `superpowers:requesting-code-review`, `superpowers:receiving-code-review` | A release no second reader has seen, and a finding agreed to without being checked |
| Finishing | Ship | `superpowers:finishing-a-development-branch` | An integration whose suite was not run green on the integrated result |
| Evidence before claims | every step | `superpowers:verification-before-completion` | A claim of done, fixed or passing with no fresh output behind it |
| A change to a skill | all four | `superpowers:writing-skills`, inside S-method-07 | A skill edited without a scenario watched failing first |

Four things still stop the work for a person, in every step and every tier: an
action that cannot be undone, an action that bears on security, an effect
outside the change's own workspace that the team's norms say is asked about
first, such as a release or a message sent outside, and a plan so broken that
every way forward is a guess.

## Specification styles

**Style A, requirements and acceptance criteria (`REQ-XXX`).** For application
features and user-facing behaviour. Requirements carry preconditions, a trigger,
expected behaviour, acceptance criteria and edge cases; criteria take
identifiers (`AC-001-01`) and become tests. Prefer Given, When, Then for
conditional behaviour.

**Style B, contracts and pins (`[C-area-NNN]`).** For libraries, interfaces,
servers and command-line surfaces, anything defined by a behavioural contract
per operation. Each contract is stated next to the behaviour it governs and
cites the test that verifies it. Style B suits Scaffold: the contracts are the
skeleton's identified surface, declared before the behaviour is specified in full.

Both styles may run in one project. Neither may skip enforcement.

## Identifiers

Band by concern so the identifier locates the area (`001` to `019` tools, `020`
to `039` transport, `070` to `089` security) and leave gaps. Decompose with
letters (`REQ-001a`) rather than by renumbering. Never renumber to close a gap.
Supersede with a dated note and leave the identifier standing. Claim every new
number at Scope, before it is written anywhere: the change number, the new
requirement and task numbers and the planned version, with
`record-step --step scope --claim <id>`. A claim held by another open run is
refused with that run named; take the next free number instead. Past about thirty
requirements, split `SPEC.md` into `specs/<area>.md` with an index.

## The change model

The specification is the living description of the system as it is now, and
every change is a delta against it, in three sections, using only those that
apply.

```markdown
## ADDED
### REQ-045: Two-factor authentication
The system MUST support time-based one-time passwords. [+ criteria]

## MODIFIED
### REQ-002: Session expiration
Sessions expire after 15 minutes. (Previously 30, changed YYYY-MM-DD, reason.)

## REMOVED
### REQ-018: Legacy cookie authentication
Superseded by REQ-045 on YYYY-MM-DD. Rationale: [why].
```

The review is small and legible, several changes can be in flight, the merge
keeps one authoritative specification, and the three sections map onto the
identifier conventions: ADDED takes the next banded number, MODIFIED edits in
place, REMOVED supersedes and leaves the gap. In Guided and Standard the delta
is drafted as a reviewable proposal before any test is touched. In Lean it is
applied into the specification with the change summarised in the commit.

## Lessons from earlier runs

**Lessons.** Every failure a run of this skill meets is a lesson: a check that refused the work, a correction from a person, a direction that overrode the skill, or a defect in what it produced. The team keeps them in `lessons.md` beside the plan, one failure and the rule it teaches a row, written by the person who met it and read at the start of every run. Each rule in force is followed until a later lesson retires it.

## The ontology

Every S Loop skill carries the same ontology, in
[`ontology/ontology.ttl`](ontology/ontology.ttl), with its rules in
[`ontology/shapes.ttl`](ontology/shapes.ttl), written to the
[Skill-O](https://skill-ontology.ai/) open standard, so the skills form one
practice. It names the things a run of the loop keeps records of (a change, its
criteria and checks, its obligations, its release and verdict), the loop's
steps, skills, moves and working practices, and the measures. When this skill
writes a record of a change as RDF, it uses the ontology's terms and checks the
record with `skill-o check <this skill> <records.ttl>` where the validator is
installed; where it is not, it says the record was not checked.

## Training

A move nobody makes identifies the objective the course offers against it. The
course is one course for the whole loop, in `PLAN.md` beside this skill, because
nobody is taught Scaffold on its own; the four step skills map their own moves
into the same file.

| Move | Objective where it is not made |
|---|---|
| S-method-01 | O1. Choosing the tier, and what each one costs |
| S-method-02 | O2. Which style a surface is honestly defined in |
| S-method-03 | O3. Identifiers that outlive their change |
| S-method-04 | O4. The delta against a living specification |
| S-method-05 | O5. One change, starting in the specification |
| S-method-06 | O6. Reading a verdict from real signal |
| S-method-07 | O7. Running the loop on the method itself |
| S-method-08 | O29. Working the disciplines each step carries, and evidence before claims |

## Proof

| Purpose clause | Made true by |
|---|---|
| the ceremony around a change is chosen rather than inherited | S-method-01 |
| the change is written in one specification style from end to end | S-method-02 |
| an identifier outlives the change that wrote it | S-method-03 |
| every change is a delta the specification absorbs so the specification describes the system as it now is | S-method-04 |
| one change is in flight and it starts in the specification | S-method-05 |
| the verdict a release reads is what the next change is written from | S-method-06 |
| the method is run on itself rather than recommended | S-method-07 |
| each step is worked through the working disciplines it carries, so that no claim of done stands without fresh evidence | S-method-08 |

## References

[`references/primitive-weighting.md`](references/primitive-weighting.md), how the
primitives distribute across the four steps.
[`references/commands.md`](references/commands.md), the invocation phrases and
the step each one runs.
[`references/files.md`](references/files.md), the artefacts the loop reads and
writes, and where each one lives.
[`references/worked-example.md`](references/worked-example.md), one change from
Scope to verdict.
