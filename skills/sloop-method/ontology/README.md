# The S Loop ontology

One ontology for the whole S Loop, at `https://dromologue.ai/ns/sloop#`,
version 1.1.0, under CC BY 4.0. Every S Loop skill carries an identical copy in
its own `ontology/` folder and names it in its `SKILL.md` metadata, so the
skills form one practice in the [Skill-O](https://skill-ontology.ai/) 1.2
sense: skills that share an ontology's address and major version, and so read
each other's records.

It was built with the method of ProntoView's
[build-an-ontology](https://github.com/dromologue-ai/prontoview/tree/main/skills/build-an-ontology)
skill: things found by modelling in colour, placed in a taxonomy of the loop's
own areas, open vocabularies reused term by term, and every rule shown to fail
on a record broken on purpose. The method's archetype ontology is carried in
`imports/archetypes.ttl`, copied unchanged from ProntoView's kit.

This folder is the canonical copy. Edit it here, then run
`python3 tools/sloop_ontology.py`, which writes the skills and their moves into
`ontology.ttl` from each `SKILL.md` and copies the folder into every skill. CI
runs it with `--check` and fails if any copy has drifted.

## What it must answer

1. Which moves does each skill state, and for which step of the loop?
2. For a change: its tier, its specification style, its hypothesis and what
   would show it wrong, the step it is in, and the practices it runs.
3. Which obligations apply to a change, which are selected, which excluded,
   and who accepted each exclusion? Did somebody other than the proposer
   confirm them?
4. Which criteria are bound to a check, and was each check seen red?
5. What verdict did each release record, who reviewed it, and which change did
   it open?
6. Which measures are evidence for which moves, which measure is each read
   against, and what did each read in a period?

## Things

| Thing | Archetype | What it is |
|---|---|---|
| Step | description (blue) | Scope, Scaffold, Specify, Ship; each followed by the next, and Ship by Scope |
| Skill | description (blue) | One S Loop skill, which states moves and governs steps |
| Move | description (blue) | S-skill-NN, a move and its gate, stated by one skill |
| Working practice | description (blue) | A discipline a step carries, such as test first; the spine is always on |
| Change | moment-interval (pink) | One change run through the loop; specialises `prov:Activity` |
| Obligation decision | moment-interval detail (pink) | One applying obligation selected or excluded for a change |
| Release | moment-interval (pink) | One release, its review and its verdict |
| Reading | moment-interval (pink) | One measure read over one period |
| Proposer, Confirmer, Reviewer | role (yellow) | The ways people take part; the records never name who plays them |
| Criterion, Check, Artefact | thing (green) | Kept one by one; an artefact specialises `prov:Entity` |
| Obligation | description (blue) | A duty, OB-NN, read out of the constitution |
| Measure, Event type | description (blue) | The ten measures and the fourteen kinds of dated event they read |

## Taxonomy

| Concept | Broader | Things |
|---|---|---|
| The loop | | Step, Skill, Move, Working practice |
| A change | | Change, Artefact |
| Specification and checks | A change | Criterion, Check |
| Obligations | A change | Obligation, Obligation decision, Proposer, Confirmer |
| Release and verdict | A change | Release, Reviewer |
| Measurement | | Measure, Reading, Event type |

Fixed lists of values are SKOS concept schemes: tiers, specification styles,
obligation decisions, verdicts, artefact kinds, dimensions of delivery, kinds
of measure and reading statuses.

## The rules

The team rules, each at violation severity and each naming the move it comes
from, are in `shapes.ttl`: a change states one tier, one style, a hypothesis
and its kill condition, and is not confirmed by its proposer; a change that
names its practices runs the spine; every criterion is bound to a check; a
check is seen red before it is trusted; an exclusion names who accepted it; a
release names a reviewer and one verdict; a measure names its kind, events,
minimum, maximum age and moves; a time measure names what starts and stops its
clock; a reading names its definition version; and a reading that cannot be
read carries no value. The archetypes' usual rules are attached as warnings.

Each team rule has a record in `examples/invalid/` that breaks it and only it,
marked with `so:breaks`; `examples/valid/` holds a change from Scope to the
verdict that opens the next, and two readings.

## Checks

- `skill-o validate skills --strict`: every skill passes, and the seven form
  one practice.
- `prontoview validate ontology.ttl shapes.ttl examples/valid/*.ttl`: syntax,
  terms, SHACL, header, archetypes, records and round-trip pass.
- ROBOT on the ontology with its import: in the OWL 2 DL profile, and HermiT
  accepts it.

## Open questions

- The roles have no `arc:playedBy`, so the archetype's usual rule warns on
  every role record. That is deliberate: the measures' fifth principle keeps
  names out of the records. A team that wants to name people adds its own
  party class and `arc:playedBy` in its own namespace.
- That a reviewer did not build the change (S-ship-09) needs a comparison
  across records that SHACL Core cannot hold; the rule checks only that a
  reviewer is named.
- The ontology's address should resolve to this folder or a page about it.
