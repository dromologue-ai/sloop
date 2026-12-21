# Explainers: the practices and measures of the S Loop

Each page here explains one practice or one measure for a reader who has not
read the skills: why it matters, what happens to a team that does without it,
and how it is measured. The skills under [`skills/`](../../skills/) remain the
authority. Where a page and a skill disagree, the skill is right and the page is
out of date.

Every practice is measured in two ways. On each change, its gate is a record
check that passes or fails, read off a named artefact such as the Scope
artefact, the plan or the release record. Across many changes, some practices
are also read by one or more of the ten delivery measures, whose definitions
list the practices whose lapse they would show. Where no measure lists a
practice, the page says so, and the gate is the only reading.

## The practices

The numbered practices are the moves each skill states, identified
`S-<skill>-NN`. Each has a gate and the artefact it is read off.

| Practice | In short | Measures that list it |
|---|---|---|
| [S-method-01](practices/S-method-01.md) | The tier is stated before Scope runs | none |
| [S-method-02](practices/S-method-02.md) | One specification style from end to end | none |
| [S-method-03](practices/S-method-03.md) | Identifiers are never renumbered | none |
| [S-method-04](practices/S-method-04.md) | Every change is a delta against the living specification | none |
| [S-method-05](practices/S-method-05.md) | One change in flight, starting in the specification | cycle time, time to version, change lead time, deployment frequency |
| [S-method-06](practices/S-method-06.md) | The verdict is written as the next Scope | deployment frequency, time to customer |
| [S-method-07](practices/S-method-07.md) | A change to a skill runs the same loop | none |
| [S-method-08](practices/S-method-08.md) | Each step runs its working disciplines, on the record | none |
| [S-scope-01](practices/S-scope-01.md) | A hypothesis that can be shown wrong | none |
| [S-scope-02](practices/S-scope-02.md) | The change states what it will not do | none |
| [S-scope-03](practices/S-scope-03.md) | Every constraint cites the principle that holds it | none |
| [S-scope-04](practices/S-scope-04.md) | A non-negotiable moves the hypothesis, or is amended in the open | none |
| [S-scope-05](practices/S-scope-05.md) | Read before you ask, and play the hypothesis back | none |
| [S-practices-01](practices/S-practices-01.md) | Scope infers the practice selection from signals | none |
| [S-practices-02](practices/S-practices-02.md) | The spine is on in every selection | none |
| [S-practices-03](practices/S-practices-03.md) | The selection is validated by somebody who did not infer it | none |
| [S-practices-04](practices/S-practices-04.md) | A practice found later is added in the open | none |
| [S-scaffold-01](practices/S-scaffold-01.md) | Obligations are selected from the constitution | obligations discharged |
| [S-scaffold-02](practices/S-scaffold-02.md) | Obligations proposed by the builders, confirmed by somebody else | none |
| [S-scaffold-03](practices/S-scaffold-03.md) | Every exclusion carries a name and a review date | none |
| [S-scaffold-04](practices/S-scaffold-04.md) | The plan is checked against the constitution first | none |
| [S-scaffold-05](practices/S-scaffold-05.md) | The oracle stands first, and every check is seen to fail | obligations discharged |
| [S-scaffold-06](practices/S-scaffold-06.md) | Obligation checks run from the first commit and may fail | obligations discharged |
| [S-scaffold-07](practices/S-scaffold-07.md) | The team lead says which lapsed practices they will improve | none |
| [S-scaffold-08](practices/S-scaffold-08.md) | Approaches compared, and the plan reviewed by its author | none |
| [S-specify-01](practices/S-specify-01.md) | Requirements state observable behaviour, with their own criteria | none |
| [S-specify-02](practices/S-specify-02.md) | Conditional behaviour is written as Given, When, Then | none |
| [S-specify-03](practices/S-specify-03.md) | The specification is read for the six smells | none |
| [S-specify-04](practices/S-specify-04.md) | Every criterion is bound to a check by marker | none |
| [S-specify-05](practices/S-specify-05.md) | Criteria are decomposed into tasks, each with its check | cycle time, change lead time |
| [S-specify-06](practices/S-specify-06.md) | The review focus lists what no criterion yet exercises | rework rate |
| [S-ship-01](practices/S-ship-01.md) | Unspecified behaviour is added as a delta or removed | none |
| [S-ship-02](practices/S-ship-02.md) | The enforced layer runs before release | change failure rate, rework rate, releases shipped past a failed check |
| [S-ship-03](practices/S-ship-03.md) | The advisory pass reports and blocks nothing | none |
| [S-ship-04](practices/S-ship-04.md) | The release is instrumented before it goes | failed deployment recovery time, time to customer |
| [S-ship-05](practices/S-ship-05.md) | The verdict is recorded and written as the next Scope | none |
| [S-ship-06](practices/S-ship-06.md) | What is filed is a complete bundle | time to version |
| [S-ship-07](practices/S-ship-07.md) | Every behaviour is written after a test seen to fail | change failure rate |
| [S-ship-08](practices/S-ship-08.md) | Root cause before the fix | rework rate, failed deployment recovery time |
| [S-ship-09](practices/S-ship-09.md) | Reviewed by somebody who did not build it | change failure rate |
| [S-ship-10](practices/S-ship-10.md) | No claim of done without fresh output | releases shipped past a failed check |
| [S-measures-01](practices/S-measures-01.md) | Every measure has a written, versioned definition | applies to the measures |
| [S-measures-02](practices/S-measures-02.md) | Every figure is computed from recorded events | applies to the measures |
| [S-measures-03](practices/S-measures-03.md) | A measure reports and blocks nothing | applies to the measures |
| [S-measures-04](practices/S-measures-04.md) | A changed definition raises its version and recomputes the history | applies to the measures |
| [S-measures-05](practices/S-measures-05.md) | Too little evidence reports that it cannot be read | applies to the measures |
| [S-measures-06](practices/S-measures-06.md) | Each reading is taken into the next change to the way of working | applies to the measures |

