# Obligations discharged

The percentage of selected obligations whose check passed at the release that
carried them. Dimension: assurance. Read against: change lead time.

## Why it matters

An obligation is a duty a change must meet: a security rule, a regulatory
requirement, an architectural constraint, selected from the team's constitution
at Scaffold and codified as a policy check. This measure reads, across
releases, how many of those duties were met when the change shipped. It is the
compliance position stated as a figure that can be reproduced from the
release records, rather than assembled for an audit.

A failed policy check does not stop a release in the S Loop; it produces a
finding with an owner and a due date. This measure shows whether those findings
are being cleared or accumulating.

## Without it

Compliance is a point-in-time exercise. Before an audit, the team assembles
evidence by hand and discovers obligations that have been failing for months.
Between audits nobody knows the position. Policy findings with owners and due
dates are recorded and never counted, so nobody sees that the same ones recur
release after release.

## How it is measured

**Denominator:** one entry per selected obligation per release in the period,
discharged or outstanding. **Numerator:** the discharged ones. **Source:** each
release handover carries one line naming the selected obligations whose policy
check passed and those whose check failed or was not evaluated. Where each
obligation is encoded as a named check in CI, the measures read the checks on
each released commit instead. A team not using the S Loop records the same
with the measures script. **Without
obligations:** a repository that keeps none reads "no source", never zero, and
every other measure is unaffected. **Minimum evidence:** 5 obligations.
**Maximum age:** 7 days.

By hand: for each release in the period, count the selected obligations whose
check passed, add up across releases, divide by the total selected, and
multiply by 100.

The measure counts only the selected set. Obligations excluded at Scaffold
([S-scaffold-03](../practices/S-scaffold-03.md)) are outside it, so a team should
read the size of its exclusions beside this figure.

It is evidence for [S-scaffold-01](../practices/S-scaffold-01.md), obligations
selected from the constitution, and [S-scaffold-05](../practices/S-scaffold-05.md)
and [S-scaffold-06](../practices/S-scaffold-06.md), their checks standing and
running from the first commit. It is read against [change lead
time](change-lead-time.md), so that discharging more obligations is not bought
by slowing every change.

Source: the obligations discharged definition in the [measures
skill](../../../skills/sloop-measures/references/definitions.md).
