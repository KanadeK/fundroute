# Repair and troubleshooting

Start with the exact command that failed. FundRoute reports stable codes in square brackets and never
silently converts an error into a default result.

## Exit `1`: valid but incomplete

This is usually a business result, not a software failure. Open `allocation.json` and inspect:

- `expenses[].uncovered_cents` for the remaining amount;
- `findings[].code` and `message` for capacity classification;
- `findings[].rejection_counts` for the declared rules that rejected funds.

Correct the reviewed source facts only if they were entered incorrectly, then write to a **new** output
directory. Do not change a restriction merely to make the command green.

## `[PLAN_MISMATCH]`

The allocation file does not equal a fresh canonical computation. Confirm that the case file is the
exact original input and that tool versions match. Regenerate to a new directory:

```console
fundroute plan CASE.json --out regenerated-plan
fundroute verify CASE.json regenerated-plan/allocation.json
```

Never repair an allocation by hand; review the differences instead.

## `[OUTPUT_EXISTS]`

FundRoute refuses to overwrite evidence. Choose a new path or deliberately move/archive the old output
outside FundRoute, then rerun. The tool will not delete it for you.

## Input errors

- `[INVALID_JSON]`: save valid UTF-8 JSON; remove comments and trailing commas.
- `[DUPLICATE_KEY]`: keep one authoritative value for the named key.
- `[INVALID_SCHEMA]`: compare the reported field path with `docs/SPEC.md` and the committed examples.
- `[FILE_TOO_LARGE]`: reduce the case to the documented v1 limits; do not split one logical expense.
- `[INPUT_IO]`: check that the path exists and the current account can read it.

Validate before planning:

```console
fundroute validate CASE.json
```

## Source environment or lock failure

```console
uv --version
uv sync --locked --dev
uv run --no-sync python scripts/check.py
```

The repository pins the accepted uv line in `uv.toml` and Python in `.python-version`. If
`uv sync --locked` reports that metadata changed, do not delete `uv.lock`; first decide whether the
dependency change was intentional, then run `uv lock` and review the diff.

## Release gate failure

`scripts/check.py` prints each command immediately before running it. Re-run that narrow command, fix
the first concrete failure, then run the complete gate again. Common checkpoints are:

```console
uv run --no-sync ruff format .
uv run --no-sync ruff check .
uv run --no-sync mypy src scripts
uv run --no-sync pytest --cov=fundroute --cov-branch --cov-fail-under=90
```

Packaging is verified separately from the source checkout. If only installation fails, remove the
temporary test directory, resync the locked environment, and rerun the complete gate. Do not publish a
tag until the full command ends with `FundRoute release gate: PASS` on both CI platforms.
