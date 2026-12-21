---
name: sloop-practices
description: >
  Choosing which working practices of the S Loop a change runs: how the work
  inside each step is done, such as the conversation before the hypothesis,
  test first, root cause before the fix, review by somebody who did not build it
  and evidence before claims. The choice is inferred at Scope from what the
  change is and validated at Scaffold against the plan and the obligations.
  States four moves, each with its gate. Load when a change is being scoped or
  scaffolded, when somebody asks which practices apply or whether one can be
  skipped, or when a step finds a practice it was not told to run. The loop as a
  whole is in the method skill beside this one.
license: CC-BY-4.0
metadata:
  version: "3.0.0"
  kind: method
  ontology: "https://dromologue.ai/ns/sloop#"
  ontology-version: "1.6.0"
  skill-o: "1.2"
---

# Choosing the working practices for a change

Runs inside two steps rather than as a step of its own: the choice is inferred
in [`../sloop-scope/SKILL.md`](../sloop-scope/SKILL.md) and validated in
[`../sloop-scaffold/SKILL.md`](../sloop-scaffold/SKILL.md). The loop as a whole,
and the index of the step in which each working discipline is written, are in
[`../sloop-method/SKILL.md`](../sloop-method/SKILL.md).

## Purpose

Every change runs the same four steps, but not every change needs every working
discipline at full weight. A one-line fix to a known system and a first build of
something nobody has seen need different amounts of conversation, comparison and
review. This skill makes the choice explicit: which working practices a change
runs, inferred from what the change is, checked once the plan exists, and
written down, so that a skipped practice is a decision somebody took and not a
habit nobody noticed. Most practices are run by a
[superpowers](https://github.com/obra/superpowers) skill, named in the table
below; this skill chooses whether each runs, and superpowers says how.

Its unit is one change's selection. It chooses among the loop's own working
disciplines. It does not choose the obligations, which Scaffold selects from the
constitution.

The outcome is that a change states which working practices it runs and why,
inferred from what Scope found rather than from habit. The practices no change
may set aside are never set aside. The selection is validated against the plan
and the obligations by somebody who did not infer it. And a practice found to be
needed later is added with its date rather than run silently or not at all.

## How to invoke

**Say:** "Which practices does this change need?" Other ways of asking: "infer
the practices", "can we skip the review?", "validate the practice selection".
It runs inside Scope and Scaffold without being asked.

**It needs:** the Scope artefact, and at Scaffold the plan and the obligations
file.

**It produces:** the practice selection, a short table in the Scope artefact:
each conditional practice, on, reduced or off, the signal that decided it, and
at Scaffold the confirmer's validation and what it changed.

**Where it is kept.** The selection sits in the Scope artefact and is copied
into `plan.md` at Scaffold's close.

## Principles

**1. Some practices are the spine and are never chosen.** Evidence before
claims, test first for behaviour and root cause before a fix protect the loop
itself: without them a verdict cannot be trusted. They run on every change in
every tier, and the only exceptions are the ones the practices themselves state,
such as a throwaway spike.

**2. The rest are chosen from signals, not preference.** A practice turned off
because it felt heavy is a practice nobody can account for. Each conditional
practice has signals that switch it on, and the selection cites the signal it
read.

**3. Whoever infers the selection does not validate it.** The builder who infers
that a review is unnecessary is the person the review was for. The validation is
made by whoever confirms the obligations, against a plan that may show what the
Scope reading could not.

## The practices, and what switches each on

| Practice | Step | Run by | Runs |
|---|---|---|---|
| Evidence before claims | every step | `superpowers:verification-before-completion` | Always |
| Test first | Ship | `superpowers:test-driven-development` | Always, for any behaviour; not for a throwaway spike, generated code or configuration, and that exception is agreed |
| Root cause before the fix | Ship | `superpowers:systematic-debugging` | Always, for any failure met |
| The conversation before the hypothesis | Scope | `superpowers:brainstorming` | In full where the request is an ambition, names no outcome, or leaves open who it is for; reduced to one playback and a yes where everything that matters is in the request |
| Approaches compared | Scaffold | `superpowers:brainstorming`, then `superpowers:writing-plans` | Where more than one way of building is plausible; otherwise one line saying why there is one way |
| Second reader of the plan | Scaffold | `superpowers:requesting-code-review` | In Guided; or where a wrong plan would cost more than a day; or where the change cannot be undone, bears on security, or moves money or personal data |
| Questions one at a time | Specify | S Loop (Specify) | Whenever Clarify runs |
| Vertical slices | Specify | S Loop (Specify) | Where the change crosses more than one layer |
| Review focus | Specify | S Loop (Specify) | Where the change accepts input from a person or another system |
| Calls recorded, not stalls | Ship | S Loop (Ship) | Where the work runs unattended, by an agent or out of hours |
| Fresh context, and starting again | Ship | `superpowers:subagent-driven-development`, `superpowers:executing-plans` | Where an agent builds, or the work spans more than one session |
| Review by somebody who did not build it | Ship | `superpowers:requesting-code-review`, `superpowers:receiving-code-review` | Always, once before release; also after each task where the tasks are independent and an agent builds them, or where the change bears on security |

**The signals Scope reads.** What kind of change it is: new behaviour, a fix, a
refactor, a change to a skill or a document, or a spike. Who builds it: a
person, an agent, or both. How settled the request is: an outcome stated, or an
ambition. What it touches: how many layers, whether it accepts outside input,
whether it bears on security, money or personal data, and whether any part of it
cannot be undone. How familiar the system is to whoever builds it. And the tier.

**The tier sets the floor, not the ceiling.** Guided switches every conditional
practice on. Standard reads the signals. Lean reads the signals too, and may
reduce the conversation to a playback and the approaches to one line, but never
turns off a practice a signal switched on.

**Some disciplines are not selected.** Recording each step as it ends, and
updating the measures after every commit with `measures.py collect
--on-commit` so that every measure has a value to date through the sprint, are
part of every step of every change, whatever the selection says (see
[`../sloop-method/SKILL.md`](../sloop-method/SKILL.md)).

## Practices

*Four moves of choosing the working practices. Each is either made on a change or it is not, and the gate beneath it
decides which.*

**S-practices-01. Scope infers the practice selection from the signals the
change presents, and states the signal behind each choice.**
- *Gate:* the Scope artefact carries the practice selection, with every
  conditional practice marked on, reduced or off and the signal that decided it.
- *Read off:* the Scope artefact, or the change record in Lean.
- *Rests on:* principle 2.
- What kind of change is this, who builds it, and what can it not undo?
- Which practice did you turn off, and which signal says it may be off?

**S-practices-02. The practices of the spine are on in every selection.**
- *Gate:* evidence before claims, test first and root cause before the fix are
  marked on, and any exception taken is one the practice itself states, with who
  agreed it.
- *Read off:* the practice selection.
- *Rests on:* principle 1.
- Is anything here marked off that no change may turn off?
- Is this exception one the practice allows, or one somebody wanted?

**S-practices-03. Scaffold validates the selection against the plan and the
obligations, and the validation is made by whoever confirms the obligations.**
- *Gate:* the selection carries a dated validation by the obligations'
  confirmer, who is not the person who inferred it, stating each practice the
  plan or the obligations switched on that Scope had off; the selection is fixed
  at Scaffold's close. Where the confirmer is unreachable, the validation is
  recorded NOT PASSED with who it is owed by, and never signed by the builder.
- *Read off:* the practice selection and the obligations file.
- *Rests on:* principle 3.
- What does the plan show that Scope could not see: a layer, an input, an
  action that cannot be undone?
- Who checked this selection who did not write it?

**S-practices-04. A practice found to be needed after Scaffold is added with the
date and the reason, and runs from that point.**
- *Gate:* any practice added after Scaffold's close carries the date it was
  added and what showed it was needed, and none is turned off after the close.
- *Read off:* the practice selection and the change record.
- *Rests on:* principle 2.
- What happened that the selection did not expect?
- Did the practice start running when it was added, or only appear in the
  record?

## What the selection looks like

```markdown
| Practice | On? | Signal |
| Conversation before the hypothesis | reduced | request states the outcome and who it serves |
| Approaches compared | on | two stores plausible |
| Second reader of the plan | on | the plan writes personal data (added at Scaffold, 2027-03-03) |
| Vertical slices | on | crosses interface, service and store |
| Review focus | on | accepts uploads from users |
| Calls recorded | off | built by a person in working hours |
| Fresh context | off | one session, built by a person |
| Review by somebody who did not build it | on, before release | always |
Validated by <the obligations' confirmer>, 2027-03-03: second reader added, because the plan writes personal data.
```

*Tier note:* Lean, the selection may be one line naming the practices off and
the signal for each. Guided, it is the full table, and the validation is walked
through with the confirmer.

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

The course is one course for the whole loop, in `PLAN.md` beside
[`../sloop-method/SKILL.md`](../sloop-method/SKILL.md).

| Move | Objective where it is not made |
|---|---|
| S-practices-01 | O38. Reading the signals a change presents, and choosing from them |
| S-practices-02 | O39. The practices no change may turn off |
| S-practices-03 | O40. Validating a selection somebody else inferred |
| S-practices-04 | O41. Adding a practice late, in the open |

## Proof

| Purpose clause | Made true by |
|---|---|
| a change states which working practices it runs and why, inferred from what Scope found rather than from habit | S-practices-01 |
| the practices no change may set aside are never set aside | S-practices-02 |
| the selection is validated against the plan and the obligations by somebody who did not infer it | S-practices-03 |
| a practice found to be needed later is added with its date rather than run silently or not at all | S-practices-04 |
