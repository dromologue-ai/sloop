# S-scope-01: a hypothesis that can be shown wrong

> The change states a hypothesis about a customer or user need, and an
> observable outcome that would disconfirm it.

## Why it matters

Every change is a bet that somebody needs something. Writing the bet down as a
hypothesis, with a success condition and a kill condition, turns the release
into a test of it. The kill condition is the half that matters: an outcome,
observable without convening a meeting, that would show the change was wrong,
and a statement of what gets abandoned if it arrives.

A hypothesis nobody can lose is a preference. If no outcome would count as
failure, every reading after the release is an argument about interpretation,
and the loop has nothing to settle.

## Without it

Features ship and are declared successful because they shipped. Usage that
falls short is explained away, and work that should have been stopped carries
on because nobody said in advance what stopping would look like. The team
accumulates capability nobody uses and cannot say which of its bets paid off.
For a business sponsor, the result is spend that cannot be tied to outcomes.

## How it is measured

On each change the gate checks that the Scope artefact carries a success
condition and a kill condition, each observable without convening anybody, and
that the kill condition says what is abandoned. It is read off the Scope
artefact, or the change record in Lean.

Across changes none of the eight delivery measures lists this move as evidence.
The delivery measures read how fast and how safely change flows; whether the
changes were worth making is read release by release, in the verdict that Ship
records against this hypothesis.

Source: [sloop-scope](../../../skills/sloop-scope/SKILL.md), principle 1.
