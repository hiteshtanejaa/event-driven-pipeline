from datetime import datetime, timezone

from pipeline.ingest import (
    build_load_job_id,
    normalized_row_to_record,
    serialize_records,
)
from pipeline.normalize import normalize_record


def test_load_job_id_is_stable_for_same_object_generation():
    first = build_load_job_id(
        "assessment-bucket", "landing/vendor_a_batch.csv", "12345"
    )
    retry = build_load_job_id(
        "assessment-bucket", "landing/vendor_a_batch.csv", "12345"
    )
    new_generation = build_load_job_id(
        "assessment-bucket", "landing/vendor_a_batch.csv", "12346"
    )

    assert first == retry
    assert first != new_generation


def test_raw_record_keeps_source_and_validation_metadata():
    row = normalize_record(
        {
            "period_start": "2026-11-02T00:00:00Z",
            "cell_id": "C99999",
            "rrc_attempts": "100",
            "rrc_success": "98",
            "erab_drops": "1",
            "dl_volume_mb": "512",
            "ul_volume_mb": "128",
            "avg_active_users": "10.5",
            "availability_pct": "99.5",
            "generated_at": "2026-11-02T06:15:00Z",
        },
        "vendor_a",
        "vendor_a_batch.csv",
    )

    record = normalized_row_to_record(
        row,
        "assessment-bucket",
        "landing/vendor_a_batch.csv",
        "12345",
        1,
        datetime(2026, 11, 2, 6, 16, tzinfo=timezone.utc),
    )
    serialized = serialize_records([record])

    assert record["source_uri"] == (
        "gs://assessment-bucket/landing/vendor_a_batch.csv"
    )
    assert record["source_generation"] == "12345"
    assert record["cell_id"] == "C99999"
    assert record["validation_errors"] == []
    assert b'"raw_payload"' in serialized
