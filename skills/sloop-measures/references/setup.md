# Setting up the measures

How to install the skill, configure the sources, keep the secrets, and run the
scheduled job. "Initialise the measures" walks a team through this; the steps
are here for a team doing it by hand.

## Installing the skill

The quickest way is the install skill,
[`sloop-measures-install`](../../sloop-measures-install/SKILL.md): say "install
the measures in this repository" and it copies this skill into the repository,
detects the sources, writes the configuration and the scheduled job, and shows
the first readings. It needs none of the other S Loop skills.

By hand, copy the `sloop-measures` folder into the directory your agent reads
skills from: `.claude/skills/` for Claude Code, `.agents/skills/` for most other
agents, or point the agent at it. Commit it, so the scheduled job can run the
script. The script needs Python 3.10 or later and git, and nothing else: there
is nothing to install.

```text
python3 .claude/skills/sloop-measures/scripts/measures.py --help
```

## One shared measures file, on the remote

A repository has one set of measures, and it lives on the remote, in the same
repository, in `measures/` on a branch of its own, `measures`. Nobody keeps a
private copy. Every command that reads or writes the measures, from a
developer's machine, an agent session or the scheduled job:

1. fetches the store's branch, the default branch and the tags;
2. checks that branch out into a temporary worktree, so the person's own
   working tree, branch and uncommitted changes are never touched;
3. reads the shared `measures/` files there, and for a command that writes,
   updates them, commits with a message starting `measures:` and pushes
   straight back to the remote;
4. where the push is refused because somebody else updated the file first,
   fetches again, recomputes from the newer copy and retries, up to three times;
5. removes the worktree.

`status` and `validate` therefore always report the remote's copy.

**The store's place is a branch of its own.** Most teams protect their default
branch, and a job that writes readings to it every night is refused. So
`init` keeps the measures, their configuration included, on the `measures`
branch from the first command:

```text
python3 <skill>/scripts/measures.py init --tag-pattern 'v*'
python3 <skill>/scripts/measures.py collect
```

The first command starts the branch empty, with only `measures/` in it, and
pushes it; nothing on the default branch changes, and no command after it
needs a flag to find the store. Changes, reverts and hotfixes are still read
from the default branch. `--branch <name>` names another branch. A team that
wants the store on the default branch, and lets the job push there, says so
with `init --store-on-default-branch`; a store kept on the default branch by an
earlier version is still found there.

**Moving a store to its own branch** takes one command:

```text
python3 <skill>/scripts/measures.py move-store
```

It copies `measures/` from the default branch to the `measures` branch (or
`--to <name>`), sets `store.branch` there and pushes it. The default branch is
left as it was: remove `measures/` from it through your usual review.

**The store is never edited by hand.** Every change to it goes through a
command, which validates what it writes. A wrong event is withdrawn, not
deleted (below), and `validate` fails on a duplicate identifier or two runs
that clash, so a hand edit that slipped through is found. A dashboard that
shows several repositories reads each one's `measures/` from its own store and
keeps no copy of its own.

## Recording the steps of a run

The S Loop records each step of a change as it ends, a fix included, so the
run can be read back from the repository:

```text
python3 <skill>/scripts/measures.py record-step --change 069 --step review --link F-01
python3 <skill>/scripts/measures.py record-step --change 069 --step fix --link F-01 --sha 1a2b3c4
```

Steps are `scope`, `scaffold`, `specify`, `build`, `review`, `fix`, `release`
and `verdict`. `status` lists each run with its number of steps and fixes.

**Claim the identifiers at Scope.** Two runs opened at once will otherwise
take the same next numbers. The `scope` step claims the change number and the
numbers and version the change will use, before any other work:

```text
python3 <skill>/scripts/measures.py record-step --change 070 --step scope --claim REQ-045 --claim T-12 --claim v2.10.0
```

The step records the branch it was run from (`--from-branch` where git cannot
tell, as in some CI jobs). A second run taking change 070 from another branch,
or any claim held by a run with no verdict yet, is refused, and the refusal
names the run that holds it. Take the next free number and record the scope
again.

