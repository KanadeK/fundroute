from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from fundroute.loader import InputError, load_scenario


def valid_case() -> dict[str, object]:
    return {
        "schema_version": 1,
        "organization": "Harbor House",
        "as_of": "2026-08-27",
        "currency": "USD",
        "funds": [
            {
                "id": "youth-flex",
                "name": "Youth flexible award",
                "kind": "restricted",
                "available_cents": 8_000,
                "restrictions": {
                    "allowed_programs": ["youth"],
                    "allowed_categories": ["supplies", "transport"],
                    "starts_on": "2026-01-01",
                    "ends_on": "2026-12-31",
                },
            },
            {
                "id": "operating",
                "name": "Operating fund",
                "kind": "unrestricted",
                "available_cents": 2_500,
            },
        ],
        "expenses": [
            {
                "id": "school-kits",
                "description": "School supply kits",
                "amount_cents": 8_000,
                "program": "youth",
                "category": "supplies",
                "incurred_on": "2026-08-10",
            }
        ],
    }


def write_case(tmp_path: Path, data: dict[str, object]) -> Path:
    path = tmp_path / "case.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_loads_typed_scenario_and_raw_source_digest(tmp_path: Path) -> None:
    path = write_case(tmp_path, valid_case())

    loaded = load_scenario(path)

    assert loaded.source_sha256 == hashlib.sha256(path.read_bytes()).hexdigest()
    assert loaded.scenario.organization == "Harbor House"
    assert loaded.scenario.as_of.isoformat() == "2026-08-27"
    assert loaded.scenario.currency == "USD"
    assert loaded.scenario.funds[0].id == "youth-flex"
    assert loaded.scenario.funds[0].restrictions.allowed_programs == frozenset({"youth"})
    assert loaded.scenario.funds[1].kind == "unrestricted"
    assert loaded.scenario.expenses[0].amount_cents == 8_000


@pytest.mark.parametrize("amount", [10.5, True, 0, -1])
def test_rejects_non_positive_integer_money(tmp_path: Path, amount: object) -> None:
    data = valid_case()
    funds = data["funds"]
    assert isinstance(funds, list)
    funds[0]["available_cents"] = amount

    with pytest.raises(InputError, match="available_cents") as caught:
        load_scenario(write_case(tmp_path, data))

    assert caught.value.code == "INVALID_SCHEMA"


def test_rejects_duplicate_json_keys(tmp_path: Path) -> None:
    path = tmp_path / "duplicate.json"
    path.write_text(
        '{"schema_version":1,"schema_version":1,"organization":"X",'
        '"as_of":"2026-08-27","funds":[],"expenses":[]}',
        encoding="utf-8",
    )

    with pytest.raises(InputError, match="schema_version") as caught:
        load_scenario(path)

    assert caught.value.code == "DUPLICATE_KEY"


def test_rejects_duplicate_ids_across_each_collection(tmp_path: Path) -> None:
    data = valid_case()
    funds = data["funds"]
    assert isinstance(funds, list)
    funds[1]["id"] = "youth-flex"

    with pytest.raises(InputError, match="fund id 'youth-flex'") as caught:
        load_scenario(write_case(tmp_path, data))

    assert caught.value.code == "INVALID_SCHEMA"


def test_restricted_fund_must_declare_a_real_restriction(tmp_path: Path) -> None:
    data = valid_case()
    funds = data["funds"]
    assert isinstance(funds, list)
    funds[0]["restrictions"] = {}

    with pytest.raises(InputError, match="at least one restriction") as caught:
        load_scenario(write_case(tmp_path, data))

    assert caught.value.code == "INVALID_SCHEMA"


def test_unrestricted_fund_cannot_smuggle_restrictions(tmp_path: Path) -> None:
    data = valid_case()
    funds = data["funds"]
    assert isinstance(funds, list)
    funds[1]["restrictions"] = {"allowed_programs": ["admin"]}

    with pytest.raises(InputError, match="unrestricted") as caught:
        load_scenario(write_case(tmp_path, data))

    assert caught.value.code == "INVALID_SCHEMA"


def test_rejects_inverted_restriction_date_range(tmp_path: Path) -> None:
    data = valid_case()
    funds = data["funds"]
    assert isinstance(funds, list)
    restrictions = funds[0]["restrictions"]
    assert isinstance(restrictions, dict)
    restrictions["starts_on"] = "2026-09-01"
    restrictions["ends_on"] = "2026-08-01"

    with pytest.raises(InputError, match="starts_on") as caught:
        load_scenario(write_case(tmp_path, data))

    assert caught.value.code == "INVALID_SCHEMA"


def test_rejects_unknown_fields_instead_of_ignoring_typos(tmp_path: Path) -> None:
    data = valid_case()
    data["organisaton"] = "typo"

    with pytest.raises(InputError, match="organisaton") as caught:
        load_scenario(write_case(tmp_path, data))

    assert caught.value.code == "INVALID_SCHEMA"


def test_rejects_missing_or_non_iso_currency(tmp_path: Path) -> None:
    data = valid_case()
    data["currency"] = "usd"

    with pytest.raises(InputError, match="currency") as caught:
        load_scenario(write_case(tmp_path, data))

    assert caught.value.code == "INVALID_SCHEMA"


def test_rejects_unsafe_identifiers_and_control_characters(tmp_path: Path) -> None:
    data = valid_case()
    expenses = data["expenses"]
    assert isinstance(expenses, list)
    expenses[0]["id"] = "../rent"
    expenses[0]["description"] = "Rent\u001b[2J"

    with pytest.raises(InputError, match=r"expenses\[0\]\.id") as caught:
        load_scenario(write_case(tmp_path, data))

    assert caught.value.code == "INVALID_SCHEMA"


def test_rejects_missing_collections(tmp_path: Path) -> None:
    data = valid_case()
    data["funds"] = []

    with pytest.raises(InputError, match="between 1 and 64") as caught:
        load_scenario(write_case(tmp_path, data))

    assert caught.value.code == "INVALID_SCHEMA"


def test_reports_malformed_json_without_a_traceback(tmp_path: Path) -> None:
    path = tmp_path / "case.json"
    path.write_text('{"schema_version":', encoding="utf-8")

    with pytest.raises(InputError, match="line 1") as caught:
        load_scenario(path)

    assert caught.value.code == "INVALID_JSON"


def test_rejects_files_over_the_documented_limit(tmp_path: Path) -> None:
    path = tmp_path / "large.json"
    path.write_bytes(b" " * (1_048_576 + 1))

    with pytest.raises(InputError, match="1 MiB") as caught:
        load_scenario(path)

    assert caught.value.code == "FILE_TOO_LARGE"
