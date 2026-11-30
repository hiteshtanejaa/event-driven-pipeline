"""Read vendor counter files and normalize their rows into one schema."""

import csv
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Iterator, Mapping

import pyarrow.parquet as parquet


_COMMON_COLUMNS = {
    "cell_id": "cell_id",
    "rrc_attempts": "rrc_attempts",
    "rrc_success": "rrc_success",
    "erab_drops": "erab_drops",
    "dl_volume_mb": "dl_volume_mb",
    "ul_volume_mb": "ul_volume_mb",
    "avg_active_users": "avg_active_users",
    "availability_pct": "availability_pct",
    "period_start": "period_start",
    "generated_at": "generated_at",
}

_VENDOR_COLUMNS = {
    "vendor_a": _COMMON_COLUMNS,
    "vendor_c": _COMMON_COLUMNS,
    "vendor_b": {
        "cell": "cell_id",
        "rrc_conn_attempts": "rrc_attempts",
        "rrc_conn_success": "rrc_success",
        "erab_abnormal_releases": "erab_drops",
        "dl_volume_kb": "dl_volume_mb",
        "ul_volume_kb": "ul_volume_mb",
        "avg_active_users": "avg_active_users",
        "cell_availability": "availability_pct",
        "interval_start_utc": "period_start",
        "export_ts": "generated_at",
    },
}

_INTEGER_FIELDS = ("rrc_attempts", "rrc_success", "erab_drops")
_DECIMAL_FIELDS = (
    "dl_volume_mb",
    "ul_volume_mb",
    "avg_active_users",
    "availability_pct",
)


@dataclass(frozen=True)
class NormalizedRow:
    source_file: str
    vendor: str
    period_start: datetime | None
    period_start_raw: str | None
    cell_id: str | None
    rrc_attempts: int | None
    rrc_success: int | None
    erab_drops: int | None
    dl_volume_mb: Decimal | None
    ul_volume_mb: Decimal | None
    avg_active_users: Decimal | None
    availability_pct: Decimal | None
    generated_at: datetime | None
    generated_at_raw: str | None
    raw_payload: str
    validation_errors: tuple[str, ...]


def _validate_period_start_quarter_hour(
    period_start: datetime | None, errors: list[str]
) -> None:
    if period_start is not None and (
        period_start.minute % 15 != 0
        or period_start.second != 0
        or period_start.microsecond != 0
    ):
        errors.append(
            "period_start must be on a quarter-hour boundary "
            "(minutes must be 00, 15, 30, or 45 or seconds and microseconds must be 0)"
        )


def detect_vendor(source_file: str | Path) -> str:
    filename = str(source_file).replace("\\", "/").rsplit("/", 1)[-1]
    for vendor in _VENDOR_COLUMNS:
        if filename.startswith(f"{vendor}_"):
            return vendor
    raise ValueError(f"Unrecognized vendor in file name: {filename}")


def read_records(source_file: str | Path) -> Iterator[Mapping[str, Any]]:
    path = Path(source_file)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="") as file:
            yield from csv.DictReader(file)
        return
    if suffix == ".parquet":
        yield from parquet.read_table(path).to_pylist()
        return
    raise ValueError(f"Unsupported feed file extension: {path.suffix}")


def _parse_timestamp(value: Any, field: str, errors: list[str]) -> datetime | None:
    if value is None or not str(value).strip():
        errors.append(f"{field} is required")
        return None
    text = str(value).strip()
    try:
        parsed = datetime.fromisoformat(text[:-1] + "+00:00" if text.endswith("Z") else text)
    except ValueError:
        errors.append(f"{field} must be a valid ISO 8601 timestamp")
        return None
    if parsed.tzinfo is None:
        errors.append(f"{field} must include a timezone")
        return None
    return parsed.astimezone(timezone.utc)


def _parse_decimal(value: Any, field: str, errors: list[str]) -> Decimal | None:
    if value is None or not str(value).strip():
        errors.append(f"{field} is required")
        return None
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        errors.append(f"{field} must be numeric")
        return None
    if not result.is_finite():
        errors.append(f"{field} must be finite")
        return None
    return result


def normalize_record(
    record: Mapping[str, Any], vendor: str, source_file: str
) -> NormalizedRow:
    if vendor not in _VENDOR_COLUMNS:
        raise ValueError(f"Unsupported vendor: {vendor}")

    column_map = _VENDOR_COLUMNS[vendor]
    values = {target: record.get(source) for source, target in column_map.items()}
    errors: list[str] = []

    cell_value = values.get("cell_id")
    cell_id = str(cell_value).strip() if cell_value is not None else None
    if not cell_id:
        cell_id = None
        errors.append("cell_id is required")

    period_start_raw = (
        str(values["period_start"]) if values.get("period_start") is not None else None
    )
    generated_at_raw = (
        str(values["generated_at"]) if values.get("generated_at") is not None else None
    )
    period_start = _parse_timestamp(period_start_raw, "period_start", errors)
    generated_at = _parse_timestamp(generated_at_raw, "generated_at", errors)

    parsed: dict[str, Decimal | None] = {}
    for field in _INTEGER_FIELDS + _DECIMAL_FIELDS:
        number = _parse_decimal(values.get(field), field, errors)
        if number is not None and field in _INTEGER_FIELDS:
            if number != number.to_integral_value():
                errors.append(f"{field} must be an integer")
                number = None
        parsed[field] = number

    _validate_period_start_quarter_hour(period_start, errors)

    if vendor == "vendor_b":
        for field in ("dl_volume_mb", "ul_volume_mb"):
            if parsed[field] is not None:
                parsed[field] /= Decimal(1024)

    for field in _INTEGER_FIELDS + _DECIMAL_FIELDS:
        value = parsed[field]
        if value is not None and value < 0:
            errors.append(f"{field} must not be negative")

    attempts = parsed["rrc_attempts"]
    successes = parsed["rrc_success"]
    drops = parsed["erab_drops"]
    if attempts is not None and successes is not None and successes > attempts:
        errors.append("rrc_success must not exceed rrc_attempts")
    if successes is not None and drops is not None and drops > successes:
        errors.append("erab_drops must not exceed rrc_success")

    availability = parsed["availability_pct"]
    if availability is not None and availability > 100:
        errors.append("availability_pct must not exceed 100")

    return NormalizedRow(
        source_file=source_file,
        vendor=vendor,
        period_start=period_start,
        period_start_raw=period_start_raw,
        cell_id=cell_id,
        rrc_attempts=int(attempts) if attempts is not None else None,
        rrc_success=int(successes) if successes is not None else None,
        erab_drops=int(drops) if drops is not None else None,
        dl_volume_mb=parsed["dl_volume_mb"],
        ul_volume_mb=parsed["ul_volume_mb"],
        avg_active_users=parsed["avg_active_users"],
        availability_pct=availability,
        generated_at=generated_at,
        generated_at_raw=generated_at_raw,
        raw_payload=json.dumps(record, sort_keys=True, default=str),
        validation_errors=tuple(errors),
    )


def normalize_file(source_file: str | Path) -> list[NormalizedRow]:
    vendor = detect_vendor(source_file)
    filename = str(source_file)
    return [
        normalize_record(record, vendor, filename)
        for record in read_records(source_file)
    ]
