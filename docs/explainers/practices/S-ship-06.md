# S-ship-06: what is filed is a complete bundle

> What is filed is a complete bundle.

## Why it matters

A change that works and cannot be picked up stays where it was built. What
leaves the loop is a bundle: the specification, the plan, the coverage matrix,
the evals, the cost profile, the guardrails, the observability, and a manifest
carrying its contract clause. The test is whether somebody starting cold,
person or agent, could set up, build and run the tests from what the bundle
says, first time.

## Without it

Capability depends on the people who built it. Another team that wants to
reuse the work has to ask; an agent asked to extend it has to reverse-engineer
the intent from the code. Running costs are unknown until the bill arrives.
When the builders move on, the capability is effectively lost.

## How it is measured

On each change the gate checks that the filed bundle carries every one of the
listed parts. A bundle missing any of them has not closed the loop. It is read
off the filed bundle.

Across changes [time to version](../measures/time-to-version.md) lists this
move as evidence. A change filed as a complete, versioned bundle is a change
somebody can take, and the time from commit to that version shows how long
finished work waits before it is packaged. Time to version is read against
[releases shipped past a failed check](../measures/releases-past-failed-check.md).
The observability the bundle carries is also what [failed deployment recovery
time](../measures/failed-deployment-recovery-time.md) depends on when something
fails, but that measure lists S-ship-04 and S-ship-08 as its evidence.

Source: [sloop-ship](../../../skills/sloop-ship/SKILL.md), principle 4.
