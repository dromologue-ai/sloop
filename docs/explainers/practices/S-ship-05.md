# S-ship-05: the verdict is recorded and written as the next Scope

> The verdict is recorded and written as the next Scope.

## Why it matters

This is Ship's half of the loop closing. The release record carries a verdict
read from the signal identified before release, and the delta that reopens
Scope cites it: what it settled, what it left open, and what it changes about
the next change. [S-method-06](S-method-06.md) states the same rule for the
loop as a whole; this move is where Ship does it.

## Without it

The release record says the change shipped and stops there. Whether the
hypothesis held is never written, so it is never acted on. The next change is
chosen without reference to what the last one learned.

## How it is measured

On each change the gate checks that the release record carries a verdict read
from the identified signal, and that the delta reopening Scope cites it. It is
read off the release record and the next change's Scope artefact.

Across changes none of the eight measures lists this move as evidence.
[Deployment frequency](../measures/deployment-frequency.md) lists S-method-06,
the method-level form of the same rule.

Source: [sloop-ship](../../../skills/sloop-ship/SKILL.md), principle 2.
