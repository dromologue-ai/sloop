# The measures dashboard

What a dashboard of the measures shows, where each item is read from, and the
rules that keep it honest. The script writes one that meets this
specification:

```text
python3 <skill>/scripts/measures.py dashboard --out site/measures.html --title "Payments"
```

It reads the repository's own measures store, the same one every other command
reads, and writes one HTML page that needs no server, script or network: every
chart is inline SVG, and every chart has a table beside it that says the same
in text. The nightly job writes it into the store itself, as
`measures/dashboard.html` beside `measures.json` (`dashboard --store`, in
[workflow-example.yml](workflow-example.yml)), so a team can open it from the
store branch or publish that file as a static page with nothing else running.
It can also be written anywhere with `--out`, opened from disk or attached to a
release. A team that builds its own
dashboard, in a BI tool or a page of its own, builds it to this specification
and checks it against the acceptance criteria at the end.

## What it reads

Two things, both from the repository's store, and nothing else:

- `measures/measures.json`: the definitions, every reading, the sources and the
  quality block. Every figure the dashboard shows for a measure is a value from
  this file, shown exactly as it is held.
- `measures/events/*.jsonl`: the dated events. The dashboard counts them for
  the stages and reads the S Loop runs from them, and says that it does.

A dashboard that links a ticket key to its ticket builds the link from the
measures file's `tracker.browse_url`, putting the key in place of `{key}` or
the digits after its last hyphen in place of `{number}`, and never from a
configuration or environment of its own. Where the file has no `tracker`, or
no `browse_url` in it (any file before schema 1.6.0 among them), no address is
known and the key is shown as plain text.

It keeps no copy of either and holds no figure of its own. A dashboard over
several repositories reads each repository's store in turn.

## The grain of a trend

Every trend is drawn by sprint: the readings named `sprint-YYYY-MM-DD`, two
weeks each unless the repository's configuration sets `sprints` otherwise (see
[definitions.md](definitions.md), under cycle time's periods). A sprint is
labelled on the axis by the day it starts. The whole page uses the one grain,
and says so.

## Units and axes

- **Times** are shown in the unit that suits their size: minutes below an hour,
  hours below two days, days above. A chart picks its unit from the largest
  value it draws, and names it above the axis; a card's figure and each row of
  its table pick theirs one by one, and carry it beside the number.
- **Rates** are percentages; their axis runs to at least 10 and never past
  100.
- **Deployment frequency** is deployments per sprint.
- **Every axis** starts at zero and ends at the first round number at or above
  the largest reading drawn: 1, 2, 3, 4, 5, 6 or 8 times a power of ten, so its
  midpoint is round too. It is marked at zero, the middle and the top. A time's
  85th percentile does not stretch the axis: where it runs higher it is drawn
  along the top, and the table gives it in full.
- **The three stop points** of where a change waits share one unit and one
  scale, so their charts can be compared by eye.

## The items

Each item has a trend, unless no source is set up for it, in which case it says
so and names what to set up. [setup.md](setup.md), under "Making every measure
readable", says which source each item needs.

| Item | Shows now | Trend | Read from |
|---|---|---|---|
| Headline | The rolling 30-day change lead time, time to version, time to customer and change failure rate, in one sentence | none; each has its own card | readings |
| Reading date | `as_of`, when the store was last collected, and the generator's name and version; a warning above everything else when the readings are more than two days old | none | measures file |
| Stories | Work items started in the 30 days to the reading | count per period | `work_item.started` |
| Development | Commits shipped in the 30 days | count per period | `change.committed` without a `kind` |
| Production | Deployments in the 30 days | count per period | `deployment.succeeded` |
| Version | Versions released in the 30 days | count per period | `version.released` |
| Customer | Releases to customers in the 30 days | count per period | `customer.released` |
| Where a change waits | The rolling 30-day median time to production, to a version and to customers | each stop point's median per period | readings of change lead time, time to version, time to customer |
| Each of the ten measures | The rolling 30-day reading, its n, and its difference from the rolling 90-day reading, coloured by whether the move is better or worse for that measure | the reading per period, the 85th percentile for times, and the evidence (n) behind each period | readings |
| S Loop runs | Each change's run: when each step last ended, with backfilled steps marked, the review's findings, the number of fixes, the hours from Scope to Release; and the runs released with no verdict, with how long each has waited | time from Scope to Release per run, with its fixes | `loop.step` events, less those withdrawn |
| Sources | Each source, its adapter, its status and when it last answered | none | `sources` |
| Data quality | The counts that say how far a reading can be trusted | none | `quality` |

The ten measures are grouped by dimension, throughput, instability and
assurance, and each card links to the measure it is read against, so that none
is improved at another's cost.

Better is lower for every measure except deployment frequency and obligations
discharged, where it is higher.

## The rules

1. **Too little evidence is never a zero.** A period whose reading is not `ok`
   shows no value. On a trend it is an open marker on the baseline, and its n
   is still drawn, so the reader sees the evidence growing.
