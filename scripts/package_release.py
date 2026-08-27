"""Build the five public FundRoute release assets."""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import zipapp
from pathlib import Path
from typing import cast
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).parents[1]


def _version() -> str:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    return cast(str, project["version"])


def _run(command: list[str]) -> None:
    subprocess.run(command, cwd=ROOT, check=True)


def _validate_release_tag(version: str) -> None:
    if os.environ.get("GITHUB_REF_TYPE") != "tag":
        return
    release_tag = os.environ.get("GITHUB_REF_NAME")
    if release_tag != f"v{version}":
        raise ValueError(f"tag {release_tag!r} does not match project version v{version}")


def _build_pyz(target: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="fundroute-pyz-") as temporary:
        stage = Path(temporary)
        shutil.copytree(
            ROOT / "src" / "fundroute",
            stage / "fundroute",
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
        (stage / "__main__.py").write_text(
            "from fundroute.cli import main\nraise SystemExit(main())\n",
            encoding="utf-8",
            newline="\n",
        )
        zipapp.create_archive(
            stage,
            target=target,
            interpreter="/usr/bin/env python3",
            compressed=True,
        )


def _build_demo_zip(target: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="fundroute-demo-") as temporary:
        demo = Path(temporary) / "demo"
        _run([sys.executable, "-m", "fundroute", "demo", "--out", str(demo)])
        with ZipFile(target, "w") as archive:
            for source in sorted(demo.iterdir(), key=lambda item: item.name):
                member = ZipInfo(source.name, date_time=(1980, 1, 1, 0, 0, 0))
                member.compress_type = ZIP_DEFLATED
                member.external_attr = 0o644 << 16
                archive.writestr(member, source.read_bytes())


def _write_checksums(output: Path) -> None:
    lines: list[str] = []
    for asset in sorted(output.iterdir(), key=lambda item: item.name):
        with asset.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        lines.append(f"{digest}  {asset.name}")
    (output / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="ascii", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    output = arguments.output.resolve()
    if output.exists():
        parser.error(f"output path already exists: {output}")

    version = _version()
    try:
        _validate_release_tag(version)
    except ValueError as error:
        parser.error(str(error))

    output.mkdir(parents=True)
    _run(
        [
            "uv",
            "build",
            "--offline",
            "--no-create-gitignore",
            "--out-dir",
            str(output),
            str(ROOT),
        ]
    )
    _build_pyz(output / f"fundroute-{version}.pyz")
    _build_demo_zip(output / f"fundroute-demo-{version}.zip")

    wheels = list(output.glob("*.whl"))
    source_archives = list(output.glob("*.tar.gz"))
    if len(wheels) != 1 or len(source_archives) != 1:
        raise SystemExit("build did not produce exactly one wheel and one source archive")
    _write_checksums(output)
    for asset in sorted(output.iterdir(), key=lambda item: item.name):
        print(asset)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
