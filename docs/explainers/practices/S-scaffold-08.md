# S-scaffold-08: approaches compared, and the plan reviewed by its author

> The plan records the approaches compared and the one chosen, and passes its
> author's own review before any behaviour is specified.

## Why it matters

A plan with one option in it has compared nothing. This move asks the plan to
name at least two approaches that were real options, what each costs and which
was chosen and why, or to say why only one fits. Then the author reviews their
own plan against the Scope artefact: every part has a task, no line is a
placeholder, every name and signature is the same wherever it appears, and the
plan is not longer than the change it describes.

The plan is written for an engineer who has not seen the code. With agents
building from plans, a placeholder line is an instruction to guess.

## Without it

The first idea is built. Alternatives that would have been cheaper or safer are
never considered, so nobody can say why the design is the way it is. Plans
carry lines such as "handle the edge cases" and "to be decided", which an agent
fills confidently and differently each time. A function renamed between tasks
breaks the build at integration.

## How it is measured

On each change the gate checks that `plan.md` has an Approaches part naming at
least two real options with their costs and the choice, or one with the reason
no other fits, and a dated self-review covering the four checks above. It is
read off the plan.

Across changes none of the ten measures lists this move as evidence. The gate
is the reading. This move holds the working practices of [approaches
compared](https://github.com/obra/superpowers/tree/main/skills/brainstorming) and, where the selection
calls for one, the [second reader of the
plan](https://github.com/obra/superpowers/tree/main/skills/requesting-code-review).

Source: [sloop-scaffold](../../../skills/sloop-scaffold/SKILL.md), principle 6.
