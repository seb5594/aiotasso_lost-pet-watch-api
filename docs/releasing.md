# Releases

Versions use `YYYY.MM.DD` for the first build of a day, then `YYYY.MM.DD.1`,
`.2`, and so on. Tags use the `v` prefix. Never use `.0` for the first build.
Update `project.version` in `pyproject.toml`, run the quality checks and build
both wheel and source distribution before tagging the matching commit.

Configure a PyPI Trusted Publisher for owner `seb5594`, repository
`aiotasso_tierregister`, workflow `publish.yml`, environment `pypi`.
The repository environment can require review. No token belongs in this repository.
The tag triggers validation, package building and publication using PyPI OIDC.
Attach the checked wheel and source distribution to the matching GitHub release.

Before switching the companion integration to a PyPI version pin, verify that
version installs in a clean environment. Until then, the integration uses an
immutable GitHub commit archive so installation does not depend on PyPI publication.