**Record each step as it ends.** Every step keeps the time it was recorded as
well as the time it ended. A step recorded more than five minutes after it
ended is a backfill: give `--at` and say why with `--reason`, a short reference
such as `missed-at-merge`, and the step is marked so that `status` and the
dashboard show it apart from live ones. A `release` step is recorded once the
release is real: for a change with its own version, at the published release;
for a change with no version of its own, at its merge commit, linking the pull
request.

**Say where the change records are.** `verdicts` finds a run left open only
where its steps were recorded. Set `runs.records` in `measures/config.json` to
the path of the team's change records, with `{change}` where the identifier
goes, and it also finds each change that landed on the default branch with no
step recorded:

```json
"runs": { "records": "changes/{change}-*.md", "from": "2026-01-05" }
```

`changes/{change}/` suits a folder for each change. `from` is the first day a
landed record is looked at, so a team starting today is not asked for the
verdicts of old changes; empty, it is `measured_from`. `init --run-records`
sets the path. Such a change is closed by recording its `release` and its
`verdict`, each with `--at` and `--reason`.

**Withdraw, never edit.** A step recorded against the wrong change, or at the
wrong time, is withdrawn and recorded again:

```text
python3 <skill>/scripts/measures.py record-step --withdraw 'step:069:release:2026-12-08T16:00:00Z:v7' --reason wrong-time
```

The withdrawal is an event of its own; the withdrawn event stays in the
record, and no reading, run or page counts it. Any recorded event can be
withdrawn this way. One read from a source, such as a tag, is corrected at
that source and collected again. `--local` works on the current checkout, for a repository with no
remote or for working offline, and is never what the scheduled job uses.

## Initialising

```text
python3 <skill>/scripts/measures.py init --jira-project PAY --tag-pattern 'v*'
```

`init` writes `measures/config.json` in the current checkout and adds `.env` to
`.gitignore`. Commit both through the team's usual review: the configuration is
a decision the team makes, and only the readings are written by the tool. Then
run `collect --dry-run` to see the first readings and the data quality before
anything is saved. [config-example.json](config-example.json) is a complete
configuration.

## Deployments

`deployments.source` names exactly one source of truth.

- **`tags`, the default.** Each tag matching `tag_pattern` is a production
  deployment at the tag's date. The work item keys in the commits since the
  previous matching tag are the items it carried.
- **`recorded`.** The deployment job records each deployment as it finishes
  with `measures.py record-deployment --ref <id> --sha <commit>`; the step is
  at the foot of [workflow-example.yml](workflow-example.yml).
- **`handovers`.** Each release handover written by Ship, matching
  `handover_glob`, carries one line the script reads:

  ```markdown
  <!-- sloop-release: {"release": "2026.12.1", "at": "2026-12-01T14:30:00Z", "sha": "a46dfdc", "environment": "production"} -->
  ```

A handover line may also carry `"unplanned": true`, for a release made to fix or
undo something in production, and `"checks": "passed"` or `"failed"`, for
whether every required check on the deployed commit had passed.

