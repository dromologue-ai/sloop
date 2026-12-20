---
name: sloop-scope
description: >
  Step one of the S Loop: stating what a change assumes about a customer or user
  need, in a form a release can disconfirm, before any structure or
  specification exists. States five moves, each with its gate: the hypothesis
  and its kill condition, the boundary, the constraints cited from the
  constitution that holds them, what happens when a hypothesis meets a non-negotiable, and the
  conversation that reads before it asks and plays the hypothesis back.
  Load when a change is being framed, when a requester brings an ambition rather
  than a hypothesis, when the principle documents are being established or
  amended, or when a Ship verdict has re-opened Scope. The loop as a whole is in
  the method skill beside this one.
license: CC-BY-4.0
metadata:
  version: "2.5.1"
  kind: method
  ontology: "https://dromologue.ai/ns/sloop#"
  ontology-version: "1.6.0"
  skill-o: "1.2"
---

# Scope: state the hypothesis the change tests

Step one of four. The loop as a whole, the maturity dial, the specification
styles and the change model are in
[`../sloop-method/SKILL.md`](../sloop-method/SKILL.md); read that first. Scope
hands over to [`../sloop-scaffold/SKILL.md`](../sloop-scaffold/SKILL.md).

## Purpose

Scope turns an ambition into a claim somebody can lose. It is where a change
stops being a preference and becomes a hypothesis about what the people it
serves need, with an outcome written down in advance that
would show the hypothesis wrong plainly enough for the work to be abandoned.

Its unit is one hypothesis. It is not a requirements-gathering step.
The outcome is that a change carries an outcome that would count as failure. The
change states what it will not do. The constraints it inherits are cited from
the constitution that holds them rather than restated beside them. A conflict
with a non-negotiable moves the change or amends the principle in the open. And
the requester is asked only what the material could not answer, and confirms
the hypothesis in their own words before Scaffold starts.

## How to invoke

**Say:** "Scope this change." Other ways of asking: "state the hypothesis",
"what would show this wrong?", "run step one". Where a Ship verdict has
re-opened Scope, the invocation is "the verdict says this; scope the next
change".

**It needs:** the ambition, in the requester's own words, and the constitution
where one exists. It asks the requester for an observable failure, and where
none can be stated it returns the change for a sharper one: that is the gate,
not a refusal to work.

**It produces:** the problem statement, the in and out boundary, the success and
kill conditions, the constraints the build inherits, and the practice selection
inferred from what the conversation found, together with any principle
amendment the hypothesis forced.

**Where constraints live.** The constitution holds every constraint: each
cites the principle that holds it, and a constraint the constitution does not
hold is added to it with a version and a date.

**Claim the identifiers first.** Before anything else is written, Scope
claims the change number and the numbers the change will use (its new
requirement and task numbers, and its planned version) by recording the
`scope` step with them:
`measures.py record-step --change <id> --step scope --claim <REQ-id> --claim <task id> --claim <version>`.
Where another run already holds one, the command refuses and names that run;
take the next free number and record again. Two runs opened at once otherwise
both take "the next number", and one of them renumbers everything it wrote.

**Kept in the repository, and recorded.** The step's artefact is committed in
the repository the change is made in, never kept only in a chat or a document
elsewhere. The `scope` step recorded with the claims marks the start of the
run; record it again, with the same claims, if the Scope artefact changes them
(see [`../sloop-method/SKILL.md`](../sloop-method/SKILL.md)). After every commit the step makes, update the measures with `measures.py collect --on-commit`, so every measure has a value to date through the sprint; it needs no credentials and never blocks the step.

## Principles

**1. A change nobody can lose is a preference.** If no observable outcome would
count as failure, there is nothing for a release to settle, and every reading
afterwards is an argument about interpretation. A hypothesis that can be
disconfirmed is what makes the rest of the loop worth running.

**2. The constitution is inherited rather than restated.** A constraint copied
into a change document is a second copy able to drift from the principle that
governs it. The principle documents state the design principles in the words
the team argues in, and the constitution is their one home: a principle held
anywhere else is one no build is checked against.

