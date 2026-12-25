---
area: valid
version: 1
sourced: yes
---

# Specialist: HTTP APIs

## Scope

**In:** requests, responses, status codes and retries.

**Out:** frontend code and network internals.

## Concepts

| id              | meaning                              | requires        |
|:----------------|:-------------------------------------|----------------:|
| `http-basics`   | Methods, status codes and headers    | none            |
| `api-design`    | Inputs, outputs and errors per call  | http-basics     |

| `retries` | What happens when a request is sent twice | api-design, http-basics |

## Levels

- 1: explains what a status code tells the caller.
- 2: designs one endpoint when prompted.
- 3: designs an API from a short brief without help.
- 4: changes the design for a new constraint and defends it.

## Judging requirements

### "A retried request must not create a duplicate"

Meets: names the key or constraint that stops the second write.

## Assignment types

- Design the API for a short brief.

## Accepted submissions

Markdown, OpenAPI files and code.

## Ways to check work

Read the contract against the brief. Behaviour under load cannot be checked.

## Defence prompts

- What happens if the client times out and sends the request again?

## Interview questions

- Level 1: What is the difference between PUT and POST?

## Common misconceptions

- "A timeout means the request failed."

## Safety notes

Use no real credentials in examples.

## Sources

- https://www.rfc-editor.org/rfc/rfc9110 - method and status code meanings. Opened 2026-12-25.

## Changes

- version 1: first version.
