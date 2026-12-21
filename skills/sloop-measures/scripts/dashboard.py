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
import math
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
HOURS_PER = {"hours": 1.0, "days": 24.0}
STALE_AFTER = timedelta(days=2)
TIME_UNITS = [("minutes", "min", 1 / 60), ("hours", "h", 1.0), ("days", "d", 24.0)]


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
    """The readings and the events the page counts: none dated before the
    configuration's measured_from, when it names a day."""
    document = json.loads((folder / "measures.json").read_text(encoding="utf-8"))
    config_file = folder / "config.json"
    config = json.loads(config_file.read_text(encoding="utf-8")) if config_file.exists() else {}
    since = config.get("measured_from") or ""
    events = []
    for path in sorted((folder / "events").glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                event = json.loads(line)
                if not since or event["at"][:10] >= since:
                    events.append(event)
    return document, events


# --------------------------------------------------------------------------
# Periods: every trend is by sprint, the span the readings name sprint-YYYY-MM-DD.


def is_sprint(period: str) -> bool:
    return period.startswith("sprint-")


def sprint_start(period: str) -> datetime:
    return datetime.strptime(period[len("sprint-"):], "%Y-%m-%d").replace(tzinfo=timezone.utc)


def sprint_of(at: str, sprints: list[str]) -> str | None:
    """The reported sprint an event falls in, or None before the first one."""
    moment = parse_time(at)
    found = None
    for period in sprints:
        if sprint_start(period) <= moment:
            found = period
    if found is None:
        return None
    if len(sprints) > 1:
        length = sprint_start(sprints[1]) - sprint_start(sprints[0])
        if moment >= sprint_start(found) + length:
            return None
    return found


def period_label(period: str) -> str:
    if is_sprint(period):
        return sprint_start(period).strftime("%-d %b")
    if len(period) == 10:
        return datetime.strptime(period, "%Y-%m-%d").strftime("%-d %b")
    return datetime.strptime(period + "-01", "%Y-%m-%d").strftime("%b %Y")


# --------------------------------------------------------------------------
# Units and axes: times are shown in the unit that suits their size, and every
# axis runs from zero to a round number just above the largest value drawn.


def time_unit(hours: float | None) -> tuple[str, str, float]:
    """Minutes below an hour, hours below two days, days above; hours when
    there is nothing to go by."""
    if hours is None:
        return TIME_UNITS[1]
    if hours < 1:
        return TIME_UNITS[0]
    if hours < 48:
        return TIME_UNITS[1]
    return TIME_UNITS[2]


def duration(value: float | None, unit: str) -> str:
    """A time reading in its own unit (hours or days), shown in the unit that suits it."""
    if value is None:
        return "–"
    hours = value * HOURS_PER.get(unit, 1.0)
    _, short, per = time_unit(hours)
    shown = hours / per
    return f"{shown:.0f} {short}" if shown >= 10 else f"{shown:.1f}".rstrip("0").rstrip(".") + f" {short}"


def nice_top(value: float) -> float:
    """The smallest round number at or above value: 1, 2, 3, 4, 5, 6 or 8 times
    a power of ten, so the axis ends close above the data and its midpoint is
    round too."""
    if value <= 0:
        return 1.0
    power = 10 ** math.floor(math.log10(value))
    for step in (1, 2, 3, 4, 5, 6, 8, 10):
        if step * power >= value - 1e-12:
            return round(step * power, 12)
    return 10 * power


def tick_label(value: float) -> str:
    return "0" if value == 0 else (f"{value:,.0f}" if value == int(value) else f"{value:.3g}")


# --------------------------------------------------------------------------
# Charts. Each is inline SVG, drawn for a fixed box and scaled by the page.

W, H = 320, 124
PAD_L, PAD_R, PAD_T, PAD_B = 34, 8, 20, 20


def line_chart(points: list[dict[str, Any]], label: str, p85: bool = False, scale: float = 1.0,
               axis: str = "", top: float | None = None, cap: float | None = None,
               floor: float | None = None) -> str:
    """A value line with gaps where a period has no reading, an open marker
    on the baseline for each such period, and the evidence count as faint
    bars, so a trend shows even while the value cannot be read. Values are
    multiplied by scale before drawing; the axis runs from zero to a round
    top just above the readings, at least floor and no higher than cap, and
    axis names its unit. An 85th percentile above the top is drawn along it."""
    if not points:
        return ""
    values = [p["value"] * scale for p in points if p["value"] is not None]
    if top is None:
        top = nice_top(max(values) if values else 0)
        if floor is not None:
            top = max(top, floor)
        if cap is not None:
            top = min(top, cap)
    most = max((p["n"] for p in points), default=0) or 1
    step = (W - PAD_L - PAD_R) / max(len(points) - 1, 1)
    xs = [PAD_L + (i * step if len(points) > 1 else (W - PAD_L - PAD_R) / 2) for i in range(len(points))]

    def y(v: float) -> float:
        return H - PAD_B - (H - PAD_T - PAD_B) * (min(v * scale, top) / top)

    parts = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(label)}" class="chart">']
    if axis:
        parts.append(f'<text x="{PAD_L}" y="{PAD_T - 10}" class="axis">{esc(axis)}</text>')
    for tick in (0, top / 2, top):
        at = H - PAD_B - (H - PAD_T - PAD_B) * tick / top
        parts.append(f'<line x1="{PAD_L}" x2="{W - PAD_R}" y1="{at:.1f}" y2="{at:.1f}" class="grid"/>')
        parts.append(f'<text x="{PAD_L - 4}" y="{at:.1f}" dy="0.32em" text-anchor="end">{esc(tick_label(tick))}</text>')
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


