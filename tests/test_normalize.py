import csv
from decimal import Decimal

import pyarrow as pa
import pyarrow.parquet as parquet
import pytest

from pipeline.normalize import normalize_file, normalize_record


def vendor_a_record():
    return {
        "period_start": "2026-11-02T00:00:00Z",
        "cell_id": "C00001",
        "rrc_attempts": "100",
        "rrc_success": "98",
        "erab_drops": "1",
        "dl_volume_mb": "512",
        "ul_volume_mb": "128",
        "avg_active_users": "10.5",
        "availability_pct": "99.5",
        "generated_at": "2026-11-02T06:15:00Z",
    }


def test_normalizes_vendor_a_row_and_preserves_unknown_cell():
    record = vendor_a_record()
    record["cell_id"] = "C99999"

    row = normalize_record(record, "vendor_a", "vendor_a_batch.csv")

    assert row.cell_id == "C99999"
    assert row.dl_volume_mb == Decimal("512")
    assert row.period_start.isoformat() == "2026-11-02T00:00:00+00:00"
    assert row.validation_errors == ()


def test_rejects_vendor_a_row_with_period_start_not_on_quarter_hour_boundary():
    record = vendor_a_record()
    record["period_start"] = "2026-11-02T00:07:00Z"

    row = normalize_record(record, "vendor_a", "vendor_a_batch.csv")

    assert (
        "period_start must be on a quarter-hour boundary "
        "(minutes must be 00, 15, 30, or 45 or seconds and microseconds must be 0)"
        in row.validation_errors
    )


def test_rejects_period_start_with_nonzero_seconds():
    record = vendor_a_record()
    record["period_start"] = "2026-11-02T00:15:30Z"

    row = normalize_record(record, "vendor_a", "vendor_a_batch.csv")

    assert any(
        "period_start must be on a quarter-hour boundary" in error
        for error in row.validation_errors
    )


def test_rejects_vendor_a_row_with_erab_drops_exceeding_rrc_success():
    record = vendor_a_record()
    record["rrc_success"] = "100"
    record["erab_drops"] = "101"

    row = normalize_record(record, "vendor_a", "vendor_a_batch.csv")

    assert "erab_drops must not exceed rrc_success" in row.validation_errors


def test_converts_vendor_b_kilobytes_to_megabytes():
    record = {
        "interval_start_utc": "2026-11-02T00:00:00Z",
        "cell": "C00002",
        "rrc_conn_attempts": 100,
        "rrc_conn_success": 98,
        "erab_abnormal_releases": 1,
        "dl_volume_kb": 1024,
        "ul_volume_kb": 512,
        "avg_active_users": 4.25,
        "cell_availability": 100,
        "export_ts": "2026-11-02T06:20:00Z",
    }

    row = normalize_record(record, "vendor_b", "vendor_b_batch.parquet")

    assert row.dl_volume_mb == Decimal("1")
    assert row.ul_volume_mb == Decimal("0.5")
    assert row.validation_errors == ()


def test_invalid_values_are_reported_and_raw_payload_is_kept():
    record = vendor_a_record()
    record["period_start"] = "2026-11-02 00:00:00 BST"
    record["rrc_success"] = "101"
    record["dl_volume_mb"] = "-1"

    row = normalize_record(record, "vendor_a", "vendor_a_batch.csv")

    assert row.period_start is None
    assert "period_start must be a valid ISO 8601 timestamp" in row.validation_errors
    assert "rrc_success must not exceed rrc_attempts" in row.validation_errors
    assert "dl_volume_mb must not be negative" in row.validation_errors
    assert row.raw_payload


@pytest.mark.parametrize(
    ("field", "value", "expected_error"),
    [
        ("cell_id", None, "cell_id is required"),
        ("period_start", "", "period_start is required"),
        ("generated_at", None, "generated_at is required"),
        ("rrc_attempts", None, "rrc_attempts is required"),
        ("rrc_attempts", "not-a-number", "rrc_attempts must be numeric"),
        ("rrc_attempts", "1.5", "rrc_attempts must be an integer"),
    ],
)
def test_reports_missing_and_malformed_fields(field, value, expected_error):
    record = vendor_a_record()
    record[field] = value

    row = normalize_record(record, "vendor_a", "vendor_a_batch.csv")

    assert expected_error in row.validation_errors


@pytest.mark.parametrize("value", ["0", "100"])
def test_accepts_availability_boundaries(value):
    record = vendor_a_record()
    record["availability_pct"] = value

    row = normalize_record(record, "vendor_a", "vendor_a_batch.csv")

    assert row.validation_errors == ()


@pytest.mark.parametrize(
    ("value", "expected_error"),
    [
        ("-0.01", "availability_pct must not be negative"),
        ("100.01", "availability_pct must not exceed 100"),
    ],
)
def test_rejects_availability_outside_boundaries(value, expected_error):
    record = vendor_a_record()
    record["availability_pct"] = value

    row = normalize_record(record, "vendor_a", "vendor_a_batch.csv")

    assert expected_error in row.validation_errors


@pytest.mark.parametrize(
    "field",
    [
        "rrc_attempts",
        "rrc_success",
        "erab_drops",
        "dl_volume_mb",
        "ul_volume_mb",
        "avg_active_users",
    ],
)
def test_rejects_negative_counters_and_metrics(field):
    record = vendor_a_record()
    record[field] = "-1"

    row = normalize_record(record, "vendor_a", "vendor_a_batch.csv")

    assert f"{field} must not be negative" in row.validation_errors


def test_reads_csv_and_parquet_feed_files(tmp_path):
    csv_path = tmp_path / "vendor_a_batch.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=vendor_a_record().keys())
        writer.writeheader()
        writer.writerow(vendor_a_record())

    parquet_path = tmp_path / "vendor_b_batch.parquet"
    parquet.write_table(
        pa.Table.from_pylist(
            [
                {
                    "interval_start_utc": "2026-11-02T00:00:00Z",
                    "cell": "C00002",
                    "rrc_conn_attempts": 100,
                    "rrc_conn_success": 98,
                    "erab_abnormal_releases": 1,
                    "dl_volume_kb": 1024,
                    "ul_volume_kb": 512,
                    "avg_active_users": 4.25,
                    "cell_availability": 100,
                    "export_ts": "2026-11-02T06:20:00Z",
                }
            ]
        ),
        parquet_path,
    )

    csv_rows = normalize_file(csv_path)
    parquet_rows = normalize_file(parquet_path)

    assert len(csv_rows) == len(parquet_rows) == 1
    assert csv_rows[0].cell_id == "C00001"
    assert parquet_rows[0].dl_volume_mb == Decimal("1")
