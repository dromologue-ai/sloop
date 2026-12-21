---
name: sloop-ship
description: >
  Step four of the S Loop, and the one that closes it: generating the behaviour
  against the specification, running the enforced and advisory validation
  layers, releasing the change instrumented so the Scope hypothesis can be
  settled against real signal, filing what leaves the loop as a complete bundle,
  and recording the verdict as the delta that opens the next Scope. States ten
  moves, each with its gate, four of them the working disciplines of
  implementation: test first, root cause before the fix, review by somebody who
  did not build it, and evidence before any claim of done. Load when implementation is under way, when the
  suite and the coverage check are being run before a release, when a release is
  being prepared, or when a verdict is being read and turned into the next
  change. The loop as a whole is in the method skill beside this one.
license: CC-BY-4.0
metadata:
  version: "2.8.0"
  kind: method
  ontology: "https://dromologue.ai/ns/sloop#"
  ontology-version: "1.6.0"
  skill-o: "1.2"
---

# Ship: implement, validate, release, take the verdict, close

Step four of four, entered from
[`../sloop-specify/SKILL.md`](../sloop-specify/SKILL.md) once every criterion is
bound to a check. The loop as a whole and the delta model the verdict is
recorded in are in [`../sloop-method/SKILL.md`](../sloop-method/SKILL.md).
Ship's verdict re-opens [`../sloop-scope/SKILL.md`](../sloop-scope/SKILL.md).

## Purpose

Ship generates the behaviour against the specification, runs the harness,
releases the change, and reads the verdict from real signal rather than from a
green suite. It is the step that closes the loop: the verdict is written as the
next Scope, and what leaves is a bundle somebody else can run rather than a
change that happens to be live.

Its unit is one release and the verdict it settles. A passing suite is not a
verdict, and a release nobody instrumented cannot produce one.

The outcome is that behaviour nobody specified is added as a delta or removed
rather than left standing. The enforced layer runs and blocks. The advisory
layer reports and blocks nothing. The release is instrumented so the hypothesis
can be settled against real signal. The verdict is recorded and written as the
next change. What is filed is a complete bundle rather than a running change.
Every piece of behaviour follows a test seen to fail. A failure is fixed at its
root cause. The change is reviewed by somebody who did not build it. And no
claim of done, fixed or passing stands without fresh evidence.

## How to invoke

**Say:** "Ship it." Other ways of asking: "run the suite and the coverage
check", "release this", "read the verdict", "run step four". Entered from
Specify once every criterion is bound to a check.

**It needs:** the specification, the plan and the standing harness, and it needs
to know what real signal will settle the hypothesis: telemetry, evals, or the
golden cases in production. It asks for that before the release rather than
after it.

**It produces:** the implemented behaviour, the enforced and advisory validation
results, the released change instrumented against its hypothesis, the filed
bundle, and the verdict recorded as the delta that opens the next Scope.

**Where things are kept.** The handover holds the verdict, what it settled
and what it changes about the next change; the obligations file's selected set
is the policies tested; and the handover records each policy test's result and
the finding that answers a failure, with its owner and due date.

**Kept in the repository, and recorded.** The handover, the verdict and the
evidence are committed in the repository the change is made in. Record each
step with `measures.py record-step --change <id> --step <step>` as it ends:
`build` when the implementation passes, `review` when the reviewer reports
(linking each finding, such as `--link F-01`), `fix` for each finding or
failed check answered (linking what it answers), `release` when the release
is real (below), and `verdict` when the hypothesis is settled. Record each
step as it ends; one recorded later gives `--at` and `--reason` and is marked
as backfilled, and one recorded wrongly is withdrawn with `--withdraw` and
recorded again, never edited. A run whose fixes are not recorded reads as
cleaner than it was. After every commit Ship makes, the build and every fix included, update the measures with `measures.py collect --on-commit`, so every measure has a value to date through the sprint; it needs no credentials and never blocks the step.

**A release is real before it is recorded.** Record `release` only after
seeing two things: the merge commit on the default branch, and the published
release or deployment that carries it. Link both, such as
`--link <merge commit> --link v1.4.0`. A pull request with auto-merge switched
on is not merged, a closed pull request cancels its merge, and a release job
still running has published nothing; none of them is a release. A change that
ships with no version of its own, such as a small follow-up between two
versions, records `release` at its merge commit, linking the pull request, and
its commits count towards the next version.

