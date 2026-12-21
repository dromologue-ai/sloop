# S-scope-05: read before you ask, and play the hypothesis back

> Before a question is asked the existing material is read, each question asked
> would change the hypothesis, and the hypothesis is played back and confirmed
> in the requester's words.

## Why it matters

A builder's belief about what the requester wants is usually thinner than it
feels. Reading the code, its history and the documents first means the
questions that remain are the ones whose answers would change the hypothesis.
Playing the hypothesis back, with what the requester said marked as theirs and
anything filled in marked as a proposal, gives them something specific to
correct before anything is built.

This is the move that holds the working practice of [the conversation before
the hypothesis](https://github.com/obra/superpowers/tree/main/skills/brainstorming).

## Without it

Requesters are asked questions the repository already answers, and their
patience runs out before the questions that matter. Builders fill gaps with
assumptions and never say so. The hypothesis is the builder's, the requester
recognises it only at the demonstration, and the change is rebuilt. With an
agent doing the building, the cost is higher: an agent fills every gap
confidently.

## How it is measured

On each change the gate checks that the Scope artefact lists what was read
before the first question, records each question with what its answer changed,
carries the requester's confirmation of the hypothesis as played back, and asks
nothing the reading already answered. It is read off the Scope artefact, or the
change record in Lean.

Across changes none of the ten measures lists this move as evidence. A
misunderstood request surfaces as rework, so a lapse may show in [rework
rate](../measures/rework-rate.md), but that measure counts unplanned
deployments from any cause.

Source: [sloop-scope](../../../skills/sloop-scope/SKILL.md), principle 4.
