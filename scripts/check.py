"""Run FundRoute's complete local and CI release gate."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import tomllib
from collections.abc import Sequence
from pathlib import Path
from typing import cast

ROOT = Path(__file__).parents[1]
COMPLETE_CASE = ROOT / "examples" / "overlap-trap.json"
INCOMPLETE_CASE = ROOT / "examples" / "restriction-conflict.json"
ENVIRONMENT = os.environ.copy()
ENVIRONMENT["PYTHONUTF8"] = "1"


def _run(
    command: Sequence[str], *, expected: int = 0, capture: bool = False
) -> subprocess.CompletedProcess[str]:
    print(f"+ {' '.join(command)}", flush=True)
    result = subprocess.run(
        list(command),
        cwd=ROOT,
        env=ENVIRONMENT,
        check=False,
        text=True,
        encoding="utf-8",
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
    )
    if result.returncode != expected:
        if capture:
            print(result.stdout, end="", file=sys.stdout)
            print(result.stderr, end="", file=sys.stderr)
        raise SystemExit(
            f"command exited {result.returncode}; expected {expected}: {' '.join(command)}"
        )
    return result


def _check_runtime_dependencies() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    dependencies = cast(list[object], project["dependencies"])
    if dependencies:
        raise SystemExit(f"runtime dependencies must remain empty: {dependencies}")


def _python_in(virtual_environment: Path) -> Path:
    directory = "Scripts" if os.name == "nt" else "bin"
    executable = "python.exe" if os.name == "nt" else "python"
    return virtual_environment / directory / executable


def _exercise_source(temporary: Path) -> None:
    complete = temporary / "complete"
    incomplete = temporary / "incomplete"
    demo = temporary / "demo"
    python = sys.executable
    _run([python, "-m", "fundroute", "validate", str(COMPLETE_CASE)])
    _run([python, "-m", "fundroute", "plan", str(COMPLETE_CASE), "--out", str(complete)])
    _run(
        [
            python,
            "-m",
            "fundroute",
            "verify",
            str(COMPLETE_CASE),
            str(complete / "allocation.json"),
        ]
    )
    _run(
        [python, "-m", "fundroute", "plan", str(INCOMPLETE_CASE), "--out", str(incomplete)],
        expected=1,
    )
    document = cast(
        dict[str, object],
        json.loads((incomplete / "allocation.json").read_text(encoding="utf-8")),
    )
    if document["status"] != "incomplete":
        raise SystemExit("restriction-conflict example did not remain incomplete")
    _run([python, "-m", "fundroute", "demo", "--out", str(demo)])
    _run(
        [
            python,
            "-m",
            "fundroute",
            "verify",
            str(demo / "scenario.json"),
            str(demo / "allocation.json"),
        ]
    )


def _exercise_packages(temporary: Path) -> None:
    assets = temporary / "release-assets"
    _run(
        [
            sys.executable,
            str(ROOT / "scripts" / "package_release.py"),
            "--output",
            str(assets),
        ]
    )
    expected = {
        "SHA256SUMS.txt",
        "fundroute-0.1.0-py3-none-any.whl",
        "fundroute-0.1.0.pyz",
        "fundroute-0.1.0.tar.gz",
        "fundroute-demo-0.1.0.zip",
    }
    actual = {asset.name for asset in assets.iterdir()}
    if actual != expected:
        raise SystemExit(f"unexpected release assets: {sorted(actual)}")

    clean_environment = temporary / "clean-environment"
    _run([sys.executable, "-m", "venv", str(clean_environment)])
    clean_python = _python_in(clean_environment)
    wheel = assets / "fundroute-0.1.0-py3-none-any.whl"
    _run([str(clean_python), "-m", "pip", "install", "--no-deps", str(wheel)])
    version = _run([str(clean_python), "-m", "fundroute", "--version"], capture=True)
    if version.stdout.strip() != "fundroute 0.1.0":
        raise SystemExit(f"unexpected installed version output: {version.stdout!r}")
    installed_demo = temporary / "installed-demo"
    _run([str(clean_python), "-m", "fundroute", "demo", "--out", str(installed_demo)])
    _run(
        [
            str(clean_python),
            "-m",
            "fundroute",
            "verify",
            str(installed_demo / "scenario.json"),
            str(installed_demo / "allocation.json"),
        ]
    )

    archive = assets / "fundroute-0.1.0.pyz"
    pyz_version = _run([sys.executable, str(archive), "--version"], capture=True)
    if pyz_version.stdout.strip() != "fundroute 0.1.0":
        raise SystemExit(f"unexpected pyz version output: {pyz_version.stdout!r}")
    pyz_incomplete = temporary / "pyz-incomplete"
    _run(
        [
            sys.executable,
            str(archive),
            "plan",
            str(INCOMPLETE_CASE),
            "--out",
            str(pyz_incomplete),
        ],
        expected=1,
    )


def main() -> int:
    _run(["uv", "lock", "--check"])
    _run(["uv", "run", "--no-sync", "ruff", "format", "--check", "."])
    _run(["uv", "run", "--no-sync", "ruff", "check", "."])
    _run(["uv", "run", "--no-sync", "mypy", "src", "scripts"])
    _run(
        [
            "uv",
            "run",
            "--no-sync",
            "pytest",
            "--cov=fundroute",
            "--cov-branch",
            "--cov-report=term-missing",
            "--cov-fail-under=90",
        ]
    )
    _check_runtime_dependencies()
    with tempfile.TemporaryDirectory(prefix="fundroute-check-") as directory:
        temporary = Path(directory)
        _exercise_source(temporary)
        _exercise_packages(temporary)
    print("FundRoute release gate: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
