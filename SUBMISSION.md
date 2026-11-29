# Submission

**Name:** [Add your name]
**Track:** Core
**Time spent:** [Add your approximate total]

## What I built

An event-driven GCP pipeline ingests vendor counter files from Cloud Storage, standardizes them into BigQuery, quarantines invalid rows, and produces daily cell KPIs.

```mermaid
flowchart LR
  GCS["Cloud Storage landing/"] -->|object finalized| CF["Cloud Functions Gen 2"]
  CF --> N["Normalize, validate, retain source metadata"]
  N --> B["BigQuery Bronze raw_counters"]
  B --> S["Silver counters"]
  B --> Q["Silver quarantine_counters"]
  S --> G["Gold daily_cell_kpis"]
  S --> DQ["Gold data_quality_results"]
  Q --> DQ
  G --> DQ
```

The function processes new objects; a one-time backfill uses the same ingestion path for objects uploaded before the trigger was deployed. BigQuery SQL builds Silver, quarantine, Gold, and the persisted data-quality results.

## Design choices

- **Trigger and ingestion service:** Cloud Functions Gen 2, Python 3.11, in `europe-west2`, triggered by finalized objects in the private landing bucket. The handler processes only objects under `landing/`.
- **Retries and restatements:** The BigQuery load-job ID is stable for a bucket, object name, and object generation, making retries idempotent. Bronze preserves source versions and metadata. Silver selects the newest valid version per `(cell_id, period_start)` using `generated_at` and deterministic tie-breakers. If a newer correction is invalid, it is quarantined and the newest older valid version is used.
- **Validation and quarantine:** Invalid rows remain in Bronze and are copied to Silver quarantine with readable validation reasons. Unknown cell IDs are retained in Silver and flagged as non-reference cells rather than discarded.
- **Partitioning and clustering:** Gold is partitioned by `report_date` and clustered by `cell_id` and `region`.
- **Transformations:** Python handles file parsing, vendor-specific normalization, unit conversion, and row validation. BigQuery SQL handles deduplication, quarantine, daily aggregation, and data-quality checks.

## Data quality results

The latest persisted run was checked at **2026-11-29 04:52 UTC**: **7 PASS, 1 WARN, 0 FAIL**.

- Bronze contains 17,881 rows from 39 objects; 36 source rows have validation errors.
- Silver contains 17,246 valid unique intervals and retains 13 valid intervals for unknown cell `C99999`. There are no duplicate Silver cell/interval keys, and every invalid Bronze row has a quarantine record with a reason.
- Gold contains 184 cell-day rows for November 2–5, including the one-row November 5 smoke test. There are no duplicate cell-day keys. Traffic values were recomputed from Silver using `1,024 MB = 1 GB`; the verification query found **0 mismatched rows**.
- The coverage check warns on 45 incomplete cell-days. This includes 41 incomplete reference-cell days across November 2–4 and four expected partial cases: the smoke-test day and three sparse `C99999` days. The reference-cell days have 48 missing interval slots: 14 slots have invalid Bronze source rows with no valid Silver replacement (15 source rows because one slot has two invalid versions), and 34 have no Bronze row matching both cell ID and interval timestamp. No valid Bronze row was found missing from Silver. A further 20 quarantined rows have unusable keys (13 blank cell IDs and 7 non-ISO timestamps); they may account for some unmatched slots, but cannot be attributed reliably to a specific cell and interval.

## Cost and query bytes

- Typical query bytes scanned before Gold: [Measure and enter bytes scanned for the chosen Bronze/Silver query.]
- Typical query bytes scanned after Gold: [Measure and enter bytes scanned for the equivalent partition-filtered Gold query.]
- Estimated monthly cost if left running: [Calculate from actual storage, query, function, and related usage; state whether free-trial credits are excluded.]

## AI tools

GitHub Copilot in VS Code was used for implementation assistance, SQL review/debugging, documentation, and step-by-step development help. I ran the Cloud Shell commands and verified the resulting BigQuery outputs. [Add any other AI tools you used.]

## What's missing, and what I'd do next

- Inspect the original feed rows for the 34 unmatched reference-cell interval slots. Do not infer missing cell IDs or timestamps; keep invalid rows quarantined unless the source format provides a reliable correction.
- Add focused tests for malformed and missing fields, availability boundaries, negative counters, correction/deduplication, and fallback to an older valid version when a newer correction is invalid.
- Record before/after bytes scanned and the monthly cost estimate.
- Capture screenshots of the BigQuery datasets, a Gold sample, quarantine rows, and the latest data-quality results in `docs/screenshots/`.
- Commit and push the remaining work, confirm collaborator access, and complete the walkthrough preparation.

## How to run it

Run these commands from the repository root in an authenticated Cloud Shell session. Confirm the required project IAM and Eventarc permissions before deploying.

Install dependencies and run the local tests:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

Deploy the event-driven function:

Use the Eventarc trigger service account configured for the deployment if it is not the default identity; it must have the required trigger permissions.

```bash
gcloud functions deploy ingest-gcs-object \
  --gen2 \
  --runtime=python311 \
  --region=europe-west2 \
  --source=. \
  --entry-point=ingest_gcs_object \
  --trigger-location=europe-west2 \
  --trigger-event-filters="type=google.cloud.storage.object.v1.finalized" \
  --trigger-event-filters="bucket=arcinsight-de-assess-hitesh-landing" \
  --memory=512MiB \
  --service-account=arcinsight-ingest@arcinsight-de-assess-hitesh.iam.gserviceaccount.com \
  --set-env-vars="GOOGLE_CLOUD_PROJECT=arcinsight-de-assess-hitesh,RAW_TABLE_ID=arcinsight-de-assess-hitesh.bronze.raw_counters,BIGQUERY_LOCATION=europe-west2"
```

For a one-time backfill of existing landing objects:

```bash
pip install -r requirements.txt
python -m pipeline.backfill \
  --project=arcinsight-de-assess-hitesh \
  --bucket=arcinsight-de-assess-hitesh-landing
```

Build the tables in order:

```bash
bq query --project_id=arcinsight-de-assess-hitesh \
  --location=europe-west2 --use_legacy_sql=false "$(cat sql/silver.sql)"

bq query --project_id=arcinsight-de-assess-hitesh \
  --location=europe-west2 --use_legacy_sql=false "$(cat sql/gold.sql)"

bq query --project_id=arcinsight-de-assess-hitesh \
  --location=europe-west2 --use_legacy_sql=false "$(cat sql/data_quality.sql)"
```
