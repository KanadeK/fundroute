"""Deterministic, human-readable evidence for a FundRoute allocation plan."""

from __future__ import annotations

import csv
import html
import io
import json
from pathlib import Path

from fundroute import __version__
from fundroute.loader import load_json_document
from fundroute.model import LoadedScenario, Scenario
from fundroute.solver import AllocationPlan, solve

MAX_PLAN_BYTES = 8_388_608


class OutputError(ValueError):
    """A stable output-boundary failure suitable for CLI reporting."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(f"[{code}] {message}")


class PlanMismatch(ValueError):
    """The supplied plan differs from a fresh canonical computation."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(f"[{code}] {message}")


_STYLE = """
:root {
  color-scheme: light;
  --ink: #18211d;
  --muted: #5d6862;
  --paper: #f7f5ed;
  --card: #fff;
  --green: #1e6b4f;
  --amber: #a64b00;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--paper);
  color: var(--ink);
  font: 16px/1.5 system-ui, sans-serif;
}
main { max-width: 980px; margin: auto; padding: 48px 24px 72px; }
h1 { font-size: clamp(2rem, 6vw, 4rem); line-height: 1; margin: .2em 0; }
.eyebrow {
  letter-spacing: .12em;
  text-transform: uppercase;
  color: var(--muted);
  font-weight: 700;
}
.status {
  display: inline-block;
  padding: .35rem .7rem;
  border-radius: 99px;
  color: #fff;
  font-weight: 700;
}
.complete { background: var(--green); }
.incomplete { background: var(--amber); }
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 12px;
  margin: 28px 0;
}
.metric, section {
  background: var(--card);
  border: 1px solid #d9ddd7;
  border-radius: 14px;
  padding: 20px;
}
.metric strong { display: block; font-size: 1.35rem; }
table { width: 100%; border-collapse: collapse; }
th, td {
  text-align: left;
  padding: 12px 8px;
  border-bottom: 1px solid #e2e5e1;
  vertical-align: top;
}
.money { text-align: right; white-space: nowrap; }
code { font-size: .85em; }
.notice { border-left: 5px solid var(--amber); }
footer { margin-top: 28px; color: var(--muted); }
""".strip()


def build_plan_document(loaded: LoadedScenario, plan: AllocationPlan) -> dict[str, object]:
    """Build the versioned canonical JSON value for one plan."""

    scenario = loaded.scenario
    return {
        "schema_version": 1,
        "tool": {"name": "fundroute", "version": __version__},
        "source": {"sha256": loaded.source_sha256},
        "organization": scenario.organization,
        "as_of": scenario.as_of.isoformat(),
        "currency": scenario.currency,
        "status": plan.status,
        "summary": {
            "available_cents": plan.available_cents,
            "covered_cents": plan.covered_cents,
            "restricted_used_cents": plan.restricted_used_cents,
            "total_expense_cents": plan.total_expense_cents,
            "uncovered_cents": plan.uncovered_cents,
            "unrestricted_used_cents": plan.unrestricted_used_cents,
        },
        "allocations": [
            {
                "amount_cents": allocation.amount_cents,
                "expense_id": allocation.expense_id,
                "fund_id": allocation.fund_id,
            }
            for allocation in plan.allocations
        ],
        "funds": [
            {
                "available_cents": balance.available_cents,
                "fund_id": balance.fund_id,
                "kind": balance.kind,
                "remaining_cents": balance.remaining_cents,
                "used_cents": balance.used_cents,
            }
            for balance in plan.fund_balances
        ],
        "expenses": [
            {
                "amount_cents": balance.amount_cents,
                "covered_cents": balance.covered_cents,
                "expense_id": balance.expense_id,
                "uncovered_cents": balance.uncovered_cents,
            }
            for balance in plan.expense_balances
        ],
        "findings": [
            {
                "code": finding.code,
                "expense_id": finding.expense_id,
                "message": finding.message,
                "rejection_counts": [
                    {"code": code, "count": count} for code, count in finding.rejection_counts
                ],
                "uncovered_cents": finding.uncovered_cents,
            }
            for finding in plan.findings
        ],
    }


def _canonical_json(document: dict[str, object]) -> str:
    return json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def _spreadsheet_text(value: str) -> str:
    return f"'{value}" if value.lstrip().startswith(("=", "+", "-", "@")) else value


def render_allocations_csv(scenario: Scenario, plan: AllocationPlan) -> str:
    """Render allocation rows safe to open in common spreadsheet programs."""

    funds = {fund.id: fund for fund in scenario.funds}
    expenses = {expense.id: expense for expense in scenario.expenses}
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(
        (
            "fund_id",
            "fund_name",
            "fund_kind",
            "expense_id",
            "expense_description",
            "program",
            "category",
            "incurred_on",
            "amount_cents",
            "currency",
        )
    )
    for allocation in plan.allocations:
        fund = funds[allocation.fund_id]
        expense = expenses[allocation.expense_id]
        writer.writerow(
            (
                fund.id,
                _spreadsheet_text(fund.name),
                fund.kind,
                expense.id,
                _spreadsheet_text(expense.description),
                expense.program,
                expense.category,
                expense.incurred_on.isoformat(),
                allocation.amount_cents,
                scenario.currency,
            )
        )
    return output.getvalue()


