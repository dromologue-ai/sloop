# Security

The S Loop is run inside other people's repositories, some of them banks', so
it is written to be safe by default and to say plainly what it relies on.

## Reporting a fault

Report a suspected vulnerability privately, through
[GitHub's private reporting](https://github.com/dromologue-ai/sloop/security/advisories/new),
not in a public issue. Say what you found, where, and how to reproduce it. You
will have an answer within five working days, and a fix or a stated plan
within thirty.

## What the S Loop holds to

- **No stored secret within reach of a branch.** A workflow the S Loop writes
  hands a stored secret only to a job that runs on the default branch and
  takes it from an environment restricted to that branch. Every other ref
  collects with `--no-secrets`. The reasoning and the two commands are in
  [skills/sloop-measures/references/setup.md](skills/sloop-measures/references/setup.md),
  "No stored secret within reach of a branch".
- **Least privilege.** Every workflow starts with read access to the contents
  and nothing else; a job is given the one write it needs. Trackers are read
  with a read-only service account.
- **Pinned actions.** Every action is pinned to a commit, and an update bot
  moves the pins.
- **No token on disk or on a command line.** Checkouts keep no credential. The
  run's token is handed to git in the command's environment for the one
  command that needs it.
- **Credentials go where the team named, encrypted.** `https://` only, and no
  redirect is followed with a credential.
- **Nothing written into a shell script.** No value from an event, a branch
  name or a commit message is interpolated into a command.
- **No workflow runs a fork's code with secrets.** Nothing uses
  `pull_request_target`.
- **The scripts have no dependencies.** They are standard-library Python, so
  there is no package to be substituted. What the S Loop does fetch (its own
  skills at a tag, the ontology builder skills, superpowers) is checked
  against a lock or unpacked with links and paths outside the target refused.
- **The measures store holds keys and timestamps only**, never summaries,
  names or descriptions, and never an internal address a team did not choose
  to write there.

## What it relies on, and cannot do for you

- Anyone with write access to a repository can change a workflow on a branch.
  Environment secrets and a protected default branch are what contain that;
  both are settings of the repository, which the S Loop describes and cannot
  set.
- A tracker's token that was ever kept as a repository secret, with the
  measures job installed from S Loop 3.3.0 or earlier, must be treated as
  read: replace it.
- The store's branch can be written by anyone who can push. It carries
  readings, not controls; the configuration the collector obeys is always the
  default branch's reviewed copy.
