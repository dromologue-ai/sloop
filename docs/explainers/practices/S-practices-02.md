# S-practices-02: the spine is on in every selection

> The practices of the spine are on in every selection.

## Why it matters

Three working practices protect the loop itself: evidence before claims, test
first for behaviour, and root cause before a fix. Without them a verdict cannot
be trusted, because nobody can tell whether a passing test proves anything or
whether a fix addressed the fault. They run on every change in every tier. The
only exceptions are the ones the practices state themselves, such as a
throwaway spike, and those are agreed by a named person.

## Without it

The spine erodes under deadline pressure, one change at a time. A fix goes in
without a reproduction because the cause seemed obvious. Tests are written
after the code because the code was nearly done. Each lapse looks reasonable,
and together they leave a test suite that passes and a release record that
claims success, neither of which says anything reliable about the system.

## How it is measured

On each change the gate checks that evidence before claims, test first and root
cause before the fix are marked on, and that any exception taken is one the
practice itself allows, with who agreed it. It is read off the practice
selection.

Across changes none of the eight measures lists this move, but each of the
three practices it protects has a measure. [Change failure
rate](../measures/change-failure-rate.md) is evidence for test first, [rework
rate](../measures/rework-rate.md) and [failed deployment recovery
time](../measures/failed-deployment-recovery-time.md) for root cause, and
[releases shipped past a failed check](../measures/releases-past-failed-check.md)
for evidence before claims.

Source: [sloop-practices](../../../skills/sloop-practices/SKILL.md), principle 1.
