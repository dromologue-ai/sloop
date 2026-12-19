# S-specify-05: criteria are decomposed into tasks, each with its check

> The criteria are decomposed into tasks, each stating the check that will
> confirm it.

## Why it matters

Each task in the decomposition names one check that will confirm it, and the
tasks are ordered by their dependencies. Tasks are cut as vertical slices, each
crossing every layer it needs, so the first task already gives an end-to-end
result that can be run and judged. A task small enough to state its own check is
small enough to review on its own and to finish without waiting on anything
else.

## Without it

Work is split by layer, all the storage then all the logic then all the
interface, so nothing can be run end to end until the last task. Tasks have no
stated check, so "done" means the builder stopped. Large tasks sit in progress
for weeks, and the first real feedback on the design arrives when changing it
is most expensive.

## How it is measured

On each change the gate checks that every task identifies one check, that the
tasks are ordered by their dependencies, and that the plan holds them. It is
read off the decomposition, in the plan or the change record.

Across changes [cycle time](../measures/cycle-time.md) and [change lead
time](../measures/change-lead-time.md) both list this move as evidence. Small
tasks with their own checks move from in progress to production quickly, and
commits from a small task reach production soon after they are written. Change
lead time is read against [rework rate](../measures/rework-rate.md), because lead
time can be cut by shipping changes that then need fixing.

Source: [sloop-specify](../../../skills/sloop-specify/SKILL.md), principle 1.
