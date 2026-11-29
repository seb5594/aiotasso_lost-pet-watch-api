# First release

Configure a PyPI Trusted Publisher for owner `seb5594`, repository
`aiotasso_tierregister`, workflow `publish.yml`, environment `pypi`.
The repository environment can require review. No token belongs in this repository.

Merge the reviewed implementation, run quality checks, and create tag `v0.1.0`.
The publishing workflow checks and builds the package before using PyPI OIDC.
Verify `pip install aiotasso-tierregister==0.1.0` in a clean environment before tagging
the companion integration. Its manifest deliberately pins this version; it must not be
released while that requirement is unavailable on PyPI.

Versions use `YYYY.MM.DD` for the first build of a day, then `YYYY.MM.DD.1`, `.2`, and so on. Tags use the `v` prefix. Never use `.0` for the first build.
