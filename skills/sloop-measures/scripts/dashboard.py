#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright 2026 dromologue.ai
"""Write the measures dashboard: one self-contained HTML page read from a
repository's own measures folder.

    python3 dashboard.py MEASURES_DIR OUT.html
    measures.py [--branch measures] dashboard --out OUT.html

The page follows references/dashboard.md. It needs no server, script or
network: every chart is inline SVG with a table beside it that says the same
in text, so it can be opened from disk, attached to a release or published as
a static page. Every figure is read from measures/measures.json and the event
files exactly as the collector wrote them; the page works out only the stage
counts, the runs and the gaps between stop points, and says so.

Python 3.10 or later, standard library only.
"""

from __future__ import annotations

import html
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

MEASURE_ORDER = [
    ("Throughput", ["cycle-time", "change-lead-time", "time-to-version", "time-to-customer",
                    "deployment-frequency", "failed-deployment-recovery-time"]),
    ("Instability", ["change-failure-rate", "rework-rate"]),
    ("Assurance", ["releases-past-failed-check", "obligations-discharged"]),
]
BETTER = {
    "cycle-time": "down", "change-lead-time": "down", "time-to-version": "down", "time-to-customer": "down",
    "deployment-frequency": "up", "failed-deployment-recovery-time": "down", "change-failure-rate": "down",
    "rework-rate": "down", "releases-past-failed-check": "down", "obligations-discharged": "up",
}
READ_AGAINST = {
    "cycle-time": "change-failure-rate", "change-lead-time": "rework-rate",
    "time-to-version": "releases-past-failed-check", "time-to-customer": "change-failure-rate",
    "deployment-frequency": "change-failure-rate", "failed-deployment-recovery-time": "change-failure-rate",
    "change-failure-rate": "deployment-frequency", "rework-rate": "change-lead-time",
    "releases-past-failed-check": "deployment-frequency", "obligations-discharged": "change-lead-time",
}
STATUS_WORDS = {
    "insufficient_evidence": "Not enough evidence",
    "no_source": "No source set up",
    "source_failed": "Its source failed at the last collection",
    "stale": "Stale",
}
STAGES = [
    ("stories", "Stories", "work items started", lambda e: e["type"] == "work_item.started"),
    ("development", "Development", "commits shipped", lambda e: e["type"] == "change.committed" and not e.get("kind")),
    ("production", "Production", "deployments", lambda e: e["type"] == "deployment.succeeded"),
    ("version", "Version", "versions released", lambda e: e["type"] == "version.released"),
    ("customer", "Customer", "releases to customers", lambda e: e["type"] == "customer.released"),
]
LOOP_STEPS = ("scope", "scaffold", "specify", "build", "review", "release", "verdict")
MONTHS_FOR_MONTHLY = 3


def esc(value: Any) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def fmt(value: Any) -> str:
    if value is None:
        return "–"
    if isinstance(value, float):
        return f"{value:,.2f}".rstrip("0").rstrip(".") if value != int(value) else f"{int(value):,}"
    return f"{value:,}" if isinstance(value, int) else str(value)


