# Security policy

## Supported versions

Security fixes go into the latest published GitHub release. Upgrade from the newest release, or install the wheel or sdist and check `SHA256SUMS`.

## Reporting a vulnerability

Do not open a public issue. Use GitHub private vulnerability reporting:

[Report a vulnerability](https://github.com/Akashdeep-Patra/mcp-sources/security/advisories/new)

Include the affected version, platform, reproduction steps, and impact. Reports are acknowledged as soon as possible, and disclosure is coordinated after a fix is available.

## Scope

`mcp-sources` runs locally over stdio and calls GitHub and Notion. Areas of interest include:

- Token leakage in logs, tool errors, or tool output.
- SQLite path traversal or writes outside `SQLITE_PATH`.
- DDL or writes that bypass tool limits, especially `sqlite_execute_ddl`.
- Unsafe handling of GitHub or Notion responses.
- Release files or checksums that do not match the published source.
