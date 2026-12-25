---
area: http-apis
version: 1
sourced: no
---

# Specialist: HTTP APIs

## Scope

In: methods, status codes and headers, inputs, outputs and errors of each call, safe retries of a repeated request. Out: everything else.

## Concepts

| id | meaning | requires |
|----|---------|----------|
| http-basics | Methods, status codes and headers | none |
| api-design | Inputs, outputs and errors of each call | http-basics |
| idempotency | Safe retries of a repeated request | api-design |

## Levels

- 1: recalls and explains the idea.
- 2: applies it with prompting.
- 3: applies it to a new brief without help.
- 4: changes the design for a new constraint and defends the cost.

## Judging requirements

- "A retry creates no duplicate": met when a key or constraint stops the second write.

## Assignment types

- Design or build a small piece for a short brief.

## Accepted submissions

- Markdown or code.

## Ways to check work

- Read the work against the brief. Behaviour under load cannot be checked.

## Defence prompts

- The client times out and sends the request again. What happens?

## Interview questions

- Level 1: Explain it in your own words.
- Level 2: Apply it to a small case.

## Common misconceptions

- "A timeout means the request failed."

## Safety notes

- Use no real credentials.

## Sources

Unsourced: a test fixture written without web access.

## Changes

- version 1: first version. Marker copy-check-7731.
