"""Eligibility rules shared by solving, findings, and reports."""

from __future__ import annotations

from fundroute.model import Expense, Fund


def ineligibility_reasons(fund: Fund, expense: Expense) -> tuple[str, ...]:
    """Return stable reason codes for every declared rule that rejects an expense."""

    if fund.kind == "unrestricted":
        return ()
    rules = fund.restrictions
    reasons: list[str] = []
    if rules.allowed_programs and expense.program not in rules.allowed_programs:
        reasons.append("PROGRAM_NOT_ALLOWED")
    if rules.allowed_categories and expense.category not in rules.allowed_categories:
        reasons.append("CATEGORY_NOT_ALLOWED")
    if rules.starts_on is not None and expense.incurred_on < rules.starts_on:
        reasons.append("BEFORE_START")
    if rules.ends_on is not None and expense.incurred_on > rules.ends_on:
        reasons.append("AFTER_END")
    return tuple(reasons)


def is_eligible(fund: Fund, expense: Expense) -> bool:
    """Return whether every explicit restriction accepts the expense."""

    return not ineligibility_reasons(fund, expense)
