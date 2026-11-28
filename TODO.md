# ARC Insights GCP Data Engineering Assessment — TODO

**Track:** Core
**Deadline:** Monday, 30 November 2026, 2:00 PM
**Workspace:** `C:\Users\Lenovo\Desktop\ArcInsight`
**GCP project:** `arcinsight-de-assess-hitesh`
**GCS bucket:** `arcinsight-de-assess-hitesh-landing`

This checklist is ordered so prerequisites come before dependent work. Check off items as they are completed. Do not commit credentials, service-account keys, or generated `output/` data.

## Current status

- The private repository exists and the `arcinsights` collaborator invitation was sent. Confirm that the invitation is accepted.
- The local sample data contains 60 reference cells and 38 feed files. The feeds have been uploaded to the GCS bucket; the user confirmed the contents.
- The GCS bucket is in `europe-west2`, uses Standard storage, and is not public.
- The user reports that the GCP project, £10 budget alert, and BigQuery `bronze`, `silver`, and `gold` datasets have been created. Verify the budget scope and all dataset locations in the Console.
- Local normalization and ingestion code is committed, but not pushed or deployed. The local `main` branch is two commits ahead of `origin/main`.
- Six local pytest tests pass. Running the parser across all 38 generated feed files produced 17,880 rows; 36 rows have validation errors. Unknown cell IDs are retained rather than treated as invalid.
- The Cloud Function is not deployed. Objects already in GCS will need a one-time backfill after deployment because their upload events happened before the trigger existed.

## 1. Confirm access, project, and local setup

- [x] Create a private copy of the assessment repository and clone it into this workspace.
- [x] Send the `arcinsights` collaborator invitation.
- [x] Confirm `arcinsights` accepted the invitation.
- [x] Confirm the assigned track is Core and record the deadline.
- [x] Create the GCP project.
- [x] Create the £10 budget alert.
- [x] Verify the budget applies only to this assessment project, is £10/month, and has email alerts enabled at the intended thresholds.
- [x] Create the local Python virtual environment and generate the sample data.
- [x] Keep generated data and credentials out of Git.

## 2. Confirm cloud storage and BigQuery foundations

- [x] Create the private GCS landing bucket in `europe-west2`.
- [x] Upload `output/landing/` and `output/reference/` to the bucket.
- [x] Confirm the three arrival-date folders and `reference/cells.csv` are present.
- [x] Create BigQuery datasets named `bronze`, `silver`, and `gold`.
- [x] Verify all three datasets are in `europe-west2` (BigQuery dataset locations cannot be changed after creation).
- [x] Confirm the bucket contains 38 feed files: 11 in `2026-11-02`, 14 in `2026-11-03`, and 13 in `2026-11-04`.

## 3. Deploy and verify the ingestion function

- [x] Implement the CSV/Parquet normalizer, vendor mapping, unit conversion, timestamp parsing, and row validation.
- [x] Implement the Cloud Storage event entry point and BigQuery load logic.
- [x] Preserve source URI, object generation, row number, load time, original row payload, and validation errors.
- [x] Use a stable BigQuery load-job ID based on bucket, object name, and object generation to make event retries idempotent.
- [x] Add local tests for normalization and ingestion helpers.
- [x] Create the `arcinsight-ingest` runtime service account without creating a key.
  - [x] Read objects from the landing bucket (`Storage Object Viewer` on the bucket).
  - [x] Create BigQuery jobs in the project (`BigQuery Job User`).
  - [x] Write to the `bronze` dataset (`BigQuery Data Editor` on that dataset only).
- [x] Enable Cloud Functions (2nd gen), Eventarc, Cloud Run, Cloud Build, Artifact Registry, Logging, Pub/Sub, Cloud Storage, and BigQuery APIs.
- [ ] Deploy `main.py` as a Cloud Functions (2nd gen) service using Python 3.11 in `europe-west2`, triggered by objects finalized in the landing bucket.
- [ ] Set and verify deployment configuration: `RAW_TABLE_ID=arcinsight-de-assess-hitesh.bronze.raw_counters` and `BIGQUERY_LOCATION=europe-west2`.
- [ ] Upload one small test feed after deployment and verify that the function runs and creates/loads `bronze.raw_counters`.
- [ ] Inspect function logs and BigQuery rows, including source metadata and validation errors.
- [ ] Add a one-time backfill command/script that lists existing `landing/` objects and calls the same processing logic for each generation.
- [ ] Run the backfill for all 38 existing feed files and verify retries do not duplicate the same object generation.

