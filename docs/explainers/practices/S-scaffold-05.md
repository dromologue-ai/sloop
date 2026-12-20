# S-scaffold-05: the oracle stands first, and every check is seen to fail

> The coverage check and every selected obligation's check stand in the suite
> before the behaviour is specified, and each is shown to go red on a seeded
> violation.

## Why it matters

This is the S Loop's first departure from linear specification-driven
development: the oracle comes before the behaviour it judges. The coverage
check, which fails when a criterion has no test, and a check for every selected
obligation are stood up in the suite before the specification is written. Each
is proved able to fail by seeding a violation and watching it go red, then
removing the seed and watching the empty skeleton go green.

A check that has never gone red is a check nobody has evidence about. When a
model writes the code, "it looks correct" proves nothing, and the only
protection is a check known to catch the fault.

## Without it

Checks are written after the behaviour, pass on the first run, and are trusted.
Some of them test nothing: a policy rule with a typo that always returns pass,
a coverage script that silently skips a directory. The suite is green, the
obligations are reported as met, and nobody has ever seen any of it catch
anything.

## How it is measured

On each change the gate checks that the harness runs, that a seeded violation
of the contract turns it red, that each selected obligation's check turns red
on a seeded violation of that obligation, and that the empty skeleton is green
with the seeds removed. It is read off the suite and the record of the seeded
run. Each check is shown red once for each kind of input it reads, not once in
total, and a gate with a floor or a baseline has its threshold measured on the
kind of run that enforces it: a scanner's floor read from a pull request can
fail on the default branch, where the same scanner scores some checks
differently.

Across changes [obligations discharged](../measures/obligations-discharged.md)
lists this move as evidence. A check that cannot fail reports every obligation
as discharged, so the measure is only as honest as this gate.

Source: [sloop-scaffold](../../../skills/sloop-scaffold/SKILL.md), principle 1.
