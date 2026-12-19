# S-method-07: a change to a skill runs the same loop

> A change to a skill runs the same four steps as a change to an application,
> with the same evidence gate.

## Why it matters

The skills that run the S Loop are themselves things people depend on. An agent
reads them and acts on them; a team follows them by hand. If they were
maintained by editing whenever somebody noticed something, the method would ask
of others a discipline its own authors do not hold.

The oracle for a skill is a scenario: run it without the change, record the
failure in the words the reader used, edit the skill, and run the scenario
again. That is the skill's equivalent of a test seen to fail before the code is
written.

## Without it

Skills accumulate edits that each fixed one reader's confusion and broke
another's. Nobody can say why a sentence is there or what would go wrong if it
were removed. Agents running the skill behave differently from release to
release with no record of which change caused which behaviour. The method
becomes advice, and teams adopting it see that its maintainers do not follow it.

## How it is measured

On each change to a skill the gate checks for a hypothesis, an oracle, a
specification and a verdict, with the scenario run before and after the edit.
It is read off the skill's change record and its history. The repository's
contributing guide applies the same rule to pull requests.

Across changes none of the eight measures lists this move as evidence. The
measures apply to a repository of skills as they do to an application, so a
skills repository that collects its own [change failure
rate](../measures/change-failure-rate.md) would see skill edits that had to be
reverted.

Source: [sloop-method](../../../skills/sloop-method/SKILL.md), principle 6.