def parse_time(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def load(folder: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    document = json.loads((folder / "measures.json").read_text(encoding="utf-8"))
    events = []
    for path in sorted((folder / "events").glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                events.append(json.loads(line))
    return document, events


def grain(document: dict[str, Any]) -> str:
    """Months once the record holds three of them, ISO weeks until then."""
    months = {r["period"] for r in document["readings"] if len(r["period"]) == 7 and r["period"][4] == "-"}
    return "month" if len(months) >= MONTHS_FOR_MONTHLY else "week"


def is_grain(period: str, unit: str) -> bool:
    return ("-W" in period) if unit == "week" else (len(period) == 7 and period[4] == "-" and "-W" not in period)


def period_of(at: str, unit: str) -> str:
    moment = parse_time(at)
    if unit == "month":
        return at[:7]
    year, week, _ = moment.isocalendar()
    return f"{year}-W{week:02d}"


def period_label(period: str) -> str:
    if len(period) == 10:
        return datetime.strptime(period, "%Y-%m-%d").strftime("%-d %b")
    if "-W" in period:
        year, week = period.split("-W")
        monday = datetime.fromisocalendar(int(year), int(week), 1)
        return monday.strftime("%-d %b")
    return datetime.strptime(period + "-01", "%Y-%m-%d").strftime("%b %Y")


# --------------------------------------------------------------------------
# Charts. Each is inline SVG, drawn for a fixed box and scaled by the page.

W, H = 320, 110
PAD_L, PAD_R, PAD_T, PAD_B = 34, 8, 8, 20


def line_chart(points: list[dict[str, Any]], label: str, p85: bool = False) -> str:
    """A value line with gaps where a period has no reading, an open marker
    on the baseline for each such period, and the evidence count as faint
    bars, so a trend shows even while the value cannot be read."""
    if not points:
        return ""
    values = [p["value"] for p in points if p["value"] is not None]
    values += [p["p85"] for p in points if p85 and p.get("p85") is not None]
    top = max(values) * 1.1 if values and max(values) > 0 else 1.0
    most = max((p["n"] for p in points), default=0) or 1
    step = (W - PAD_L - PAD_R) / max(len(points) - 1, 1)
    xs = [PAD_L + (i * step if len(points) > 1 else (W - PAD_L - PAD_R) / 2) for i in range(len(points))]

    def y(v: float) -> float:
        return H - PAD_B - (H - PAD_T - PAD_B) * (v / top)

    parts = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(label)}" class="chart">']
    for tick in (0, top / 2, top):
        parts.append(f'<line x1="{PAD_L}" x2="{W - PAD_R}" y1="{y(tick):.1f}" y2="{y(tick):.1f}" class="grid"/>')
        parts.append(f'<text x="{PAD_L - 4}" y="{y(tick):.1f}" dy="0.32em" text-anchor="end">{esc(tick_label(tick))}</text>')
    bar = max(2.0, min(14.0, step * 0.5))
    for x, p in zip(xs, points):
        h = (H - PAD_T - PAD_B) * 0.35 * (p["n"] / most)
        parts.append(f'<rect x="{x - bar / 2:.1f}" y="{H - PAD_B - h:.1f}" width="{bar:.1f}" height="{h:.1f}" class="n"/>')
    series = [("value", "line")] + ([("p85", "p85")] if p85 else [])
    for key, cls in series:
        run: list[str] = []
        for x, p in zip(xs, points):
            v = p.get(key)
            if v is None:
                if len(run) > 1:
                    parts.append(f'<polyline points="{" ".join(run)}" class="{cls}"/>')
                run = []
                continue
            run.append(f"{x:.1f},{y(v):.1f}")
        if len(run) > 1:
            parts.append(f'<polyline points="{" ".join(run)}" class="{cls}"/>')
    for x, p in zip(xs, points):
        if p["value"] is None:
            parts.append(f'<circle cx="{x:.1f}" cy="{H - PAD_B:.1f}" r="3.5" class="gap"/>')
        else:
            parts.append(f'<circle cx="{x:.1f}" cy="{y(p["value"]):.1f}" r="3" class="dot"/>')
    for i in sorted({0, len(points) // 2, len(points) - 1}):
        parts.append(f'<text x="{xs[i]:.1f}" y="{H - 5}" text-anchor="middle">{esc(period_label(points[i]["period"]))}</text>')
    parts.append("</svg>")
    return "".join(parts)


def tick_label(value: float) -> str:
    """An axis label with two significant figures, so small times do not all read 0."""
    return "0" if value == 0 else f"{value:.2g}" if value < 10 else f"{value:,.0f}"


def bar_chart(points: list[tuple[str, int]], label: str) -> str:
    """Counts by period, drawn narrower than a line chart so it fits a stage card."""
    return _bars(points, label)


def _bars(points: list[tuple[str, int]], label: str) -> str:
    if not points:
        return ""
    top = max(c for _, c in points) or 1
    W = 200  # noqa: N806 - the narrower box of a stage card
    step = (W - PAD_L - PAD_R) / len(points)
    parts = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(label)}" class="chart">']
    parts.append(f'<line x1="{PAD_L}" x2="{W - PAD_R}" y1="{H - PAD_B}" y2="{H - PAD_B}" class="grid"/>')
    parts.append(f'<text x="{PAD_L - 4}" y="{PAD_T}" dy="0.32em" text-anchor="end">{esc(fmt(top))}</text>')
    for i, (_, count) in enumerate(points):
        h = (H - PAD_T - PAD_B) * count / top
        parts.append(f'<rect x="{PAD_L + i * step + step * 0.15:.1f}" y="{H - PAD_B - h:.1f}" '
                     f'width="{step * 0.7:.1f}" height="{h:.1f}" class="bar"/>')
    for i in sorted({0, len(points) - 1}):
        parts.append(f'<text x="{PAD_L + i * step + step / 2:.1f}" y="{H - 5}" text-anchor="middle">'
                     f'{esc(period_label(points[i][0]))}</text>')
    parts.append("</svg>")
    return "".join(parts)


def table(head: list[str], rows: list[list[Any]], caption: str = "") -> str:
    out = ['<table>']
    if caption:
        out.append(f"<caption>{esc(caption)}</caption>")
    out.append("<thead><tr>" + "".join(f'<th scope="col">{esc(h)}</th>' for h in head) + "</tr></thead><tbody>")
    for row in rows:
        out.append("<tr>" + "".join(f"<td>{esc(fmt(c))}</td>" for c in row) + "</tr>")
    out.append("</tbody></table>")
    return "".join(out)


def as_text(caption: str, table_html: str) -> str:
    return f"<details><summary>{esc(caption)}</summary>{table_html}</details>"


# --------------------------------------------------------------------------
# The page


def periods_for(document: dict[str, Any], unit: str) -> list[str]:
    return sorted({r["period"] for r in document["readings"] if is_grain(r["period"], unit)})


def readings_of(document: dict[str, Any]) -> dict[tuple[str, str], dict[str, Any]]:
    return {(r["measure"], r["period"]): r for r in document["readings"]}


def measure_card(definition: dict[str, Any], readings: dict, periods: list[str], unit: str) -> str:
    mid = definition["id"]
    r30 = readings.get((mid, "rolling-30d"), {})
    r90 = readings.get((mid, "rolling-90d"), {})
    shown = definition["unit"].replace("deployments per week", "per week").replace("percent", "%")
    out = [f'<article class="card" id="m-{esc(mid)}"><h4>{esc(definition["label"])}</h4>']
    out.append(f'<p class="muted">{esc(definition["description"])}</p>')
    if r30.get("status") == "ok":
        out.append(f'<p class="value">{esc(fmt(r30["value"]))}<span class="unit"> {esc(shown)} · last 30 days · n {esc(r30["n"])}</span></p>')
        if r90.get("status") == "ok":
            change = round(r30["value"] - r90["value"], 2)
            better = None if change == 0 else (change < 0) == (BETTER[mid] == "down")
            cls = "flat" if better is None else ("good" if better else "bad")
            sign = "+" if change > 0 else ("−" if change < 0 else "±")
            out.append(f'<p class="{cls}">{sign}{esc(fmt(abs(change)))} against the 90-day reading of {esc(fmt(r90["value"]))}</p>')
        else:
            out.append('<p class="flat">No 90-day reading to compare</p>')
    else:
        status = r30.get("status", "no_source")
        out.append(f'<p class="value">–</p><p class="warn">{esc(STATUS_WORDS.get(status, status))} in the last 30 days (n {esc(r30.get("n", 0))})</p>')
    rows = [readings.get((mid, p)) for p in periods]
    points = [{"period": p, "value": r["value"] if r and r["status"] == "ok" else None,
               "p85": (r.get("aggregates") or {}).get("p85") if r and r["status"] == "ok" else None,
               "n": r["n"] if r else 0, "status": r["status"] if r else "no_source"}
              for p, r in zip(periods, rows)]
    if all(p["status"] == "no_source" for p in points):
        out.append('<p class="muted">No source is set up for this measure here, so there is no trend to draw. '
                   'references/setup.md says which source it needs.</p>')
    else:
        word = "week" if unit == "week" else "month"
        out.append(line_chart(points, f"{definition['label']} by {word}", p85=definition["measure_kind"] == "time"))
        out.append(as_text(f"{definition['label']} by {word}, as a table", table(
            [word.capitalize(), "Reading", "85th percentile" if definition["measure_kind"] == "time" else "Of", "n", "Status"],
            [[period_label(p["period"]), p["value"],
              p["p85"] if definition["measure_kind"] == "time" else
              (f'{r.get("numerator")} of {r.get("denominator")}' if r and r.get("denominator") is not None else None),
              p["n"], p["status"].replace("_", " ")] for p, r in zip(points, rows)])))
    against = READ_AGAINST.get(mid)
    if against:
        out.append(f'<p class="muted">Read against <a href="#m-{esc(against)}">{esc(against.replace("-", " "))}</a>.</p>')
    out.append("</article>")
    return "".join(out)


def loop_runs(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    runs: dict[str, dict[str, Any]] = {}
    for e in events:
        if e["type"] != "loop.step":
            continue
        run = runs.setdefault(e["ref"], {"change": e["ref"], "fixes": 0, "findings": 0, **{s: None for s in LOOP_STEPS}})
        if e["kind"] == "fix":
            run["fixes"] += 1
        elif not run[e["kind"]] or e["at"] > run[e["kind"]]:
            run[e["kind"]] = e["at"]
        if e["kind"] == "review":
            run["findings"] = max(run["findings"], len(e.get("links", [])))
    for run in runs.values():
        run["hours"] = (round((parse_time(run["release"]) - parse_time(run["scope"])).total_seconds() / 3600, 2)
                        if run["scope"] and run["release"] else None)
    return sorted(runs.values(), key=lambda r: (r["scope"] or r["release"] or "", r["change"]))


def render(document: dict[str, Any], events: list[dict[str, Any]], title: str = "") -> str:
    unit = grain(document)
    periods = periods_for(document, unit)
    readings = readings_of(document)
    definitions = {d["id"]: d for d in document["definitions"]}
    as_of = document["as_of"]
    end = parse_time(document["generated_at"])
    recent = [e for e in events if end - timedelta(days=30) <= parse_time(e["at"]) < end]
    name = title or "Delivery measures"
    word = "week" if unit == "week" else "month"

    def value30(mid: str) -> Any:
        r = readings.get((mid, "rolling-30d"))
        return r["value"] if r and r["status"] == "ok" else None

    out = [f"""<!DOCTYPE html>
<html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(name)}</title>
<style>
:root {{ color-scheme: light dark; --fg: #1f1f1d; --muted: #66645e; --line: #d9d6cc; --panel: #faf9f5; --bg: #ffffff;
  --accent: #2f5d8a; --warn: #a35a00; --good: #2e7d32; --bad: #b3261e; }}
@media (prefers-color-scheme: dark) {{ :root {{ --fg: #ecebe6; --muted: #a9a79f; --line: #3a3935; --panel: #1f1e1c;
  --bg: #141413; --accent: #8ab4dc; --warn: #f0a845; --good: #81c784; --bad: #ef8a80; }} }}
body {{ font: 15px/1.5 system-ui, sans-serif; color: var(--fg); background: var(--bg); margin: 0; }}
main {{ max-width: 1200px; margin: 0 auto; padding: 24px; display: grid; gap: 28px; font-variant-numeric: tabular-nums; }}
h1 {{ font-weight: 500; margin: 0; }} h2 {{ font-weight: 500; margin: 0 0 4px; }} h3, h4 {{ margin: 0; font-weight: 600; }}
p {{ margin: 0; }} .muted {{ color: var(--muted); font-size: 13px; }}
.grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 14px; }}
.stages {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 14px; }}
.card {{ background: var(--panel); border: 1px solid var(--line); border-radius: 8px; padding: 16px; display: grid; gap: 8px; align-content: start; min-width: 0; }}
.value {{ font-size: 28px; line-height: 1.1; }} .unit {{ font-size: 13px; color: var(--muted); }}
.good {{ color: var(--good); font-size: 13px; }} .bad {{ color: var(--bad); font-size: 13px; }} .flat {{ color: var(--muted); font-size: 13px; }}
.warn {{ color: var(--warn); font-size: 13px; }}
svg.chart {{ width: 100%; max-width: 480px; height: auto; overflow: visible; }}
svg text {{ fill: var(--muted); font-size: 10px; }} .grid line, line.grid {{ stroke: var(--line); }}
polyline.line {{ fill: none; stroke: var(--accent); stroke-width: 2; }}
polyline.p85 {{ fill: none; stroke: var(--muted); stroke-width: 1.2; stroke-dasharray: 4 3; }}
circle.dot {{ fill: var(--accent); }} circle.gap {{ fill: var(--panel); stroke: var(--warn); stroke-width: 1.5; }}
rect.n {{ fill: var(--muted); opacity: .25; }} rect.bar {{ fill: var(--accent); opacity: .8; }}
table {{ border-collapse: collapse; width: 100%; font-size: 13px; }} caption {{ text-align: left; color: var(--muted); }}
th, td {{ text-align: left; padding: 4px 6px; border-bottom: 1px solid var(--line); }}
details summary {{ cursor: pointer; color: var(--muted); font-size: 13px; }}
.wrap {{ overflow-x: auto; }} a {{ color: inherit; }}
</style></head><body><main>
<header style="display:grid;gap:8px">
<h1>{esc(name)}</h1>
<p>Over the last 30 days a change took a median of <b>{esc(fmt(value30("change-lead-time")))}</b> hours from commit to production with its full CI passed,
<b>{esc(fmt(value30("time-to-version")))}</b> hours to a released version and <b>{esc(fmt(value30("time-to-customer")))}</b> hours to customers,
and <b>{esc(fmt(value30("change-failure-rate")))}</b>% of deployments needed remediation.</p>
<p class="muted">Readings as of {esc(as_of)}, written by {esc(document["generator"]["name"])} {esc(document["generator"]["version"])}.
Each trend is by {esc(word)}; a {esc(word)} without enough evidence shows an open marker on the baseline, never a zero, and the faint bars are the evidence behind each reading.
Each measure is compared with its own history, never with an industry tier.</p>
</header>
"""]

    # Stages
    out.append('<section><h2>The stages a change passes through</h2>'
               f'<p class="muted">Events in the 30 days to the reading date, and each {esc(word)} of the record.</p><div class="stages">')
    stage_periods = sorted({period_of(e["at"], unit) for e in events if e["type"] == "deployment.succeeded"})
    for number, (key, label, noun, test) in enumerate(STAGES, start=1):
        count = len([e for e in recent if test(e)])
        series = [(p, len([e for e in events if test(e) and period_of(e["at"], unit) == p])) for p in stage_periods]
        has = any(test(e) for e in events)
        out.append(f'<article class="card"><span class="muted">{number} · {esc(label)}</span>')
        if has:
            out.append(f'<p class="value">{esc(fmt(count))}</p><p class="muted">{esc(noun)}</p>')
            out.append(bar_chart(series, f"{label}: {noun} by {word}"))
            out.append(as_text(f"{label} by {word}, as a table", table([word.capitalize(), noun.capitalize()],
                                                                       [[period_label(p), c] for p, c in series])))
        else:
            out.append(f'<p class="value">–</p><p class="warn">No source set up for {esc(noun)}</p>')
        out.append("</article>")
    out.append("</div></section>")

    # Where a change waits, and its trend
    stops = [("change-lead-time", "Commit to production"), ("time-to-version", "Commit to version"),
             ("time-to-customer", "Commit to customer")]
    wait_rows = []
    for p in periods:
        wait_rows.append([period_label(p)] + [
            (readings.get((mid, p)) or {}).get("value") if (readings.get((mid, p)) or {}).get("status") == "ok" else None
            for mid, _ in stops])
    out.append('<section class="card"><h3>Where a change waits</h3>'
               '<p class="muted">Median hours from a commit to each stop point. The gaps between the three show where the queue sits; they are differences between medians, not exact sums.</p>')
    now_row = [value30(mid) for mid, _ in stops]
    out.append(table(["", *[label for _, label in stops]], [["Last 30 days", *now_row]]))
    out.append('<div class="grid">')
    for (mid, label), i in zip(stops, range(3)):
        pts = [{"period": p, "value": wait_rows[j][i + 1], "n": (readings.get((mid, p)) or {}).get("n", 0),
                "status": (readings.get((mid, p)) or {}).get("status", "no_source")} for j, p in enumerate(periods)]
        out.append(f'<div><p class="muted">{esc(label)}, median hours by {esc(word)}</p>')
        if all(pt["status"] == "no_source" for pt in pts):
            out.append('<p class="warn">No source set up for this stop point</p>')
        else:
            out.append(line_chart(pts, f"{label}, median hours by {word}"))
        out.append("</div>")
    out.append("</div>")
    out.append(as_text(f"Median hours to each stop point by {word}, as a table",
                       table([word.capitalize(), *[label for _, label in stops]], wait_rows)))
    out.append("</section>")

    # The measures
    out.append('<section><h2>The ten measures, with their trends</h2>'
               '<p class="muted">The large figure is the rolling 30-day reading, compared with the rolling 90-day one. '
               'For times the dashed line is the 85th percentile.</p>')
    for dimension, ids in MEASURE_ORDER:
        out.append(f'<h3 style="margin-top:16px">{esc(dimension)}</h3><div class="grid">')
        for mid in ids:
            if mid in definitions:
                out.append(measure_card(definitions[mid], readings, periods, unit))
        out.append("</div>")
    out.append("</section>")

    # S Loop runs
    runs = loop_runs(events)
    out.append('<section class="card"><h3>S Loop runs, step by step</h3>'
               '<p class="muted">Each change\'s run as recorded in the repository: when each step last ended, the review\'s findings, every fix, and the hours from Scope to Release. Times are UTC.</p>')
    if runs:
        out.append(line_chart([{"period": r["release"][:10] if r["release"] else "", "value": r["hours"],
                                "n": r["fixes"], "status": "ok"} for r in runs if r["release"]][-20:],
                              "Hours from Scope to Release for each run, with its fixes as bars")
                   if any(r["release"] for r in runs) else "")
        out.append('<div class="wrap">' + table(
            ["Change", "Scope", "Scaffold", "Specify", "Build", "Review", "Findings", "Fixes", "Release", "Verdict", "Scope to release, hours"],
            [[r["change"], *(r[s][5:16].replace("T", " ") if r[s] else None for s in LOOP_STEPS[:5]),
              r["findings"], r["fixes"], *(r[s][5:16].replace("T", " ") if r[s] else None for s in LOOP_STEPS[5:]), r["hours"]]
             for r in runs]) + "</div>")
    else:
        out.append('<p class="muted">No S Loop run has been recorded in this repository yet. Each step is recorded with <code>measures.py record-step</code> as it ends.</p>')
    out.append("</section>")

    # Sources and quality
    quality = document["quality"]
    out.append('<section class="grid"><article class="card"><h3>Sources</h3>')
    out.append(table(["Source", "Adapter", "Status", "Last sync"],
                     [[s["id"], s["adapter"], s["status"], s["last_sync"]] for s in document["sources"]]))
    out.append('</article><article class="card"><h3>Data quality</h3>')
    out.append(table(["Across the whole record", "Count"], [
        ["Deployments recorded", quality.get("deployments")],
        ["Share of deployments with no work item", quality.get("deployments_without_work_items")],
        ["Work items shipped with no start recorded", quality.get("work_items_without_start")],
        ["Versions released", quality.get("versions")],
        ["Customer releases", quality.get("customer_releases")],
        ["Deployments with a failed check", quality.get("deployments_held_by_failed_check")],
        ["Share of deployments with no check result", quality.get("deployments_without_check_result")],
        ["Failures attributed", quality.get("failures_attributed")],
        ["Failures not yet recovered", quality.get("failures_unrecovered")],
    ]))
    out.append("</article></section></main></body></html>\n")
    return "".join(out)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) not in (2, 3):
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    document, events = load(Path(args[0]))
    Path(args[1]).write_text(render(document, events, args[2] if len(args) == 3 else ""), encoding="utf-8")
    print(f"Wrote {args[1]}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
