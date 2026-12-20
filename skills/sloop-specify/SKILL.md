---
name: sloop-specify
description: >
  Step three of the S Loop: writing the behaviour the standing skeleton must
  exhibit, precise enough to generate against and to test, with every criterion
  bound by marker to a check the Scaffold harness already runs. States six
  moves, each with its gate, covering observable behaviour, the Given When Then
  form, the clarify pass that removes ambiguity before the code exists, the
  binding of tests to the standing checks, the decomposition into tasks, and
  the review focus that covers the inputs the specification implies but never
  states.
  Load when a requirement or acceptance criterion is being written or reviewed,
  when a specification reads as ambiguous, or when tests are being derived from
  criteria. The loop as a whole is in the method skill beside this one.
license: CC-BY-4.0
metadata:
  version: "2.5.1"
  kind: method
  ontology: "https://dromologue.ai/ns/sloop#"
  ontology-version: "1.6.0"
  skill-o: "1.2"
---

# Specify: declare intent, bound to the standing checks

Step three of four, entered from
[`../sloop-scaffold/SKILL.md`](../sloop-scaffold/SKILL.md) once the harness can
fail. The loop as a whole, the two specification styles, the identifier
conventions and the change model are in
[`../sloop-method/SKILL.md`](../sloop-method/SKILL.md). Specify hands over to
[`../sloop-ship/SKILL.md`](../sloop-ship/SKILL.md).

## Purpose

Specify writes the behaviour the standing skeleton must exhibit, precisely
enough to generate against and to test. Because the skeleton and its checks
already stand, the specification is written against something that can
immediately contradict it rather than into a vacuum, and an ambiguity is removed
at the point where removing it is cheapest.

Its unit is one requirement and the criteria beneath it. It states what the
system does and never how it does it; the how was settled in the plan.

The outcome is that every requirement states observable behaviour a second stack
could satisfy without a word changing. Conditional behaviour is written in a
form that maps onto a test. An ambiguity is answered in writing rather than
guessed later. Every criterion is bound by marker to a check that can pass or
fail. The work is decomposed into tasks each pointing at the check that
confirms it. And the inputs the specification implies but never states are
listed and given criteria before the code meets them.

## How to invoke

**Say:** "Specify this." Other ways of asking: "write the acceptance criteria",
"clarify the specification", "bind the tests", "run step three". Entered from
Scaffold once the harness can fail.

**It needs:** the plan and the standing checks, so that every criterion has
something to bind to. Clarify asks up to five targeted questions and writes
every answer back into the specification, which is the point at which a decision
a future reader would otherwise guess gets recorded.

**It produces:** the specification or a delta against it, the clarifications,
the tests carrying their markers, and the decomposition into tasks.

**Where things are kept.** The specification holds the criteria and the
clarifications, the tests hold their markers, and the plan holds the tasks,
each with its check and its dependencies.

**Kept in the repository, and recorded.** The step's artefact is committed in
the repository the change is made in, never kept only in a chat or a document
elsewhere. Once every criterion is bound to a check, record the step with
`measures.py record-step --change <id> --step specify` as it ends, not afterwards from memory; a step recorded later gives `--at` and `--reason` and is marked as backfilled, and a wrong one is withdrawn with `--withdraw`, never edited (see
[`../sloop-method/SKILL.md`](../sloop-method/SKILL.md)). After every commit the step makes, update the measures with `measures.py collect --on-commit`, so every measure has a value to date through the sprint; it needs no credentials and never blocks the step.

## Principles

**1. A criterion with no check is a wish.** A specification whose statements
nothing can refuse is a document that reads well and decides nothing, and the
binding is what turns intent into something a release can be judged against.

**2. Ambiguity is cheapest to remove before the code exists.** A sentence two
readers read two ways costs a question now and a rewrite later. The questions
are asked of a person and the answers are written into the specification, not
held in a conversation.

**3. The what and the how live apart.** A specification carrying technology
decisions is a plan wearing a specification's clothes, and the decisions inside
it were never argued where design decisions are argued. A well-written
specification could be implemented in two stacks without a word changing.

**4. A specification's silence is not permission to break.** A specification
says what the system must do, not everything it will meet. The empty field, the
duplicate request and the input twice the expected size arrive whether or not a
sentence mentions them, and the system is judged on them by the person who meets
them.

## Practices

*Six moves of step three. Each is either
made on a change or it is not, and the gate beneath it decides which.*

**S-specify-01. Every requirement states observable behaviour and carries
acceptance criteria with their own identifiers.**
- *Gate:* each requirement carries a banded identifier, observable behaviour,
  and at least one criterion with an identifier of its own; no requirement states
  a framework, a library or a store.
- *Read off:* `SPEC.md`, or the specification files under `specs/`.
- *Rests on:* principle 3.
- What would somebody observe if this were true?
- Which word here is a technology decision the plan should be carrying?

**S-specify-02. Conditional behaviour is written as Given, When, Then.**
- *Gate:* every criterion describing behaviour under a condition carries the
  three clauses, and each maps onto a test's arrange, act and assert.
- *Read off:* the specification.
- *Rests on:* principle 2.
- What is true before this happens?
- What starts it, and what must be true afterwards?

**S-specify-03. The drafted specification is read for the six
under-specification smells and every answer is written back into it.**
- *Gate:* the specification carries no vague qualifier, no unspecified error or
  edge behaviour, no missing actor or trigger, no undefined data shape, limit or
  default, no unstated non-functional bound, and no leftover placeholder; and
  every answer given is in the specification rather than in the conversation.