def bar_chart(points: list[tuple[str, int]], label: str) -> str:
    """Counts by period, drawn narrower than a line chart so it fits a stage card."""
    return _bars(points, label)


def _bars(points: list[tuple[str, int]], label: str) -> str:
    if not points:
        return ""
    top = nice_top(max(c for _, c in points))
    W = 200  # noqa: N806 - the narrower box of a stage card
    step = (W - PAD_L - PAD_R) / len(points)
    parts = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{esc(label)}" class="chart">']
    parts.append(f'<line x1="{PAD_L}" x2="{W - PAD_R}" y1="{H - PAD_B}" y2="{H - PAD_B}" class="grid"/>')
    for tick in (top / 2, top):
        at = H - PAD_B - (H - PAD_T - PAD_B) * tick / top
        parts.append(f'<line x1="{PAD_L}" x2="{W - PAD_R}" y1="{at:.1f}" y2="{at:.1f}" class="grid"/>')
        parts.append(f'<text x="{PAD_L - 4}" y="{at:.1f}" dy="0.32em" text-anchor="end">{esc(tick_label(tick))}</text>')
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
# The ledger: pull requests by team, story and feature, and what each release carried


def median(values: list[float]) -> float | None:
    ordered = sorted(values)
    if not ordered:
        return None
    middle = len(ordered) // 2
    return round(ordered[middle] if len(ordered) % 2 else (ordered[middle - 1] + ordered[middle]) / 2, 1)


def ledger_rows(document: dict[str, Any], team: str = "", author: str = "") -> list[dict[str, Any]]:
    """The file's pull requests, narrowed to one team's or one author's when the page is drawn for them."""
    rows = (document.get("ledger") or {}).get("pull_requests", [])
    if team:
        rows = [r for r in rows if team in (r.get("teams") or [r.get("team")])]
    if author:
        rows = [r for r in rows if r.get("author") == author]
    return rows


def ledger_groups(rows: list[dict[str, Any]], key: str) -> list[list[Any]]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        names = row.get(key) if key == "stories" else (row.get("teams") or [row.get(key, "")]) if key == "team" \
            else [row.get(key, "")]
        for name in names or [""]:
            groups.setdefault(name or "(none given)", []).append(row)
    out = []
    for name, found in sorted(groups.items()):
        done = [r for r in found if "production" in r]
        out.append([name, len(found), len(done), len(found) - len(done),
                    median([r["hours_merge_to_production"] for r in done]),
                    median([r["hours_start_to_production"] for r in done])])
    return out


