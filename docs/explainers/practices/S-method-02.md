# S-method-02: one specification style from end to end

> Every change states the specification style it is written in, and the style
> holds from end to end.

## Why it matters

The S Loop offers two ways of writing a specification. Style A states
requirements and acceptance criteria (`REQ-XXX`, `AC-001-01`) and suits
behaviour a user sees. Style B states a contract per operation
(`[C-area-NNN]`) and suits libraries, interfaces and command-line surfaces.
Both bind to tests through markers, and the coverage check reads the markers.

A change that states its style is a change whose identifiers the coverage check
can parse and whose reviewers know what shape of statement to expect. Holding
the style from end to end means the identifiers written in Specify are the
ones the tests carry in Ship.

## Without it

Mixed styles inside one file produce identifiers the coverage check cannot read
consistently, so criteria go unbound without anyone noticing. Reviewers argue
about form rather than behaviour. Worse, a surface described as user behaviour
when it is really a contract per operation ends up specified loosely, and the
tests bound to it check the wrong thing.

## How it is measured

On each change the gate checks that the change names Style A or Style B and
that every requirement or contract it writes carries that style's identifier
form. It is read off `SPEC.md` or the files under `specs/`.

Across changes none of the eight measures lists this move as evidence. A style
that slips produces markers pointing at nothing, which the coverage check
catches at release; it would appear in [releases shipped past a failed
check](../measures/releases-past-failed-check.md) only if a team released over
that failure.

Source: [sloop-method](../../../skills/sloop-method/SKILL.md), principle 1.
