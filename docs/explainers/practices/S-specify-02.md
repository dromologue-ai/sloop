# S-specify-02: conditional behaviour is written as Given, When, Then

> Conditional behaviour is written as Given, When, Then.

## Why it matters

A criterion that describes behaviour under a condition has three parts: what is
true before, what starts it, and what must be true afterwards. Writing it as
Given, When, Then makes each part explicit, and each maps onto a test's
arrange, act and assert. The criterion can then be turned into a test without
interpretation, by a person or an agent.

## Without it

Conditions are buried in prose: "users with expired sessions should be
redirected appropriately". Two readers build two different tests. The
precondition nobody stated turns out to be the one that matters, and the test
passes in a state the real system never reaches.

## How it is measured

On each change the gate checks that every criterion describing conditional
behaviour carries the three clauses and that each maps onto a test's arrange,
act and assert. It is read off the specification.

Across changes none of the eight measures lists this move as evidence. The gate
is the reading.

Source: [sloop-specify](../../../skills/sloop-specify/SKILL.md), principle 2.
