"""Deterministic exact allocation for FundRoute's documented v1 objective."""

from __future__ import annotations

from collections import Counter, deque
from dataclasses import dataclass
from typing import Literal

from fundroute.eligibility import ineligibility_reasons, is_eligible
from fundroute.model import Expense, Fund, Scenario

PlanStatus = Literal["complete", "incomplete"]


@dataclass(frozen=True, slots=True)
class Allocation:
    fund_id: str
    expense_id: str
    amount_cents: int


@dataclass(frozen=True, slots=True)
class FundBalance:
    fund_id: str
    kind: str
    available_cents: int
    used_cents: int
    remaining_cents: int


@dataclass(frozen=True, slots=True)
class ExpenseBalance:
    expense_id: str
    amount_cents: int
    covered_cents: int
    uncovered_cents: int


@dataclass(frozen=True, slots=True)
class Finding:
    code: str
    expense_id: str
    uncovered_cents: int
    message: str
    rejection_counts: tuple[tuple[str, int], ...]


@dataclass(frozen=True, slots=True)
class AllocationPlan:
    status: PlanStatus
    total_expense_cents: int
    available_cents: int
    covered_cents: int
    uncovered_cents: int
    restricted_used_cents: int
    unrestricted_used_cents: int
    allocations: tuple[Allocation, ...]
    fund_balances: tuple[FundBalance, ...]
    expense_balances: tuple[ExpenseBalance, ...]
    findings: tuple[Finding, ...]


@dataclass(slots=True)
class _Edge:
    to: int
    reverse: int
    capacity: int
    original_capacity: int


class _FlowNetwork:
    def __init__(self, node_count: int) -> None:
        self.graph: list[list[_Edge]] = [[] for _ in range(node_count)]

    def add_edge(self, source: int, target: int, capacity: int) -> _Edge:
        forward = _Edge(target, len(self.graph[target]), capacity, capacity)
        reverse = _Edge(source, len(self.graph[source]), 0, 0)
        self.graph[source].append(forward)
        self.graph[target].append(reverse)
        return forward

    def max_flow(self, source: int, sink: int) -> int:
        total = 0
        while True:
            levels = [-1] * len(self.graph)
            levels[source] = 0
            queue = deque([source])
            while queue:
                node = queue.popleft()
                for edge in self.graph[node]:
                    if edge.capacity and levels[edge.to] < 0:
                        levels[edge.to] = levels[node] + 1
                        queue.append(edge.to)
            if levels[sink] < 0:
                return total
            next_edge = [0] * len(self.graph)
            while True:
                pushed = self._send(source, sink, 10**30, levels, next_edge)
                if not pushed:
                    break
                total += pushed

    def _send(
        self,
        node: int,
        sink: int,
        limit: int,
        levels: list[int],
        next_edge: list[int],
    ) -> int:
        if node == sink:
            return limit
        while next_edge[node] < len(self.graph[node]):
            edge = self.graph[node][next_edge[node]]
            if edge.capacity and levels[edge.to] == levels[node] + 1:
                pushed = self._send(
                    edge.to,
                    sink,
                    min(limit, edge.capacity),
                    levels,
                    next_edge,
                )
                if pushed:
                    edge.capacity -= pushed
                    reverse = self.graph[edge.to][edge.reverse]
                    reverse.capacity += pushed
                    return pushed
            next_edge[node] += 1
        return 0


def _restricted_allocations(
    restricted: tuple[Fund, ...], expenses: tuple[Expense, ...]
) -> tuple[list[Allocation], int]:
    if not restricted:
        return [], 0
    source = 0
    fund_offset = 1
    expense_offset = fund_offset + len(restricted)
    sink = expense_offset + len(expenses)
    network = _FlowNetwork(sink + 1)
    for fund_index, fund in enumerate(restricted):
        network.add_edge(source, fund_offset + fund_index, fund.available_cents)
    for expense_index, expense in enumerate(expenses):
        network.add_edge(expense_offset + expense_index, sink, expense.amount_cents)
    allocation_edges: dict[tuple[str, str], _Edge] = {}
    for fund_index, fund in enumerate(restricted):
        for expense_index, expense in enumerate(expenses):
            if is_eligible(fund, expense):
                allocation_edges[(fund.id, expense.id)] = network.add_edge(
                    fund_offset + fund_index,
                    expense_offset + expense_index,
                    min(fund.available_cents, expense.amount_cents),
                )
    restricted_used = network.max_flow(source, sink)
    allocations = [
        Allocation(fund_id, expense_id, edge.original_capacity - edge.capacity)
        for (fund_id, expense_id), edge in allocation_edges.items()
        if edge.original_capacity > edge.capacity
    ]
    return allocations, restricted_used