## 4. Build the Silver layer and quarantine

- [ ] Load `reference/cells.csv` into BigQuery, for example as `bronze.cells`.
- [ ] Create SQL files under `sql/` for the Silver transformations.
- [ ] Build one standardized Silver schema with UTC timestamps and consistent metric names/units.
- [ ] Route invalid rows to a quarantine table with a readable reason for each failure.
- [ ] Keep unknown cell IDs in the valid reporting data; flag them as missing from the reference instead of quarantining them.
- [ ] Deduplicate valid rows by `(cell_id, period_start)`, choosing the greatest `generated_at`.
- [ ] Add deterministic tie-breakers for equal export timestamps, such as load time and source URI.
- [ ] Document and test what happens if a newer correction is invalid but an older version was valid.
- [ ] Verify the same file event does not inflate Silver or downstream counts.

## 5. Build the Gold daily KPI table

- [ ] Create one Gold row per cell and UTC date.
- [ ] Include the cell reference attributes using a left join so unknown cells remain present.
- [ ] Calculate setup success rate as `SUM(rrc_success) / SUM(rrc_attempts)`, with safe handling for a zero denominator.
- [ ] Calculate drop rate as `SUM(erab_drops) / SUM(rrc_success)`, with safe handling for a zero denominator.
- [ ] Convert and sum downlink and uplink traffic into GB using one documented unit convention.
- [ ] Calculate average availability and peak average active users.
- [ ] Partition by report date and cluster by useful filters such as `cell_id` and `region`.
- [ ] Query the table and verify sample cells, unknown-cell behavior, and daily totals.

## 6. Add data quality checks and tests

- [x] Add pytest coverage for vendor normalization, KB-to-MB conversion, invalid values, unknown cells, and idempotent job IDs.
- [ ] Add tests for malformed/missing fields, availability boundaries, negative counters, and correction/deduplication behavior.
- [ ] Add at least four readable checks, such as file-to-row counts, duplicate keys, null keys, invalid/quarantined rows, and freshness.
- [ ] Store or display check results in BigQuery so a reviewer can inspect them.
- [ ] Run the full test suite and an end-to-end test after deployment.

## 7. Document, capture evidence, and submit

- [ ] Update `SUBMISSION.md` with name, Core track, time spent, architecture, and how to run/deploy the pipeline.
- [ ] Explain trigger choice, file-level retries, restatements, validation/quarantine, table partitioning/clustering, and SQL/Python responsibilities.
- [ ] Record actual data-quality results and counts from BigQuery.
- [ ] Measure bytes scanned for a typical query before and after the Gold table's partitioning/clustering.
- [ ] Estimate monthly costs from the actual resources and usage; distinguish gross usage from free-trial credits.
- [ ] Disclose AI tools used and what they helped with; be prepared to explain and modify every submitted part without an assistant.
- [ ] Add screenshots to `docs/screenshots/`: BigQuery datasets, a Gold sample, quarantine rows, and data-quality results.
- [ ] Keep the README run/deploy instructions accurate and tested.
- [ ] Commit work in small steps and push all required commits to the private repository before **Monday, 30 November 2026, 2:00 PM**.
- [ ] Confirm the `arcinsights` collaborator can access the pushed work.
- [ ] Book the 20-minute walkthrough for Monday afternoon or Tuesday morning and prepare the interview walkthrough.

## 8. After the interview

- [ ] Keep the GCP project available until after the walkthrough.
- [ ] Delete the assessment project/resources after the call to avoid ongoing charges.

## Optional only after Core works end to end

- [ ] Consider Terraform, GitHub Actions, Dataform/dbt, Looker Studio, or a streaming-design note only if time remains.
