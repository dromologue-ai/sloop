# S-measures-02: every figure is computed from recorded events

> Every figure is computed from recorded events, never typed in, and cites the
> records behind it.

## Why it matters

A figure nobody can reproduce is not evidence. A cycle time typed into a slide,
or worked out by an agent in a conversation, cannot be checked, and a measure
that cannot be checked is argued with rather than acted on. Every figure is
computed by the measures script from dated events, carries the number of
records it was read from, and names the event file behind it. The agent running
the skill sets the measures up and explains them, and never computes or edits a
figure itself.

## Without it

Dashboards drift from the data. Figures are adjusted for a board pack and the
adjustment is never undone. An agent summarising delivery invents a plausible
number. When somebody asks where a figure came from, nobody can answer, and the
team learns to distrust all the figures, including the accurate ones.

## How it is measured

The gate checks that every reading in the measures file was written by the
script, carries the number of records it was read from, and names the event
file behind it, and that no reading was edited by hand. It is read off the
measures file, its history in version control, and the event files. Because the
file lives in git, a hand edit shows in its history as a commit that is not the
script's.

Source: [sloop-measures](../../../skills/sloop-measures/SKILL.md), principle 1.
