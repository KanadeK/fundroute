from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
COMPLETE_CASE = ROOT / "examples" / "overlap-trap.json"
INCOMPLETE_CASE = ROOT / "examples" / "restriction-conflict.json"


def run_cli(*arguments: object) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "fundroute", *(str(argument) for argument in arguments)],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )


def test_version_and_validate() -> None:
    version = run_cli("--version")
    valid = run_cli("validate", COMPLETE_CASE)

    assert version.returncode == 0
    assert version.stdout.strip() == "fundroute 0.1.0"
    assert valid.returncode == 0
    assert "VALID" in valid.stdout
    assert valid.stderr == ""


def test_complete_plan_writes_evidence_and_exits_zero(tmp_path: Path) -> None:
    output = tmp_path / "complete"

    result = run_cli("plan", COMPLETE_CASE, "--out", output)

    assert result.returncode == 0
    assert "COMPLETE" in result.stdout
    assert {item.name for item in output.iterdir()} == {
        "allocation.json",
        "allocations.csv",
        "report.html",
    }
    plan = json.loads((output / "allocation.json").read_text(encoding="utf-8"))
    assert plan["status"] == "complete"
    assert plan["summary"]["covered_cents"] == 15_500


def test_incomplete_plan_writes_diagnostics_and_exits_one(tmp_path: Path) -> None:
    output = tmp_path / "incomplete"

    result = run_cli("plan", INCOMPLETE_CASE, "--out", output)

    assert result.returncode == 1
    assert "INCOMPLETE" in result.stdout
    plan = json.loads((output / "allocation.json").read_text(encoding="utf-8"))
    assert plan["summary"]["uncovered_cents"] == 2_000
    assert plan["findings"][0]["expense_id"] == "insurance"
    assert plan["findings"][0]["code"] == "ELIGIBLE_CAPACITY_SHORTAGE"


def test_verify_detects_mutation_with_exit_one(tmp_path: Path) -> None:
    output = tmp_path / "plan"
    assert run_cli("plan", COMPLETE_CASE, "--out", output).returncode == 0
    plan_file = output / "allocation.json"

    valid = run_cli("verify", COMPLETE_CASE, plan_file)
    document = json.loads(plan_file.read_text(encoding="utf-8"))
    document["allocations"][0]["amount_cents"] += 1
    plan_file.write_text(json.dumps(document), encoding="utf-8")
    mutated = run_cli("verify", COMPLETE_CASE, plan_file)

    assert valid.returncode == 0
    assert "VERIFIED COMPLETE" in valid.stdout
    assert mutated.returncode == 1
    assert "PLAN_MISMATCH" in mutated.stderr


def test_boundary_failures_exit_two(tmp_path: Path) -> None:
    malformed = tmp_path / "malformed.json"
    malformed.write_text("{", encoding="utf-8")
    existing = tmp_path / "existing"
    existing.mkdir()

    bad_input = run_cli("validate", malformed)
    bad_output = run_cli("plan", COMPLETE_CASE, "--out", existing)

    assert bad_input.returncode == 2
    assert "INVALID_JSON" in bad_input.stderr
    assert bad_output.returncode == 2
    assert "OUTPUT_EXISTS" in bad_output.stderr
    assert list(existing.iterdir()) == []


def test_demo_is_self_contained_and_verifiable(tmp_path: Path) -> None:
    output = tmp_path / "demo"

    result = run_cli("demo", "--out", output)
    verified = run_cli("verify", output / "scenario.json", output / "allocation.json")

    assert result.returncode == 0
    assert {item.name for item in output.iterdir()} == {
        "allocation.json",
        "allocations.csv",
        "report.html",
        "scenario.json",
    }
    assert verified.returncode == 0
