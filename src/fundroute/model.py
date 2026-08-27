"""Immutable domain models created at the JSON trust boundary."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Literal

FundKind = Literal["restricted", "unrestricted"]


@dataclass(frozen=True, slots=True)
class Restrictions:
    """Explicit eligibility rules for one restricted fund."""

    allowed_programs: frozenset[str]
    allowed_categories: frozenset[str]
    starts_on: date | None
    ends_on: date | None


@dataclass(frozen=True, slots=True)
class Fund:
    """A bounded source of integer cents."""

    id: str
    name: str
    kind: FundKind
    available_cents: int
    restrictions: Restrictions


@dataclass(frozen=True, slots=True)
class Expense:
    """A reviewed expense that may receive allocations."""

    id: str
    description: str
    amount_cents: int
    program: str
    category: str
    incurred_on: date


@dataclass(frozen=True, slots=True)
class Scenario:
    """Validated v1 allocation input."""

    organization: str
    as_of: date
    currency: str
    funds: tuple[Fund, ...]
    expenses: tuple[Expense, ...]


@dataclass(frozen=True, slots=True)
class LoadedScenario:
    """A validated scenario plus the digest of its exact source bytes."""

    scenario: Scenario
    source_sha256: str
