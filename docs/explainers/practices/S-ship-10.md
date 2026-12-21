# S-ship-10: no claim of done without fresh output

> No claim that something is done, fixed or passing is made without the output
> of a check run after the last change.

## Why it matters

Confidence is not evidence. "Should pass", "looks right" and "the agent
reported success" are statements about belief, not about the system. Every
claim of passing, fixed or done in the release record cites the command that
shows it and its output, run after the last change it covers. A delegated piece
of work is accepted on its diff and its checks, not on its report. This is the
record of [evidence before
claims](https://github.com/obra/superpowers/tree/main/skills/verification-before-completion), one of the three
practices no change may switch off.

## Without it

Release records fill with claims nobody verified. An agent reports that the
tests pass, and they did, before the last edit. A fix is called done because the
code changed, not because the symptom was tested again. Each claim is
plausible, and the release goes out on a stack of them.

## How it is measured

On each change the gate checks that every claim of passing, fixed or done in
the release record and the verdict cites a command and its output, run after the
last change it covers. It is read off the release record against the suite's
own output.

Across changes [releases shipped past a failed
check](../measures/releases-past-failed-check.md) lists this move as evidence.
It reads, from the CI platform or the handover, how often a deployment's commit
had a failed check, which is the case where a claim of passing was made over
output that said otherwise.

Source: [sloop-ship](../../../skills/sloop-ship/SKILL.md), principle 7.
