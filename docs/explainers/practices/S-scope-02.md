# S-scope-02: the change states what it will not do

> The change states what it will not do.

## Why it matters

The boundary of a change has two halves, and the out half is the one nobody
writes down. Saying plainly what the change excludes sets what the release is
allowed to be judged on, and it gives the requester something specific to
correct before any work starts. It also forces the question of the smallest
change worth making.

## Without it

Scope grows during the build. Everybody holds a slightly different picture of
what is included, and each picture is reasonable. The release is judged against
the largest of them and found wanting, or the build stretches to meet it and
the hypothesis is lost under extra work. Disputes about whether a feature was
"in" are settled by memory and seniority.

## How it is measured

On each change the gate checks that the Scope artefact carries an in and out
boundary and that the out half is not empty. It is read off the Scope artefact.

Across changes none of the eight measures lists this move as evidence. A change
whose boundary was never stated tends to grow, and larger changes lengthen
[cycle time](../measures/cycle-time.md), but that measure cannot separate this
cause from others. The gate is the reading.

Source: [sloop-scope](../../../skills/sloop-scope/SKILL.md), principle 3.