def _unrestricted_allocations(
    unrestricted: tuple[Fund, ...],
    expenses: tuple[Expense, ...],
    covered_by_expense: dict[str, int],
) -> tuple[list[Allocation], int]:
    allocations: list[Allocation] = []
    used = 0
    for fund in unrestricted:
        remaining_fund = fund.available_cents
        for expense in expenses:
            remaining_expense = expense.amount_cents - covered_by_expense[expense.id]
            amount = min(remaining_fund, remaining_expense)
            if amount:
                allocations.append(Allocation(fund.id, expense.id, amount))
                covered_by_expense[expense.id] += amount
                remaining_fund -= amount
                used += amount
            if not remaining_fund:
                break
    return allocations, used


def _finding(expense: Expense, uncovered_cents: int, funds: tuple[Fund, ...]) -> Finding:
    eligible_capacity = sum(fund.available_cents for fund in funds if is_eligible(fund, expense))
    rejection_counts: Counter[str] = Counter()
    for fund in funds:
        rejection_counts.update(ineligibility_reasons(fund, expense))
    if eligible_capacity == 0:
        code = "NO_ELIGIBLE_FUND"
        message = "No declared fund is eligible for this expense."
    elif eligible_capacity < expense.amount_cents:
        code = "ELIGIBLE_CAPACITY_SHORTAGE"
        message = (
            f"Eligible funds provide {eligible_capacity} cents for an expense of "
            f"{expense.amount_cents} cents."
        )
    else:
        code = "SHARED_CAPACITY_CONFLICT"
        message = "Eligible capacity exists but is consumed by competing expenses."
    return Finding(
        code=code,
        expense_id=expense.id,
        uncovered_cents=uncovered_cents,
        message=message,
        rejection_counts=tuple(sorted(rejection_counts.items())),
    )


def solve(scenario: Scenario) -> AllocationPlan:
    """Return FundRoute's canonical exact v1 allocation plan."""

    funds = tuple(sorted(scenario.funds, key=lambda item: item.id))
    expenses = tuple(sorted(scenario.expenses, key=lambda item: item.id))
    restricted = tuple(fund for fund in funds if fund.kind == "restricted")
    unrestricted = tuple(fund for fund in funds if fund.kind == "unrestricted")
    restricted_allocations, restricted_used = _restricted_allocations(restricted, expenses)
    covered_by_expense = {expense.id: 0 for expense in expenses}
    for allocation in restricted_allocations:
        covered_by_expense[allocation.expense_id] += allocation.amount_cents
    unrestricted_allocations, unrestricted_used = _unrestricted_allocations(
        unrestricted, expenses, covered_by_expense
    )
    allocations = tuple(
        sorted(
            restricted_allocations + unrestricted_allocations,
            key=lambda item: (item.fund_id, item.expense_id),
        )
    )
    used_by_fund = {fund.id: 0 for fund in funds}
    for allocation in allocations:
        used_by_fund[allocation.fund_id] += allocation.amount_cents
    fund_balances = tuple(
        FundBalance(
            fund.id,
            fund.kind,
            fund.available_cents,
            used_by_fund[fund.id],
            fund.available_cents - used_by_fund[fund.id],
        )
        for fund in funds
    )
    expense_balances = tuple(
        ExpenseBalance(
            expense.id,
            expense.amount_cents,
            covered_by_expense[expense.id],
            expense.amount_cents - covered_by_expense[expense.id],
        )
        for expense in expenses
    )
    findings = tuple(
        _finding(expense, balance.uncovered_cents, funds)
        for expense, balance in zip(expenses, expense_balances, strict=True)
        if balance.uncovered_cents
    )
    total_expense = sum(expense.amount_cents for expense in expenses)
    covered = restricted_used + unrestricted_used
    uncovered = total_expense - covered
    return AllocationPlan(
        status="complete" if not uncovered else "incomplete",
        total_expense_cents=total_expense,
        available_cents=sum(fund.available_cents for fund in funds),
        covered_cents=covered,
        uncovered_cents=uncovered,
        restricted_used_cents=restricted_used,
        unrestricted_used_cents=unrestricted_used,
        allocations=allocations,
        fund_balances=fund_balances,
        expense_balances=expense_balances,
        findings=findings,
    )
