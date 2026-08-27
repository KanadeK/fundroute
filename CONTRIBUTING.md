# Contributing

FundRoute keeps a deliberately narrow contract. Before proposing code, open an issue describing the
reviewed-input allocation problem and why it belongs before accounting-system posting. Integrations,
OCR/LLM inference, agreement interpretation, money movement, and compliance claims are out of scope.

## Development

```console
uv sync --locked --dev
uv run --no-sync python scripts/check.py
```

Every behavior change needs a failing test first. Preserve integer cents, deterministic outputs, stable
exit meanings, zero runtime dependencies, and fail-fast boundary errors. Do not add fallback values for
invalid finance data.

Keep commits focused and do not include generated environments, output bundles, real financial data, or
secrets. The complete gate must pass before review. Changes to the schema, optimization objective,
runtime dependency set, or exit-code contract require an explicit design decision.
