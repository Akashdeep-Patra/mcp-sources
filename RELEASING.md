# Releasing mcp-sources

Releases are automatic through GitHub Actions. You do not need to create a branch, tag, or release by hand.

## One-click release (recommended)

1. Make sure [testing on `main`](https://github.com/Akashdeep-Patra/mcp-sources/actions/workflows/ci.yml) is green.
2. Open the [publish workflow](https://github.com/Akashdeep-Patra/mcp-sources/actions/workflows/release.yml).
3. Click **Run workflow**.
4. Keep the branch set to `main`.
5. Choose a **bump**:
   - `patch`: `v0.2.0` becomes `v0.2.1`
   - `minor`: `v0.2.0` becomes `v0.3.0`
   - `major`: `v0.2.0` becomes `v1.0.0`
6. Leave **version** empty to use the bump, or enter an exact version such as `v0.2.0` or `v0.3.0-rc.1`.
7. Leave **dry_run** off to publish, or turn it on to test the full build and packaging without creating a tag or release.
8. Click **Run workflow**.

The workflow then:
- Resolves the next version from the latest stable `vX.Y.Z` tag, or uses the version you entered.
- Rejects an existing tag that points to a different commit.
- Checks that `pyproject.toml` version matches the tag version.
- Runs ruff and the unit test suite.
- Builds the wheel and sdist with `python -m build`.
- Creates `SHA256SUMS` and verifies every checksum.
- Creates the `vX.Y.Z` git tag if it does not exist.
- Creates or updates the GitHub Release with the wheel, sdist, and `SHA256SUMS`, and generates release notes.
- Tries PyPI trusted publishing. This step is skipped when the `pypi` trusted publisher is not configured; the release still succeeds.

## Before a release

Update `version` in `pyproject.toml` in a pull request to match the version you plan to publish. Merge it to `main` first. The publish workflow checks that `pyproject.toml` matches the tag.

## Other release trigger: tag push

You can still release from Git:

```bash
git tag -a v0.2.1 -m "v0.2.1"
git push origin v0.2.1
```

Pushing a `v*` tag runs the same test, build, checksum, and release steps. The tag must match `vMAJOR.MINOR.PATCH` with an optional prerelease or build suffix.

## Re-running and updating a release

- Re-running a failed workflow uses the same commit and tag.
- Running the workflow again for an existing tag at the same commit updates the release assets with `--clobber`.
- A tag that points to a different commit is rejected. Delete the wrong tag and release first, or use a new version.

## Dry run

Use **dry_run** in the publish workflow to verify:
- version resolution and checks
- the `pyproject.toml` version check
- lint and tests
- wheel and sdist build
- checksum creation and verification
- upload of the `release-assets` artifact

A dry run does not create a tag or GitHub Release. The `publish release` and `publish to PyPI` jobs are skipped.

## Release artifacts

Each release publishes:
- `mcp_sources-X.Y.Z-py3-none-any.whl`
- `mcp_sources-X.Y.Z.tar.gz`
- `SHA256SUMS`

## Testing on main

`.github/workflows/ci.yml` runs on every push to `main`, every pull request to `main`, and manual dispatch.

It runs:
- On Ubuntu, macOS, and Windows: ruff and unit tests with coverage (Ubuntu uploads `coverage.xml`)
- A separate Ubuntu job for performance and load tests
- A live integration job when tokens are configured
- A package build job after tests pass

See [docs/TESTING.md](docs/TESTING.md) for the test layers and how to run tests locally.

## Rollback

Delete the GitHub Release and the tag, fix the problem on `main`, and run the publish workflow with a new patch version. For example, if `v0.2.1` is bad, delete it and release `v0.2.2`.
