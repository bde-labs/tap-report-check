# tap-report-check

tap-report-check checks a saved TAP 14 text report and reports its verdict.

[![Checks](https://github.com/bde-labs/tap-report-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/tap-report-check/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen) ![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

Run directly with uvx:

```sh
uvx --from git+https://github.com/bde-labs/tap-report-check tap-report-check samples/clean.tap
```

Or install with pipx:

```sh
pipx install git+https://github.com/bde-labs/tap-report-check
tap-report-check samples/clean.tap
```

From a checkout, run the bundled example:

```sh
python3 -B -m tap_report_check samples/clean.tap
```

Output:

```text
ok
```

## What it checks

It checks the exact version line, plan, test point IDs and counts, test failures, directives, and bailouts. Invalid lines are reported after the verdict. An empty plan is reported as skipped. Exit status is 0 for passing or skipped reports, 1 for failing reports, and 2 for invocation or file errors.

## Scope and non-goals

The tool reads one saved UTF-8 report. It does not run tests, access the network, or write files. YAML diagnostics and subtests are unsupported and fail the report.

## Contributing

Run `bash check` from the project directory. Tests use the Python standard library and run offline.

Report bugs or request checks at https://github.com/bde-labs/tap-report-check/issues. Ask questions and share fixtures at https://github.com/bde-labs/tap-report-check/discussions.
