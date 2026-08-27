# Implementation plan: FundRoute v0.1.0

## Overview

Build and publicly release an offline exact allocator for reviewed restricted/unrestricted funds and
expenses. Each phase leaves a runnable, tested state and ends with a commit.

## Architecture decisions

- Immutable boundary models and one versioned JSON contract.
- Deterministic two-stage allocation: restricted maximum flow, then unrestricted fill.
- Standard-library runtime, script-free artifacts, and a canonical recomputation verifier.
- GitHub Actions enforces the same single local release gate used by maintainers.

## Task list

### Phase 1: Contract and boundary

- [x] Task 1: Initialize repository metadata, package skeleton, and exact schema documentation.
- [x] Task 2: Add failing loader/model tests, then implement strict JSON-to-model parsing.

### Checkpoint: Boundary

- [x] Focused loader tests pass.
- [x] Invalid and duplicate-key examples fail with exit 2.

### Phase 2: Exact allocation

- [x] Task 3: Add failing eligibility/solver tests, including the greedy-overlap trap.
- [x] Task 4: Implement deterministic restricted maximum flow, unrestricted fill, and findings.
- [x] Task 5: Compare small solver cases against an independent brute-force oracle.

### Checkpoint: Core

- [x] Solver tests pass.
- [x] Complete example covers every cent; conflict example remains explicitly incomplete.

### Phase 3: User workflow

- [x] Task 6: Add failing CLI/artifact/verification tests.
- [x] Task 7: Implement validate, plan, verify, demo, JSON, CSV, and offline HTML.
- [x] Task 8: Add bilingual quick starts, security boundary, troubleshooting, and release notes.

### Checkpoint: End to end

- [x] Real subprocess commands return documented codes.
- [x] A one-cent plan mutation is rejected.
- [x] Artifact bytes are deterministic.

### Phase 4: Release

- [x] Task 9: Add CI, packaging, clean-install checks, release automation, and complete gate.
- [x] Task 10: Run review/simplification, resolve findings, and freeze v0.1.0.
- [ ] Task 11: Commit, publish, verify CI/tag/Release/assets/contributors, then send Gmail.

## Risks and mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| A flexible fund is consumed before a narrow fund | Incorrect incomplete plan | Maximum flow plus greedy-trap and oracle tests |
| Users treat the result as accounting advice | Professional harm | Explicit reviewed-input and non-compliance boundary in every report/doc |
| HTML/CSV turns labels into executable content | Local injection | Escape HTML and neutralize formula-leading CSV cells |
| Network/auth blocks publication | Local work mistaken for completion | Keep remote release as a separate hard gate; use official GitHub login/retry path |
| Packaging differs from source checkout | Broken release | Clean wheel install and standalone `.pyz` execution in the release gate |

## Open questions

None for v0.1.0.
