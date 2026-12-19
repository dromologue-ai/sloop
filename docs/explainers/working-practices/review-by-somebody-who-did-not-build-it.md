# Review by somebody who did not build it

Runs in Ship: always, once before release; also after each task where the
tasks are independent and an agent builds them, or where the change bears on
security.

## Why it matters

The reviewer, a person or a separate agent working from a fresh start, is given
the specification, the plan, the range of commits and a short account of what
was built, never the builder's working history. Findings come back graded: the
highest severity fixed before going on, the middle before release, the lowest
recorded. Receiving a finding is technical work. Each is checked against the
system as it is; a wrong finding is answered with evidence, a right one is
fixed, and agreement offered before checking is no answer. A finding that recurs
across reviews becomes a check in the harness.

## Without it

Review is approval. The reviewer reads the builder's reasoning and agrees with
it. Findings are accepted without being checked, so some "fixes" break working
code, or dismissed without evidence, so real faults ship. An agent reviewing its
own work in the same context repeats its own blind spots.

## How it is measured

On each change the practice selection marks it on before release, always. Its
gate is [S-ship-09](../practices/S-ship-09.md): the release record names a
reviewer who is not the builder, what they were given, and each finding with its
severity and answer.

Across changes [change failure rate](../measures/change-failure-rate.md) lists
S-ship-09 as evidence. Faults an independent reader would have caught reach
production.

Source: [sloop-ship](../../../skills/sloop-ship/SKILL.md), the working
disciplines of implementation.
