# S-specify-06: the review focus lists what no criterion yet exercises

> The input classes and failure modes the specification implies but no
> criterion exercises are listed as the review focus, most likely first, and
> each is given a criterion and a test.

## Why it matters

A specification says what the system must do, not everything it will meet. The
empty field, the duplicate request and the input twice the expected size
arrive whether or not a sentence mentions them. The review focus lists up to
five such inputs or conditions, most likely first, each with the behaviour a
reasonable person would expect, and each becomes a criterion with a test. An
empty review focus states that the check was made and found nothing.

## Without it

The happy path is specified and tested; the rest is discovered by users. The
first production incident is an input everybody could have predicted and nobody
wrote down. With agents generating the code, the gap is larger, because an
agent implements exactly what it was told and nothing else.

## How it is measured

On each change the gate checks that the specification or plan carries a review
focus of up to five inputs or conditions, each with the expected behaviour and
bound to a criterion with its marker, or states that none was found. It is read
off the review focus and the coverage matrix.

Across changes [rework rate](../measures/rework-rate.md) lists this move as
evidence. An input nobody anticipated tends to come back as an unplanned fix
in production, and rework rate counts the deployments made to put such things
right.

Source: [sloop-specify](../../../skills/sloop-specify/SKILL.md), principle 4.
