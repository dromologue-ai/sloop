# Release handover: <change>

The release record is this dated handover document, kept at the path specified in
the plan. Identify the change, release or version, date and deployed artefact
or deployment evidence. Record the agreed signal, its collection location and
the evidence used to read the outcome.

## The release, shown real

Fill both before recording the `release` step, and link both in it. A pull
request with auto-merge on is not merged, a closed one cancels its merge, and a
release job still running has published nothing.

| | Value | Seen on |
|---|---|---|
| Merge commit on the default branch | `<full sha>` | `<date, and the command or page that showed it>` |
| Published release or deployment | `<version tag and release URL, or deployment id>` | `<date, and where it was seen>` |
| Cut by | `<the pipeline job and its run>` | never by hand from a machine or an agent session |

A change with no version of its own records the merge commit and the pull
request here, writes "none; counts towards `<next version>`" in the second row,
and records `release` at the merge commit, linking the pull request.

Where the measures read deployments from the release handovers, put this line
in the record, filled in, so the release is counted as a production deployment:

```markdown
<!-- sloop-release: {"release": "<version>", "at": "<ISO 8601 time, UTC>", "sha": "<commit deployed>", "environment": "production", "unplanned": false, "checks": "<passed or failed>"} -->
<!-- sloop-obligations: {"release": "<version>", "discharged": ["<OB id>"], "outstanding": ["<OB id>"]} -->
```

Set `"unplanned": true` when the release was made to fix or undo something in
production, so rework rate counts it. Set `"checks"` to `"failed"` when the
release went out with any required check on the deployed commit not passed; a
release shipped past a failed check is counted, never hidden. The
Where the measures read versions or customer releases from the handovers, add
a line like the release line with `"stage": "version"` or `"stage":
"customer"`, timed when the version was released or the release reached
customers. The `sloop-obligations` line lists the selected obligations this release
discharged and those still outstanding, from the obligations file; leave it out
when the plan selected none.

Record the dated outcome and its evidence here: what the release settled, and
what it changes about the next change. Do not invent an outcome where the identified signal supplies no evidence.

## Delivery artefacts

The bundle is a versioned package or indexed collection another pod can
retrieve and use. Each row below needs an artefact or an accessible versioned
reference. A required artefact that is missing remains marked missing, and
S-ship-06 is incomplete.

| Artefact | Contents | Versioned location |
|---|---|---|
| Specification | Scoped delta and its criteria | <location> |
| Plan | Delivery steps, obligations selection and run instructions | <location> |
| Coverage matrix | Criteria linked to checks | <location> |
| Evals or tests | Checks, dependencies, run instructions and dated results | <location> |
| Cost profile | Measured values and their basis; estimates and missing measurements identified | <location> |
| Guardrails | Applicable controls and unresolved findings | <location> |
| Observability | Agreed signal, collection location and reading instructions | <location> |
| Manifest | Change/version, artefact locations and contract clauses or requirement identifiers | <location> |

## Review

The reviewer, who did not build the change, and what they were given: the
specification, the plan and the range of commits, not the builder's working
notes (S-ship-09).

| Finding | Severity | Fixed, or checked and wrong, with the evidence |
|---|---|---|
| <finding> | <highest / middle / lowest> | <fix and where, or the test or code that shows it is wrong> |

## Evidence behind each claim

Every claim in this record that something passes, is fixed or is done, with the
command that shows it and its output, run after the last change it covers
(S-ship-10). A claim with no row here is not made.

| Claim | Command | Output, and when it ran |
|---|---|---|
| <claim> | <command> | <result, date> |

## Calls made during implementation

Each decision taken without stopping for a person: what was decided, why, and
what it costs if it is wrong.

| Call | Why | What it costs if it is wrong |
|---|---|---|
| <decision> | <reason> | <cost> |

Use the project's actual commands throughout.
