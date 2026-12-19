# Review focus

Runs in Specify, where the change accepts input from a person or another
system.

## Why it matters

With the specification in front of them, after the criteria and before the
tasks, the specifier lists the five inputs or conditions most likely to hurt a
person using the system that no criterion yet exercises, most likely first,
each with the behaviour a reasonable person would expect. Each becomes a
criterion with a test. The empty field, the duplicate request and the oversized
upload arrive whether or not the specification mentions them.

## Without it

The happy path is tested and the rest is found by users. The first incident is
an input everybody could have predicted. An agent building from the
specification implements exactly what it says and handles nothing it does not.

## How it is measured

On each change the practice selection marks it on or off with the signal that
decided. Its gate is [S-specify-06](../practices/S-specify-06.md): a review focus
of up to five inputs or conditions, each bound to a criterion and test, or a
statement that none was found.

Across changes [rework rate](../measures/rework-rate.md) lists S-specify-06 as
evidence. Inputs nobody anticipated come back as unplanned fixes.

Source: [sloop-specify](../../../skills/sloop-specify/SKILL.md), the review
focus.