**3. A boundary stated is a boundary that can be defended.** What a change will
not do is the half nobody writes down, and it is the half that decides what the
release is allowed to be judged on.

**4. Read before you ask, and ask only what would change the answer.** A
builder's belief about what the requester wants is usually thinner than it
feels, and a question the repository, its history or the request already answers
spends the requester's attention on nothing. The questions worth asking are the
ones whose answer would change the hypothesis.

## Practices

*Five moves of step one. Each is either
made on a change or it is not, and the gate beneath it decides which.*

**S-scope-01. The change states a hypothesis about a customer or user need, and
an observable outcome that would disconfirm it.**
- *Gate:* the Scope artefact carries a success condition and a kill condition,
  each observable without convening anybody, and the kill condition says what is
  abandoned.
- *Read off:* the Scope artefact, or the change record in Lean.
- *Rests on:* principle 1.
- What do you believe the people this serves want, and what would show you
  wrong?
- If that outcome arrived, would this change actually be abandoned, or argued
  with?

**S-scope-02. The change states what it will not do.**
- *Gate:* the Scope artefact carries an in and out boundary, and the out half is
  not empty.
- *Read off:* the Scope artefact.
- *Rests on:* principle 3.
- What is the smallest change worth making here?
- What will somebody assume this includes, that it does not?

**S-scope-03. Every constraint the build inherits cites the principle that
holds it, and a constraint no principle holds is added to the constitution.**
- *Gate:* each constraint in the Scope artefact states the constitution's
  principle that holds it, or the amendment written for it.
- *Read off:* the Scope artefact against the constitution.
- *Rests on:* principle 2.
- Which of these constraints is already written down, and where?
- Which one is real and unwritten, and who owns the principle it needs?

**S-scope-04. A hypothesis that conflicts with a non-negotiable moves, or the
principle is amended with a reason, a version and a date.**
- *Gate:* no change proceeds against a principle marked non-negotiable without a
  recorded amendment carrying a justification and a version bump.
- *Read off:* the constitution's own history and the change record.
- *Rests on:* principle 2.
- Which principle does this change press against?
- Is the principle wrong, or is the change?

**S-scope-05. Before a question is asked the existing material is read, each
question asked would change the hypothesis, and the hypothesis is played back
and confirmed in the requester's words.**
- *Gate:* the Scope artefact lists what was read before the first question,
  records each question asked with what its answer changed, and carries the
  requester's confirmation of the hypothesis as played back; no question asks
  what the material read already answered.
- *Read off:* the Scope artefact, or the change record in Lean.
- *Rests on:* principle 4.
- What did you read before you asked, and what did it already settle?
- If the answer to this question came back either way, would the hypothesis
  change?

## The conversation before the hypothesis

This is the working discipline of step one, and it runs before the artefact is
written.

**Look first.** Read what the requester pointed at, and the code, its history or
the documents it connects to, until you can say how the relevant part works
today and what the change would touch. Never ask what that reading answers, and
never reopen what the requester has already decided.

**Say back what you found.** Open with the request in your own words, what it
is for and who it serves as far as the requester has said, and what the reading
found that bears on it, each finding stated as what it means for the request.
Where something found would change what is asked for, such as a constraint, a
conflict or a cheaper route, say so plainly. Where you cannot tell why they want
it, say what you take it to be for, as a reading they can correct.

**Get them describing before offering options.** Until the reason is on the
table, ask open questions with no example answers attached: options steer, and
the requester's own words carry intent a list cannot. Once the reason is known,
a decision with choices that can be named is sketched with each choice, what it
costs and which you would pick.

**One question at a time, built on the last answer.** Ask only where the answer
would change the hypothesis and nothing read answers it; otherwise state your
call and your reason as a proposal they can correct. Make each question specific
to the change, so it helps the requester think through a case they may have
missed. The ground to cover is what the change is for, why now, what success
looks like, the goals, the non-goals and the anti-goals, which are the outcomes
that would make the change a failure even if it works as built. An anti-goal is
usually the kill condition, stated before anybody has a reason to soften it.