def ledger_section(document: dict[str, Any], team: str = "", author: str = "") -> str:
    if "ledger" not in document:
        return ('<section class="card"><h3>Pull requests, by team, story and feature</h3>'
                '<p class="muted">No source set up. Set <code>ledger.source</code> to <code>github</code> in '
                '<code>measures/config.json</code> to record every merged pull request with its team, story and '
                'feature, and the release that carried it.</p></section>')
    rows = ledger_rows(document, team, author)
    view = f"team {team}" if team else f"author {author}" if author else "every team"
    out = ['<section class="card"><h3>Pull requests, by team, story and feature</h3>',
           f'<p class="muted">Showing {esc(view)}: {len(rows)} merged pull requests in the record. Each is carried by '
           'the release that shipped its merge commit; one that no release has shipped is awaiting release. These '
           'counts are worked out by this page from the pull requests the measures file lists. A team is read beside '
           'its own history, never ranked against another.</p>']
    bots = sum(1 for r in rows if r.get("automated"))
    unlisted = sorted({t for r in rows for t in r.get("unlisted_teams", [])})
    stacked = sum(1 for r in rows if r.get("via"))
    notes = []
    if bots:
        notes.append(f"{bots} opened by a bot, which has no team, story or feature to give")
    if unlisted:
        notes.append("the configuration does not list " + ", ".join(esc(t) for t in unlisted)
                     + ", so pull requests naming it have no team: add it to ledger.team.names or correct the marker")
    if stacked:
        notes.append(f"{stacked} merged into another pull request's branch and carried to release by that one")
    if any(len(r.get("teams") or []) > 1 for r in rows):
        notes.append("a pull request that names several teams is counted for each")
    if notes:
        out.append('<p class="muted">To read these counts: ' + "; ".join(notes) + ".</p>")
    head = ["Merged", "Released", "Awaiting release", "Median hours, merge to production",
            "Median hours, opened to production"]
    if not team and not author:
        out.append('<h4>By team</h4><div class="wrap">' + table(["Team", *head], ledger_groups(rows, "team")) + "</div>")
    out.append('<h4>By feature</h4><div class="wrap">' + table(["Feature", *head], ledger_groups(rows, "feature")) + "</div>")
    out.append(as_text("By story", table(["Story", *head], ledger_groups(rows, "stories"))))
    bundles: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for row in rows:
        for stage in ("production", "version", "customer"):
            if stage in row:
                bundles.setdefault((row[stage]["at"], stage, row[stage]["ref"]), []).append(row)
    releases = [[ref, stage, at[:16].replace("T", " "), len(found),
                 ", ".join(f"#{r['number']}" for r in sorted(found, key=lambda r: r["number"])),
                 ", ".join(sorted({t for r in found for t in (r.get("teams") or [r.get("team")]) if t})),
                 ", ".join(sorted({k for r in found for k in r.get("stories", [])})),
                 ", ".join(sorted({r["feature"] for r in found if r.get("feature")}))]
                for (at, stage, ref), found in sorted(bundles.items(), reverse=True)[:30]]
    out.append('<h4>What each release carried</h4><div class="wrap">' + table(
        ["Release", "Stop point", "At (UTC)", "Pull requests", "Numbers", "Teams", "Stories", "Features"], releases)
        + "</div>")
    waiting = [[f"#{r['number']}", r.get("team") or "(none given)", ", ".join(r.get("stories", [])),
                r.get("feature", ""), r["merged_at"][:16].replace("T", " ")]
               for r in sorted(rows, key=lambda r: r["merged_at"]) if "production" not in r]
    out.append('<h4>Merged and awaiting release</h4>')
    out.append('<div class="wrap">' + table(["Pull request", "Team", "Stories", "Feature", "Merged (UTC)"], waiting)
               + "</div>" if waiting else '<p class="muted">None: every merged pull request has been released.</p>')
    out.append("</section>")
    return "".join(out)



# --------------------------------------------------------------------------
# The page


