#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright 2026 dromologue.ai
"""Keep the S Loop ontology in step with the skills, and in every skill.

The canonical ontology is in the repository's top-level `ontology/` folder.
This script writes the skills and their moves into its generated region,
read from each skill's SKILL.md, then copies the folder into every skill's
`ontology/`, so that every S Loop skill carries the same ontology and the
skills form one Skill-O practice.

    python3 tools/sloop_ontology.py           # regenerate and copy
    python3 tools/sloop_ontology.py --check   # fail if anything is out of step

Standard library only.
"""

from __future__ import annotations

import argparse
import filecmp
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CANONICAL = ROOT / "ontology"
SKILLS = ROOT / "skills"
BEGIN, END = "# BEGIN GENERATED\n", "# END GENERATED\n"
IRI = "https://dromologue.ai/ns/sloop#"

# Which steps of the loop each skill states the moves of. The method skill
# governs the whole loop; the practices skill runs at Scope and Scaffold; the
# measures skills run beside the steps.
GOVERNS = {
    "sloop-method": ["Scope", "Scaffold", "Specify", "Ship"],
    "sloop-scope": ["Scope"],
    "sloop-scaffold": ["Scaffold"],
    "sloop-specify": ["Specify"],
    "sloop-ship": ["Ship"],
    "sloop-practices": ["Scope", "Scaffold"],
}

MOVE = re.compile(r"^\*\*(S-[a-z]+-[0-9]{2})\.\s+(.*?)\*\*", re.S | re.M)


def front(text: str) -> dict[str, str]:
    head = text.split("\n---", 1)[0]
    found = {}
    for key in ("name", "version", "ontology", "ontology-version"):
        match = re.search(rf"^\s*{key}:\s*\"?([^\"\n]+)\"?\s*$", head, re.M)
        if match:
            found[key] = match.group(1).strip()
    return found


def literal(text: str) -> str:
    text = " ".join(text.split())
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def skills() -> list[Path]:
    return sorted(p.parent for p in SKILLS.glob("*/SKILL.md"))


def generated() -> str:
    lines = []
    for folder in skills():
        text = (folder / "SKILL.md").read_text(encoding="utf-8")
        name = front(text)["name"]
        lines.append(f"sloop:{name} a sloop:Skill ; arc:typeName \"skill\" ;")
        lines.append(f"    rdfs:label {literal(name)} ; sloop:skillName {literal(name)}"
                     + (" ;" if name in GOVERNS else " ."))
        if name in GOVERNS:
            lines.append("    sloop:governs " + " , ".join(f"sloop:{s}" for s in GOVERNS[name]) + " .")
        for ident, statement in MOVE.findall(text):
            lines.append(f"sloop:{ident} a sloop:Move ; arc:typeName \"move\" ; sloop:moveId {literal(ident)} ; sloop:statedBy sloop:{name} ;")
            lines.append(f"    rdfs:label {literal(statement)} .")
        lines.append("")
    return "".join(line + "\n" for line in lines)


def regenerate() -> str:
    path = CANONICAL / "ontology.ttl"
    text = path.read_text(encoding="utf-8")
    before, rest = text.split(BEGIN, 1)
    _, after = rest.split(END, 1)
    return before + BEGIN + generated() + END + after


def problems() -> list[str]:
    found = []
    if regenerate() != (CANONICAL / "ontology.ttl").read_text(encoding="utf-8"):
        found.append("ontology/ontology.ttl: the skills or moves have changed; run tools/sloop_ontology.py")
    version = re.search(r'owl:versionInfo "([^"]+)"', (CANONICAL / "ontology.ttl").read_text(encoding="utf-8")).group(1)
    for folder in skills():
        meta = front((folder / "SKILL.md").read_text(encoding="utf-8"))
        if meta.get("ontology") != IRI or meta.get("ontology-version") != version:
            found.append(f"{folder.name}/SKILL.md: metadata must name ontology \"{IRI}\" version \"{version}\"")
        copy = folder / "ontology"
        compare = filecmp.dircmp(CANONICAL, copy) if copy.is_dir() else None
        if compare is None or differs(compare):
            found.append(f"{folder.name}/ontology/ differs from ontology/; run tools/sloop_ontology.py")
    return found


def differs(compare: filecmp.dircmp) -> bool:
    if compare.left_only or compare.right_only or compare.funny_files:
        return True
    _, mismatch, errors = filecmp.cmpfiles(compare.left, compare.right, compare.common_files, shallow=False)
    return bool(mismatch or errors) or any(differs(sub) for sub in compare.subdirs.values())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--check", action="store_true", help="report what is out of step and change nothing")
    args = parser.parse_args()
    if args.check:
        found = problems()
        for problem in found:
            print(problem, file=sys.stderr)
        print("The ontology is in step with every skill." if not found else f"{len(found)} problems.")
        return 1 if found else 0
    (CANONICAL / "ontology.ttl").write_text(regenerate(), encoding="utf-8")
    for folder in skills():
        target = folder / "ontology"
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(CANONICAL, target)
    print(f"Wrote the ontology into {len(skills())} skills.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
