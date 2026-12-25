---
area: python-coding
version: 1
sourced: no
---

# Specialist: Python coding

## Scope

In: data structures, behaviour at boundaries, time and memory cost of small Python components. Out: deployment and frameworks.

## Concepts

| id | meaning | requires |
|----|---------|----------|
| rate-limiting | Limiting how many requests a key may make in a period | none |

## Levels

- 1: recalls and explains the idea.
- 2: applies it with prompting.
- 3: applies it to a new brief without help.
- 4: changes the design for a new constraint and defends the cost.

## Judging requirements

- "At most N in any window": met when no choice of call times gets more than N accepted within one window length. Try calls just before and after a boundary.
- "Cost is explained": met when time and memory are stated for the structure used and match the code.

## Assignment types

- Build a small component with a stated interface.

## Accepted submissions

- Python files and a short note.

## Ways to check work

- Read the code against each requirement; run small call sequences. Behaviour under concurrent load is not checked.

## Defence prompts

- What happens to a burst that arrives just before and just after a boundary?

## Interview questions

- Level 1: What does a rate limiter do?
- Level 2: Count the requests of the last minute.

## Common misconceptions

- "Resetting a counter every period limits every period-long window."

## Safety notes

- Use no real credentials.

## Sources

Unsourced: a test fixture written without web access.

## Changes

- version 1: first version.
