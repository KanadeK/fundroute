"""Strict JSON loading at FundRoute's untrusted file boundary."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable
from datetime import date
from pathlib import Path
from typing import NoReturn, cast

from fundroute.model import Expense, Fund, FundKind, LoadedScenario, Restrictions, Scenario

MAX_INPUT_BYTES = 1_048_576
MAX_MONEY_CENTS = 1_000_000_000_000
ID_PATTERN = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}\Z")
DATE_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}\Z")
CURRENCY_PATTERN = re.compile(r"[A-Z]{3}\Z")


class InputError(ValueError):
    """A stable boundary failure suitable for CLI error reporting."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(f"[{code}] {message}")


class _DuplicateKeyError(ValueError):
    pass


class _InvalidConstantError(ValueError):
    pass


def _object_without_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise _DuplicateKeyError(key)
        result[key] = value
    return result


def _reject_constant(value: str) -> NoReturn:
    raise _InvalidConstantError(value)


def _fail(path: str, message: str) -> NoReturn:
    raise InputError("INVALID_SCHEMA", f"{path}: {message}")


def _object(value: object, path: str) -> dict[str, object]:
    if not isinstance(value, dict):
        _fail(path, "must be an object")
    return cast(dict[str, object], value)


def _exact_keys(
    value: dict[str, object],
    *,
    required: Iterable[str],
    optional: Iterable[str] = (),
    path: str,
) -> None:
    required_set = set(required)
    allowed = required_set | set(optional)
    missing = sorted(required_set - value.keys())
    unknown = sorted(value.keys() - allowed)
    if missing:
        _fail(path, f"missing field(s): {', '.join(missing)}")
    if unknown:
        _fail(path, f"unknown field(s): {', '.join(unknown)}")


def _text(value: object, path: str, *, maximum: int = 200) -> str:
    if not isinstance(value, str) or not value or len(value) > maximum:
        _fail(path, f"must be a non-empty string of at most {maximum} characters")
    if any(ord(character) < 32 or ord(character) == 127 for character in value):
        _fail(path, "must not contain control characters")
    return value


def _identifier(value: object, path: str) -> str:
    text = _text(value, path, maximum=64)
    if ID_PATTERN.fullmatch(text) is None:
        _fail(path, "must match [a-z0-9][a-z0-9_-]{0,63}")
    return text


