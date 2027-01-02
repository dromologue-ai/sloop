# Rules for agents working in this repository

An agent that changes this repository follows [CONTRIBUTING.md](CONTRIBUTING.md) like anybody else, and runs each change
through the loop the repository describes. Four standing orders from the maintainer (2 January 2027) sit on top of that.

- **Keep working unattended.** A question for the maintainer is put once and does not stop the rest of the work. What
  cannot be undone, and anything that would weaken a check, still waits for the maintainer. So does the merge into
  `main`, which needs the maintainer's approval.
- **Stay S Loop compliant.** Working unattended shortens no step: Scope, Scaffold, Specify and Ship all stand, with the
  review by somebody who did not write the change.
- **Waste no run.** Before any push, pass every step of `.github/workflows/ci.yml` with the commands it runs, in all of
  its jobs. Two of them ask whether something newer has been published (`python3 tools/ontology_skills.py --latest` and
  `python3 tools/superpowers.py --latest`) and fail on any change at all when it has, so start by running
  `python3 tools/ontology_skills.py` and commit what it changes. Bring the branch level with `main` first and push once.
  Never start a run to see what a check says. When a run does fail, read its log, fix the cause and pass the same step
  outside GitHub before pushing again.
- **Park what is failing.** A part that fails and needs more work, or an answer from the maintainer, moves to a branch
  of its own with no pull request, so that it starts no run. Say in the pull request of the rest what was parked and
  what it waits for, and go on with the rest.