**The run does not end at the release.** The session that records `release`
reads the signal and records `verdict` before it ends, whenever the signal can
be read that day. Where it cannot, because the hypothesis waits on use that has
not happened yet, the `release` step names the day it can be read,
`--verdict-due YYYY-MM-DD`, the release record says the same day, and the
session leaves something that will come back on that day: a scheduled job, or
a dated task with an owner. "To be read after release" with no day and nothing
to bring it back is how a run is left open for good. `measures.py verdicts`
lists every run released with no verdict and exits 1 once one is overdue; run
it at the start of every run and in the scheduled job, and settle any overdue
run before starting new work.

**Releases come from the pipeline.** A release is cut by the repository's own
pipeline when a merge raises the version, never by hand from a person's machine
or from an agent session: a release made by hand is one nobody can repeat or
audit, and an agent session may not be allowed to make one at all. A minimal
workflow is in [`references/release-workflow.yml`](references/release-workflow.yml);
it tags and publishes the version a merge to the default branch states, and
does nothing when that version is already out. It is the workflow this
skill's own repository releases with, and it reads the version from the
README's line "This is S Loop X.Y.Z."; point that one `sed` at wherever your
repository states its version. Where two changes are in
flight, the second merges only once the first's release has published, so two
release jobs never run on the same version line.

## Principles

**1. Behaviour that appears unspecified is a change nobody scoped.** Code that
does more than the specification says is a second change riding inside the
first, with no hypothesis and nothing to settle it, and it is the route by which
a specification stops describing the system.

**2. A release with no readable verdict settles nothing.** The point of the
hypothesis is that a release answers it, and an answer needs signal somebody
arranged in advance. A suite going green says the change does what it was told
to; only the signal says whether that was worth doing.

**3. Two layers, and only one of them blocks.** A machine can enforce coverage
and contract; it cannot yet enforce whether a specification is complete,
consistent and unambiguous. Mixing the two either blocks a release on an opinion
or lets a coverage failure through as advice, and a measurement never
blocks.

**4. What leaves the loop is a bundle, not a running change.** A change that
works and cannot be picked up is capability that stays where it was built, which
is the whole difference between a change delivered and a capability others
can use.

**5. A test nobody saw fail proves nothing.** A test written after the code
passes at once, and a test that passes at once may test the wrong thing, the
implementation rather than the behaviour, or nothing at all. Watching it fail
for the expected reason is what shows it can catch the fault it is for.

**6. A fix without a root cause is a guess.** A fix proposed before the failure
is reproduced and traced treats a symptom, and each guess that misses makes the
next one harder to read. Where three fixes in a row have failed, the fault is
usually in the design and not in the line being changed.

**7. The builder is the worst reader of their own work, and confidence is not
evidence.** A second reader who did not build the change sees what its author
cannot, and a claim that something passes is worth exactly the output behind
it. "Should pass", "looks right" and "the agent reported success" are
statements about belief, not about the system.

## Practices

*Ten moves of step four. Each is either
made on a change or it is not, and the gate beneath it decides which.*

**S-ship-01. Behaviour that is not in the specification is added as a delta or
removed, never left in.**
- *Gate:* nothing in the change implements behaviour no requirement or contract
  states, and anything that appeared is either an ADDED delta carrying its own
  criteria or is gone. A criterion first found at Ship has its check written
  and run red against the tree as it stands, that output kept beside the
  record of Scaffold's seeded run with the date the criterion arrived, before
  the change is made and the check run green; never the check and the change
  in one step. Where the change lies outside the Scope's boundary, it opens the
  next Scope.
- *Read off:* the change against the specification.
- *Rests on:* principle 1.
- Does this satisfy the specification, or only the test?
- What did this add that nobody asked for, and is it worth a delta?

**S-ship-02. The enforced layer runs before release: the full suite and the
coverage check, with no criterion unbound, no marker pointing at nothing, and no
drift in the regenerated matrix.**
- *Gate:* the suite passes, the coverage check passes, and `TRACEABILITY.md`
  regenerates identical to what is committed.
