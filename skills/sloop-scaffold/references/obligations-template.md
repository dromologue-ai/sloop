# Obligations: `<feature or change name>`

*Produced in Scaffold, before the plan and before the oracle. Fixed at the close of
Scaffold. See the method skill at [`../../sloop-method/SKILL.md`](../../sloop-method/SKILL.md).*

## Confirmation

| | Name | Role | Date |
|---|---|---|---|
| Proposed by | | the pod building the change | |
| Confirmed by | | accountable for the obligations, not the build | |

**Difference between proposed and confirmed:** `<what the confirmer added, removed or
tightened, or "none">`. Record this even when it is none. A set the builder both
proposes and confirms is self-marking, and the difference is the most informative
line in this file.

## The applying set (the denominator)

Every obligation that bears on this change, whether or not it is selected for checking. This is not
chosen; it is enumerated from the constitution. Where the organisation keeps an
obligations register, this section cites it rather than restating it.

| ID | Obligation | Source and clause | In force on | To be met by | Applies because |
|---|---|---|---|---|---|
| | | | | | |

## The selected set (the checks fixed for this change)

The subset whose checks run at release. A failed or unevaluated policy check
does not itself stop release; Ship records its finding with an owner and due
date. Each entry states the
constitution's principle it comes from, the codified rule a policy engine
evaluates, the inputs the rule reads, and the marker that binds the check
back to this file.

| ID | Obligation | Principle | Codified rule | Evidence it reads | Threshold, and the run it was measured on | Marker | Seeded violation goes red |
|---|---|---|---|---|---|---|---|
| | | | `<name>.rego` | | `<value>, measured on <default branch / pull request / release>, <date>`, or none | `// OBLIGATION: <ID>` | ☐ |

A check with a floor or a baseline, such as a scanner's minimum score, takes
it from the kind of run that enforces it: a floor read from a pull request and
enforced on the default branch can fail there on the same code, because a
scanner may score some checks differently on each. Write the value, the kind
of run it was measured on and the date, and raise it only from a measured
result on that kind of run.

An obligation whose seeded violation the harness does not notice has not been
encoded, only listed. The Scaffold gate is not passed until every row is ticked:
for a codified policy the seeded violations are the test inputs kept beside its
rule, and the engine turns each red. This file's selected set is the set fixed,
and the handover records the policy tests' results at every release.

## The exclusions (applying, outside the selected set)

Every obligation in the applying set that is *not* in the selected set. Selection
narrows the fixed check set; it never removes an applying duty. An exclusion with no
name against it is not a decision, it is an omission.

| ID | Obligation | Why excluded | Accepted by | Review date |
|---|---|---|---|---|
| | | | | |

## Additions after the freeze

The set is fixed at the close of Scaffold. Obligations arriving later are recorded
here with the date they arrived and reported as additions. They are never folded back
into the selected set above, because a set revised whenever it is inconvenient cannot
be missed, and a target that cannot be missed measures nothing.

| ID | Obligation | Arrived | Source of the change | Checked this iteration? |
|---|---|---|---|---|
| | | | | |
