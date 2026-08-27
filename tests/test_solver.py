from __future__ import annotations

from datetime import date
from itertools import product

from fundroute.eligibility import ineligibility_reasons, is_eligible
from fundroute.model import Expense, Fund, Restrictions, Scenario
from fundroute.solver import AllocationPlan, solve


def restrictions(
    *,
    programs: tuple[str, ...] = (),
    categories: tuple[str, ...] = (),
    starts_on: date | None = None,
    ends_on: date | None = None,
) -> Restrictions:
    return Restrictions(frozenset(programs), frozenset(categories), starts_on, ends_on)


def fund(
    fund_id: str,
    cents: int,
    *,
    kind: str = "restricted",
    programs: tuple[str, ...] = (),
    categories: tuple[str, ...] = (),
    starts_on: date | None = None,
    ends_on: date | None = None,
) -> Fund:
    return Fund(
        id=fund_id,
        name=fund_id.replace("-", " ").title(),
        kind=kind,  # type: ignore[arg-type]
        available_cents=cents,
        restrictions=restrictions(
            programs=programs,
            categories=categories,
            starts_on=starts_on,
            ends_on=ends_on,
        ),
    )


def expense(
    expense_id: str,
    cents: int,
    *,
    program: str,
    category: str,
    incurred_on: date = date(2026, 8, 10),
) -> Expense:
    return Expense(
        id=expense_id,
        description=expense_id.replace("-", " ").title(),
        amount_cents=cents,
        program=program,
        category=category,
        incurred_on=incurred_on,
    )


def scenario(funds: tuple[Fund, ...], expenses: tuple[Expense, ...]) -> Scenario:
    return Scenario("Harbor House", date(2026, 8, 27), "USD", funds, expenses)


def allocation_map(plan: AllocationPlan) -> dict[tuple[str, str], int]:
    return {
        (allocation.fund_id, allocation.expense_id): allocation.amount_cents
        for allocation in plan.allocations
    }


def test_eligibility_requires_every_declared_restriction_and_includes_boundaries() -> None:
    grant = fund(
        "summer-grant",
        100,
        programs=("youth",),
        categories=("transport",),
        starts_on=date(2026, 6, 1),
        ends_on=date(2026, 8, 31),
    )

    assert is_eligible(
        grant,
        expense(
            "first-day-bus",
            10,
            program="youth",
            category="transport",
            incurred_on=date(2026, 6, 1),
        ),
    )
    assert is_eligible(
        grant,
        expense(
            "last-day-bus",
            10,
            program="youth",
            category="transport",
            incurred_on=date(2026, 8, 31),
        ),
    )
    rejected = expense(
        "late-rent",
        10,
        program="housing",
        category="rent",
        incurred_on=date(2026, 9, 1),
    )
    assert ineligibility_reasons(grant, rejected) == (
        "PROGRAM_NOT_ALLOWED",
        "CATEGORY_NOT_ALLOWED",
        "AFTER_END",
    )


def test_overlap_trap_reassigns_flexible_money_instead_of_stranding_an_expense() -> None:
    case = scenario(
        (
            fund(
                "youth-flex",
                8_000,
                programs=("youth",),
                categories=("supplies", "transport"),
            ),
            fund(
                "transit-award",
                5_000,
                programs=("youth",),
                categories=("transport",),
            ),
            fund("operating", 2_500, kind="unrestricted"),
        ),
        (
            expense("bus-passes", 5_000, program="youth", category="transport"),
            expense("school-kits", 8_000, program="youth", category="supplies"),
            expense("insurance", 2_500, program="admin", category="insurance"),
        ),
    )

    plan = solve(case)

    assert plan.status == "complete"
    assert plan.covered_cents == 15_500
    assert plan.restricted_used_cents == 13_000
    assert plan.unrestricted_used_cents == 2_500
    assert allocation_map(plan) == {
        ("operating", "insurance"): 2_500,
        ("transit-award", "bus-passes"): 5_000,
        ("youth-flex", "school-kits"): 8_000,
    }


