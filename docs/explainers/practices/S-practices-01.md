# S-practices-01: Scope infers the practice selection from signals

> Scope infers the practice selection from the signals the change presents, and
> states the signal behind each choice.

## Why it matters

Not every change needs every working practice at full weight. A one-line fix to
a known system and a first build of something nobody has seen need different
amounts of conversation, comparison and review. This move makes the choice
explicit. Scope reads the signals the change presents (what kind of change it
is, who builds it, how settled the request is, what it touches, what it cannot
undo) and marks each conditional practice on, reduced or off, with the signal
that decided it.

A practice switched off because it felt heavy is one nobody can account for. A
practice switched off because the signal said so is a decision somebody can
check.

## Without it

Teams run every practice on every change until the method feels like
bureaucracy, then drop practices by habit. The practices dropped are usually
the ones that cost the most time, which are often the ones the risky change
needed. Nobody can say afterwards why a change touching personal data had no
second reader of its plan.

## How it is measured

On each change the gate checks that the Scope artefact carries the practice
selection, with every conditional practice marked on, reduced or off and the
signal that decided it. It is read off the Scope artefact, or the change record
in Lean.

Across changes none of the eight measures lists this move as evidence. A
selection that switches off practices a change needed may show in [change
failure rate](../measures/change-failure-rate.md) or [rework
rate](../measures/rework-rate.md), and the selection tables are where the cause
is read.

Source: [sloop-practices](../../../skills/sloop-practices/SKILL.md), principle 2.
