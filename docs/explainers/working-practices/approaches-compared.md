# Approaches compared

Runs in Scaffold, where more than one way of building is plausible. Otherwise
the plan carries one line saying why there is one way.

## Why it matters

Before the plan is written, several real ways of building the change are named
and the weak ones dropped, including any that work against the hypothesis or
that the existing system rules out. The two or three that remain are sketched
concretely enough to picture, with what each costs, and one is recommended.
The comparison is what lets a reviewer, or the team a year later, see why the
design is the way it is.

## Without it

The first idea is built. Cheaper or safer alternatives are never considered,
and nobody can explain the design except by describing it. When the chosen
approach runs into trouble, there is no record of what else was possible.

## How it is measured

On each change the practice selection marks it on, reduced to one line, or off,
with the signal that decided. Its gate is
[S-scaffold-08](../practices/S-scaffold-08.md): the plan carries an Approaches
part naming at least two real options with their costs and the choice, or one
with the reason no other fits.

Across changes none of the eight measures lists S-scaffold-08 as evidence. The
gate is the reading.

Source: [sloop-scaffold](../../../skills/sloop-scaffold/SKILL.md), writing the
plan.
