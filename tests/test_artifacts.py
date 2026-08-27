from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from fundroute.artifacts import (
    OutputError,
    PlanMismatch,
    build_plan_document,
    render_allocations_csv,
    render_report_html,
    verify_plan_file,
    write_plan_bundle,
)
from fundroute.loader import LoadedScenario, load_scenario
from fundroute.solver import AllocationPlan, solve


def write_complete_case(tmp_path: Path) -> LoadedScenario:
    case = {
        "schema_version": 1,
        "organization": "Harbor <House>",
        "as_of": "2026-08-27",
        "currency": "USD",
        "funds": [
            {
                "id": "youth-flex",
                "name": "Youth & Community",
                "kind": "restricted",
                "available_cents": 8_000,
                "restrictions": {
                    "allowed_programs": ["youth"],
                    "allowed_categories": ["supplies", "transport"],
                },
            },
            {
                "id": "transit-award",
                "name": "Transit award",
                "kind": "restricted",
                "available_cents": 5_000,
                "restrictions": {
                    "allowed_programs": ["youth"],
                    "allowed_categories": ["transport"],
                },
            },
            {
                "id": "operating",
                "name": " =Operating fund",
                "kind": "unrestricted",
                "available_cents": 2_500,
            },
        ],
        "expenses": [
            {
                "id": "bus-passes",
                "description": "Bus passes",
                "amount_cents": 5_000,
                "program": "youth",
                "category": "transport",
                "incurred_on": "2026-08-10",
            },
            {
                "id": "school-kits",
                "description": "School kits <script>alert(1)</script>",
                "amount_cents": 8_000,
                "program": "youth",
                "category": "supplies",
                "incurred_on": "2026-08-11",
            },
            {
                "id": "insurance",
                "description": "+Insurance",
                "amount_cents": 2_500,
                "program": "admin",
                "category": "insurance",
                "incurred_on": "2026-08-12",
            },
        ],
    }
    path = tmp_path / "case.json"
    path.write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
    return load_scenario(path)


def make_plan(tmp_path: Path) -> tuple[LoadedScenario, AllocationPlan]:
    loaded = write_complete_case(tmp_path)
    return loaded, solve(loaded.scenario)


def test_plan_document_exposes_versioned_replayable_facts(tmp_path: Path) -> None:
    loaded, plan = make_plan(tmp_path)

    document = build_plan_document(loaded, plan)

    assert document["schema_version"] == 1
    assert document["tool"] == {"name": "fundroute", "version": "0.1.0"}
    assert document["source"] == {"sha256": loaded.source_sha256}
    assert document["organization"] == "Harbor <House>"
    assert document["currency"] == "USD"
    assert document["status"] == "complete"
    assert document["summary"] == {
        "available_cents": 15_500,
        "covered_cents": 15_500,
        "restricted_used_cents": 13_000,
        "total_expense_cents": 15_500,
        "uncovered_cents": 0,
        "unrestricted_used_cents": 2_500,
    }


def test_csv_neutralizes_formula_cells_and_uses_lf(tmp_path: Path) -> None:
    loaded, plan = make_plan(tmp_path)

    content = render_allocations_csv(loaded.scenario, plan)

    assert "' =Operating fund" in content
    assert "'+Insurance" in content
    assert "\r\n" not in content
    assert content.endswith("\n")


def test_html_escapes_case_text_and_contains_no_script(tmp_path: Path) -> None:
    loaded, plan = make_plan(tmp_path)
    plan = replace(
        plan,
        total_expense_cents=255_999_999_999_999,
        covered_cents=255_999_999_999_999,
    )

    content = render_report_html(loaded.scenario, plan)

    assert "Harbor &lt;House&gt;" in content
    assert "School kits &lt;script&gt;alert(1)&lt;/script&gt;" in content
    assert "<script" not in content.lower()
    assert "Planning evidence only" in content
    assert "USD 2,559,999,999,999.99" in content


def test_bundle_is_deterministic_and_contains_exactly_three_files(tmp_path: Path) -> None:
    loaded, plan = make_plan(tmp_path)
    first = tmp_path / "first"
    second = tmp_path / "second"

    write_plan_bundle(loaded, plan, first)
    write_plan_bundle(loaded, plan, second)

    expected = {"allocation.json", "allocations.csv", "report.html"}
    assert {item.name for item in first.iterdir()} == expected
    assert {item.name for item in second.iterdir()} == expected
    for name in expected:
        assert (first / name).read_bytes() == (second / name).read_bytes()


def test_bundle_refuses_to_overwrite_an_existing_directory(tmp_path: Path) -> None:
    loaded, plan = make_plan(tmp_path)
    output = tmp_path / "existing"
    output.mkdir()

    with pytest.raises(OutputError, match="already exists") as caught:
        write_plan_bundle(loaded, plan, output)

    assert caught.value.code == "OUTPUT_EXISTS"
    assert list(output.iterdir()) == []


def test_verifier_accepts_canonical_plan_and_rejects_one_cent_mutation(tmp_path: Path) -> None:
    loaded, plan = make_plan(tmp_path)
    output = tmp_path / "plan"
    write_plan_bundle(loaded, plan, output)
    plan_file = output / "allocation.json"

    verified = verify_plan_file(loaded, plan_file)

    assert verified == plan
    document = json.loads(plan_file.read_text(encoding="utf-8"))
    document["allocations"][0]["amount_cents"] += 1
    plan_file.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(PlanMismatch, match="canonical") as caught:
        verify_plan_file(loaded, plan_file)

    assert caught.value.code == "PLAN_MISMATCH"


def test_verifier_accepts_plan_sized_json_before_comparing_canonical_data(
    tmp_path: Path,
) -> None:
    loaded, plan = make_plan(tmp_path)
    document = build_plan_document(loaded, plan)
    document["untrusted_padding"] = "x" * 1_048_576
    plan_file = tmp_path / "large-plan.json"
    plan_file.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(PlanMismatch, match="canonical"):
        verify_plan_file(loaded, plan_file)
