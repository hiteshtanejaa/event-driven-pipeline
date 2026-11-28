"""Load normalized Cloud Storage feed rows into the BigQuery Bronze table."""

import hashlib
import io
import json
import logging
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Mapping

from google.api_core.exceptions import Conflict, GoogleAPICallError, NotFound
from google.cloud import bigquery, storage

from pipeline.normalize import NormalizedRow, normalize_file

_BIGQUERY_LOCATION = os.environ.get("BIGQUERY_LOCATION", "europe-west2")
_MAX_LOAD_ATTEMPTS = 10

_RAW_SCHEMA = [
    bigquery.SchemaField("source_uri", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("source_generation", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("loaded_at", "TIMESTAMP", mode="REQUIRED"),
    bigquery.SchemaField("source_row_number", "INT64", mode="REQUIRED"),
    bigquery.SchemaField("vendor", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("period_start", "TIMESTAMP"),
    bigquery.SchemaField("period_start_raw", "STRING"),
    bigquery.SchemaField("cell_id", "STRING"),
    bigquery.SchemaField("rrc_attempts", "INT64"),
    bigquery.SchemaField("rrc_success", "INT64"),
    bigquery.SchemaField("erab_drops", "INT64"),
    bigquery.SchemaField("dl_volume_mb", "FLOAT64"),
    bigquery.SchemaField("ul_volume_mb", "FLOAT64"),
    bigquery.SchemaField("avg_active_users", "FLOAT64"),
    bigquery.SchemaField("availability_pct", "FLOAT64"),
    bigquery.SchemaField("generated_at", "TIMESTAMP"),
    bigquery.SchemaField("generated_at_raw", "STRING"),
    bigquery.SchemaField("raw_payload", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("validation_errors", "STRING", mode="REPEATED"),
]


def build_load_job_id(bucket_name: str, object_name: str, generation: str) -> str:
    file_identity = f"{bucket_name}/{object_name}#{generation}"
    digest = hashlib.sha256(file_identity.encode("utf-8")).hexdigest()
    return f"ingest_{digest[:32]}"


def normalized_row_to_record(
    row: NormalizedRow,
    bucket_name: str,
    object_name: str,
    generation: str,
    row_number: int,
    loaded_at: datetime,
) -> dict[str, Any]:
    def timestamp_value(value: datetime | None) -> str | None:
        return value.isoformat() if value is not None else None

    def float_value(value: Any) -> float | None:
        return float(value) if value is not None else None

    return {
        "source_uri": f"gs://{bucket_name}/{object_name}",
        "source_generation": generation,
        "loaded_at": loaded_at.isoformat(),
        "source_row_number": row_number,
        "vendor": row.vendor,
        "period_start": timestamp_value(row.period_start),
        "period_start_raw": row.period_start_raw,
        "cell_id": row.cell_id,
        "rrc_attempts": row.rrc_attempts,
        "rrc_success": row.rrc_success,
        "erab_drops": row.erab_drops,
        "dl_volume_mb": float_value(row.dl_volume_mb),
        "ul_volume_mb": float_value(row.ul_volume_mb),
        "avg_active_users": float_value(row.avg_active_users),
        "availability_pct": float_value(row.availability_pct),
        "generated_at": timestamp_value(row.generated_at),
        "generated_at_raw": row.generated_at_raw,
        "raw_payload": row.raw_payload,
        "validation_errors": list(row.validation_errors),
    }


def serialize_records(records: list[Mapping[str, Any]]) -> bytes:
    return b"".join(
        json.dumps(record, separators=(",", ":"), allow_nan=False).encode("utf-8")
        + b"\n"
        for record in records
    )


def _load_once_per_file_generation(
    client: bigquery.Client,
    table_id: str,
    payload: bytes,
    location: str,
    base_job_id: str,
) -> None:
    job_config = bigquery.LoadJobConfig(
        schema=_RAW_SCHEMA,
        source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
        write_disposition=bigquery.WriteDisposition.WRITE_APPEND,
        create_disposition=bigquery.CreateDisposition.CREATE_IF_NEEDED,
    )

    for attempt in range(_MAX_LOAD_ATTEMPTS):
        job_id = base_job_id if attempt == 0 else f"{base_job_id}_{attempt}"
        try:
            job = client.get_job(job_id, location=location)
        except NotFound:
            try:
                job = client.load_table_from_file(
                    io.BytesIO(payload),
                    table_id,
                    job_id=job_id,
                    job_config=job_config,
                    location=location,
                )
            except Conflict:
                job = client.get_job(job_id, location=location)
            else:
                job.result()
                return

        try:
            job.result()
        except GoogleAPICallError:
            if job.error_result is None:
                raise
            continue
        return

    raise RuntimeError(
        f"All BigQuery load attempts failed for job {base_job_id}"
    )


def process_gcs_object(
    bucket_name: str, object_name: str, generation: str
) -> None:
    project_id = os.environ.get("GOOGLE_CLOUD_PROJECT")
    if not project_id:
        raise RuntimeError("GOOGLE_CLOUD_PROJECT must be configured")

    table_id = os.environ.get(
        "RAW_TABLE_ID", f"{project_id}.bronze.raw_counters"
    )
    location = os.environ.get("BIGQUERY_LOCATION", _BIGQUERY_LOCATION)
    blob = storage.Client(project=project_id).bucket(bucket_name).blob(
        object_name, generation=int(generation)
    )

    with tempfile.TemporaryDirectory() as temp_dir:
        local_path = Path(temp_dir) / PurePosixPath(object_name).name
        blob.download_to_filename(str(local_path))
        normalized_rows = normalize_file(local_path)

    if not normalized_rows:
        raise ValueError(f"Feed file contains no rows: gs://{bucket_name}/{object_name}")

    loaded_at = datetime.now(timezone.utc)
    records = [
        normalized_row_to_record(
            row,
            bucket_name,
            object_name,
            generation,
            row_number,
            loaded_at,
        )
        for row_number, row in enumerate(normalized_rows, start=1)
    ]
    payload = serialize_records(records)
    job_id = build_load_job_id(bucket_name, object_name, generation)

    _load_once_per_file_generation(
        bigquery.Client(project=project_id),
        table_id,
        payload,
        location,
        job_id,
    )
    logging.info(
        "Loaded %s rows from gs://%s/%s generation %s into %s",
        len(records),
        bucket_name,
        object_name,
        generation,
        table_id,
    )
