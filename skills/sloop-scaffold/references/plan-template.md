# Implementation Plan

> The plan is the HOW. It is a **separate document from the specification**, which
> is the WHAT. Technology, architecture, and sequencing enter here, never in the
> spec. Keeping them apart lets the spec stay stable while the implementation varies.
>
> Changes flow: Principles → Obligations → **Plan (HOW)** → Oracle → Spec (WHAT) → Clarify → Tests → Implementation

## Metadata

- **Feature / Change:** [Name or change-id]
- **Spec reference:** [Link to the REQ-XXX / contracts this plan implements]
- **Created:** [DATE]
- **Tier:** Guided | Standard | Lean
- **S Loop version:** 2.1

---

## Approaches

> The two or three ways of building this that were real options, what each
> costs, which was chosen and why. Where there is one sensible way, say so and
> why the others do not fit. A plan with one option in it has compared nothing.

| Approach | What it costs | Chosen? Why or why not |
|----------|---------------|------------------------|
| [A] | [cost] | [why] |
| [B] | [cost] | [why] |

---

## Global Constraints

> Project-wide requirements every task inherits, one line each, with exact values
> copied from the constitution or the obligations: version floors, naming rules,
> platform limits.

- [constraint, exact value, source]

---

## File Structure

> Which files are created or changed, and what each is responsible for. One clear
> purpose per unit; files that change together live together; follow the
> existing system's patterns.

| File | Create / Modify | Responsible for |
|------|-----------------|-----------------|
| [path] | [C / M] | [one line] |

---

## Technical Approach & Stack

> The first document where technology is identified. State each choice and *why*,
> tie it to a constraint or a principle. A choice with no rationale is a smell.

| Area | Choice | Rationale |
|------|--------|-----------|
| Language / runtime | [e.g. TypeScript / Node 20] | [why] |
| Framework | [e.g. Fastify] | [why] |
| Data store | [e.g. Postgres] | [why] |
| Key libraries | [list] | [why] |

---

## Architecture

> Components, boundaries, and data flow. Must obey the architecture principles.

```
[ASCII diagram: components and their relationships / data flow]
```

- **Module boundaries:** [how responsibilities are split]
- **Data flow:** [how data moves through the system]
- **State / source of truth:** [where state lives]

---

## Data Model
*(where relevant)*

- **Entities:** [entity → fields, types]
- **Relationships:** [how entities relate]
- **Schema / migration notes:** [if applicable]

---

## Contracts / Interfaces
*(where relevant, APIs, function signatures, protocol details)*

- [Operation → inputs, outputs, error conditions]
- For Style B specs, the plan's contracts should line up with the spec's `[C-area-NNN]` markers.

---

## Task Breakdown (Sequencing)

> Ordered, dependency-aware. In **Guided**, make this an explicit numbered list the
> implementation phase works through. In **Lean**, a few lines or omit for a small delta.

1. [ ] [Task], confirmed by: [the one check that goes green], depends on: [none | task #]
2. [ ] [Task], confirmed by: [check], depends on: [#1]
3. [ ] [Task], confirmed by: [check]

---

## The Oracle

> Every check the change will be judged by, stood up before the behaviour is
> specified. For each check, list every kind of input it reads and the defect
> planted in each, and record that it went red. One planted defect for the whole
> check shows only that the check can fail on the input the builder thought of.
> A gate with a floor names the kind of run that enforces it, and its threshold
> was measured there. The reviewer at Ship checks this list against what each
> check actually reads.

| Check | Input it reads | Defect planted | Went red (date, output) | Threshold, measured on |
|-------|----------------|----------------|-------------------------|------------------------|
| [check] | [input 1, e.g. the style sheet] | [defect] | [ ] | [none] |
| [check] | [input 2, e.g. the page's script] | [defect] | [ ] | [none] |

---

## Constitution Check (GATE)

> Must pass before implementation begins. Re-check after any material design change.
> An unjustified violation of a **non-negotiable (MUST)** principle blocks the plan,
> adjust the plan, not the principle.

| Principle domain | Compliant? | If not: justification & remediation |
|------------------|-----------|-------------------------------------|
| Architecture | ✅ / ⚠️ / ❌ | [violation + why justified, or how it will be fixed] |
| Development | ✅ / ⚠️ / ❌ | [...] |
| Security | ✅ / ⚠️ / ❌ | [...] |

**Gate status:** PASS | PASS-WITH-JUSTIFICATION | BLOCKED

---

## Self-Review (dated)

> Read the Scope artefact again with fresh eyes. Fix in place what you find.

- [ ] Every part of the Scope artefact has a task
- [ ] No line decides nothing ("to be decided", "handle edge cases"), and no step
      carries a body the signature and the test already determine
- [ ] Every name and signature is the same in every task that uses it
- [ ] The plan is in proportion to the change, not longer than the code it describes
- **Reviewed on:** [DATE]

---

## Risks & Open Questions

- [Risk / unknown the plan can't yet resolve, and how it will be closed]

---

## See Also

- `SPEC.md`, the specification this plan implements, the file you write beside this one
- `specs/constitution.md`, the constitution this plan is checked against
- `specs/principles-architecture.md`, `specs/principles-development.md` and
  `specs/principles-security.md`, where the constitution keeps its principles
  in three documents
