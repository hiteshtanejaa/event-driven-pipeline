# Telecom Network Performance Data Platform

An end-to-end Google Cloud portfolio project that ingests synthetic mobile-network counter files from three vendors, standardizes and validates the data, and produces daily KPIs for each radio cell.

This is a implementation based on a data-engineering project brief. The feeds are generated locally; no customer or network data is included.

![Pipeline architecture](docs/screenshots/architecture.png)

## Project overview

Three vendors provide cell performance counters in CSV and Parquet files. Their schemas and traffic units differ. The platform loads the files into BigQuery, preserves source lineage, isolates invalid records, resolves valid corrections, enriches readings with cell reference data, and builds daily reporting tables.

| Area | Implementation |
|---|---|
| Landing | Private Cloud Storage bucket |
| Event handling | Eventarc routes object-finalized events to a Cloud Functions (2nd gen) Python 3.11 function |
| Normalization | Python maps vendor schemas, converts Vendor B traffic from KB to MB, parses UTC timestamps, and validates rows |
| Warehouse | BigQuery Bronze, Silver, quarantine, and Gold tables |
| Data quality | SQL checks persisted to a readable BigQuery results table |
| Region | `europe-west2` |

The generated sample contains 60 reference cells, three days of counter feeds, late arrivals, repeated or corrected data, malformed values, and unknown cell IDs.

## My contribution

I designed and implemented the pipeline end to end: the Cloud Storage event-driven ingestion path, Python vendor normalization and validation, idempotent BigQuery loading and backfill, Silver/quarantine and Gold SQL, data-quality checks, and automated tests. I deployed and verified the GCP components, investigated sample-data coverage gaps, and measured query bytes and modeled operating costs. This is a build using synthetic data not on client's data.

## Data flow

1. Vendor files land under `landing/` in Cloud Storage. The cell reference file is loaded into `bronze.cells`.
2. Eventarc sends a finalized-object event to the ingestion function.
3. The function reads the specific object generation, normalizes and validates rows, and loads them with source metadata into `bronze.raw_counters`.
4. `sql/silver.sql` writes invalid rows to `silver.quarantine_counters` with readable reasons. It selects the latest valid counter per `(cell_id, period_start)` and enriches it with cell reference details. Unknown cells remain in Silver with `is_reference_cell = FALSE`.
5. `sql/gold.sql` aggregates Silver into one daily KPI row per cell.
6. `sql/data_quality.sql` persists uniqueness, quarantine, reference, interval-limit, and coverage checks in `gold.data_quality_results`.

**Operational boundary:** object ingestion is event-driven. Silver, Gold, and data-quality SQL are run as separate commands; this repository does not currently orchestrate those transformations end to end.

## Design decisions

- **Idempotent file retries:** a stable BigQuery load-job ID is derived from bucket, object name, and object generation. Retrying the same object version does not load it twice; an overwritten object has a new generation.
- **Valid correction policy:** invalid versions are quarantined before ranking. Silver chooses the newest valid version, falling back to an older valid version if a newer correction is invalid. Deterministic metadata fields break timestamp ties.
- **Keep bad input inspectable:** invalid rows are retained in Bronze and copied to quarantine with validation reasons rather than silently discarded.
- **Preserve unknown cells:** a left join enriches counters without dropping valid readings whose IDs are absent from the reference table.
- **Use the right layer for each job:** Python handles file formats, vendor mapping, unit conversion, and row-level validation. BigQuery SQL handles deduplication, relational transformations, aggregation, and data-quality checks.
- **Counter-weighted KPIs:** daily setup and drop rates are calculated from summed numerators and denominators, not averages of interval percentages. Traffic uses the documented `1,024 MB = 1 GB` convention.
- **Query layout:** Gold is partitioned by `report_date` and clustered by `cell_id` and `region`.

## Verified results

The following is a recorded BigQuery snapshot from **29 November 2026**, not a claim about a currently running deployment:

