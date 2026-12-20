# Reflection

## What worked
- ICM folders provided clear sequencing
- Plain-file lessons persisted context across sessions and agents
- The built-in Go graph engine added code and doc exploration without extra runtimes

## Improvements
- Add project-specific details to each `CONTEXT.md`
- Keep lessons short, specific, and reusable
- Review the 100-line `LESSONS.md` window and remove stale or sensitive notes
- Rebuild the graph after large changes and review `GRAPH_REPORT.md`

## Lessons learned
Save one lesson per stage with `icm remember "lesson" <stage>`, then run `icm clean`.
The next session, or another agent in this repo, reads the same files through `icm session` or `icm recall`.

## Release lessons
- `main` is protected. All changes go through a branch and a pull request with a squash merge.
- The testing workflow runs lint, unit tests on three OSes, performance, load, live integration, and a package build.
- The publish workflow resolves the version, checks `pyproject.toml`, builds the wheel and sdist, writes checksums, creates the tag, and publishes the GitHub Release. See `RELEASING.md`.
- The first release `v0.2.0` is published with wheel, sdist, and `SHA256SUMS`.
- PyPI trusted publishing needs setup on PyPI for repo `Akashdeep-Patra/mcp-sources`, workflow `release.yml`, environment `pypi`.
