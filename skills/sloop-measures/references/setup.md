# Setting up the measures

How to install the skill, configure the sources, keep the secrets, and run the
scheduled job. "Initialise the measures" walks a team through this; the steps
are here for a team doing it by hand.

## Installing the skill

Copy the `sloop-measures` folder into the directory your agent reads skills
from, beside the other S Loop skills: `.claude/skills/` for Claude Code, or the
equivalent for your agent, or point the agent at it. The script needs Python
3.10 or later and git, and nothing else: there is nothing to install.

```text
python3 .claude/skills/sloop-measures/scripts/measures.py --help
```

## One shared measures file, on the remote

A repository has one set of measures, and it lives on the remote, normally on
the default branch, in `measures/`. Nobody keeps a private copy. Every command
that reads or writes the measures, from a developer's machine, an agent session
or the scheduled job:

1. fetches the remote's default branch and its tags;
2. checks that branch out into a temporary worktree, so the person's own
   working tree, branch and uncommitted changes are never touched;
3. reads the shared `measures/` files there, and for a command that writes,
   updates them, commits with a message starting `measures:` and pushes
   straight back to the remote;
4. where the push is refused because somebody else updated the file first,
   fetches again, recomputes from the newer copy and retries, up to three times;
5. removes the worktree.

`status` and `validate` therefore always report the remote's copy. Where a
branch protection rule refuses the push, the command says so and exits without
failing anything; set `store.branch` in `measures/config.json` to a branch the
job may push to, such as `measures`, and every command will use that branch
instead. `--local` works on the current checkout, for a repository with no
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

Work item keys are joined to deployments through commit messages, so put the
key in each commit or squash-merge title. The status report gives the share of
deployments with no key; a high share means the cycle time is being read from
a minority of the work.

## Work items: Jira Cloud

The adapter uses the enhanced search endpoint, `/rest/api/3/search/jql`, with
each issue's changelog, and reads only keys, status categories and times. Each
run asks only for issues updated since the last run's cursor, less a day for
safety; the first run looks back `lookback_days`.

Create a service account with browse permission on the configured projects and
nothing more, and give it an API token. Atlassian's API tokens carry an expiry
date: when one lapses the source is recorded as `auth_failed` and the readings
that need it say `source_failed`, never a quiet zero, so plan the rotation.

## Failures

Reverts and hotfixes are read from git with no configuration. A rollback or an
incident with no tracker record is recorded with
`measures.py record-failure --deployment <ref> --kind rollback --ref <id>`. To
read incidents from Jira, set `failures.incident_jql`; an incident is
attributed through its issue links to the work items a deployment shipped.

## Secrets

No credential is ever written to the repository, the measures file, the event
files or the logs. The script reads them from the environment:

| Variable | For |
|---|---|
| `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN` | reading work items and incidents |
| `CONFLUENCE_BASE_URL`, `CONFLUENCE_EMAIL`, `CONFLUENCE_API_TOKEN` | publishing the page, with write access to that page only |

In CI they come from the platform's secret store. On a developer machine they
come from the operating system's keychain or a git-ignored `.env` loaded by the
shell. Keep the publishing credential separate from the reading one, so the
collector stays read-only.

In an agent session the Atlassian Rovo MCP server, signed in with OAuth, is the
easier way to explore Jira and explain a reading. The figures still come only
from the script.

## The scheduled job

[workflow-example.yml](workflow-example.yml) runs `collect` nightly with the
full history, in one concurrency group so two runs never race, and writes the
status to the job summary. The deployment step, where used, joins the same
group.

## The Confluence page

`measures.py publish` overwrites the page named by `confluence.page_id` with a
table generated from the shared measures file, headed by a line saying the
repository file is the source of truth. `publish --dry-run` prints the page
body. Never edit the figures on the page: the next run overwrites them.

## Privacy

The files hold keys, timestamps and counts. No summary, title, description,
name, email address or assignee is read into an event, and the schema refuses
any event that carries a field outside its list. Issue titles often name
clients; keeping them out is what lets the measures sit in an open repository.
