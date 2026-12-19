# Fresh context, and starting again

Runs in Ship, where an agent builds or the work spans more than one session.

## Why it matters

An agent's work degrades as its working context fills with searches, dead ends
and corrections. Each change starts in a fresh context, briefed from the plan
and the specification rather than from a previous conversation. A wide search
or long investigation goes to a separate worker, and only its conclusion comes
back. When an attempt fails, the work returns to the point before it and starts
again with what was learned, rather than piling corrections on top. Before a
context is reset, a short handover records what was done, what was decided and
what is next.

## Without it

Long agent sessions drift. The agent acts on an early misunderstanding that was
corrected forty turns ago, or on a dead end it has forgotten was a dead end.
Corrections stacked on a failed attempt produce code nobody would have designed.
Work that spans sessions loses its decisions at each boundary.

## How it is measured

On each change the practice selection marks it on or off with the signal that
decided, and [S-method-08](../practices/S-method-08.md) checks that the record
states the selected practices ran. The handovers written before each reset are
the record of it.

Across changes none of the eight measures lists this practice as evidence. The
change record is the reading.

Source: [sloop-ship](../../../skills/sloop-ship/SKILL.md), the working
disciplines of implementation.