## The working practices

The working practices are how the work inside each step is done. Three of them,
evidence before claims, test first and root cause before the fix, are the
spine and run on every change. The rest are switched on, reduced or off for
each change from signals Scope reads, and the choice is validated at Scaffold
([S-practices-01](practices/S-practices-01.md) to
[S-practices-04](practices/S-practices-04.md)).

S Loop does not write out the practices that
[superpowers](https://github.com/obra/superpowers) already runs: it wraps
superpowers at its latest release, and the skill named below is the
explanation. The four practices that are S Loop's own have a page here.

| Working practice | Step | Runs | Explained by |
|---|---|---|---|
| Evidence before claims | every step | always | [`verification-before-completion`](https://github.com/obra/superpowers/tree/main/skills/verification-before-completion) |
| Test first | Ship | always, for any behaviour | [`test-driven-development`](https://github.com/obra/superpowers/tree/main/skills/test-driven-development) |
| Root cause before the fix | Ship | always, for any failure met | [`systematic-debugging`](https://github.com/obra/superpowers/tree/main/skills/systematic-debugging) |
| The conversation before the hypothesis | Scope | in full, or reduced to one playback | [`brainstorming`](https://github.com/obra/superpowers/tree/main/skills/brainstorming) |
| Approaches compared | Scaffold | where more than one way is plausible | [`brainstorming`](https://github.com/obra/superpowers/tree/main/skills/brainstorming), [`writing-plans`](https://github.com/obra/superpowers/tree/main/skills/writing-plans) |
| Second reader of the plan | Scaffold | where a wrong plan is costly | [`requesting-code-review`](https://github.com/obra/superpowers/tree/main/skills/requesting-code-review) |
| Questions one at a time | Specify | whenever Clarify runs | [S Loop](working-practices/questions-one-at-a-time.md) |
| Vertical slices | Specify | where the change crosses layers | [S Loop](working-practices/vertical-slices.md) |
| Review focus | Specify | where the change accepts input | [S Loop](working-practices/review-focus.md) |
| Calls recorded, not stalls | Ship | where the work runs unattended | [S Loop](working-practices/calls-recorded-not-stalls.md) |
| Fresh context, and starting again | Ship | where an agent builds | [`subagent-driven-development`](https://github.com/obra/superpowers/tree/main/skills/subagent-driven-development) |
| Review by somebody who did not build it | Ship | always, before release | [`requesting-code-review`](https://github.com/obra/superpowers/tree/main/skills/requesting-code-review), [`receiving-code-review`](https://github.com/obra/superpowers/tree/main/skills/receiving-code-review) |

## The measures

The measures read how well delivery runs across many changes, from records the
team already keeps. Each is computed by a script from dated events, never
typed in, and compared with the team's own history, never with an industry
tier. The S Loop ontology, written to the
[Skill-O](https://skill-ontology.ai/) open standard and carried by every skill,
gives each measure a dimension and the measure it is read against, so that none
is improved at another's cost.

| Measure | Reads | Dimension | Read against |
|---|---|---|---|
| [Cycle time](measures/cycle-time.md) | days from work started to production | throughput | change failure rate |
| [Time to version](measures/time-to-version.md) | hours from commit to a released version | throughput | releases shipped past a failed check |
| [Change lead time](measures/change-lead-time.md) | hours from commit to production with full CI passed | throughput | rework rate |
| [Time to customer](measures/time-to-customer.md) | hours from commit to a release to customers | throughput | change failure rate |
| [Deployment frequency](measures/deployment-frequency.md) | production deployments per sprint | throughput | change failure rate |
| [Failed deployment recovery time](measures/failed-deployment-recovery-time.md) | hours from a failed deployment to its recovery | throughput | change failure rate |
| [Change failure rate](measures/change-failure-rate.md) | share of deployments that failed | instability | |
| [Rework rate](measures/rework-rate.md) | share of deployments that were unplanned | instability | |
| [Releases shipped past a failed check](measures/releases-past-failed-check.md) | share of deployments whose commit had a failed check | assurance | deployment frequency |
| [Obligations discharged](measures/obligations-discharged.md) | share of selected obligations whose check passed at release | assurance | change lead time |

Fourteen of the forty-one practices that govern a change are listed by a
measure; the six measures practices govern the measures themselves. The
measures read the flow and stability of delivery, so the practices about the
reasoning inside one change, such as a hypothesis that can be shown wrong, are
read only at their gates.