- **Bronze:** 17,881 rows from 39 objects; 36 rows had validation errors.
- **Silver:** 17,246 valid, unique cell/interval rows, including 13 valid readings for unknown cell `C99999`. No duplicate cell/interval keys were found; all invalid Bronze rows had a quarantine record with a reason.
- **Gold:** 184 cell-day rows for 2–5 November, including a one-row smoke-test day. Recomputing traffic from Silver found zero mismatched Gold rows.
- **Data quality:** 7 checks passed, 1 coverage check warned, and 0 checks failed in the persisted snapshot.
- **Coverage investigation:** 45 cell-days were incomplete. Across the 41 incomplete reference-cell days, 48 intervals were missing: 14 had invalid source rows with no valid replacement, and 34 had no matching Bronze cell/interval key. Source inspection traced the latter to blank cell IDs, malformed timestamps, and IDs changed to `C99999`. Source records were not rewritten; invalid rows remain quarantined and unknown IDs remain flagged.

The warning is a coverage signal, not 45 missing readings: it counts cell-and-date combinations with fewer than the expected 96 valid 15-minute intervals. The 48 missing intervals above refer specifically to the 41 incomplete reference-cell days.

## Query and cost observations

- For the same setup-success query over 2–4 November and two cells, the Silver query processed **538.94 KB**; the partition-filtered Gold query processed **4.29 KB**, about **99.2% fewer bytes processed**.
- Both benchmark queries were billed at BigQuery's **10 MB minimum**. This small benchmark shows lower bytes scanned, not lower billed bytes per query.
- A pricing-calculator model estimated around **£0.05/month gross** for the measured small workload. This is an estimate, not an observed bill; free-trial credits are excluded. Eventarc was not listed in the calculator and Cloud Build was treated as deployment-time usage.
- The assumptions and calculator line items are in [Cost Estimate Summary.csv](docs/Cost%20Estimate%20Summary.csv).

## Testing

Run the local tests:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The last recorded local run completed with **27 passed and 1 skipped**. The skipped test is the opt-in BigQuery integration test, which requires `BIGQUERY_TEST_PROJECT` (and optionally `BIGQUERY_TEST_LOCATION`) plus Google Cloud credentials. It runs the production Silver SQL against temporary tables; it does not modify production tables.

The unit tests cover vendor normalization, unit conversion, timestamp and metric validation, idempotent job IDs, and backfill behavior.

## Run and deploy

Local test data and tests do not require a Google Cloud project:

```bash
python data/generate_data.py --out output
python -m pytest
```

For a cloud deployment, configure a project and use `europe-west2`; create a private landing bucket and the `bronze`, `silver`, and `gold` BigQuery datasets; load the reference cells; then deploy the Gen 2 function with a runtime service account. Grant that identity only the required bucket read, BigQuery job, and Bronze write permissions. Configure the Storage finalized-object Eventarc trigger and required function environment variables. The SQL files currently use project-qualified BigQuery table names, so update those names for a different project.

To reprocess existing landing objects safely:

```bash
pip install -r requirements.txt
python -m pipeline.backfill \
  --project=YOUR_PROJECT_ID \
  --bucket=YOUR_LANDING_BUCKET
```

After ingestion and reference loading, execute the SQL scripts in order from an authenticated Cloud Shell:

```bash
bq query --project_id=YOUR_PROJECT_ID --location=europe-west2 \
  --use_legacy_sql=false "$(cat sql/silver.sql)"

bq query --project_id=YOUR_PROJECT_ID --location=europe-west2 \
  --use_legacy_sql=false "$(cat sql/gold.sql)"

bq query --project_id=YOUR_PROJECT_ID --location=europe-west2 \
  --use_legacy_sql=false "$(cat sql/data_quality.sql)"
```

## Repository map

- `main.py`, `pipeline/`: event handler, ingestion, normalization, and backfill code
- `sql/`: Silver, Gold, and data-quality transformations
- `data/`: synthetic feed generator
- `tests/`: unit tests and opt-in BigQuery integration test
- `docs/screenshots/`: architecture and BigQuery output evidence
- `DATA.md`: source feed and reference-data schema

## Evidence

- [BigQuery datasets](docs/screenshots/bigquery-datasets.png)
- [Gold daily KPI sample](docs/screenshots/gold-daily-kpis.png)
- [Silver quarantine sample](docs/screenshots/silver-quarantine.png)
- [Data-quality results](docs/screenshots/data-quality-results.png)
