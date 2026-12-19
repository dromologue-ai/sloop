# S-scaffold-01: obligations are selected from the constitution

> The obligations checked for this change are selected from the principles the
> constitution already holds, and a duty with no principle is added to the
> constitution rather than written beside it.

## Why it matters

An obligation is a duty a change must meet: a security rule, a regulatory
requirement, an architectural constraint. Selecting the obligations for a
change from the constitution keeps one vocabulary for those duties. Each
selected obligation is codified: it names the rule a policy engine evaluates,
the engine, and the inputs the rule reads. That is what turns a policy from a
sentence in a document into a check that runs on every change.

A duty invented beside the constitution is a second vocabulary for something
the team has usually written down already, and it will not be checked on the
next change.

## Without it

Each change writes its own list of compliance duties, in its own words. Some
are checked, most are not. The same duty is described three ways across three
changes and enforced on one. When an auditor asks which policies apply to the
system and how each is enforced, the answer has to be assembled by hand, and it
is incomplete.

## How it is measured

On each change the gate checks that every obligation in the selected set states
the constitution principle it comes from, and that each is codified with its
rule, engine and inputs. It is read off `obligations.md` against the
constitution.

Across changes [obligations discharged](../measures/obligations-discharged.md)
lists this move as evidence. It counts, release by release, the share of
selected obligations whose policy check passed. Selection from the constitution
is what gives that measure a stable denominator. The measure is read against
[change lead time](../measures/change-lead-time.md), so that discharging more
obligations is not bought by slowing every change.

Source: [sloop-scaffold](../../../skills/sloop-scaffold/SKILL.md), principle 2.
