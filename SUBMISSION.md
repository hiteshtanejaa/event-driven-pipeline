# Submission

**Name:** Hitesh Taneja
**Track:** Core
**Time spent:** Approximately 8 hours (active work)

## What I built

An event-driven GCP pipeline ingests vendor counter files from Cloud Storage, standardizes them into BigQuery, quarantines invalid rows, and produces daily cell KPIs.

![Architecture diagram](docs/screenshots/architecture.png)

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
- The coverage check warns on 45 incomplete cell-days. This includes 41 incomplete reference-cell days across November 2–4 and four expected partial cases: the smoke-test day and three sparse `C99999` days. The reference-cell days have 48 missing interval slots: 14 have invalid Bronze source rows with no valid Silver replacement (15 source rows because one slot has two invalid versions), and 34 have no exact Bronze `(cell_id, period_start)` key.
- Inspection of the original feeds and `data/generate_data.py` attributes those 34 unmatched slots to 13 blank cell IDs, 7 malformed `period_start` values with a `BST` suffix, and 14 cell IDs overwritten as `C99999`. The generator's deterministic row ordering matched all unaffected source IDs and timestamps. One `C99999` row also has a negative volume, and a resend duplicates one of the 14 unique `C99999` intervals. No source rows were repaired: invalid rows remain quarantined and unknown IDs remain flagged. No valid Bronze row was found missing from Silver.

## Evidence screenshots

- [BigQuery datasets and locations](docs/screenshots/bigquery-datasets.png)
- [Gold daily KPI sample](docs/screenshots/gold-daily-kpis.png)
- [Silver quarantine sample](docs/screenshots/silver-quarantine.png)
- [Data-quality results](docs/screenshots/data-quality-results.png)

## Cost and query bytes

- For the equivalent setup-success-rate query over November 2–4 for cells `C00028` and `C99999`, Silver processed **538.94 KB** before Gold, while the partition-filtered Gold query processed **4.29 KB**—about **99.2% fewer bytes processed**. Both queries were run uncached and billed **10 MB** each, so this small benchmark demonstrates lower bytes scanned, not lower billed bytes per query.
- Estimated monthly cost if left running: approximately **£0.05/month gross**, based on the [Google Cloud Pricing Calculator estimate](docs/Cost%20Estimate%20Summary.csv). Inputs include 18.9 MiB of BigQuery storage and 1.5 GiB queried monthly; 0.02 GiB of London Standard Cloud Storage; 1,000 Cloud Run function requests/month at 512 MiB, 0.333 vCPU, and 5 seconds/request; 0.01 GiB of logs with 30-day retention; and 0.14 GiB in Artifact Registry. Free-trial credits are excluded. Eventarc was not listed in the calculator, and Cloud Build is treated as a deployment-time rather than recurring cost.

## AI tools

GitHub Copilot in VS Code was used for implementation assistance, SQL review/debugging, documentation, and step-by-step development help. I ran the Cloud Shell commands and verified the resulting BigQuery outputs.

## What's missing, and what I'd do next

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