**Play it back.** As soon as one part is understood, describe it back in a short
paragraph: only what the requester said goes in as theirs, and anything you
filled in goes in as your proposal with its reason. End each playback by asking
what is wrong or missing. The hypothesis, boundary and kill condition are
played back whole before Scaffold starts, and the requester's yes covers what
they were shown and nothing more.

**Split what is several changes.** Where the request is really several
independent changes, say so, agree an order, and scope them one at a time: one
change is in flight per iteration.

**Where the change is small.** Where everything that matters is in the request,
the conversation is one playback and a yes. The gate still holds: the record
says what was read and that the requester confirmed it.

## Inferring the practices the change runs

Scope ends by inferring which working practices the change runs, from what the
conversation and the reading found: what kind of change it is, who builds it,
how settled the request was, what it touches and what it cannot undo. The
practices of the spine are always on; each other practice is marked on, reduced
or off with the signal that decided it. The table of practices and their
signals, and the moves that hold the selection, are in
[`../sloop-practices/SKILL.md`](../sloop-practices/SKILL.md) (S-practices-01 and
S-practices-02). Scaffold validates the selection.

## What Scope produces

A one-paragraph problem statement. An explicit in and out boundary. Success and
kill conditions, the first being what would confirm the hypothesis and the
second what would disconfirm it so plainly that the work stops. And the
constraints the build inherits, each cited to the constitution's principle
that holds it. And the practice selection.

```markdown
Problem: people with a phone full of photos have no low-friction way to show a small, chosen audience.
In / out: in, upload of one JPEG or PNG that appears in followers' feeds; out, albums, video, comments and editing.
Success / kill: success, 30% of active users upload within a fortnight and p95 upload-to-visible is under four seconds; kill, under 10% upload at all, and the feature is abandoned.
Constraints: uploads are served from a separate origin (constitution, security 1); one module owns blob access (constitution, architecture 1).
Practices: spine on; conversation reduced (outcome stated); second reader of the plan on (personal data); vertical slices on; review focus on (accepts uploads); calls recorded off (built by a person).
Claimed: change 042; REQ-001, REQ-020, REQ-070; tasks T-01 to T-05; version 1.4.0.
```

**The constitution is standing input.** Look for it first, at
`specs/constitution.md` or wherever the repository keeps one, read it,
summarise it, ask whether it still holds, and offer to update it. Where there
is none and the team wants one, work through the architecture, development and
security principles and write them from
[`references/principles-architecture.md`](references/principles-architecture.md),
[`references/principles-development.md`](references/principles-development.md)
and [`references/principles-security.md`](references/principles-security.md).
Give the constitution a version and a ratification date, and mark the
non-negotiables. What must NOT happen is the three principle files being
created empty: `specs/principles-architecture.md`, `-development.md` and
`-security.md` with nothing in them read as three domains with no principles.

*Tier note:* Lean, a practised pod may state the hypothesis in a few lines and
confirm an existing constitution in a sentence. Guided, write the kill condition
out in full, confirm it with the requester, and take at least one identified
non-negotiable per domain.

**Transition:** the hypothesis is bounded and can be proven wrong. Stand up the
structure and the checks that will judge it, before the detailed specification
is written. Continue in
[`../sloop-scaffold/SKILL.md`](../sloop-scaffold/SKILL.md).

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
| S-scope-01 | O8. The hypothesis and the kill condition |
| S-scope-02 | O9. The boundary, and the half nobody writes |
| S-scope-03 | O10. Constraints cited rather than copied |
| S-scope-04 | O11. When a change meets a non-negotiable |
| S-scope-05 | O30. Reading before asking, and playing the hypothesis back |

## Proof

| Purpose clause | Made true by |
|---|---|
| a change carries an outcome that would count as failure | S-scope-01 |
| the change states what it will not do | S-scope-02 |
| the constraints it inherits are cited from the constitution that holds them rather than restated beside them | S-scope-03 |
| a conflict with a non-negotiable moves the change or amends the principle in the open | S-scope-04 |
| the requester is asked only what the material could not answer, and confirms the hypothesis in their own words before Scaffold starts | S-scope-05 |
