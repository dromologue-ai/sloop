---
name: sloop-scaffold
description: >
  Step two of the S Loop, and where it departs hardest from linear
  specification-driven development: selecting from the obligations the
  constitution already holds, writing the plan, erecting the running skeleton, and standing up
  the oracle before the behaviour exists. States eight moves, each with its gate,
  including the one that separates a step gate from a policy check permitted to
  fail through development, and the one that holds the plan to compared
  approaches and its author's own review. Load when obligations are being chosen or frozen,
  when a technical plan is being written, or when the coverage check and the
  evaluation harness are being stood up. The loop as a whole is in the method
  skill beside this one.
license: CC-BY-4.0
metadata:
  version: "2.5.0"
  kind: method
  ontology: "https://dromologue.ai/ns/sloop#"
  ontology-version: "1.5.0"
  skill-o: "1.2"
---

# Scaffold: decide what must hold, then stand up the oracle that holds it

Step two of four, entered from
[`../sloop-scope/SKILL.md`](../sloop-scope/SKILL.md) once the hypothesis can be
proven wrong. The loop as a whole, the maturity dial and the two specification
styles are in [`../sloop-method/SKILL.md`](../sloop-method/SKILL.md). Scaffold
hands over to [`../sloop-specify/SKILL.md`](../sloop-specify/SKILL.md).

## Purpose

Scaffold selects the obligations checked for a change, and stands up
the checks before the behaviour those checks judge exists.
This is where the loop departs hardest from linear specification-driven
development, which leaves the test scaffolding implicit and late and the
obligations later still.

Its unit is one change's oracle: the selected duties and their checks, the skeleton it
hangs on, and the harness that can go red. It invents no duty: the selected
duties are ones the team was already answerable for.

The outcome is that the duties checked for a change are selected from what the
constitution already holds. The set is confirmed by somebody who is not building
the change. Every applying duty left outside the selected set carries a name and a
review date. The plan is checked against the constitution before any detail is
specified. The harness is shown to go red before it is trusted. A step gate
is never the green state of a policy check. And the team lead is asked which
of the team's own lapsed practices they mean to improve, so that a practice
nobody is working on and a practice somebody is working on stop reading alike.
And the plan records the approaches it compared and passes its author's own
review before Specify starts.

## How to invoke

**Say:** "Scaffold this change." Other ways of asking: "which obligations apply
to this?", "write the plan", "stand up the oracle", "run step two". Entered from
Scope once the hypothesis can be proven wrong.

**It needs:** Scope's artefact and the constitution, because the applying set
is read out of it rather than assembled.
It needs to know who is accountable for the obligations, and asks for that
person by name.

**It produces:** the obligations file with its applying set, selected set,
exclusions and confirmation; the plan; the practice selection, validated and
fixed; the running skeleton; and the harness, each of whose checks has been
shown to go red.

**Where things are kept.** The constitution's principles are the applying
set, and each obligation in the selected set cites the principle it comes from.
A duty the constitution does not hold is added to it with a version and a date.
The undertakings are a list in the plan with the team lead's name on each, and
the obligations file's selected set at Scaffold's close is the obligations
fixed.

**Kept in the repository, and recorded.** The step's artefact is committed in
the repository the change is made in, never kept only in a chat or a document
elsewhere. Once every selected check has been seen red, record the step with
`measures.py record-step --change <id> --step scaffold` as it ends, not afterwards from memory; a step recorded later gives `--at` and `--reason` and is marked as backfilled, and a wrong one is withdrawn with `--withdraw`, never edited (see
[`../sloop-method/SKILL.md`](../sloop-method/SKILL.md)). After every commit the step makes, update the measures with `measures.py collect --on-commit`, so every measure has a value to date through the sprint; it needs no credentials and never blocks the step.

## Principles

**1. The oracle before the behaviour.** A check that cannot fail is not a check,
and "it looks correct" proves nothing when a model wrote the code. Standing the
harness up first is what makes the specification written against something that
can already contradict it.

**2. What is checked is selected from what already applies, and confirmed by
somebody who is not building it.** A set the builder both proposes and confirms
is self-marking. And a duty invented beside the constitution is a second
vocabulary for something the team has already written down: every policy that
can be encoded runs as a check, the constitution is its home, and the selection
is a reading of it.

**3. An exclusion with no name on it is an omission.** Leaving a duty outside
the selected set is a decision somebody is answerable for, and a decision with no name
and no review date is indistinguishable from a duty nobody noticed.

**4. A step gate is not a policy check.** The loop refuses to advance past a
failing gate, while policy checks run from the first commit and are permitted to
fail through development, with the failing profile published and dated. The
gate is the step's own artefact. A failed or unevaluated policy check does not
itself stop release. Ship records each result and its finding, with an owner
and due date. The enforced delivery suite and coverage check must still pass,
and any release restrictions the organisation sets still apply.

