from types import SimpleNamespace
from unittest.mock import Mock, call

from pipeline import backfill


def test_backfill_processes_each_non_directory_object_generation(monkeypatch):
    blobs = [
        SimpleNamespace(name="landing/2026-11-02/", generation=None),
        SimpleNamespace(
            name="landing/2026-11-02/vendor_a_batch.csv",
            generation=12345,
        ),
        SimpleNamespace(
            name="landing/2026-11-03/vendor_b_batch.parquet",
            generation=67890,
        ),
    ]
    client = Mock()
    client.list_blobs.return_value = iter(blobs)
    monkeypatch.setattr(backfill.storage, "Client", Mock(return_value=client))
    process = Mock()
    monkeypatch.setattr(backfill, "process_gcs_object", process)

    seen, processed, failed = backfill.backfill_landing_bucket(
        "assessment-bucket", "assessment-project"
    )

    assert (seen, processed, failed) == (2, 2, 0)
    assert process.call_args_list == [
        call("assessment-bucket", "landing/2026-11-02/vendor_a_batch.csv", "12345"),
        call("assessment-bucket", "landing/2026-11-03/vendor_b_batch.parquet", "67890"),
    ]


def test_backfill_continues_after_a_file_failure(monkeypatch, caplog):
    blobs = [
        SimpleNamespace(name="landing/vendor_a_bad.csv", generation=12345),
        SimpleNamespace(name="landing/vendor_a_good.csv", generation=67890),
    ]
    client = Mock()
    client.list_blobs.return_value = iter(blobs)
    monkeypatch.setattr(backfill.storage, "Client", Mock(return_value=client))
    process = Mock(side_effect=[ValueError("invalid feed"), None])
    monkeypatch.setattr(backfill, "process_gcs_object", process)

    seen, processed, failed = backfill.backfill_landing_bucket(
        "assessment-bucket", "assessment-project"
    )

    assert (seen, processed, failed) == (2, 1, 1)
    assert (
        "Failed processing gs://assessment-bucket/landing/vendor_a_bad.csv"
        in caplog.text
    )
    assert process.call_count == 2
