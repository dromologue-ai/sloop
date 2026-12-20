# The ontology builder skills

Six skills for building and keeping an ontology, published by Dromologue at
<https://ontology.dromologue.ai/downloads/> under CC BY 4.0 and carried here
unchanged, so that the S Loop ontology is built, extended and tested with the
same method its publishers use, and so that a team running the loop can model
its own domain the same way.

| Skill | What it does |
|---|---|
| [test-an-ontology](test-an-ontology/SKILL.md) | Checks an ontology project and reports every finding with its place and fix |
| [create-an-ontology](create-an-ontology/SKILL.md) | Builds an ontology from a blank start in seven tasks, in one of five designs |
| [create-an-ontology-from-documents](create-an-ontology-from-documents/SKILL.md) | Draws candidate terms from an organisation's documents, then hands to create-an-ontology |
| [extend-an-ontology](extend-an-ontology/SKILL.md) | Adds to an existing ontology by a declared extension and sets the version the change needs |
| [map-an-ontology-to-data](map-an-ontology-to-data/SKILL.md) | Maps classes and properties to data sources with RML, with provenance and a shape check |
| [create-an-agent-skill](create-an-agent-skill/SKILL.md) | Packages one bounded context and role as a Skill-O skill, with planted refusals |

Never edit these folders by hand. The S Loop always carries the latest
published set: `skills.lock.json` is the publisher's manifest at the last sync,
naming each skill's version and the SHA-256 of every file, and

```sh
python3 tools/ontology_skills.py
```

fetches the latest manifest and the zip of all six, checks every file against
the manifest before it writes anything, and replaces the copy whole. CI fails
when the copy differs from its lock (`--check`) and when a newer set has been
published than the lock names (`--latest`), so the first change after a new
publication carries the sync. In Claude Code the same command runs when a
session starts in this repository.

These skills are not part of the S Loop practice: they carry no S Loop
ontology, and `tools/sloop_ontology.py` leaves them alone. Install them the
same way as the S Loop skills, by copying a folder whole into the skills
directory your agent reads.
