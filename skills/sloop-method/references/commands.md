# The invocation phrases

Say one of these to the agent running the loop and it runs that step or phase. A
harness that offers its own commands may expose them as such; nothing
in this bundle installs commands, so the phrase does the same work everywhere.

| Phrase | Step | What it does |
|---|---|---|
| set up the S Loop | setup | read the repository, ask the thirteen setup questions, install the skills and superpowers, and write `sloop.json` |
| run the loop | start | begin at the chosen tier, or assess the current state |
| initialise | setup | create the specification, the coverage matrix, the plan and the constitution documents |
| review the principles | Scope | review or amend the constitution, versioned |
| scope this change | Scope | state the hypothesis, the boundary, the success and kill conditions |
| which practices | Scope | infer which working practices the change runs, and the signal behind each |
| validate the practices | Scaffold | the confirmer reads the selection against the plan and the obligations, and fixes it |
| select the obligations | Scaffold | select, confirm and freeze the obligations checked for this change |
| write the plan | Scaffold | the technical plan, with its constitution check |
| stand up the oracle | Scaffold | wire the coverage check and the obligation checks, and show each can go red |
| specify this | Specify | add or edit requirements, the what only |
| clarify | Specify | ask up to five targeted questions and write every answer back |
| bind the tests | Specify | generate tests carrying their markers |
| review focus | Specify | list the inputs the specification implies but no criterion exercises, and give each a criterion |
| debug this | Ship | reproduce, trace to the root cause, test the one hypothesis, then fix with a failing test first |
| review this | Ship | hand the change to a reviewer who did not build it, and answer each finding |
| verify | any | run the check behind a claim, read its output, and state what it shows |
| validate | Ship | run the suite and the coverage check, and report alignment |
| analyse | Ship | the advisory cross-artefact pass, which blocks nothing |
| checklist | Ship | unit tests for the requirements, not for the code |
| ship it | Ship | release, record the verdict, draft the delta that opens the next Scope |
| status | report | coverage, tier, constitution alignment, and which step you are in |
| initialise the measures | measures | read the repository, write the measures configuration, add the nightly job and show the first readings |
| take the measures | measures | collect from every source and show the readings; save them to the shared file on the remote when asked |
| measures status | measures | report the shared measures file: what is current, what cannot be read and why |
| define a measure | measures | write or change a definition, raise its version, and recompute the history under it |