def _money(value: object, path: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        _fail(path, "must be a positive integer number of cents")
    if not 1 <= value <= MAX_MONEY_CENTS:
        _fail(path, f"must be between 1 and {MAX_MONEY_CENTS} cents")
    return value


def _currency(value: object) -> str:
    if not isinstance(value, str) or CURRENCY_PATTERN.fullmatch(value) is None:
        _fail("currency", "must be a three-letter uppercase ISO 4217 code")
    return value


def _date(value: object, path: str) -> date:
    if not isinstance(value, str) or DATE_PATTERN.fullmatch(value) is None:
        _fail(path, "must be an ISO date in YYYY-MM-DD form")
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise InputError("INVALID_SCHEMA", f"{path}: invalid calendar date {value!r}") from error


def _unique_identifiers(value: object, path: str) -> frozenset[str]:
    if not isinstance(value, list) or len(value) > 64:
        _fail(path, "must be a list with at most 64 identifiers")
    items = [_identifier(item, f"{path}[{index}]") for index, item in enumerate(value)]
    if len(items) != len(set(items)):
        _fail(path, "must not contain duplicate identifiers")
    return frozenset(items)


def _restrictions(value: object, path: str) -> Restrictions:
    data = _object(value, path)
    _exact_keys(
        data,
        required=(),
        optional=("allowed_programs", "allowed_categories", "starts_on", "ends_on"),
        path=path,
    )
    programs = _unique_identifiers(data.get("allowed_programs", []), f"{path}.allowed_programs")
    categories = _unique_identifiers(
        data.get("allowed_categories", []), f"{path}.allowed_categories"
    )
    starts_on = _date(data["starts_on"], f"{path}.starts_on") if "starts_on" in data else None
    ends_on = _date(data["ends_on"], f"{path}.ends_on") if "ends_on" in data else None
    if starts_on is not None and ends_on is not None and starts_on > ends_on:
        _fail(path, "starts_on must be on or before ends_on")
    return Restrictions(programs, categories, starts_on, ends_on)


def _fund(value: object, index: int) -> Fund:
    path = f"funds[{index}]"
    data = _object(value, path)
    _exact_keys(
        data,
        required=("id", "name", "kind", "available_cents"),
        optional=("restrictions",),
        path=path,
    )
    kind_value = data["kind"]
    if kind_value not in ("restricted", "unrestricted"):
        _fail(f"{path}.kind", "must be 'restricted' or 'unrestricted'")
    kind: FundKind = kind_value
    restrictions = _restrictions(data.get("restrictions", {}), f"{path}.restrictions")
    has_restriction = bool(
        restrictions.allowed_programs
        or restrictions.allowed_categories
        or restrictions.starts_on
        or restrictions.ends_on
    )
    if kind == "restricted" and not has_restriction:
        _fail(f"{path}.restrictions", "restricted funds need at least one restriction")
    if kind == "unrestricted" and has_restriction:
        _fail(f"{path}.restrictions", "unrestricted funds cannot declare restrictions")
    return Fund(
        id=_identifier(data["id"], f"{path}.id"),
        name=_text(data["name"], f"{path}.name"),
        kind=kind,
        available_cents=_money(data["available_cents"], f"{path}.available_cents"),
        restrictions=restrictions,
    )


def _expense(value: object, index: int) -> Expense:
    path = f"expenses[{index}]"
    data = _object(value, path)
    _exact_keys(
        data,
        required=("id", "description", "amount_cents", "program", "category", "incurred_on"),
        path=path,
    )
    return Expense(
        id=_identifier(data["id"], f"{path}.id"),
        description=_text(data["description"], f"{path}.description"),
        amount_cents=_money(data["amount_cents"], f"{path}.amount_cents"),
        program=_identifier(data["program"], f"{path}.program"),
        category=_identifier(data["category"], f"{path}.category"),
        incurred_on=_date(data["incurred_on"], f"{path}.incurred_on"),
    )


def _check_unique_ids(items: Iterable[Fund] | Iterable[Expense], kind: str) -> None:
    seen: set[str] = set()
    for item in items:
        if item.id in seen:
            _fail(kind, f"duplicate {kind[:-1]} id {item.id!r}")
        seen.add(item.id)


def _scenario(value: object) -> Scenario:
    data = _object(value, "root")
    _exact_keys(
        data,
        required=("schema_version", "organization", "as_of", "currency", "funds", "expenses"),
        path="root",
    )
    if isinstance(data["schema_version"], bool) or data["schema_version"] != 1:
        _fail("schema_version", "must be integer 1")
    funds_value = data["funds"]
    expenses_value = data["expenses"]
    if not isinstance(funds_value, list) or not 1 <= len(funds_value) <= 64:
        _fail("funds", "must contain between 1 and 64 funds")
    if not isinstance(expenses_value, list) or not 1 <= len(expenses_value) <= 256:
        _fail("expenses", "must contain between 1 and 256 expenses")
    funds = tuple(_fund(item, index) for index, item in enumerate(funds_value))
    expenses = tuple(_expense(item, index) for index, item in enumerate(expenses_value))
    _check_unique_ids(funds, "funds")
    _check_unique_ids(expenses, "expenses")
    return Scenario(
        organization=_text(data["organization"], "organization"),
        as_of=_date(data["as_of"], "as_of"),
        currency=_currency(data["currency"]),
        funds=funds,
        expenses=expenses,
    )


def load_json_document(path: Path, *, maximum_bytes: int = MAX_INPUT_BYTES) -> tuple[bytes, object]:
    """Read one bounded UTF-8 JSON document without duplicate keys or NaN values."""

    try:
        raw = path.read_bytes()
    except OSError as error:
        raise InputError("INPUT_IO", f"cannot read {path}: {error.strerror or error}") from error
    if len(raw) > maximum_bytes:
        limit = f"{maximum_bytes // 1_048_576} MiB"
        raise InputError("FILE_TOO_LARGE", f"JSON document exceeds the {limit} limit")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise InputError("INVALID_JSON", "input must be UTF-8 JSON") from error
    try:
        value = json.loads(
            text,
            object_pairs_hook=_object_without_duplicates,
            parse_constant=_reject_constant,
        )
    except _DuplicateKeyError as error:
        raise InputError("DUPLICATE_KEY", f"duplicate JSON key {error.args[0]!r}") from error
    except _InvalidConstantError as error:
        raise InputError(
            "INVALID_JSON", f"invalid JSON numeric constant {error.args[0]!r}"
        ) from error
    except json.JSONDecodeError as error:
        raise InputError(
            "INVALID_JSON", f"malformed JSON at line {error.lineno}, column {error.colno}"
        ) from error
    return raw, value


def load_scenario(path: Path) -> LoadedScenario:
    """Load, size-check, parse, and validate one FundRoute v1 case."""

    raw, value = load_json_document(path)
    return LoadedScenario(_scenario(value), hashlib.sha256(raw).hexdigest())