- *Read off:* the suite's own output and the regenerated matrix.
- *Rests on:* principle 3.
- Which specification has a test that carries its marker but does not test it?
- What changed in the matrix, and which artefact is actually wrong?

**S-ship-03. The advisory pass reports and blocks nothing.**
- *Gate:* the advisory findings are written before Guided work is called done,
  and no finding among them has stopped a release on its own.
- *Read off:* the advisory findings.
- *Rests on:* principle 3.
- What ambiguity survived Specify?
- Which non-negotiable does this change sit awkwardly against, and who should
  see that?

The release record is the dated handover document at the path specified in the
plan. Its [template](references/handover-template.md) identifies the release,
its evidence and its filed bundle, and records the outcome.

**S-ship-04. The release is instrumented so the hypothesis can be settled
against real signal.**
- *Gate:* before the release, the signal that will settle the hypothesis is
  identified, and after it, that signal is being collected. The release
  record links the merge commit on the default branch and the published
  release or deployment, both seen before the release was recorded, and the
  release was cut by the repository's pipeline, not by hand.
- *Read off:* the release record.
- *Rests on:* principle 2.
- What will tell us the hypothesis was right, and when will it say so?
- If nothing changes in that signal, what does that mean?
- Where is the merge commit, and where is the release it went out in?

**S-ship-05. The verdict is recorded and written as the next Scope.**
- *Gate:* the release record carries a verdict read from the identified signal, and
  the delta that re-opens Scope cites it: what it settled, and what it changes
  about the next change. The verdict is recorded on the day of the release, or
  by the day the release named for it; `measures.py verdicts` shows none overdue.
- *Read off:* the release record and the next change's Scope artefact.
- *Rests on:* principle 2.
- What did this settle, and what did it leave open?
- What does the verdict say the next change is?

**S-ship-06. What is filed is a complete bundle.**
- *Gate:* what leaves the loop carries its specification, its plan, its coverage
  matrix, its evals, its cost profile, its guardrails, its observability, and a
  manifest carrying its contract clause. A bundle missing any of these has not
  closed the loop.
- *Read off:* the filed bundle.
- *Rests on:* principle 4.
- Could another pod run this without asking you anything?
- Could somebody starting cold, person or agent, set up, build and run the
  tests from what the bundle says, first time?
- What does this cost to run, and where is that written?

**S-ship-07. Every piece of behaviour is written after a test for it was run and
seen to fail for the reason the task expects.**
- *Gate:* for each task the record holds the failing run, its message showing
  the behaviour missing rather than a typing error, before the code that turns
  it green; code found written before its test was set aside and written again
  from the test, not kept as a reference.
- *Read off:* the task's record of runs, and the order of the commits.
- *Rests on:* principle 5.
- Which test here passed the first time it ran, and what does it actually test?
- Why did this test fail, in the words of its own message?

**S-ship-08. A failure is reproduced and traced to its root cause before any
fix, the fix starts with a failing test that reproduces it, and a third failed
fix returns the change to the plan.**
- *Gate:* each failure fixed in the change records how it was reproduced, the
  root cause stated as "X causes this because Y", the test that failed before
  the fix and passes after, and one change per fix; where three fixes in a row
  failed, the record shows the plan reopened with the confirmer rather than a
  fourth fix.
- *Read off:* the change record and the tests the fixes added.
- *Rests on:* principle 6.
- Can you make it fail on demand, and what exactly did you see?
- How many fixes have you tried, and what does that say about the design?

**S-ship-09. The change is reviewed before release by somebody who did not
build it, and every finding is answered with a fix or a reason.**
- *Gate:* the release record names the reviewer, who is not the builder, states
  what they were given, which is the specification, the plan and the change and
  not the builder's working notes, and lists each finding with its severity and
  either the fix, or the evidence that it was checked and is wrong. A finding of
  the highest severity is fixed before release or the release record says who
  accepted it and why. The reviewer checks the oracle's list of inputs for
  each check against what the check actually reads, and an input with no
  planted defect against it is a finding.
