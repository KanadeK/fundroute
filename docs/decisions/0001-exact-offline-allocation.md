# ADR-0001: Use a two-stage exact offline allocator

## Status

Accepted

## Date

2026-08-27

## Context

FundRoute must produce useful evidence without becoming an accounting platform. Inputs are reviewed
fund and expense facts. Restricted funds have eligibility edges; unrestricted funds can cover every
expense. The result must be deterministic, explainable, dependency-free at runtime, and verifiable in a
clean installation.

## Decision

Use a two-stage solver:

1. a deterministic Dinic maximum-flow network maximizes eligible restricted cents;
2. unrestricted funds fill remaining expense balances in sorted-ID order.

Use integer cents throughout. Emit a canonical JSON plan and verify it by recomputing the same public
contract from the original input bytes. Keep the CLI offline and use only the Python standard library at
runtime.

## Alternatives considered

### General mixed-integer programming package

This could express future fixed charges, percentages, and indivisible expenses, but it adds a large
runtime dependency and platform-specific packaging for requirements v0.1 does not have. Rejected.

### Greedy first-fit allocation

It is simple but can consume a flexible fund on an expense that a narrow fund could cover, leaving a
later expense stranded. The acceptance fixture deliberately demonstrates this failure. Rejected.

### Full double-entry ledger

Adjacent projects already serve this need, and implementing accounting semantics would make the tool
larger, jurisdiction-sensitive, and professionally risky. Rejected.

### Browser-only planner

A visual interface would improve discovery but would not by itself provide a stable automation and
verification contract. It can be an additive future client over the same schema; it is not v0.1.

## Consequences

- The restricted-use and total-coverage objectives are exact for the documented model.
- Results are reproducible across platforms and require no solver binary.
- v0.1 permits splitting an expense by cents and does not optimize the number of splits.
- More complex grant rules require a future schema/objective decision, not hidden heuristics.
