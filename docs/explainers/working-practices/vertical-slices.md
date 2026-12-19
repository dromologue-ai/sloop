# Vertical slices

Runs in Specify, where the change crosses more than one layer.

## Why it matters

Tasks are cut so each crosses every layer it needs, from the surface a user
meets to the store. The first task already gives an end-to-end result that can
be run and judged. Each task is the smallest unit that carries its own test
cycle and is worth a reviewer's look on its own, and it names the files it
touches and the interfaces it uses and provides, by exact name and signature,
because whoever builds a task may see only that task.

## Without it

Work is split by layer: all the storage, then all the logic, then all the
interface. Nothing runs end to end until the last task, so the first real
feedback on the design arrives when changing it is most expensive. Tasks wait on
each other, and work in progress grows.

## How it is measured

On each change the practice selection marks it on or off with the signal that
decided. Its gate is [S-specify-05](../practices/S-specify-05.md): every task
names one check and the tasks are ordered by their dependencies.

Across changes [cycle time](../measures/cycle-time.md) and [change lead
time](../measures/change-lead-time.md) both list S-specify-05 as evidence. Small
end-to-end tasks reach production soon after they start and soon after they are
committed.

Source: [sloop-specify](../../../skills/sloop-specify/SKILL.md), the tasks.