- *Read off:* the specification and its dated clarifications.
- *Rests on:* principle 2.
- What number or observable event would satisfy that word?
- What happens on the empty, the malformed and the late input?

**S-specify-04. Every criterion is bound by marker to a check the standing
harness runs.**
- *Gate:* every criterion or contract has a test carrying its `// SPEC:` or
  `// CONTRACT:` marker, and the coverage check finds no criterion without one
  and no marker pointing at nothing.
- *Read off:* the test files and the regenerated coverage matrix.
- *Rests on:* principle 1.
- Which criterion here has nothing that could refuse it?
- Which marker points at a requirement that no longer exists?

**S-specify-05. The criteria are decomposed into tasks, each stating the check
that will confirm it.**
- *Gate:* every task in the decomposition identifies one check, and the tasks are
  ordered by their dependencies, and the plan holds them.
- *Read off:* the decomposition, in the plan or the change record.
- *Rests on:* principle 1.
- What has to be true before this task can start?
- When this task is done, what goes green?

**S-specify-06. The input classes and failure modes the specification implies
but no criterion exercises are listed as the review focus, most likely first,
and each is given a criterion and a test.**
- *Gate:* the specification or the plan carries a review focus of up to five
  inputs or conditions, each stating the behaviour a reasonable person would
  expect, and each is bound to a criterion with its marker; an empty review
  focus states that the check was made and found none.
- *Read off:* the review focus and the coverage matrix.
- *Rests on:* principle 4.
- What will a person using this send it that no sentence here mentions?
- Which of those would hurt most if it broke, and where is its test?

## What Specify produces

A specification, or a delta against one, from
[`references/spec-template.md`](references/spec-template.md); a worked shape is
in [`references/sample-spec.md`](references/sample-spec.md). Requirements are
precise, testable, complete, independent and technology-independent.

```markdown
- [ ] **AC-002-01** Valid credentials return a session token
  - GIVEN a registered user with valid credentials
  - WHEN the user submits the login form
  - THEN a signed session token is returned
```

```javascript
// SPEC: AC-002-01 - Valid credentials return a session token
test('login with valid credentials returns session token', () => { /* arrange, act, assert */ });
```

The test-side marker is the one that is required. A marker in the source is
optional, and is not maintained.

**Clarify** asks up to five targeted questions, one at a time, each built on the
last answer and each asked only where the answer would change what gets built.
Where the options can be named, it offers them with what each costs and which it
would pick; where a sensible person could settle the point without changing the
outcome, it states its call as a proposal the person can correct instead of
asking. It writes every answer back as a dated clarification or folded into
the requirement, and never leaves one in the conversation. A new requirement that Clarify surfaces enters as an ADDED
delta, in the form the method skill states.

**The tasks** are cut as vertical slices: each crosses every layer it needs,
from the surface a user meets to the store, so the first task already gives an
end-to-end result that can be run and judged. A decomposition by layer, all the
storage then all the logic then all the interface, delays the first real
feedback to the last task. Each task is the smallest unit that carries its own
test cycle and is worth a reviewer's look on its own. Setup, configuration and documentation fold
into the task whose result needs them; split only where a reviewer could reject
one task while accepting its neighbour. Each task states the files it touches,
the interfaces it uses from earlier tasks and those it gives to later ones, by
exact name and signature, because whoever builds a task may see only that task.
Each step inside a task is one action with a result that can be checked: write
the failing test, run it and see it fail, write the least code that passes, run
it and see it pass, commit. A step is written well enough when the builder can
do exactly one reasonable thing from it.

**The review focus** is written once, with the specification in front of you,
after the criteria and before the tasks: the five inputs or conditions most
likely to hurt a person using the system that no criterion yet exercises, most
likely first, each with the behaviour a reasonable person would expect. Each
becomes a criterion, and its test goes into the task that owns the code.

*Tier note:* Guided, Clarify is mandatory and Specify does not close with an
unresolved ambiguity. Standard, it is recommended, and skipping it raises the
rework risk, which is said out loud rather than discovered. Lean, it is
self-clarification, and any decision a future reader would otherwise guess is
still captured.

**Transition:** the intent is executable and every criterion is bound to a
check. Generate against it and ship, reading the verdict rather than only
passing tests. Continue in [`../sloop-ship/SKILL.md`](../sloop-ship/SKILL.md).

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
| S-specify-01 | O18. Observable behaviour, and the how that leaks into it |
| S-specify-02 | O19. Given, When, Then, and the test it becomes |
| S-specify-03 | O20. The six smells and the questions that catch them |
| S-specify-04 | O21. Binding a criterion to a check |
| S-specify-05 | O22. Decomposition that states its own confirmation |
| S-specify-06 | O33. The review focus, and the inputs nobody wrote down |

## Proof

| Purpose clause | Made true by |
|---|---|
| every requirement states observable behaviour a second stack could satisfy without a word changing | S-specify-01 |
| conditional behaviour is written in a form that maps onto a test | S-specify-02 |
| an ambiguity is answered in writing rather than guessed later | S-specify-03 |
| every criterion is bound by marker to a check that can pass or fail | S-specify-04 |
| the work is decomposed into tasks each pointing at the check that confirms it | S-specify-05 |
| the inputs the specification implies but never states are listed and given criteria before the code meets them | S-specify-06 |
