"""Opt-in BigQuery regression test for the production Silver SQL."""

import os
import re
from pathlib import Path

import pytest
from google.cloud import bigquery


_PROJECT_ID = os.environ.get("BIGQUERY_TEST_PROJECT")
pytestmark = pytest.mark.skipif(
    not _PROJECT_ID,
    reason="set BIGQUERY_TEST_PROJECT to run the BigQuery SQL integration test",
)

_COLUMNS = (
    "source_uri",
    "source_generation",
    "loaded_at",
    "source_row_number",
    "vendor",
    "period_start",
    "period_start_raw",
    "cell_id",
    "rrc_attempts",
    "rrc_success",
    "erab_drops",
    "dl_volume_mb",
    "ul_volume_mb",
    "avg_active_users",
    "availability_pct",
    "generated_at",
    "generated_at_raw",
    "raw_payload",
    "validation_errors",
)
_TIMESTAMP_COLUMNS = {"loaded_at", "period_start", "generated_at"}


def _quote(value):
    return "'" + value.replace("'", "''") + "'"


def _sql_value(column, value):
    if value is None:
        return "NULL"
    if column in _TIMESTAMP_COLUMNS:
        return f"TIMESTAMP({_quote(value)})"
    if column == "validation_errors":
        return "[" + ", ".join(_quote(error) for error in value) + "]"
    if isinstance(value, (int, float)):
        return str(value)
    return _quote(value)


def _counter(
    cell_id,
    name,
    *,
    generation="1",
    loaded_at="2026-11-02T06:00:00Z",
    row_number=1,
    generated_at="2026-11-02T06:00:00Z",
    successes=90,
    validation_errors=(),
):
    return {
        "source_uri": f"gs://test-bucket/{name}.csv",
        "source_generation": generation,
        "loaded_at": loaded_at,
        "source_row_number": row_number,
        "vendor": "vendor_a",
        "period_start": "2026-11-02T00:00:00Z",
        "period_start_raw": "2026-11-02T00:00:00Z",
        "cell_id": cell_id,
        "rrc_attempts": 100,
        "rrc_success": successes,
        "erab_drops": 0,
        "dl_volume_mb": 1.0,
        "ul_volume_mb": 1.0,
        "avg_active_users": 1.0,
        "availability_pct": 100.0,
        "generated_at": generated_at,
        "generated_at_raw": generated_at,
        "raw_payload": "{}",
        "validation_errors": list(validation_errors),
    }


def _test_rows():
    rows = [
        _counter("C90001", "older-valid"),
        _counter(
            "C90001",
            "newer-invalid",
            generation="2",
            loaded_at="2026-11-02T07:00:00Z",
            generated_at="2026-11-02T07:00:00Z",
            successes=101,
            validation_errors=("rrc_success must not exceed rrc_attempts",),
        ),
        _counter("C90002", "valid-revisions", row_number=1),
        _counter(
            "C90002",
            "valid-revisions",
            row_number=2,
            generated_at="2026-11-02T06:30:00Z",
            successes=95,
        ),
        _counter("C90003", "earlier-load", generated_at="2026-11-02T06:00:00Z"),
        _counter(
            "C90003",
            "later-load",
            loaded_at="2026-11-02T06:30:00Z",
            generated_at="2026-11-02T06:00:00Z",
        ),
        _counter(
            "C90004",
            "a-source",
            loaded_at="2026-11-02T06:00:00Z",
            generated_at="2026-11-02T06:00:00Z",
        ),
        _counter(
            "C90004",
            "z-source",
            loaded_at="2026-11-02T06:00:00Z",
            generated_at="2026-11-02T06:00:00Z",
        ),
        _counter(
            "C90005",
            "same-source-generation",
            generation="1",
            loaded_at="2026-11-02T06:00:00Z",
            generated_at="2026-11-02T06:00:00Z",
        ),
        _counter(
            "C90005",
            "same-source-generation",
            generation="2",
            loaded_at="2026-11-02T06:00:00Z",
            generated_at="2026-11-02T06:00:00Z",
        ),
        _counter(
            "C90006",
            "same-row-source",
            loaded_at="2026-11-02T06:00:00Z",
            generated_at="2026-11-02T06:00:00Z",
            row_number=1,
        ),
        _counter(
            "C90006",
            "same-row-source",
            loaded_at="2026-11-02T06:00:00Z",
            generated_at="2026-11-02T06:00:00Z",
            row_number=2,
        ),
        _counter(
            "C12349",
            "unknown-cell",
        ),
    ]
    return rows