def periods_for(document: dict[str, Any]) -> list[str]:
    return sorted({r["period"] for r in document["readings"] if is_sprint(r["period"])})


def axis_for(definition: dict[str, Any], points: list[dict[str, Any]]) -> dict[str, Any]:
    """How a measure's chart is scaled and labelled: times in the unit that
    suits the largest value drawn, rates as a percentage no higher than 100."""
    unit = definition["unit"]
    if definition["measure_kind"] == "time":
        hours = [p["value"] * HOURS_PER.get(unit, 1.0) for p in points if p["value"] is not None]
        name, _, per = time_unit(max(hours) if hours else None)
        return {"scale": HOURS_PER.get(unit, 1.0) / per, "axis": name, "cap": None, "floor": None}
    if unit == "percent":
        return {"scale": 1.0, "axis": "% of " + ("obligations" if definition["id"] == "obligations-discharged" else "deployments"),
                "cap": 100.0, "floor": 10.0}
    return {"scale": 1.0, "axis": unit, "cap": None, "floor": None}


def shown(value: Any, definition: dict[str, Any]) -> str:
    if definition["measure_kind"] == "time":
        return duration(value, definition["unit"])
    if value is None:
        return "–"
    return fmt(value) + ("%" if definition["unit"] == "percent" else "")


def readings_of(document: dict[str, Any]) -> dict[tuple[str, str], dict[str, Any]]:
    return {(r["measure"], r["period"]): r for r in document["readings"]}


def measure_card(definition: dict[str, Any], readings: dict, periods: list[str]) -> str:
    mid = definition["id"]
    r30 = readings.get((mid, "rolling-30d"), {})
    r90 = readings.get((mid, "rolling-90d"), {})
    rows = [readings.get((mid, p)) for p in periods]
    points = [{"period": p, "value": r["value"] if r and r["status"] == "ok" else None,
               "p85": (r.get("aggregates") or {}).get("p85") if r and r["status"] == "ok" else None,
               "n": r["n"] if r else 0, "status": r["status"] if r else "no_source"}
              for p, r in zip(periods, rows)]
    out = [f'<article class="card" id="m-{esc(mid)}"><h4>{esc(definition["label"])}</h4>']
    out.append(f'<p class="muted">{esc(definition["description"])}</p>')
    rest = "" if definition["measure_kind"] == "time" or definition["unit"] == "percent" else " " + definition["unit"]
    if r30.get("status") == "ok":
        part = (f' · to date, {r30["covered"]["days"]} days measured'
                if r30.get("complete") is False and r30.get("covered") else "")
        out.append(f'<p class="value">{esc(shown(r30["value"], definition))}<span class="unit">{esc(rest)} · last 30 days{esc(part)} · n {esc(r30["n"])}</span></p>')
        if r30.get("covered") and r30.get("complete") is False and r90.get("covered") == r30["covered"]:
            out.append('<p class="flat">Too soon to compare: the 30 and 90 days hold the same days</p>')
        elif r90.get("status") == "ok":
            change = round(r30["value"] - r90["value"], 2)
            better = None if change == 0 else (change < 0) == (BETTER[mid] == "down")
            cls = "flat" if better is None else ("good" if better else "bad")
            word = "unchanged from" if change == 0 else ("up from" if change > 0 else "down from")
            out.append(f'<p class="{cls}">{word} {esc(shown(r90["value"], definition))} over 90 days</p>')
        else:
            out.append('<p class="flat">No 90-day reading to compare</p>')
    else:
        status = r30.get("status", "no_source")
        to_date = r30.get("to_date") if status == "insufficient_evidence" else None
        if to_date:
            # Marked as to date, and never compared with anything.
            unit = " deployments" if definition["measure_kind"] == "count" else rest
            out.append(f'<p class="value todate">{esc(shown(to_date["value"], definition))}'
                       f'<span class="badge">to date</span><span class="unit">{esc(unit)} · {esc(to_date["basis"])}</span></p>')
        elif status == "insufficient_evidence" and mid == "failed-deployment-recovery-time" and not r30.get("n"):
            out.append('<p class="value">–</p><p class="flat">No failed deployment to recover from so far</p>')
        else:
            out.append('<p class="value">–</p>')
        out.append(f'<p class="warn">{esc(STATUS_WORDS.get(status, status))} in the last 30 days (n {esc(r30.get("n", 0))})'
                   + ("; the to-date value is not for comparison" if to_date else "") + '</p>')
    if all(p["status"] == "no_source" for p in points):
        out.append('<p class="muted">No source is set up for this measure here, so there is no trend to draw. '
                   'references/setup.md says which source it needs.</p>')
    else:
        scaled = axis_for(definition, points)
        time = definition["measure_kind"] == "time"
        out.append(line_chart(points, f"{definition['label']} by sprint, in {scaled['axis']}", p85=time,
                              scale=scaled["scale"], axis=scaled["axis"] + (", median" if time else ""), cap=scaled["cap"],
                              floor=scaled["floor"]))
        out.append(as_text(f"{definition['label']} by sprint, as a table", table(
            ["Sprint from", "Reading", "85th percentile" if time else "Of", "n", "Status"],
            [[period_label(p["period"]), shown(p["value"], definition) if p["value"] is not None else
              (f'{shown(r["to_date"]["value"], definition)} to date' if r and r.get("to_date") else None),
              (shown(p["p85"], definition) if p["p85"] is not None else None) if time else
              (f'{r.get("numerator")} of {r.get("denominator")}' if r and r.get("denominator") is not None else None),
              p["n"], p["status"].replace("_", " ")] for p, r in zip(points, rows)])))
    against = READ_AGAINST.get(mid)
    if against:
        out.append(f'<p class="muted">Read against <a href="#m-{esc(against)}">{esc(against.replace("-", " "))}</a>.</p>')
    out.append("</article>")
    return "".join(out)