- *Read off:* the release record, and the oracle table in the plan.
- *Rests on:* principle 7.
- Who read this who did not write it, and what did they read it against?
- Which finding did you agree with before checking it?
- Which input does this check read that no planted defect touched?

**S-ship-10. No claim that something is done, fixed or passing is made without
the output of a check run after the last change.**
- *Gate:* every claim of passing, fixed or done in the release record and the
  verdict cites the command and its output, run after the last change it covers;
  a delegated piece of work is accepted on its diff and its checks, not on its
  report.
- *Read off:* the release record against the suite's own output.
- *Rests on:* principle 7.
- What command shows this, and when was it last run?
- Which line here says "should"?

## Validation

The enforced layer is non-negotiable in every tier. The advisory pass reports
coverage gaps, surviving ambiguity, duplication, constitution alignment and term
drift, and blocks nothing. The optional checklist, from
[`references/checklist-template.md`](references/checklist-template.md), is unit
tests for the requirements rather than assertions about the code: it asks
whether the specification is complete, clear and consistent. The coverage
matrix's own shape is in
[`references/traceability.md`](references/traceability.md).

**The policy tests fixed in Scaffold run at the release.** The engine evaluates
each policy in the obligations file's selected set, and each result is recorded
in the handover with the engine's reason and the evidence it read. A run that
fails or is not evaluated states the finding that answers it, and the release
goes ahead: the finding, with its owner and due date, is what the verdict
reads.

**Implementation** is red, green, refactor against the standing skeleton,
satisfying the specification and following the plan rather than only passing the
test. **The release** is instrumented before it goes, not after. **The close**
files the bundle, drafts the delta, merges it back into the living
specification, and captures what the change taught where it exposes a recurring
miss. The working disciplines below are how the implementation is done.

## The working disciplines of implementation

**Test first.** For each step of a task: write one small test of one behaviour,
with a name that says what it shows and real code rather than a mock wherever a
mock is avoidable. Run it and watch it fail. It must fail, not error, and fail
because the behaviour is missing; a test that passes at once is testing what
already exists, and is fixed before anything else. Write the least code that
makes it pass, with no option or feature the test does not ask for. Run it
again, then run the project's whole suite, not only the new test: a failure
anywhere in that run goes into the record by name, whoever caused it. Only then
tidy names and remove duplication, keeping every test green and adding no
behaviour. Code written before its test is set aside and written again from the
test. The exceptions, a throwaway spike, generated code and configuration, are
agreed with the person who confirmed the obligations, and a spike that is kept
comes back through Specify as a change of its own.

**Root cause before the fix.** When a test fails, a build breaks or the system
does something unexpected, work in four phases and finish each before the next.
First, read the whole error, reproduce the failure reliably, look at what
changed recently, and where the system has several parts, record what enters
and leaves each boundary to find the part where it breaks; trace a bad value
back to where it came from and fix it there. Second, find similar code that
works and list every difference between it and what is broken. Third, state one
hypothesis, "X causes this because Y", and test it with the smallest change,
one variable at a time; where it fails, form a new hypothesis rather than
stacking a second change on the first, and where you do not understand
something, say so. Fourth, write the failing test that reproduces the fault, make
one change at the root cause, with nothing else improved alongside it, and run
the suite. Where three fixes have each failed, or each fix exposes a new problem
somewhere else, stop: the design is in question, and the plan is reopened with
the confirmer before a fourth attempt.

**Calls recorded, not stalls.** Once the plan is running, a conflict, an
ambiguity or a defect in the plan is decided rather than left waiting for a
person. The specification binds, the plan argues for it, and judgement settles
what neither answers. Each call goes into the change record as what was
decided, why, and what it costs if it is wrong, so a person can see it and undo
it; a deviation from the plan with no call recorded is a decision made in
secret. Four things stop the work for a person instead, and only these: an
action that cannot be undone, an action that bears on security, an effect
outside the change's own workspace that the team's norms say is asked about
first, and a plan so broken that every way forward is a guess.