def _temporary_silver_sql():
    project_sql = (
        Path(__file__).parents[1] / "sql" / "silver.sql"
    ).read_text(encoding="utf-8")
    replacements = {
        "bronze.raw_counters": "raw_counters",
        "bronze.cells": "cells",
        "silver.quarantine_counters": "quarantine_result",
        "silver.counters": "silver_result",
    }
    for table, temporary_table in replacements.items():
        pattern = rf"`[^`]+\.{re.escape(table)}`"
        project_sql, count = re.subn(
            pattern, f"`{temporary_table}`", project_sql
        )
        assert count > 0, f"Silver SQL no longer references {table}"
    return project_sql.replace(
        "CREATE OR REPLACE TABLE", "CREATE OR REPLACE TEMP TABLE"
    )


def test_silver_sql_falls_back_and_deduplicates_deterministically():
    client = bigquery.Client(project=_PROJECT_ID)
    location = os.environ.get("BIGQUERY_TEST_LOCATION", "europe-west2")
    values = ",\n".join(
        "(" + ", ".join(_sql_value(column, row[column]) for column in _COLUMNS) + ")"
        for row in _test_rows()
    )
    cells = ",\n".join(
        f"('{cell_id}', 'S{cell_id[1:]}', 'vendor_a', 'London', '5G', 51.5, -0.1)"
        for cell_id in ("C90001", "C90002", "C90003", "C90004", "C90005", "C90006")
    )
    script = f"""
CREATE TEMP TABLE raw_counters (
  source_uri STRING, source_generation STRING, loaded_at TIMESTAMP,
  source_row_number INT64, vendor STRING, period_start TIMESTAMP,
  period_start_raw STRING, cell_id STRING, rrc_attempts INT64,
  rrc_success INT64, erab_drops INT64, dl_volume_mb FLOAT64,
  ul_volume_mb FLOAT64, avg_active_users FLOAT64, availability_pct FLOAT64,
  generated_at TIMESTAMP, generated_at_raw STRING, raw_payload STRING,
  validation_errors ARRAY<STRING>
);
INSERT INTO raw_counters ({", ".join(_COLUMNS)}) VALUES
{values};
CREATE TEMP TABLE cells (
  cell_id STRING, site_id STRING, vendor STRING, region STRING,
  technology STRING, latitude FLOAT64, longitude FLOAT64
);
INSERT INTO cells VALUES
{cells};
{_temporary_silver_sql()}
SELECT
  cell_id, source_uri, source_generation, source_row_number, rrc_success,
  is_reference_cell,
  site_id,
  (SELECT COUNT(*) FROM `quarantine_result`) AS quarantined_rows
FROM `silver_result`
ORDER BY cell_id;
"""
    job = client.query(
        script,
        location=location,
        job_config=bigquery.QueryJobConfig(use_query_cache=False),
    )
    rows = {row.cell_id: row for row in job.result()}

    assert len(rows) == 7
    assert rows["C90001"].source_uri.endswith("/older-valid.csv")
    assert rows["C90001"].rrc_success == 90
    assert rows["C90002"].rrc_success == 95
    assert rows["C90003"].source_uri.endswith("/later-load.csv")
    assert rows["C90004"].source_uri.endswith("/z-source.csv")
    assert rows["C90005"].source_generation == "2"
    assert rows["C90006"].source_row_number == 2
    assert rows["C90001"].quarantined_rows == 1
    assert rows["C12349"].is_reference_cell is False
    assert rows["C12349"].site_id is None