def _money(currency: str, cents: int) -> str:
    units, remainder = divmod(cents, 100)
    return f"{currency} {units:,}.{remainder:02d}"


def render_report_html(scenario: Scenario, plan: AllocationPlan) -> str:
    """Render one self-contained, escaped, script-free review report."""

    funds = {fund.id: fund for fund in scenario.funds}
    expenses = {expense.id: expense for expense in scenario.expenses}
    allocation_rows = "\n".join(
        "<tr>"
        f"<td><code>{html.escape(allocation.fund_id)}</code><br>"
        f"{html.escape(funds[allocation.fund_id].name)}</td>"
        f"<td><code>{html.escape(allocation.expense_id)}</code><br>"
        f"{html.escape(expenses[allocation.expense_id].description)}</td>"
        f'<td class="money">{_money(scenario.currency, allocation.amount_cents)}</td>'
        "</tr>"
        for allocation in plan.allocations
    )
    if not allocation_rows:
        allocation_rows = '<tr><td colspan="3">No allocations.</td></tr>'
    finding_rows = "\n".join(
        "<li>"
        f"<strong>{html.escape(finding.code)}</strong> — "
        f"<code>{html.escape(finding.expense_id)}</code>: "
        f"{html.escape(finding.message)} "
        f"({_money(scenario.currency, finding.uncovered_cents)} uncovered)"
        "</li>"
        for finding in plan.findings
    )
    if not finding_rows:
        finding_rows = "<li>No uncovered expenses.</li>"
    status_class = "complete" if plan.status == "complete" else "incomplete"
    lines = [
        "<!doctype html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        (
            '<meta http-equiv="Content-Security-Policy" '
            "content=\"default-src 'none'; style-src 'unsafe-inline'\">"
        ),
        f"<title>FundRoute plan — {html.escape(scenario.organization)}</title>",
        "<style>",
        _STYLE,
        "</style>",
        "</head>",
        "<body><main>",
        '<p class="eyebrow">FundRoute allocation evidence</p>',
        f"<h1>{html.escape(scenario.organization)}</h1>",
        (
            f'<p><span class="status {status_class}">{plan.status.upper()}</span> '
            f"As of {scenario.as_of.isoformat()}</p>"
        ),
        '<div class="grid">',
        (
            '<div class="metric">Expenses<strong>'
            f"{_money(scenario.currency, plan.total_expense_cents)}</strong></div>"
        ),
        (
            '<div class="metric">Covered<strong>'
            f"{_money(scenario.currency, plan.covered_cents)}</strong></div>"
        ),
        (
            '<div class="metric">Uncovered<strong>'
            f"{_money(scenario.currency, plan.uncovered_cents)}</strong></div>"
        ),
        "</div>",
        (
            "<section><h2>Allocations</h2><table><thead><tr><th>Fund</th>"
            '<th>Expense</th><th class="money">Amount</th></tr></thead><tbody>'
        ),
        allocation_rows,
        "</tbody></table></section>",
        f"<section><h2>Findings</h2><ul>{finding_rows}</ul></section>",
        (
            '<section class="notice"><h2>Planning evidence only</h2><p>Review '
            "eligibility and posting decisions with the organization's authorized "
            "finance professional. FundRoute does not post transactions or determine "
            "legal compliance.</p></section>"
        ),
        f"<footer>Generated by FundRoute {html.escape(__version__)}</footer>",
        "</main></body></html>",
    ]
    return "\n".join(lines) + "\n"


def write_plan_bundle(loaded: LoadedScenario, plan: AllocationPlan, output: Path) -> None:
    """Create a new output directory containing the three canonical artifacts."""

    if output.exists():
        raise OutputError("OUTPUT_EXISTS", f"output path already exists: {output}")
    files = {
        "allocation.json": _canonical_json(build_plan_document(loaded, plan)),
        "allocations.csv": render_allocations_csv(loaded.scenario, plan),
        "report.html": render_report_html(loaded.scenario, plan),
    }
    output.mkdir()
    for name, content in files.items():
        (output / name).write_text(content, encoding="utf-8", newline="\n")


def verify_plan_file(loaded: LoadedScenario, plan_file: Path) -> AllocationPlan:
    """Recompute a plan and compare it to the supplied canonical JSON value."""

    _, supplied = load_json_document(plan_file, maximum_bytes=MAX_PLAN_BYTES)
    plan = solve(loaded.scenario)
    expected = build_plan_document(loaded, plan)
    if supplied != expected:
        raise PlanMismatch("PLAN_MISMATCH", "plan does not match the fresh canonical result")
    return plan