def test_incomplete_plan_explains_eligible_capacity_shortage() -> None:
    case = scenario(
        (
            fund("youth-only", 5_000, programs=("youth",)),
            fund("operating", 1_000, kind="unrestricted"),
        ),
        (
            expense("kits", 5_000, program="youth", category="supplies"),
            expense("insurance", 3_000, program="admin", category="insurance"),
        ),
    )

    plan = solve(case)

    assert plan.status == "incomplete"
    assert plan.covered_cents == 6_000
    assert plan.uncovered_cents == 2_000
    finding = plan.findings[0]
    assert finding.code == "ELIGIBLE_CAPACITY_SHORTAGE"
    assert finding.expense_id == "insurance"
    assert finding.uncovered_cents == 2_000
    assert finding.rejection_counts == (("PROGRAM_NOT_ALLOWED", 1),)


def test_incomplete_plan_identifies_when_no_fund_is_eligible() -> None:
    case = scenario(
        (fund("housing-only", 10_000, programs=("housing",)),),
        (expense("clinic", 2_000, program="health", category="supplies"),),
    )

    plan = solve(case)

    assert plan.status == "incomplete"
    assert plan.findings[0].code == "NO_ELIGIBLE_FUND"
    assert plan.findings[0].rejection_counts == (("PROGRAM_NOT_ALLOWED", 1),)


def test_results_do_not_depend_on_declaration_order() -> None:
    funds = (
        fund("broad", 3, programs=("a", "b")),
        fund("narrow", 2, programs=("b",)),
        fund("general", 1, kind="unrestricted"),
    )
    expenses = (
        expense("a-cost", 3, program="a", category="x"),
        expense("b-cost", 2, program="b", category="x"),
        expense("c-cost", 1, program="c", category="x"),
    )

    forward = solve(scenario(funds, expenses))
    reversed_input = solve(scenario(tuple(reversed(funds)), tuple(reversed(expenses))))

    assert forward == reversed_input


def brute_force_max_restricted(case: Scenario) -> int:
    restricted = [item for item in case.funds if item.kind == "restricted"]
    units = [item for item in restricted for _ in range(item.available_cents)]
    choices = [
        (
            -1,
            *(
                index
                for index, candidate in enumerate(case.expenses)
                if is_eligible(item, candidate)
            ),
        )
        for item in units
    ]
    best = 0
    for assignment in product(*choices):
        used = [0] * len(case.expenses)
        valid = True
        for expense_index in assignment:
            if expense_index < 0:
                continue
            used[expense_index] += 1
            if used[expense_index] > case.expenses[expense_index].amount_cents:
                valid = False
                break
        if valid:
            best = max(best, sum(used))
    return best


def test_solver_matches_an_independent_small_integer_oracle() -> None:
    cases = (
        scenario(
            (
                fund("flex", 2, programs=("a", "b")),
                fund("only-b", 1, programs=("b",)),
                fund("general", 1, kind="unrestricted"),
            ),
            (
                expense("a", 2, program="a", category="x"),
                expense("b", 1, program="b", category="x"),
                expense("c", 1, program="c", category="x"),
            ),
        ),
        scenario(
            (
                fund("january", 2, ends_on=date(2026, 1, 31)),
                fund("summer", 2, starts_on=date(2026, 6, 1)),
            ),
            (
                expense(
                    "winter",
                    3,
                    program="p",
                    category="x",
                    incurred_on=date(2026, 1, 15),
                ),
                expense(
                    "summer",
                    2,
                    program="p",
                    category="x",
                    incurred_on=date(2026, 7, 15),
                ),
            ),
        ),
    )

    for case in cases:
        plan = solve(case)
        oracle_restricted = brute_force_max_restricted(case)
        unrestricted = sum(
            item.available_cents for item in case.funds if item.kind == "unrestricted"
        )
        total_expense = sum(item.amount_cents for item in case.expenses)
        assert plan.restricted_used_cents == oracle_restricted
        assert plan.covered_cents == min(total_expense, oracle_restricted + unrestricted)
