"""FundRoute command-line interface and stable exit-code boundary."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from importlib import resources
from pathlib import Path

from fundroute import __version__
from fundroute.artifacts import OutputError, PlanMismatch, verify_plan_file, write_plan_bundle
from fundroute.loader import InputError, load_scenario
from fundroute.solver import AllocationPlan, solve


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fundroute",
        description="Plan deterministic allocations from reviewed funds to eligible expenses.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    validate = commands.add_parser("validate", help="validate a v1 case without planning")
    validate.add_argument("case", type=Path)

    plan = commands.add_parser("plan", help="compute a canonical allocation bundle")
    plan.add_argument("case", type=Path)
    plan.add_argument("--out", type=Path, required=True)

    verify = commands.add_parser("verify", help="recompute and verify allocation.json")
    verify.add_argument("case", type=Path)
    verify.add_argument("allocation", type=Path)

    demo = commands.add_parser("demo", help="write a self-contained complete demonstration")
    demo.add_argument("--out", type=Path, required=True)
    return parser


def _print_plan(plan: AllocationPlan, location: Path | None = None) -> None:
    destination = f" Evidence: {location}" if location is not None else ""
    print(
        f"{plan.status.upper()} — covered {plan.covered_cents} of "
        f"{plan.total_expense_cents} cents; uncovered {plan.uncovered_cents}.{destination}"
    )


def _plan_exit(plan: AllocationPlan) -> int:
    return 0 if plan.status == "complete" else 1


def main(argv: Sequence[str] | None = None) -> int:
    """Run FundRoute and return its documented process exit code."""

    arguments = _parser().parse_args(argv)
    try:
        if arguments.command == "validate":
            loaded = load_scenario(arguments.case)
            print(
                f"VALID — {len(loaded.scenario.funds)} funds, "
                f"{len(loaded.scenario.expenses)} expenses."
            )
            return 0
        if arguments.command == "plan":
            loaded = load_scenario(arguments.case)
            plan = solve(loaded.scenario)
            write_plan_bundle(loaded, plan, arguments.out)
            _print_plan(plan, arguments.out)
            return _plan_exit(plan)
        if arguments.command == "verify":
            loaded = load_scenario(arguments.case)
            plan = verify_plan_file(loaded, arguments.allocation)
            print(f"VERIFIED {plan.status.upper()} — canonical plan matches fresh computation.")
            return _plan_exit(plan)

        demo_resource = resources.files("fundroute").joinpath("demo.json")
        with resources.as_file(demo_resource) as demo_path:
            demo_bytes = demo_path.read_bytes()
            loaded = load_scenario(demo_path)
        plan = solve(loaded.scenario)
        write_plan_bundle(loaded, plan, arguments.out)
        (arguments.out / "scenario.json").write_bytes(demo_bytes)
        _print_plan(plan, arguments.out)
        return _plan_exit(plan)
    except PlanMismatch as error:
        print(error, file=sys.stderr)
        return 1
    except (InputError, OutputError) as error:
        print(error, file=sys.stderr)
        return 2
    except OSError as error:
        print(f"[FILESYSTEM] {error}", file=sys.stderr)
        return 2
