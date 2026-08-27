# FundRoute research and differentiation

Research date: 2026-08-27

## Selection rule

The project had to satisfy all of these conditions:

- it must not duplicate an existing `KanadeK` project or a previously discussed project;
- its value must come from executable analysis, not a dashboard or form shell;
- several GitHub searches must not reveal a highly isomorphic maintained project;
- a complete v0.1 must be feasible with real examples, failures, tests, CI, packages, and a public release;
- the use case must be understandable from one generated report and useful without an account or paid API.

Popularity cannot be guaranteed. The discoverability thesis is narrower: small nonprofits repeatedly
describe restricted-fund and grant-expense allocation as spreadsheet work, while the open-source
projects found in this scan focus on full bookkeeping, lifecycle tracking, AI categorization, or
cryptographic proof rather than deterministic pre-posting allocation.

## Local and prior-project boundary

The local workspace and project memory already cover developer tooling, repository analysis, data
privacy, spreadsheet QA, save compatibility, captions, media rights, household scheduling, physical
layout, manufacturing capacity, cooking timelines, clothing allocation, board-game teaching, music
production, print preflight, and many other domains. The closest reusable algorithmic precedent is
capacity allocation, but no prior project models donor/grant restrictions, expense eligibility, or a
canonical allocation receipt. FundRoute remains in the nonprofit finance-planning domain and does not
reuse another project's data contract or implementation.

Rejected candidates:

- Gallery-wall layout: multiple 2026 repositories already offer a virtual wall, measured layouts,
  export, and exact hanging positions, including
  [gallery-wall-planner](https://github.com/NateShoffner/gallery-wall-planner),
  [frameline](https://github.com/brod-dev/frameline), and
  [Gallery-Designer](https://github.com/eslutz/Gallery-Designer).
- Cross-seller shopping optimization: several TCGPlayer/Cardmarket projects already optimize seller
  count, item price, and shipping, including [tcgmizer](https://github.com/natefinch/tcgmizer),
  [cartsmith](https://github.com/Evan-Whitehouse/cartsmith), and
  [CMBuyerStudio](https://github.com/PolPuigdo/CMBuyerStudio).
- Film-continuity and choir-layout ideas: exact repository searches were sparse, but these directions
  were too close to the workspace's existing production, stage, portrait-order, roster, and music
  projects.

## GitHub search evidence

Repository-name/description searches were run through the GitHub connector. The following query groups
returned no direct repository match:

- `restricted fund allocation nonprofit`
- `nonprofit grant allocation optimizer`
- `grant expense allocation tool`
- `fund accounting allocation cli`
- `restricted funds planner`
- `expense allocation grants nonprofit`
- `fund allocation optimizer nonprofit`
- `FundRoute`

Broader searches such as `nonprofit fund accounting`, `grant tracking nonprofit`, `donor restricted
funds`, and `grant management ledger` found adjacent projects. Representative repositories were opened
and inspected rather than treating an empty narrow search as proof of novelty:

| Project | Observed scope on 2026-08-27 | Why FundRoute is different |
| --- | --- | --- |
| [LineLedger](https://github.com/lineledger/lineledger) | Full multi-tenant double-entry accounting suite; 1 star | FundRoute has no ledger, posting, payroll, auth, or database; it solves one offline allocation problem. |
| [Nonprofit Ledger](https://github.com/NLSM-JeremiahOBrien/nonprofit-ledger) | Self-hosted QuickBooks replacement; 0 stars; early phased build | FundRoute is an installable CLI today and does not attempt GAAP bookkeeping. |
| [Grant Tracker](https://github.com/dorkb/grant-tracker) | CRUD lifecycle, deadlines, budgets, and restricted-fund tracking; 0 stars | Tracking records is not an exact cross-fund allocation or a replayable solver certificate. |
| [GrantLedger](https://github.com/ethan-haas/grantledger) | SaaS integrations and AI classification for federal grants; 0 stars | FundRoute uses explicit reviewed rules, no cloud keys, and no probabilistic classification. |
| [DonorProof](https://github.com/udaymanhas9/DonorProof) | Blockchain/ZK compliance proof; 0 stars | FundRoute neither moves money nor proves legal compliance; it plans and verifies an allocation locally. |

Counts and descriptions are time-specific. This scan establishes a bounded differentiation claim, not
that no private, unindexed, embedded, or future implementation exists.

## User/problem evidence

- Nonprofit discussions describe transaction-by-transaction grant assignment and spreadsheet-based
  allocation work: [restricted-fund practices](https://www.reddit.com/r/nonprofit/comments/1ou9pvw/what_are_your_accounting_practices_for_restricted/)
  and [expense allocation across grantors](https://www.reddit.com/r/nonprofit/comments/1f0ufr7/worksheetsoftware_to_allocate_expenses_to_different_grantors/).
- Existing products emphasize that purpose, period, budget-line, and approval restrictions make manual
  invoice allocation difficult. That validates the workflow, but FundRoute deliberately avoids claiming
  accounting, tax, legal, audit, or compliance correctness.

## v0.1 differentiation contract

FundRoute accepts reviewed facts. It does not infer restrictions from award letters or classify
expenses. It computes the maximum eligible restricted-fund allocation, uses unrestricted capacity only
for the remaining eligible amount, identifies uncovered expenses, and emits a canonical plan that can be
recomputed byte-for-data from the same source. It is intentionally not:

- a general ledger or accounting replacement;
- a bank, payment, donation, or invoice integration;
- an OCR, LLM, or contract-interpretation tool;
- an authority on FASB, tax, grant, donor, or legal compliance;
- a promise that the user's encoded restrictions are complete or correct.