2. **Every figure is the file's.** A measure's value, aggregates and n are
   the measures file's own; a time is only converted to the unit that suits it
   and shown to the precision that unit needs. The only figures
   the dashboard works out are the stage counts, the runs and the gaps between
   stop points, and the page says which they are.
3. **Compared with its own history only.** A reading is set against the same
   measure's 90-day reading and its own trend, never an industry tier or
   another team.
4. **No source is said plainly.** A measure or stage with no source says "No
   source set up", never a dash that could be read as nothing happening.
5. **A text equivalent for every chart.** Each chart carries a label naming
   what it shows and has a table with the same figures, reachable by keyboard
   and read by a screen reader.
6. **Data, never markup.** Every value read from the files is escaped before
   it reaches the page, so nothing in a record can change the page.
7. **No names.** The page shows keys, times and counts, as the files do. The
   one exception is a page a person draws of their own pull requests with
   `--author`, which is written where they ask and never kept in the store.
8. **Its own age, said first.** The page says when the store was last
   collected, and when that is more than two days before the page is drawn it
   says so above everything else, so a page whose nightly job stopped is not
   read as current.
9. **Withdrawn is gone, backfilled is marked.** An event withdrawn with
   `event.withdrawn` is left out of every count; a step recorded after the
   event is marked as backfilled wherever its time is shown.

## The ledger on the page

Where the measures file has a `ledger` block, the page shows the pull requests
by team, by feature and by story (merged, released, awaiting release, and the
median hours from merge and from opening to production), what each of the last
thirty releases carried, and the pull requests merged and awaiting release.
These counts are worked out by the page from the pull requests the file lists,
and the page says so. A team is shown beside its own figures and never ranked.

One page serves three readers, each as static HTML that any browser, agent or
harness can open:

| Page | Drawn with | Kept |
|---|---|---|
| Everyone who uses the repository | `measures.py dashboard --store` | `measures/dashboard.html` in the store |
| One team | the same command writes one for each team in the ledger | `measures/teams/<team>.html` in the store |
| One person | `measures.py dashboard --author <login> --out <file>` | where they ask, never in the store; needs `ledger.authors` |

`--team <team> --out <file>` draws one team's page anywhere else. On a team's
or a person's page the ten measures are still the repository's, and the ledger
is narrowed to that team's or person's pull requests.

## Readings to date

A reading that covers only part of its period (`complete` false, schema 1.8.0)
is shown with the days it covers, marked "to date". A reading with too little
evidence that carries a `to_date` value shows that value in grey italics with a
dashed "to date" badge and the phrase that says what it is, such as "22
deployments in the 4 days measured". It is never compared with the 90 days and
never drawn on the trend; where both rolling windows hold the same days the
card says it is too soon to compare. Failed deployment recovery time with no
failed deployment at all says so rather than showing an empty value. A file
before 1.8.0 has none of these fields, and the page reads its readings as
before. The definitions are in [definitions.md](definitions.md), "Readings to
date".

## Acceptance criteria

- **AC-DASH-01.** Given a measures folder, the page is written with every one
  of the ten measures, the five stages, where a change waits, the runs, the
  sources and the data quality, and it loads no script, style sheet, font or
  image from anywhere.
- **AC-DASH-02.** Every trend is by sprint, however long the record. A time
  of a quarter of an hour is shown in minutes and one of three days in days,
  each chart naming its unit above its axis; an axis tops at the first round
  number at or above the largest reading drawn, and a rate's never above 100.
- **AC-DASH-03.** Given a period with insufficient evidence, its value is
  drawn as an open marker and never as a zero, and its n is still shown; given
  a measure with no source, the card says "No source set up" and draws no
  trend.
- **AC-DASH-04.** Every chart has an accessible label and a table with the
  same periods and values.
- **AC-DASH-05.** Given a reference in an event that holds markup, the page
  shows it as text.
- **AC-DASH-06.** `measures.py dashboard` reads the shared store, as every
  other command does, and writes the page where it is told.
- **AC-DASH-07.** Given a store collected three days before the page is drawn,
  the page says when it was collected and carries a stale warning, and one
  collected the same day carries none; a run released with no verdict appears
  in the list of open runs with the days it has waited; a backfilled step is
  marked in the runs table; and a withdrawn step is not shown.
- **AC-DASH-08.** Given a configuration whose `measured_from` names a day, the
  page counts no event dated before it (AC-PER-02).
- **AC-DASH-10.** Given a measures file with a ledger, the page shows the pull
  requests by team, feature and story, what each release carried and the pull
  requests awaiting release, with no author on it and no script; drawn for one
  team or one author it shows only their pull requests and says whose; given
  no ledger, it says no source is set up.
- **AC-DASH-11.** `dashboard --store` keeps the shared page and one page for
  each team in the ledger; a page for one author is written only with `--out`,
  and `--store` with `--team` or `--author` is refused.
- **AC-DASH-09.** Given a to-date value, the card shows it marked as to date
  with what it is, and neither the trend nor the 90-day comparison uses it
  (AC-TODATE-07).
