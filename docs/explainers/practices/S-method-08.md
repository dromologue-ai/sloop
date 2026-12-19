# S-method-08: each step runs its working disciplines, and the record says where one was set aside

> Each step runs through the working disciplines it carries, and the change
> record says where one was set aside and why.

## Why it matters

The moves say what a step must produce. The working disciplines say how the
work inside it is done: the conversation before the hypothesis, the plan an
engineer new to the code could follow, the test seen failing first, the root
cause before the fix, the review by somebody who did not build it, and the
command run before anything is called done. This move makes their use visible.
The practice selection is inferred at Scope and validated at Scaffold, and the
record states that each selected discipline ran, names any set aside with the
reason and who agreed, and cites fresh output behind every claim that
something passes.

## Without it

Disciplines lapse silently. A review is skipped because the change felt small;
a test is written after the code because the deadline was close. None of this
is recorded, so nobody can distinguish a considered exception from a habit
forming. The claims in the release record read as evidence and are only belief:
"should pass" and "the agent said it worked" stand in for output nobody ran.

## How it is measured

On each change the gate checks that the change record carries the practice
selection, states that the selected practices ran, names each one set aside
with its reason and approver, and cites fresh output for every claim of
passing. It is read off the change record, or the commit message in Lean.

Across changes none of the eight measures lists this move itself, but several
list the disciplines it records: [change failure
rate](../measures/change-failure-rate.md) is evidence for test first and for
review by somebody who did not build it, [rework rate](../measures/rework-rate.md)
for root cause before the fix, and [releases shipped past a failed
check](../measures/releases-past-failed-check.md) for evidence before claims. The
measures show that a discipline lapsed; the change records show which.

Source: [sloop-method](../../../skills/sloop-method/SKILL.md), principle 7.
