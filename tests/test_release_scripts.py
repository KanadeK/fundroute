from __future__ import annotations

import pytest

from scripts.package_release import _validate_release_tag


def test_branch_ci_ref_is_not_treated_as_a_release_tag(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GITHUB_REF_TYPE", "branch")
    monkeypatch.setenv("GITHUB_REF_NAME", "main")

    _validate_release_tag("0.1.0")


def test_release_tag_must_match_project_version(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GITHUB_REF_TYPE", "tag")
    monkeypatch.setenv("GITHUB_REF_NAME", "v9.9.9")

    with pytest.raises(ValueError, match="does not match"):
        _validate_release_tag("0.1.0")
