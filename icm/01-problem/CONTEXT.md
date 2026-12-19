# Problem

## Goal
Build an MCP server that connects GitHub, Notion, and a local SQLite database to an AI agent, with per-source failure isolation, auth, and least-privilege tools.

## Constraints
- Python with the official MCP Python SDK
- Each source fails on its own; the other two keep answering
- Narrow tool set with least privilege
- README explains auth per source and known limits
- No secrets in logs

## Starting Point
Run `icm session`, then build the first source (GitHub) end to end before adding the next.