**5. The how is settled before the what is detailed.** A plan written after the
specification is a rationalisation, and the specification then carries
technology decisions nobody argued.

**6. A plan is the decisions the builder cannot make alone.** It is written for
an engineer who has not seen the code or the hypothesis: which files, which
names and signatures, which values, which check proves each task. A plan with
one option in it has compared nothing, a line that decides nothing ("handle the
edge cases", "to be decided") is a gap, and a plan longer than the code it
describes has written the code instead.

## Practices

*Eight moves of step two. Each is either made on a change or it is not, and the
gate beneath it decides which. Seven are about the change; S-scaffold-07 is
about the team running it, and it is here because the scaffold is the one stage
of the loop where the team lead is in the room and the constitution is already
open.*

**S-scaffold-01. The obligations checked for this change are selected from the
principles the constitution already holds, and a duty with no principle is added
to the constitution rather than written beside it.**
- *Gate:* every obligation in the selected set states the constitution's
  principle it comes from, and each is codified: its `enforcement` states the
  rule a policy engine evaluates, the engine and the inputs the rule reads.
- *Read off:* `obligations.md` against the constitution.
- *Rests on:* principle 2.
- Which of the duties bearing on this change is already a principle, and
  which is not?
- Who owns the principle that is missing, and what does it say?

**S-scaffold-02. The selected set is proposed by the pod building the change and
confirmed by whoever is accountable for the obligations.**
- *Gate:* `obligations.md` states a proposer and a confirmer, and they are not
  the same person. Where the confirmer is unreachable in the session, the gate
  is recorded NOT PASSED with who is owed the confirmation, and never signed by
  the builder.
- *Read off:* the obligations file.
- *Rests on:* principle 2.
- Who is answerable for these duties when the change is live?
- Have they seen the set, or only the summary of it?

**S-scaffold-03. Every applying obligation left outside the selected set carries an identified
acceptance and a review date.**
- *Gate:* each entry in the exclusions carries a name and a date in the future.
- *Read off:* the obligations file.
- *Rests on:* principle 3.
- What is being left out, and who is carrying that?
- When is it looked at again, and what would put it back in?

**S-scaffold-04. The plan states the how and is checked against the constitution
before any behaviour is specified.**
- *Gate:* `plan.md` exists and records a constitution check, and any violation
  of a non-negotiable is either justified in writing or the plan changes.
- *Read off:* the plan and its constitution-check record.
- *Rests on:* principle 5.
- Which principle does this design press against, and what did you change?
- What is in the plan that a reader would expect to find in the specification?

**S-scaffold-05. The coverage check and every selected obligation's check stand
in the suite before the behaviour is specified, and each is shown to go red on a
seeded violation.**
- *Gate:* the harness runs, a seeded violation of the contract turns it red,
  each selected obligation's check turns red on a seeded violation of that
  obligation, and the empty skeleton is green with the seeds removed. Each
  check lists the kinds of input it reads, and is shown red by one planted
  defect for each of them, not one in total. A gate with a floor or a
  baseline names the kind of run that enforces it (the default branch, a pull
  request or a release), and its threshold was measured on that kind of run.
  For a codified policy the check is its rule, and the seeded violations are
  the test inputs kept beside the rule.
- *Read off:* the suite, the oracle's list of inputs in the plan, and the
  record of the seeded run.
- *Rests on:* principle 1.
- Which of these checks has anybody actually seen fail?
- Which obligation is listed but not encoded, and would the harness notice?
- Which input does this check read that no planted defect has touched?
- Where was this floor measured, and is that the run that will enforce it?

**S-scaffold-06. The obligation checks run from the first commit and are
permitted to fail through development; what gates the step is the harness proven
able to fail.**
- *Gate:* no obligation check blocks a step, each runs from the first commit,
  each failing check carries the date it began failing, and the failure profile
  is published within the period.
- *Read off:* the suite's own record and the failure profile.
- *Rests on:* principle 4.
- Which checks are red on purpose right now, and does anybody read the profile?
- What is being stopped that should be running and failing?

**S-scaffold-07. The team lead is asked which of the team's lapsed practices
they mean to improve this iteration, and each undertaking is written in the plan
with their name on it.**
- *Gate:* every working practice the last handover or review found set aside or
  not followed was put to the team lead, and each one they took on carries a row
  in the plan's undertakings identifying them, the date and the iteration it is
  due by. A practice they did not take on carries no row.
- *Read off:* the plan's undertakings against the last handover and review.
- *Rests on:* principle 4.
- Which of these are you actually going to work on before the next release?
- Which are you not, and is that because it is not worth it or because nobody
  can?

**S-scaffold-08. The plan records the approaches compared and the one chosen,
and passes its author's own review before any behaviour is specified.**
- *Gate:* `plan.md` carries an Approaches part naming at least two approaches
  that were real options, what each costs and which was chosen and why, or one
  approach with the reason no other fits; and a dated self-review stating that
  every part of the Scope artefact has a task, no line is a placeholder, every
  name and signature is the same in every task that uses it, and the plan is
  not longer than the change it describes.
- *Read off:* the plan.
- *Rests on:* principle 6.
- What was the other way to build this, and why not that?
- Which line of this plan could an engineer new to the code not act on?

**Nothing here blocks.** A lapsed practice fails no commit, with or without a
row, and a team lead who takes nothing on is recorded as having taken nothing
on. What the row buys is that the next run can tell an undertaking from an
intention, and that the course can be offered for that practice to a team who
said they would improve it and, by the iteration it was due, had not.

**No row is written on a team's behalf.** An undertaking nobody gave is the one
thing this list must not carry: the state it records is a person's commitment,
and inventing one puts a name against a promise they did not make.

The team lead's undertaking and the obligation confirmer's decision remain
their own acts: nobody writes either on their behalf.

## The obligations file

`obligations.md`, or `specs/<feature>/obligations.md`, from
[`references/obligations-template.md`](references/obligations-template.md). Four
parts. The **applying set**, every duty that bears on this change, read out of
the constitution's principles and any obligations register the organisation
keeps: this is the denominator and it is not chosen. The **selected set**, the
subset whose checks are fixed for this change, each stating the principle it
comes from and the check that principle already states. The **exclusions**,
each with a name and a review date. And the **confirmation**, who proposed, who
confirmed, and the difference between them.

```markdown
| Proposed by | <builder's name> | the pod building the change | 2027-03-02 |
| Confirmed by | <confirmer's name> | accountable for the obligations, not the build | 2027-03-03 |

| ID | Principle | Obligation | Enforcing check | Codified rule | Marker | Seeded violation goes red |
| OB-03 | security 1 | Uploaded files are never served from the API's origin | test_upload_origin_separate | upload_origin.rego | `// OBLIGATION: OB-03` | yes |
| OB-07 | added: privacy 3, 2027-03-02 | Location data is stripped from every stored photo | test_exif_location_stripped | exif_location.rego | `// OBLIGATION: OB-07` | yes |
```

The set is fixed at the close of Scaffold. An obligation arriving later is added
with the date it arrived and reported as an addition, never folded back into the
original set, because a set revised after the fact cannot be missed.

## Policy as code

A policy in the selected set is specified as code before the plan is written.
Its principle states the source that imposes it, the instrument and clause it
codifies, the date it came into force, the date it must be met by where a
regulation or the sponsor sets one, and the person accountable for it. Its
enforcement states the rule, the engine that evaluates it, the inputs it reads
and the control's owner. The rule and its test inputs sit beside the
obligations file. The engine in the example, opa with its `.rego` rules, is one
example of a policy engine; use whichever the team runs.

```yaml
enforcement:
  check: agent-credential-own
  rule: <the codified rule's path>
  engine: opa 1.21.1
  reads: [<each input the rule reads>]
  owner: <the control's owner>
```

The engine evaluates the decision input built from those inputs against the
rule and returns pass, fail or not-evaluated with a reason, in the pipeline, on
every change. The oracle therefore includes the policy tests: each rule has test
inputs beside it that turn it red and green, which is move five's proof.

The obligations fixed at the close of Scaffold identify each policy and its
rule. Ship reads the same list: each release records one result per policy in
the handover, and a run that fails or is not evaluated states the finding that
answers it, with an owner and a due date. A failing policy check is permitted
to fail through development under principle 4; the finding is how the failure
is owned.

## The plan, and the oracle

The plan, from
[`references/plan-template.md`](references/plan-template.md), carries the stack
and why, the components and their boundaries, the identified interfaces or contracts
the harness will pin, the data model where one is relevant, the sequencing, and
the risks. Then, before any behaviour is specified: erect the running skeleton
with its identified interfaces and seams; wire the coverage check
(`tests/traceability.<ext>`) and any architectural fitness functions into the
normal suite; encode every selected obligation as a check carrying its
`// OBLIGATION:` marker; and prove each of them can fail.

**Show a check red for each input it guards.** A check is shown red once for
each kind of input it reads, not once in total. A check that the README's
pictures match the page, for example, reads the page's style sheet and its
script: a defect planted in the style sheet alone shows nothing about the
script, which is where most of what the pictures show comes from. The plan's
oracle table lists, for each check, the inputs it reads and the defect planted
in each; the reviewer at Ship checks that list against what the check reads
(S-ship-09).

**Take a threshold from where it is enforced.** A gate with a floor or a
baseline, such as a security scanner's minimum score or a coverage floor, is
measured on the kind of run that enforces it: the default branch, a pull
request or a release. The same scanner can score some checks differently on a
pull request and on the default branch, so a floor set from one fails the
other. The obligations file records where each threshold was measured, and a
threshold is raised only from a measured result on that kind of run.

The coverage check parses the specification for every requirement, criterion or
contract, scans the test files for `// SPEC:` and `// CONTRACT:` markers, fails
where a specification has no test carrying its marker, where a marker points at
nothing, or where the regenerated matrix differs from the committed
`TRACEABILITY.md`, and regenerates that matrix as a side effect. It is never
hand-edited.

### Validating the practice selection

Once the plan and the obligations exist, the practice selection Scope inferred
is read against them by whoever confirms the obligations, in the same sitting.
The plan may show what Scope could not: a layer the change crosses, an input it
accepts, personal data it writes, an action that cannot be undone. Each practice
the plan or the obligations switch on is turned on, with the reason. The
confirmer dates the validation and the selection is fixed at Scaffold's close;
a practice needed later is added with its date and is never turned off. The
moves are S-practices-03 and S-practices-04 in
[`../sloop-practices/SKILL.md`](../sloop-practices/SKILL.md).

### Writing the plan

This is the working discipline of the plan, and S-scaffold-08's gate reads its
result.

**Compare the approaches first.** Come up with several real ways of building the
change and drop the weak ones, including any that work against the hypothesis
and any the existing system rules out. Sketch the two or three that remain
concretely enough to picture, with what each costs, and recommend one. Where
there is genuinely one sensible way, say so and say why the others do not fit.

**Map the files before the tasks.** Say which files are created or changed and
what each is responsible for. Give each unit one clear purpose and a stated
interface; files that change together live together; and in an existing system
follow its patterns rather than restructuring it unasked. Where the change
touches a migration left half done, the plan either finishes it or records which
pattern is current, because two patterns side by side are read as two equal
choices. This is where the decomposition Specify writes is decided.

**State the global constraints once.** The project-wide requirements, such as
version floors, naming rules and platform limits, go at the head of the plan,
one line each, with exact values copied from the constitution or the
obligations. Every task inherits them.

**Review it yourself before handing it on.** Read the Scope artefact again with
fresh eyes and check four things: that every part of it has a task; that no line
decides nothing and no step carries a body the signature and test already
determine; that a function, a field or a file has the same name in every task
that uses it; and that the plan is in proportion to the change. Fix what you find
in place and date the review.

**Have a second reader check it where a wrong plan is costly.** In Guided, and
wherever a wrong plan would cost more than a day, a reader who did not write it,
a colleague or a separate agent or model working from a fresh start, reviews the
plan against the system as it actually is. The reader adds findings beside the
parts they concern and does not rewrite the author's plan, so both readings stay
visible; the author answers each before Specify starts.

*Tier note:* Lean, the plan may be a few lines and the applying set may be
short, but the set is still selected from the constitution and confirmed by
somebody else, and the oracle still stands first. Guided, a full ordered plan,
an explicit written constitution check, the set walked through with whoever
confirms it, and the seeded run shown to them.

**Transition:** the skeleton stands and the checks can fail. Write the detailed
intent against something that can already contradict it. Continue in
[`../sloop-specify/SKILL.md`](../sloop-specify/SKILL.md).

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
| S-scaffold-01 | O12. Selecting from the constitution rather than beside it |
| S-scaffold-02 | O13. Who proposes and who confirms |
| S-scaffold-03 | O14. Exclusions with a name on them |
| S-scaffold-04 | O15. The plan and its constitution check |
| S-scaffold-05 | O16. Standing up an oracle and proving it can fail |
| S-scaffold-06 | O17. The step gate and the policy check are different things |
| S-scaffold-07 | O31. Asking what the team will improve, and recording who said it |
| S-scaffold-08 | O32. Comparing approaches, and reviewing your own plan |

## Proof

| Purpose clause | Made true by |
|---|---|
| the duties checked for a change are selected from what the constitution already holds | S-scaffold-01 |
| the set is confirmed by somebody who is not building the change | S-scaffold-02 |
| every applying duty left outside the selected set carries a name and a review date | S-scaffold-03 |
| the plan is checked against the constitution before any detail is specified | S-scaffold-04 |
| the harness is shown to go red before it is trusted | S-scaffold-05 |
| a step gate is never the green state of a policy check | S-scaffold-06 |
| the team lead is asked which of the team's own lapsed practices they mean to improve | S-scaffold-07 |
| the plan records the approaches it compared and passes its author's own review before Specify starts | S-scaffold-08 |
