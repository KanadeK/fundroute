# Spec: FundRoute v0.1.0

## Objective

FundRoute is a local, deterministic command-line planner for a narrow pre-posting question:

> Given reviewed fund balances, explicit purpose/category/date restrictions, and reviewed expenses,
> what maximum eligible allocation is possible, and which expenses remain uncovered?

The primary user is a small nonprofit finance or program team currently testing allocations in a
spreadsheet. The tool produces planning evidence for human review; it does not post entries, move money,
interpret agreements, or provide accounting, tax, or legal advice.

## Tech stack

- Python 3.11 or newer.
- Python standard library only at runtime.
- `uv_build` for wheel/sdist construction.
- pytest, pytest-cov, Ruff, and strict mypy for development verification.
- GitHub Actions on Ubuntu/Python 3.11 and Windows/Python 3.14.

## Public contract

### Commands

```text
fundroute validate CASE.json
fundroute plan CASE.json --out DIRECTORY
fundroute verify CASE.json ALLOCATION.json
fundroute demo --out DIRECTORY
fundroute --version
```

Exit codes are stable:

- `0`: valid input, or a complete canonical allocation/verification;
- `1`: valid input but incomplete allocation, or a plan that fails canonical verification;
- `2`: CLI usage, invalid JSON/schema, or filesystem boundary failure.

### Input

The JSON root uses `schema_version: 1` and contains:

- `organization`: non-empty display name;
- `as_of`: ISO date chosen by the user;
- `currency`: explicit three-letter uppercase ISO 4217 code; no default is inferred;
- `funds`: unique funds with positive integer `available_cents` and kind `restricted` or
  `unrestricted`;
- restricted funds: at least one explicit `allowed_programs`, `allowed_categories`, `starts_on`, or
  `ends_on` rule;
- `expenses`: unique expenses with positive integer `amount_cents`, program, category, and ISO
  `incurred_on`.

Fund and expense IDs use lowercase ASCII letters, digits, `_`, and `-`. Money is integer cents; floats
are rejected. A restricted fund is eligible only when every restriction it declares matches. An
unrestricted fund is eligible for every valid expense.

### Allocation objective

The v0.1 objective is lexicographic and exact:

1. maximize cents allocated from eligible restricted funds;
2. allocate unrestricted funds to the remaining expense balance;
3. use sorted IDs for deterministic tie behavior.

Because unrestricted funds can cover every valid expense, maximizing restricted use first cannot reduce
the final maximum covered total. Restricted allocation is solved as a capacitated bipartite maximum-flow
problem. Unrestricted allocation then fills remaining balances deterministically.

FundRoute does not claim to minimize the number of splits or choose the best accounting treatment.

### Artifacts

`plan` writes a new output directory containing exactly:

- `allocation.json`: canonical versioned machine result and source SHA-256;
- `allocations.csv`: spreadsheet-safe allocation rows;
- `report.html`: script-free, self-contained review report.

The output directory must not already exist. No timestamp or absolute source path enters artifacts, so
the same input bytes and FundRoute version produce byte-identical output.

`verify` reloads the case, recomputes FundRoute's canonical result, and compares it with
`allocation.json`. It validates FundRoute's plan—not every theoretically valid alternative optimum.
Case inputs are capped at 1 MiB; verification accepts allocation documents up to 8 MiB so every result
within the v1 collection bounds can be reloaded while remaining size-bounded.

## Project structure

```text
src/fundroute/       package, model, boundary loader, eligibility, solver, reporting, CLI
tests/               unit, integration, CLI, failure, and artifact tests
examples/            one complete case and one restriction-conflict case
docs/                research, architecture, security, repair, decisions, release notes
scripts/             complete verification and release packaging
tasks/               implementation plan and live checklist
.github/workflows/   CI and tag-release automation
```

## Code style

Boundary parsing converts untrusted dictionaries into immutable typed models. Internal functions trust
those models and do not repeat validation.

```python
def is_eligible(fund: Fund, expense: Expense) -> bool:
    if fund.kind == "unrestricted":
        return True
    rules = fund.restrictions
    return (
        (not rules.allowed_programs or expense.program in rules.allowed_programs)
        and (not rules.allowed_categories or expense.category in rules.allowed_categories)
        and (rules.starts_on is None or expense.incurred_on >= rules.starts_on)
        and (rules.ends_on is None or expense.incurred_on <= rules.ends_on)
    )
```

- Ruff formatting, 100-column limit, Python 3.11 syntax.
- Strict mypy for `src` and `scripts`.
- No broad exception catches, silent defaults, speculative adapters, or one-use abstraction layers.

## Testing strategy

- Unit tests: duplicate-key/schema rejection, eligibility boundaries, maximum flow, stable diagnostics,
  HTML/CSV encoding.
- Independent small-case oracle: enumerate integer allocations for tiny fixtures and compare the solver's
  restricted-use and total-coverage scores.
- Integration tests: complete case, incomplete case, deterministic artifacts, canonical verification.
- CLI tests: real subprocesses and documented exit codes.
- Packaging test: build wheel, sdist, standalone `.pyz`, install wheel in a clean environment, and run
  the installed command.
- Coverage gate: at least 90% branch coverage over `src/fundroute`.

## Security and trust boundaries

- JSON input and allocation files are untrusted and size-bounded.
- Duplicate JSON keys, non-integer money, unsafe IDs, excessive item counts, and invalid dates fail fast.
- HTML text is escaped; CSV cells that could become spreadsheet formulas are neutralized.
- No network calls, database, authentication, secrets, shell execution, or user-provided URLs exist.
- Runtime dependency count is zero.

## Boundaries

### Always

- preserve exact integer cents;
- keep outputs deterministic and independently verifiable;
- expose incomplete coverage with exit 1 and machine-readable findings;
- run the complete release gate before every release commit/tag;
- keep author and contributor history limited to the repository owner unless a real contributor joins.

### Ask first

- adding runtime dependencies;
- changing schema or exit-code semantics after v0.1.0;
- adding accounting-system integrations, document parsing, or money movement;
- changing the exact optimization objective.

### Never

- infer a restriction, grant term, or accounting conclusion;
- label a plan compliant, approved, or audit-ready;
- overwrite an existing output directory;
- upload case data or add telemetry;
- commit secrets or generated environments/caches.

## Success criteria

- The committed `overlap-trap.json` case allocates 100% even though a first-fit greedy strategy would
  strand an expense.
- The committed `restriction-conflict.json` case exits 1, writes evidence, and identifies the uncovered
  expense plus actionable restriction/capacity reasons.
- Invalid JSON, duplicate IDs/keys, float amounts, invalid dates, and unsafe output paths exit 2.
- `verify` accepts the untouched canonical plan and rejects a one-cent mutation.
- JSON, CSV, and HTML are deterministic and safe for their target consumers.
- Formatting, lint, strict types, 90% branch coverage, build, standalone archive, clean-wheel install,
  example commands, and runtime-dependency check all pass in one command.
- The public `main` and `v0.1.0` CI runs pass; the non-draft Release contains the promised assets; a
  fresh download runs; the only contributor is `KanadeK`; Gmail is sent only afterward.

## Open questions

None for v0.1. The user delegated product selection and end-to-end delivery. Future support for fixed
allocation percentages, indirect-cost caps, unsplittable expenses, or accounting adapters is explicitly
out of scope.