A deployment counts as the change reaching production with its full CI passed
only when its check result is not failed (see [Check results](#check-results)).
Set `"require_passed_checks": false` under `deployments` to count every
deployment whatever its checks.

## The three stop points

Change lead time stops at production. Two more stop points sit either side of
it, each with its own signal, and each is off until the team sets it up:

| Stop point | Configuration | Measure |
|---|---|---|
| A version is released | `stages.version` | time to version |
| In production, full CI passed | `deployments` | change lead time |
| Released to customers | `stages.customer` | time to customer |

Each of `stages.version` and `stages.customer` takes one source:

- **`tags`.** Each tag matching the stage's `tag_pattern` marks the stop point
  at the tag's date. Use a pattern that tells the stages apart, for example
  `v*` for versions, `deploy-*` for production and `ga-*` for customer
  releases. Where the same tags mark two stop points, give both the same
  pattern: the two readings then match, which is itself a finding.
- **`releases`.** Each release published on the code host marks the stop
  point when it was published; drafts and pre-releases are left out, and a
  `tag_pattern` narrows the releases read. Use it where publishing a release is
  what makes a version available to the people it is for. The GitHub adapter
  reads them with the job's `GITHUB_TOKEN`, from `GITHUB_REPOSITORY`, the
  `origin` remote or the stage's `repository`.
- **`recorded`.** The pipeline step that publishes a version, or releases to
  customers, records it as it happens:

  ```text
  python3 <skill>/scripts/measures.py record-release --stage version --ref 1.4.0 --sha "$COMMIT"
  python3 <skill>/scripts/measures.py record-release --stage customer --ref store-2026-12-08 --of 1.4.0
  ```

  A customer release may name the version it released with `--of` instead of
  a commit. The steps are at the foot of
  [workflow-example.yml](workflow-example.yml).
- **`handovers`.** Ship's handover carries one more `sloop-release` line with
  `"stage": "version"` or `"stage": "customer"`. A line with no stage is a
  production deployment.

Set them when initialising, for example:

```text
python3 <skill>/scripts/measures.py init --tag-pattern 'deploy-*' \
  --version-source tags --version-tag-pattern 'v*' \
  --customer-source recorded
```

or edit `stages` in `measures/config.json`. The installer asks for each.

Work item keys are joined to deployments through commit messages, so put the
key in each commit or squash-merge title. The status report gives the share of
deployments with no key; a high share means the cycle time is being read from
a minority of the work.

## Where a ticket is opened

`work_items.browse_url` is the address at which a person opens a ticket, with
one placeholder: `{key}` for the whole key, such as `PAY-12`, or `{number}` for
the digits after its last hyphen, such as `12`. For example
`https://yourteam.atlassian.net/browse/{key}`, or `init --browse-url` with the
same value. It must start with `https://` and carry exactly one placeholder;
`validate` reports any other value as a configuration error naming the setting,
and `collect` leaves it out. Each collection writes it into the measures file
as `tracker.browse_url`, beside `tracker.source`, so a dashboard or any other
reader can turn a key into a link without a configuration of its own. For
GitHub Issues and pull requests it is derived from the repository when not set
(`/issues/{number}` or `/pull/{number}`, on `GITHUB_SERVER_URL` where that is
set); for any other tracker there is no default, and it is never taken from the
collector's environment. This setting is the only place a tracker's address is
kept in the repository, so an internal address reaches a committed, possibly
public, file only when the team put it there on purpose. Leave it empty to keep
tickets as plain keys.

## Work items: Jira Cloud

The adapter uses the enhanced search endpoint, `/rest/api/3/search/jql`, with
each issue's changelog, and reads only keys, status categories and times. Each
run asks only for issues updated since the last run's cursor, less a day for
safety; the first run looks back `lookback_days`.

Create a service account with browse permission on the configured projects and
nothing more, and give it an API token. Atlassian's API tokens carry an expiry
date: when one lapses the source is recorded as `auth_failed` and the readings
that need it say `source_failed`, never a quiet zero, so plan the rotation.

## Work items: GitHub Issues

Where the stories are kept in GitHub Issues, set `work_items.source` to
`github`, or run `init --work-items github`. The code host and the work tracker
are chosen apart: a repository on GitHub can keep its stories in Jira, and a
repository elsewhere can keep them in GitHub Issues by setting
`work_items.repository` to the `owner/name` that holds them.

A GitHub Project's Status field keeps no history the API can read, so the
adapter reads each issue's timeline instead:

- **Started** is the earliest of three moments: a label in
  `work_items.started_labels` (by default `in progress`) being added, a pull
  request being linked to the issue, and the first commit on a branch named for
  it, such as `12-fix-export` or `feature/issue-12`. A Project workflow that
  adds the label when a card moves to In Progress makes the board the signal.
- **Done** is the last time the issue was closed as completed, while it is
  still closed that way. Reopening does not restart the clock, and an issue
  closed as not planned is never done.
- **Incidents** are issues carrying `failures.incident_label` (by default
  `incident`), opened and resolved when the issue was, and linked to the issues
  their body names. Only the numbers are kept.

Commits name an issue as `#12` or `owner/name#12`. A squash merge titled with
its pull request's number, `(#40)`, carries the issues that pull request is
linked to. The adapter needs a token that can read issues: in GitHub Actions,
the job's own `GITHUB_TOKEN` with `issues: read`, as in
[workflow-example.yml](workflow-example.yml). Each run asks only for issues
updated since the last run, and the readings say `source_failed` if the token
cannot read them.

## Work items: pull requests

A team that keeps no work tracker can treat each pull request as the work
item: set `work_items.source` to `pull_requests`, or run
`init --work-items pull_requests`; the installer does this by default on
GitHub when the commits name no tracker's keys. A pull request starts at the
earlier of being opened and its first commit being written, and is done when
merged; one closed without merging is never done. A squash merge titled with
the pull request's number, `(#40)`, joins it to the deployment that ships it,
so cycle time reads from opening the work to running in production. The
adapter needs `pull-requests: read`, as in
[workflow-example.yml](workflow-example.yml).

## Failures

Reverts and hotfixes are read from git with no configuration. A commit whose
subject matches `rework.fix_pattern` (by default "Fix ...", "Fixes ...",
"fix(scope): ...", "Bugfix ..." or "hotfix ...") makes its own deployment
rework, and does not mark the deployment before it as failed; narrow the
pattern where a team names other work that way. So is a release
shipped with a failed check, once check results are read (below): it is a
failure attributed to itself, recovered by the next release whose checks
passed. `failures.sources` lists which of `reverts`, `hotfixes`,
`failed_checks` and `recorded` are read; all four are on by default. A rollback or an
incident with no tracker record is recorded with
`measures.py record-failure --deployment <ref> --kind rollback --ref <id>`. To
read incidents from Jira, set `failures.incident_jql`; an incident is
attributed through its issue links to the work items a deployment shipped.
Where stories are kept in GitHub Issues, an issue labelled `incident` is an
incident, attributed through the issues its body names.

## Commits and lead time

Change lead time reads every commit between one deployment and the one before
it, timed by its author date. It needs nothing configured. Merge commits and the
script's own `measures:` commits are left out, and so is the first deployment in
the record, whose range has no start.

## Check results

Releases shipped past a failed check needs to know, for each deployment, whether
the deployed commit had a failed check. Set `checks.source` to `github` and the
script reads the check runs and commit statuses for each deployed commit, up to
200 a run, with the job's `GITHUB_TOKEN`; the repository is read from
`GITHUB_REPOSITORY` or the `origin` remote, or set in `checks.repository`. List
the required checks in `checks.names` (`init --check-name`, or the installer's `--check-name`, repeated) to ignore
optional ones and the release jobs themselves; a name is the one the commit shows, which on GitHub is the
job's name, not the workflow's. The measures job's own check, `sloop-measures`, is never counted unless named. Elsewhere, record
the result as each deployment happens with `record-deployment --checks failed`,
or put `"checks"` in the handover line.

## Recovery

A revert or hotfix recovers its failed deployment when the deployment that
ships it goes out, and an incident read from Jira recovers it when the incident
is resolved, with nothing configured. A rollback, or a recovery the records do
not show, is recorded with
`measures.py record-recovery --deployment <ref> --ref <id> --at <time>`.

## Obligations

Obligations discharged reads the `sloop-obligations` line in each release
handover, written by Ship from the obligations file's selected set:

```markdown
<!-- sloop-obligations: {"release": "2026.12.1", "discharged": ["OB-01", "OB-02"], "outstanding": ["OB-03"]} -->
```

Where each selected obligation is encoded as a check in CI, as S-scaffold-05
asks, read them from the checks instead: set `obligations` to
`{"source": "checks", "names": ["policy", "licences"]}`, or run `init` with
`--obligation-check policy --obligation-check licences`. At each release a
named check that passed on the released commit is discharged and one that
failed or did not run is outstanding. Check results must be read
(`checks.source`), since the same lookup serves both.

A team not using the S Loop records the same at each release with
`measures.py record-obligations --release <ref> --discharged OB-01,OB-02
--outstanding OB-03`, or leaves the measure reading "no source", which affects
nothing else.

## Sprints

Every measure is read for each sprint as well as each month, and the dashboard
draws every trend by sprint. A sprint is fourteen days counted from 2024-01-01,
a Monday, unless the configuration says otherwise. Set the team's own:

```json
"sprints": {"start": "2026-01-05", "length_days": 14}
```

`start` is the first day of any one sprint, past or future; the rest follow
from it. Deployment frequency is read per sprint of that length. The installer asks
for both, the first day of a sprint and the cadence in weeks, and writes them
here; `measures.py init --sprint-start --sprint-days` does the same.

## Where the measures start

A team that adopts the S Loop part way through a repository's life can start
the measures on the day it did, so the readings and the dashboard show the
work done under the loop and nothing from before it:

```json
"measured_from": "2026-12-17"
```

The events before that day stay in the store, untouched; no reading counts
them, except a commit written or an item started before the day whose clock
stops on or after it. Empty, the default, counts the whole record. Set the
first day of a sprint to the same day if the sprints should start with it.

## Making every measure readable

A measure reads "no source" until the record it is computed from is set up,
and the dashboard draws no trend for it. To have every measure read, and every
item of the dashboard show a trend, set up each of these:

| Measure | Needs | Set up with |
|---|---|---|
| Cycle time | work items | `work_items.source`: `jira`, `github` or `pull_requests` |
| Change lead time, deployment frequency, rework rate | deployments | `deployments.source`, with tags by default |
| Time to version | the version stop point | `stages.version.source` |
| Time to customer | the customer stop point | `stages.customer.source` |
| Change failure rate, recovery time | failures | on by default; `checks.source` adds failed checks, `failures.incident_jql` or the `incident` label adds incidents |
| Releases shipped past a failed check | check results | `checks.source` and `checks.names` |
| Obligations discharged | obligations | the release handovers, or `obligations` with `source` `checks` |

Then run `collect --dry-run` and read the `sources` block: every source should
say `ok`. A reading that says `insufficient_evidence` is not a set-up fault; it
fills in as the record grows, and the dashboard's trend by sprint shows it
growing. Recovery time in particular reads only once three failures have been
recovered in a period, which a healthy repository may take a long time to
reach.

## Several teams, one repository: the ledger

Set `ledger.source` to `github` (`init --ledger github`, and the installer's
default on GitHub) and every merged pull request is recorded with its team, its
stories and its feature, then reconciled with the release that carried it
([definitions.md](definitions.md), "The ledger"). Say how a pull request names
its team with `--team-marker`:

| Marker | A pull request says its team by |
|---|---|
| `label` (the default) | a label `team:<name>`; change the prefix in `ledger.team.label_prefix` |
| `codeowners` | the CODEOWNERS owner of most of the files it changed |
| `branch` | its branch's prefix, `payments/pay-12-export` |
| `title` | its title's prefix, `payments: export totals` |

Name the teams with `--team` (repeated) to count only those; leave it out to
count whatever the marker says. A feature is a label `feature:<name>`. Stories
are the work item keys in the pull request's title, body and branch, so a
squash merge that keeps `PAY-12` in its title is enough. `--ledger-authors`
keeps each author's login, which is what lets a person draw a page of their
own pull requests; leave it off and no login is stored.

The configuration the team reviews is `measures/config.json` on the default
branch. The store keeps a copy and takes each change merged there at the next
collection, so a team is added, or a check named, by an ordinary pull request.

A pull request with several team labels counts for each team it names. One
that names a team missing from `--team` has no team, and the page says which
name was not listed, so add the team or correct the label. A pull request
merged into another pull request's branch is carried to release by that one,
and a bot's pull request is counted apart. A label added after the merge is
picked up by the next collection.

Three things about GitHub are worth knowing before the first week. A commit
whose message holds `[skip ci]` starts no workflow, the measures job included,
and a squash merge keeps that text when the pull request has one commit. A
release published by a workflow with its own `GITHUB_TOKEN` starts no further
workflow, so the job's `release` trigger fires only for a release a person or
an app token publishes: name that workflow with the installer's
`--release-workflow`, and the job runs when it finishes (a `workflow_run`
trigger, which a job's own token does set off), or leave it to the next push
or the night's run. And every
check on the released commit counts unless `checks.names` says which must
pass, so an advisory scan that always fails holds every release back: name the
required checks with `--check-name`, by the name the commit shows, which on
GitHub is the job's name and not the workflow's. When the named checks change,
the results already read are read again.

The job is written hardened, so a repository that tests its own workflows
passes it unchanged: it starts read-only and gives the one job its write,
pins both actions to a commit, writes no value into a shell script, and its
checkout leaves no token on disk. The script hands the job's token to git for
each fetch and push instead, and stores it nowhere. A step added elsewhere
that writes to the store, such as `record-deployment` in a deployment job,
needs `GITHUB_TOKEN` in its `env` for the same reason.

The job's own `GITHUB_TOKEN` reads the pull requests with the `pull-requests:
read` permission the example job already asks for. Nothing is recorded by a
person's agent: the job runs on every merge, every published release and every
night.

## The dashboard

`measures.py dashboard --store` writes the dashboard specified in
[dashboard.md](dashboard.md) into the store, as `measures/dashboard.html`
beside `measures.json`, and pushes it: one HTML page with every measure's
trend, the stages, where a change waits, the S Loop runs, the runs waiting for
a verdict and the data quality. The nightly job does this after each
collection, so the page is on the store branch the next morning with nothing
else running; open it from there or publish that file as a static page.
`--out <file>` writes it anywhere else. The page says when the store was last
collected, and warns when that is more than two days before it was drawn; so
does `status`. A team building its own dashboard follows the same
specification.

With a ledger, the same command also keeps one page for each team, in
`measures/teams/<team>.html`, and anyone can draw a page of their own pull
requests with `measures.py dashboard --author <login> --out my-measures.html`,
which is never kept in the store. Every page is one static HTML file with no
script, so it opens the same in a browser, in Claude as an artifact, or in any
other agent that can show a file.

## The measures as RDF

`measures.py rdf` prints the shared readings as Turtle in the terms of the
measures ontology, [`../ontology/ontology.ttl`](../ontology/ontology.ttl). Check
them against the ontology's shapes with the Skill-O validator:

```text
pip install skill-o
python3 <skill>/scripts/measures.py rdf > readings.ttl
skill-o check <skill> readings.ttl
```

The readings are named under `urn:sloop-measures:<date>:` unless you give
`--base`. Where you publish them, pass your own address, for example
`--base https://measures.example.org/shop/`, so each reading has an address
you control.

## Hosting the ontology

The ontology's address is specific to whoever hosts it. Its name,
`https://dromologue.ai/ns/sloop#`, is an identifier: it is what makes the
skills one Skill-O practice, so keep it unchanged in every skill and every
record. Nothing needs it to resolve. Every skill carries its own copy in
`ontology/`, and the validator and `measures.py rdf` read that copy.

A team that wants the ontology readable on the web publishes the `ontology/`
folder at an address of its own, such as `https://example.org/ontology/sloop/`,
and points to that address in its own documentation and catalogues. The files
are the same wherever they are hosted, so records written against one copy
check against any other.

## Secrets

No credential is ever written to the repository, the measures file, the event
files or the logs. The script reads them from the environment:

| Variable | For |
|---|---|
| `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN` | reading work items and incidents |
| `CONFLUENCE_BASE_URL`, `CONFLUENCE_EMAIL`, `CONFLUENCE_API_TOKEN` | publishing the page, with write access to that page only |
| `GITHUB_TOKEN` | reading check results and GitHub issues, with read access to checks, statuses and issues |

On a developer machine they come from the operating system's keychain or a
git-ignored `.env` loaded by the shell. Keep the publishing credential
separate from the reading one, so the collector stays read-only. Use a
service account that can read the named projects and nothing else, and
replace its token on a schedule.

### No stored secret within reach of a branch

On GitHub a push to any branch runs that branch's copy of the workflow and of
the script. A repository or organisation secret is given to any workflow on
any branch, so whoever can push a branch can read it, simply by editing the
workflow on that branch; no review stands in the way. The measures job runs
on every push, so a tracker's token kept as a repository secret would be
within reach of every person and every agent with write access.

The job is therefore written as two, and the secrets are kept where GitHub
itself refuses them to a branch:

- `sloop-measures` runs on the default branch alone and takes the tracker's
  credentials from the **environment** `sloop-measures`.
- `sloop-measures-branch` runs for every other ref, is handed no stored
  secret, and collects with `collect --no-secrets`: everything the run's own
  token reaches is read, and the tracker's last state is kept.

The `if:` lines in the workflow only save a wasted run, since a branch can
edit them. The control is the environment, and it holds only with both parts:

1. Create the environment and restrict it to the default branch (Settings,
   Environments, `sloop-measures`, Deployment branches and tags: Selected
   branches and tags, the default branch alone):

   ```sh
   gh api -X PUT repos/OWNER/REPO/environments/sloop-measures --input - \
     <<< '{"deployment_branch_policy":{"protected_branches":false,"custom_branch_policies":true}}'
   gh api -X POST repos/OWNER/REPO/environments/sloop-measures/deployment-branch-policies \
     -f name=main -f type=branch
   ```

2. Add the credentials as secrets of that environment, and of nothing else:

   ```sh
   gh secret set JIRA_BASE_URL  --env sloop-measures
   gh secret set JIRA_EMAIL     --env sloop-measures
   gh secret set JIRA_API_TOKEN --env sloop-measures
   ```

   Delete any repository or organisation secret of the same name
   (`gh secret delete JIRA_API_TOKEN`), and replace a token that was ever
   kept as one: it must be treated as read.

A run from any other branch or tag that names the environment is refused by
GitHub before it starts, whatever its workflow says. Protect the default
branch itself with required review, so that the copy of the script the
trusted job runs has been read by a second person; for a stricter house, add
required reviewers to the environment, at the cost of an approval per run.
Should a token still reach a branch's run, the script puts it down unused and
the run warns that it must be moved and replaced.

The script's own handling follows the same rule. A credential is sent only to
an `https://` address, a redirect is refused, so it is never repeated to
another host, git is never started with a tracker's credential in its
environment, and the run's token is handed to git in the command's
environment, never on a command line or on disk. Secrets are not given to
workflows run from forks: never switch the job to `pull_request_target`.

Other code hosts have the same shape under other names: keep the tracker's
credential in a protected variable (GitLab), a secured environment (Bitbucket)
or a variable group with a branch check (Azure DevOps), given to the default
branch alone, and run `collect --no-secrets` everywhere else.

In an agent session the Atlassian Rovo MCP server, signed in with OAuth, is the
easier way to explore Jira and explain a reading. The figures still come only
from the script.

## The scheduled job and every commit

[workflow-example.yml](workflow-example.yml) runs `collect` on every push and
every night with the full history (with the tracker's credentials on the
default branch alone, and `collect --no-secrets` on every other ref), leaving out pushes to the store's own
branch, in one concurrency group so two runs never race, and writes the
status to the job summary. The deployment step, where used, joins the same
group.

Between those runs, every S Loop skill that commits runs
`measures.py collect --on-commit` straight after the commit. It reads git,
tags, handovers and recorded events only, and keeps the work tracker's, the
check results' and the code host's releases as the last full collection left
them, so it needs no secrets and a developer's machine never marks a source as
failed. It pushes only when a reading changed, as every collection does.

## The Confluence page

`measures.py publish` overwrites the page named by `confluence.page_id` with a
table generated from the shared measures file, headed by a line saying the
repository file is the source of truth. `publish --dry-run` prints the page
body. Never edit the figures on the page: the next run overwrites them.

## Privacy

The files hold keys, timestamps and counts. No summary, title, description,
name, email address or assignee is read into an event, with one exception the
team chooses: where `ledger.authors` is on, a merged pull request keeps its
author's login. The schema refuses
any event that carries a field outside its list. Issue titles often name
clients; keeping them out is what lets the measures sit in an open repository.
Events never hold an address either: the one address in the measures file is
`tracker.browse_url`, and only as the team set it or as derived from a GitHub
repository.
