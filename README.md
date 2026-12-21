# FundRoute

[![CI](https://github.com/KanadeK/fundroute/actions/workflows/ci.yml/badge.svg)](https://github.com/KanadeK/fundroute/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/KanadeK/fundroute)](https://github.com/KanadeK/fundroute/releases/latest)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB)](https://www.python.org/)
[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](LICENSE)

**An offline exact-route planner for reviewed nonprofit fund restrictions and expenses.**

[中文说明](README.zh-CN.md) · [Specification](docs/SPEC.md) ·
[Research](docs/RESEARCH.md) · [Repair guide](docs/REPAIR.md)

FundRoute answers one pre-posting question: given reviewed fund balances, explicit
program/category/date restrictions, and reviewed expenses, what maximum eligible allocation is
possible—and what remains uncovered?

It is a real solver, not a dashboard shell. A deterministic maximum-flow pass preserves narrow
restricted capacity before unrestricted funds fill the remainder. Every run produces machine JSON,
spreadsheet-safe CSV, and a self-contained script-free HTML report. A separate command recomputes the
plan and rejects even a one-cent mutation.

> FundRoute produces planning evidence for human review. It does not interpret grant agreements,
> post entries, move money, or determine accounting, tax, legal, grant-compliance, or audit treatment.

## Try it without installing

Download `fundroute-0.1.0.pyz` from the
[latest release](https://github.com/KanadeK/fundroute/releases/latest), then run:

```console
python fundroute-0.1.0.pyz demo --out fundroute-demo
python fundroute-0.1.0.pyz verify fundroute-demo/scenario.json fundroute-demo/allocation.json
```

The demo contains an overlap trap: a flexible youth award can cover transport or supplies, while a
transit award can cover only transport. A first-fit allocator can strand the supplies expense;
FundRoute finds the complete `15,500`-cent allocation.

## Run from source

Requirements: Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```console
git clone https://github.com/KanadeK/fundroute.git
cd fundroute
uv sync --locked --dev
uv run --no-sync fundroute validate examples/overlap-trap.json
uv run --no-sync fundroute plan examples/overlap-trap.json --out plan-complete
uv run --no-sync fundroute verify examples/overlap-trap.json plan-complete/allocation.json
```

An intentionally incomplete case still writes useful evidence and exits `1`:

```console
uv run --no-sync fundroute plan examples/restriction-conflict.json --out plan-conflict
```

`plan-conflict/allocation.json` identifies the uncovered expense, missing capacity, and declared-rule
rejection counts.

## Commands and exit codes

```text
fundroute validate CASE.json
fundroute plan CASE.json --out NEW_DIRECTORY
fundroute verify CASE.json ALLOCATION.json
fundroute demo --out NEW_DIRECTORY
fundroute --version
```

| Exit | Meaning |
| ---: | --- |
| `0` | Valid input, or complete canonical plan/verification |
| `1` | Valid input but incomplete coverage, or canonical verification mismatch |
| `2` | CLI usage, JSON/schema, or filesystem boundary failure |

`plan` refuses an existing output directory. A successful plan directory contains exactly:

- `allocation.json` — versioned result, findings, balances, and source-byte SHA-256;
- `allocations.csv` — allocation rows with formula-leading display text neutralized;
- `report.html` — escaped, responsive, script-free review report.

`demo` adds `scenario.json` so the downloaded demonstration is self-contained.

## Input boundary

See the complete [v1 contract](docs/SPEC.md) and the two committed
[examples](examples). Important rules:

- amounts are positive integer cents—floats are rejected;
- currency is an explicit uppercase three-letter ISO 4217 code;
- restricted funds declare at least one program, category, start-date, or end-date rule;
- every declared rule must match for an expense to be eligible;
- duplicate JSON keys and IDs, invalid dates, unknown fields, and case files over 1 MiB fail fast;
- no input, output, or telemetry leaves the machine.

## Acceptance

The same release gate runs locally and in GitHub Actions:

```console
uv run --no-sync python scripts/check.py
```

It checks the lockfile, formatting, lint, strict types, branch coverage (minimum 90%), both examples,
canonical verification, wheel/sdist, the standalone `.pyz`, a clean wheel install, and the exact release
asset set. See [Repair and troubleshooting](docs/REPAIR.md) when any step fails.

## Design and scope

- [Architecture](docs/ARCHITECTURE.md)
- [Security and trust boundaries](docs/SECURITY.md)
- [Why this project is differentiated](docs/RESEARCH.md)
- [Exact v0.1 decision](docs/decisions/0001-exact-offline-allocation.md)
- [Release notes](docs/releases/v0.1.0.md)

FundRoute deliberately has no ledger, database, account, bank connection, OCR, LLM, contract parser,
or accounting-system adapter. Those omissions keep the result local, inspectable, and honest about the
facts it was given.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Security reports follow [SECURITY.md](SECURITY.md).

MIT licensed.
