# S-ship-03: the advisory pass reports and blocks nothing

> The advisory pass reports and blocks nothing.

## Why it matters

A machine can enforce coverage and contract; it cannot yet enforce whether a
specification is complete, consistent and unambiguous. The advisory pass
reports on those questions (coverage gaps, surviving ambiguity, duplication,
constitution alignment, term drift) and the findings are written down before
Guided work is called done. None of them stops a release on its own. Keeping
judgement out of the gate stops a release being blocked on an opinion, and
keeping it written down stops it being lost.

## Without it

One of two failures. Either advisory findings are treated as blocking, so a
release waits on a reviewer's taste and teams learn to avoid the review; or
they are never written, so surviving ambiguity and drift from the constitution
are noticed only when they cause a fault.

## How it is measured

On each change the gate checks that the advisory findings were written before
Guided work was called done, and that no finding among them stopped a release
on its own. It is read off the advisory findings.

Across changes none of the eight measures lists this move as evidence. The gate
is the reading.

Source: [sloop-ship](../../../skills/sloop-ship/SKILL.md), principle 3.