def live(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The events the page may count: none withdrawn, and no withdrawal."""
    withdrawn = {e["ref"] for e in events if e["type"] == "event.withdrawn"}
    return [e for e in events if e["type"] != "event.withdrawn" and e["id"] not in withdrawn]


def age_words(seconds: float) -> str:
    days = int(seconds // 86400)
    if days >= 1:
        return f"{days} day{'s' if days > 1 else ''}"
    hours = int(seconds // 3600)
    return f"{hours} hour{'s' if hours != 1 else ''}"


def loop_runs(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    runs: dict[str, dict[str, Any]] = {}
    for e in events:
        if e["type"] != "loop.step":
            continue
        run = runs.setdefault(e["ref"], {"change": e["ref"], "fixes": 0, "findings": 0, "backfilled": set(),
                                         **{s: None for s in LOOP_STEPS}})
        if e["kind"] == "fix":
            run["fixes"] += 1
        elif not run[e["kind"]] or e["at"] > run[e["kind"]]:
            run[e["kind"]] = e["at"]
            run["backfilled"].discard(e["kind"])
            if e.get("backfilled"):
                run["backfilled"].add(e["kind"])
        if e["kind"] == "review":
            run["findings"] = max(run["findings"], len(e.get("links", [])))
    for run in runs.values():
        run["hours"] = (round((parse_time(run["release"]) - parse_time(run["scope"])).total_seconds() / 3600, 2)
                        if run["scope"] and run["release"] else None)
    return sorted(runs.values(), key=lambda r: (r["scope"] or r["release"] or "", r["change"]))


def when(run: dict[str, Any], step: str) -> str | None:
    """When a run's step ended, marked where it was recorded after the event."""
    if not run[step]:
        return None
    shown = run[step][5:16].replace("T", " ")
    return shown + " (backfilled)" if step in run["backfilled"] else shown


def render(document: dict[str, Any], events: list[dict[str, Any]], title: str = "",
           now: datetime | None = None, team: str = "", author: str = "") -> str:
    """The page. `now` is when it is drawn, which sets whether its readings
    are flagged as stale; the default is the present moment."""
    now = now or datetime.now(timezone.utc)
    events = live(events)
    periods = periods_for(document)
    readings = readings_of(document)
    definitions = {d["id"]: d for d in document["definitions"]}
    as_of = document["as_of"]
    end = parse_time(document["generated_at"])
    recent = [e for e in events if end - timedelta(days=30) <= parse_time(e["at"]) < end]
    name = title or "Delivery measures"
    word = "sprint"

    def value30(mid: str) -> Any:
        r = readings.get((mid, "rolling-30d"))
        return r["value"] if r and r["status"] == "ok" else None

    age = (now - end).total_seconds()
    stale_banner = (f'<p class="stale" role="alert">These readings are {esc(age_words(age))} old: the store was last '
                    f'collected {esc(document["generated_at"])}, more than two days before this page was drawn. '
                    'The scheduled collection may not have run; read every figure below as of that date.</p>\n'
                    if age > STALE_AFTER.total_seconds() else "")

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
.todate {{ color: var(--muted); font-style: italic; }}
.badge {{ font-size: 11px; font-style: normal; border: 1px dashed var(--muted); border-radius: 4px; padding: 1px 5px; margin: 0 6px; vertical-align: middle; }}
svg.chart {{ width: 100%; max-width: 420px; height: auto; overflow: visible; }}
svg text {{ fill: var(--muted); font-size: 10px; }} svg text.axis {{ font-size: 11px; }} .grid line, line.grid {{ stroke: var(--line); }}
polyline.line {{ fill: none; stroke: var(--accent); stroke-width: 2; }}
polyline.p85 {{ fill: none; stroke: var(--muted); stroke-width: 1.2; stroke-dasharray: 4 3; }}
circle.dot {{ fill: var(--accent); }} circle.gap {{ fill: var(--panel); stroke: var(--warn); stroke-width: 1.5; }}
rect.n {{ fill: var(--muted); opacity: .25; }} rect.bar {{ fill: var(--accent); opacity: .8; }}
table {{ border-collapse: collapse; width: 100%; font-size: 13px; }} caption {{ text-align: left; color: var(--muted); }}
th, td {{ text-align: left; padding: 4px 6px; border-bottom: 1px solid var(--line); }}
details summary {{ cursor: pointer; color: var(--muted); font-size: 13px; }}
.wrap {{ overflow-x: auto; }} a {{ color: inherit; }}
.stale {{ border: 2px solid var(--warn); border-radius: 8px; padding: 10px 14px; color: var(--warn); font-weight: 600; }}
</style></head><body><main>
<header style="display:grid;gap:8px">
<h1>{esc(name)}</h1>
<p>Over the last 30 days a change took a median of <b>{esc(duration(value30("change-lead-time"), "hours"))}</b> from commit to production with its full CI passed,
<b>{esc(duration(value30("time-to-version"), "hours"))}</b> to a released version and <b>{esc(duration(value30("time-to-customer"), "hours"))}</b> to customers,
and <b>{esc(fmt(value30("change-failure-rate")))}%</b> of deployments needed remediation.</p>
{stale_banner}<p class="muted">Readings as of {esc(as_of)}. Last collected {esc(document["generated_at"])}, written by {esc(document["generator"]["name"])} {esc(document["generator"]["version"])}.
Each trend is by sprint of two weeks, named by the day it starts; a sprint without enough evidence shows an open marker on the baseline, never a zero, and the faint bars are the evidence behind each reading.
Each measure is compared with its own history, never with an industry tier.</p>
</header>
"""]

    # Stages
    out.append('<section><h2>The stages a change passes through</h2>'
               f'<p class="muted">Events in the 30 days to the reading date, and each {esc(word)} of the record.</p><div class="stages">')
    stage_periods = periods
    for number, (key, label, noun, test) in enumerate(STAGES, start=1):
        count = len([e for e in recent if test(e)])
        series = [(p, len([e for e in events if test(e) and sprint_of(e["at"], periods) == p])) for p in stage_periods]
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
               '<p class="muted">Median time from a commit to each stop point. The gaps between the three show where the queue sits; '
               'they are differences between medians, not exact sums. The three charts share one scale.</p>')
    now_row = [duration(value30(mid), "hours") for mid, _ in stops]
    out.append(table(["", *[label for _, label in stops]], [["Last 30 days", *now_row]]))
    drawn = [v for row in wait_rows for v in row[1:] if v is not None]
    name, _, per = time_unit(max(drawn) if drawn else None)
    top = nice_top(max(drawn) / per if drawn else 0)
    out.append('<div class="grid">')
    for (mid, label), i in zip(stops, range(3)):
        pts = [{"period": p, "value": wait_rows[j][i + 1], "n": (readings.get((mid, p)) or {}).get("n", 0),
                "status": (readings.get((mid, p)) or {}).get("status", "no_source")} for j, p in enumerate(periods)]
        out.append(f'<div><p class="muted">{esc(label)}, median by sprint</p>')
        if all(pt["status"] == "no_source" for pt in pts):
            out.append('<p class="warn">No source set up for this stop point</p>')
        else:
            out.append(line_chart(pts, f"{label}, median {name} by sprint", scale=1 / per, axis=name, top=top))
        out.append("</div>")
    out.append("</div>")
    out.append(as_text("Median time to each stop point by sprint, as a table",
                       table(["Sprint from", *[label for _, label in stops]],
                             [[row[0], *(duration(v, "hours") if v is not None else None for v in row[1:])] for row in wait_rows])))
    out.append("</section>")

    # The measures
    out.append('<section><h2>The ten measures, with their trends</h2>'
               '<p class="muted">The large figure is the rolling 30-day reading, compared with the rolling 90-day one. '
               'For times the dashed line is the 85th percentile.</p>')
    for dimension, ids in MEASURE_ORDER:
        out.append(f'<h3 style="margin-top:16px">{esc(dimension)}</h3><div class="grid">')
        for mid in ids:
            if mid in definitions:
                out.append(measure_card(definitions[mid], readings, periods))
        out.append("</div>")
    out.append("</section>")

    out.append(ledger_section(document, team, author))

    # S Loop runs
    runs = loop_runs(events)
    out.append('<section class="card"><h3>S Loop runs, step by step</h3>'
               '<p class="muted">Each change\'s run as recorded in the repository: when each step last ended, the review\'s findings, every fix, and the hours from Scope to Release. Times are UTC.</p>')
    if runs:
        released = [r for r in runs if r["release"] and r["hours"] is not None][-20:]
        if released:
            name, _, per = time_unit(max(r["hours"] for r in released))
            out.append(line_chart([{"period": r["release"][:10], "value": r["hours"], "n": r["fixes"], "status": "ok"}
                                   for r in released],
                                  f"{name.capitalize()} from Scope to Release for each run, with its fixes as bars",
                                  scale=1 / per, axis=f"{name}, Scope to Release"))
        out.append('<div class="wrap">' + table(
            ["Change", "Scope", "Scaffold", "Specify", "Build", "Review", "Findings", "Fixes", "Release", "Verdict", "Scope to release, hours"],
            [[r["change"], *(when(r, s) for s in LOOP_STEPS[:5]),
              r["findings"], r["fixes"], *(when(r, s) for s in LOOP_STEPS[5:]), r["hours"]]
             for r in runs]) + "</div>")
        if any(r["backfilled"] for r in runs):
            out.append('<p class="muted">A time marked (backfilled) was recorded after the step ended, with a reason; '
                       'every other time was recorded as the step ended.</p>')
        waiting = [r for r in runs if r["release"] and not r["verdict"]]
        out.append('<h4 style="margin-top:12px">Released with no verdict</h4>')
        if waiting:
            out.append('<p class="muted">A run is open until its verdict is recorded. Each of these has released and is '
                       'waiting for the signal that settles its hypothesis.</p>')
            out.append(table(["Change", "Released", "Waiting"],
                             [[r["change"], r["release"][5:16].replace("T", " "),
                               age_words((now - parse_time(r["release"])).total_seconds())] for r in waiting]))
        else:
            out.append('<p class="muted">None: every released run has its verdict.</p>')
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
