# Evidence before claims

Runs in every step, on every change. One of the three practices of the spine,
which no change may switch off.

## Why it matters

Before saying anything passes, is fixed or is done, the person or agent
identifies the command that would show it, runs it in full after the last
change, reads the whole output and its exit code, and says what it shows. Each
kind of claim has its own evidence: the suite's output for "the tests pass",
the original symptom tested again for "it is fixed", the feature used end to
end for "it works". Words such as "should", "probably" and "seems to" in a claim
mean the check has not been run.

This matters more as agents do more of the work. An agent's report that it
succeeded is a statement about its belief. The diff and the checks are
statements about the system.

## Without it

Release records are built from claims nobody verified. A test suite passed
before the last edit and is reported as passing after it. A delegated task is
accepted on its summary. Each claim is reasonable on its own, and the release
goes out on a stack of them; when it fails, nobody can say which claim was
false.

## How it is measured

On each change the practice selection marks it on, always. Its gate is
[S-ship-10](../practices/S-ship-10.md): every claim of passing, fixed or done in
the release record cites a command and its output, run after the last change.
[S-method-08](../practices/S-method-08.md) checks the same for every step's
claims.

Across changes [releases shipped past a failed
check](../measures/releases-past-failed-check.md) lists S-ship-10 as evidence: it
reads how often a deployment's commit had a failed check, which is a claim of
passing made over output that said otherwise.

Source: [sloop-ship](../../../skills/sloop-ship/SKILL.md), the working
disciplines of implementation; [sloop-practices](../../../skills/sloop-practices/SKILL.md).
