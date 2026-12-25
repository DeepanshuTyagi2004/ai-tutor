---
area: system-design
version: 1
sourced: no
---

# Specialist: System design

## Scope

In: requests, responses and status codes, choosing and modelling a data store, keeping copies of data close to readers, timeouts, retries and degraded service, moving work out of the request path. Out: everything else.

## Concepts

| id | meaning | requires |
|----|---------|----------|
| http-basics | Requests, responses and status codes | none |
| storage | Choosing and modelling a data store | http-basics |
| caching | Keeping copies of data close to readers | storage |
| failure-handling | Timeouts, retries and degraded service | storage |
| queues | Moving work out of the request path | storage |

## Levels

- 1: recalls and explains the idea.
- 2: applies it with prompting.
- 3: applies it to a new brief without help.
- 4: changes the design for a new constraint and defends the cost.

## Judging requirements

- "Reads stay fast": met when the design says what is cached, where, and how it goes stale.

## Assignment types

- Design or build a small piece for a short brief.

## Accepted submissions

- Markdown or code.

## Ways to check work

- Read the work against the brief. Behaviour under load cannot be checked.

## Defence prompts

- The cache is lost at peak traffic. What happens?

## Interview questions

- Level 1: Explain it in your own words.
- Level 2: Apply it to a small case.

## Common misconceptions

- "A cache is durable storage."

## Safety notes

- Use no real credentials.

## Sources

Unsourced: a test fixture written without web access.

## Changes

- version 1: first version.
