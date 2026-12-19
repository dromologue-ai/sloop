# S-method-04: every change is a delta against the living specification

> Every change is written as a delta against the living specification and
> merged back at the close.

## Why it matters

The S Loop treats the specification as the source of truth and the running
system as a projection of it. That holds only while the specification
describes the system as it is now. Writing each change as a delta, in ADDED,
MODIFIED and REMOVED sections, keeps the review small and legible, and merging
the delta back at the close keeps one authoritative description.

The delta is also what lets several changes be in review at once without
fighting over one document, and it maps directly onto the identifier rules:
ADDED takes the next banded number, MODIFIED edits in place, REMOVED supersedes
and leaves the gap.

## Without it

Changes are made in the code and the specification is updated later, if at
all. Within a few releases the specification describes a system that used to
exist. It can no longer be used to regenerate the system, to brief an agent, or
to onboard a new engineer, and the team stops reading it. At that point every
other practice that rests on the specification, binding criteria to tests and
reading coverage among them, has nothing true to bind to.

## How it is measured

On each change the gate checks that the change carries a delta, and that after
the merge the specification describes the system as it now behaves. It is read
off the delta block, or `changes/<change-id>/` in Guided and Standard.

Across changes none of the eight measures lists this move as evidence. Work
built against a specification that no longer matches the system is more likely
to need an unplanned deployment, so a lapse may show in [rework
rate](../measures/rework-rate.md), but only the gate isolates this cause.

Source: [sloop-method](../../../skills/sloop-method/SKILL.md), principle 1.
