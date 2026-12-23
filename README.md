# Permit Copilot

A Python MCP server that lets a permit caseworker ask Claude what is holding up an application, using live data from Salesforce Public Sector Solutions.

Personal project by Omar Hernandez. The customer, the City of Riverton, is fictional and all data is generated. **Status: the five read-only tools work; none of them changes Salesforce data.**

## What it answers

| Question | Tool |
|---|---|
| Which applications are stalled? | `search_applications` |
| What is the status of this one? | `get_application` |
| Which documents, licenses or fees are missing? | `check_requirements` |
| Did it pass inspection, and what failed? | `get_inspections` |
| What is blocking the backlog? | `backlog_summary` |

## How it works

Claude Desktop → MCP server (Python) → Salesforce, through a JWT login and fixed SOQL queries.

- **Code decides, the model explains.** Python works out what is missing; Claude gets the verdict.
- **No free-form queries.** Claude can only call these five tools, with validated inputs.
- **Personal data is reduced before Claude sees it.** Applicants appear as initials. Emails, phones and SSNs in notes are masked; names in notes are not yet.
- **Every tool call that runs is logged**, with its arguments, outcome and duration.
- **Standard Salesforce objects only.** No custom objects were added.

## Results so far

- **Correctness:** tool results matched the seeded data for all 40 applications, and all 4 backlog checks passed. This tests the tools, not Claude's answers.
- **Speed:** `backlog_summary` covers 34 open applications with 6 queries, a count that a unit test holds at 300 applications. It took 0.82 seconds in a test run and 1.7 to 3.7 seconds in Claude Desktop. One at a time, I estimate about 28 seconds.

## Not built yet

- **Concurrent queries:** the 6 backlog queries still run one after another.
- **Writes with human approval:** a caseworker will approve each change before it is saved.
- **Evaluations of Claude's answers:** tool choice, accuracy, and instructions hidden in notes.

Before any production use, I would also replace the shared integration user, whose permissions are still broader than it needs, with per-user login.

## Run it

Needs Python 3.12, [uv](https://docs.astral.sh/uv/) and a Public Sector Solutions org with JWT login. Fill in `.env` from `.env.example`, then run `uv sync`, `uv run python seed/seed_org.py` and `uv run permit-copilot`.
