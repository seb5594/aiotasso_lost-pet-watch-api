# Releases and PyPI publication

Versions use `YYYY.MM.DD` for the first build of a day, then `YYYY.MM.DD.1`,
`.2`, and so on. Tags use the `v` prefix. Never use `.0` for the first build.

## First PyPI publication

The distribution is named `lost-pet-watch-api`; its supported import is
`lost_pet_watch_api`. The former `aiotasso_tierregister` import remains as a compatibility alias.

Before the first release, register a **pending Trusted Publisher** in PyPI account settings with:

- PyPI project: `lost-pet-watch-api`
- Owner: `seb5594`
- Repository: `aiotasso_lost-pet-watch-api`
- Workflow: `publish.yml`
- GitHub environment: `pypi`

The publisher can create the new PyPI project on its first successful use. Use the `pypi`
environment to allow approval rules without storing a long-lived PyPI token in GitHub.

Update `project.version` in `pyproject.toml`, run the quality checks and build both wheel and
source distribution before tagging the matching commit. The current first-release version is
`2026.12.06`; its tag is `v2026.12.06`. The `publish.yml` workflow validates the tag, builds and
checks the distributions, then publishes through PyPI Trusted Publishing. Attach the checked
wheel and source distribution to the matching GitHub release.

After the release appears on PyPI, verify `pip install lost-pet-watch-api==2026.12.06` in a clean
environment. Only then change the Home Assistant manifest from the immutable GitHub archive pin
to that exact PyPI version.