**Review by somebody who did not build it.** Before release, and after any
large task where the plan calls for it, the change goes to a reviewer, a person
or a separate agent working from a fresh start. Give them the specification, the
plan, the range of commits and a short account of what was built, never the
builder's working history, so they read the work and not the reasoning behind
it. Findings come back graded: the highest severity is fixed before going on,
the middle before release, and the lowest is recorded for later. Receiving a
finding is technical work, not courtesy. Read all of them before acting; where
any is unclear, ask about it before implementing the others, because findings
are often related. Check each against the system as it is: does it hold here,
does it break something that works, is there a reason for the current code?
Where a reviewer asks for something nothing uses, ask whether it is wanted
before building it. Where a finding is wrong, answer with the evidence, a test or
the code, and where it is right, fix it and say what changed. Agreement offered
before checking is not an answer. Fix one finding at a time and run the tests
after each. A finding that recurs across reviews is turned into a check in the
harness, so the next review does not have to find it again.

**Evidence before claims.** Before saying that anything passes, is fixed or is
done, identify the command that would show it, run it in full after the last
change, read the whole output and its exit code, and say what it shows. A claim
that the tests pass needs the suite's output with no failures; that the build
works, the build's own exit; that a fault is fixed, the original symptom
tested again; that a regression test works, the test seen to fail with the fix
taken out and pass with it restored; that the requirements are met, each
criterion checked off against the specification, not the suite going green;
that a delegated task is complete, its diff and its checks, not its report; that
a feature works, the feature used end to end through the surface a person
meets, a page, a command or an interface, not only its unit tests.
Words such as "should", "probably" and "seems to" in a claim mean the check has
not been run.

**Fresh context, and starting again.** Work done by an agent degrades as its
working context fills with searches, dead ends and corrections. Start each
change in a fresh context, briefed from the plan and the specification rather
than from a previous conversation. Hand a wide search or a long investigation to
a separate worker and keep only its conclusion. When an attempt has failed, go
back to the point before it and start again with what was learned, rather than
piling corrections on top of the failed attempt. Where a fix works but is
awkward, write it again cleanly now that the problem is understood, test first,
before moving on. Before a context is reset, write a short handover for whoever
continues: what was done, what was decided, and what is next.

**Small, and committed as it goes.** A change kept small is easier to review and
to undo. Commit when each task's checks go green, with a message that names the
task, so the history reads as the plan did.

**Finishing.** Before the change is integrated, the whole suite runs green on
the integrated result, not only on the branch it was built on; where it fails
there, the integration is held and the failure is treated as above. Work that
was never committed exists nowhere else, and it is deleted only on the word of
the person who owns it.

*Tier note:* Lean, the verdict may be two lines in the release record, but it is
read from signal and it is written down. Guided, the checklist is generated and
the advisory findings are read with whoever confirmed the obligations.

**Transition:** the verdict is the next Scope. Re-enter the loop at
[`../sloop-scope/SKILL.md`](../sloop-scope/SKILL.md).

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
| S-ship-01 | O23. Unspecified behaviour, and what to do with it |
| S-ship-02 | O24. The enforced layer and what it refuses |
| S-ship-03 | O25. Advice that never blocks |
| S-ship-04 | O26. Instrumenting a release before it goes |
| S-ship-05 | O27. Reading a verdict and writing the next change |
| S-ship-06 | O28. The bundle somebody else can run |
| S-ship-07 | O34. Test first, and watching the test fail |
| S-ship-08 | O35. Root cause before the fix |
| S-ship-09 | O36. Asking for review, and answering it |
| S-ship-10 | O37. Evidence before claims |

## Proof

| Purpose clause | Made true by |
|---|---|
| behaviour nobody specified is added as a delta or removed rather than left standing | S-ship-01 |
| the enforced layer runs and blocks | S-ship-02 |
| the advisory layer reports and blocks nothing | S-ship-03 |
| the release is instrumented so the hypothesis can be settled against real signal | S-ship-04 |
| the verdict is recorded and written as the next change | S-ship-05 |
| what is filed is a complete bundle rather than a running change | S-ship-06 |
| every piece of behaviour follows a test seen to fail | S-ship-07 |
| a failure is fixed at its root cause | S-ship-08 |
| the change is reviewed by somebody who did not build it | S-ship-09 |
| no claim of done, fixed or passing stands without fresh evidence | S-ship-10 |
