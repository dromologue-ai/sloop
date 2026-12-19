# S-method-06: the verdict is written as the next Scope

> Ship's verdict is written as the next Scope, and the loop re-enters at Scope.

## Why it matters

The loop closes only when what a release settled becomes the input to the next
change. Ship reads a verdict from real signal, and that verdict is written as
the next Scope: what it settled, what it left open, and what the next change is
in the verdict's own words. The arrow out of Ship goes to Scope and never back
to Scaffold, because the release has answered the hypothesis the iteration was
framed on and the next question deserves its own framing.

## Without it

Releases happen and nothing is learned from them. Verdicts, where they exist,
live in a retrospective document nobody reopens. The next change is chosen from
the backlog's order or from whoever argued loudest, and the team keeps building
on hypotheses the last release had already disproved. The loop has become a
line with ceremony.

## How it is measured

On each change the gate checks that the release recorded a verdict read from
real signal and that the next change's hypothesis cites it. It is read off the
release record and the next change's Scope artefact.

Across changes [deployment frequency](../measures/deployment-frequency.md)
lists this move as evidence. A loop whose verdicts open the next change keeps
releasing; a loop whose verdicts go unread waits on the backlog, and releases
less often. Deployment frequency is read against [change failure
rate](../measures/change-failure-rate.md), because releasing more often is worth
nothing if more of what is released fails. [Time to
customer](../measures/time-to-customer.md) also lists this move: a verdict read
from real signal needs customers to have the change, so the time to reach them
sets how soon the verdict can be read.

Source: [sloop-method](../../../skills/sloop-method/SKILL.md), principle 5.
