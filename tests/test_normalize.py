import csv
from decimal import Decimal

import pyarrow as pa
import pyarrow.parquet as parquet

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
