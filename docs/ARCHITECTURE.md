# Architecture

## Data flow

```text
untrusted CASE.json
        │  size / UTF-8 / duplicate-key / schema validation
        ▼
immutable Scenario
        │
        ├── eligibility predicates ──► stable rejection reasons
        │
        └── exact solver
              ├── restricted bipartite maximum flow
              └── sorted unrestricted fill
                         │
                         ▼
                 immutable AllocationPlan
                         │
          ┌──────────────┼──────────────┐
          ▼              ▼              ▼
 allocation.json   allocations.csv   report.html
          │
          └── verify: reload case, recompute, compare canonical data
```

`loader.py` is the trust boundary. Once it creates immutable models, internal modules trust those
models and do not repeat impossible-state checks.

## Exact objective

For restricted funds, FundRoute constructs a capacitated directed graph:

- source to each restricted fund: available cents;
- eligible fund to expense: the smaller of the fund and expense capacities;
- each expense to sink: expense amount in cents.

Dinic's algorithm computes maximum restricted use. Fund, expense, and emitted allocation IDs are sorted
to make tie behavior stable. Unrestricted funds then fill remaining expense balances in sorted order.
Since every unrestricted fund is eligible for every validated expense, maximizing restricted use first
cannot reduce total covered cents.

The result does **not** minimize split count and does not claim that one of several equal optima is
professionally preferable. `verify` checks the tool's canonical optimum, not every possible optimum.

## Determinism

- all money is integer cents;
- source order does not change the canonical plan;
- artifacts include no timestamp or absolute input path;
- JSON keys and domain records have stable order;
- CSV uses LF line endings;
- HTML contains only escaped input text and inline CSS, with no script;
- the source SHA-256 binds `allocation.json` to the exact input bytes.

## Package boundaries

| Module | Responsibility |
| --- | --- |
| `model.py` | Immutable trusted domain values |
| `loader.py` | Untrusted JSON and schema boundary |
| `eligibility.py` | Eligibility predicate and stable reason codes |
| `solver.py` | Exact allocation and uncovered findings |
| `artifacts.py` | Canonical JSON, safe CSV, script-free HTML, verification |
| `cli.py` | Commands, user messages, and stable process exits |

Runtime code uses only the Python standard library. `scripts/check.py` is the one release gate;
`scripts/package_release.py` builds the five public assets.
