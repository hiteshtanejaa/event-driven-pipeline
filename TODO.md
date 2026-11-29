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
- Normalization and ingestion are committed; the backfill runner is implemented and tested but still needs to be committed and pushed.
- 25 tests pass, including an opt-in BigQuery integration test of the Silver SQL using temporary tables. Running the parser across all 38 generated feed files produced 17,880 rows; 36 rows have validation errors. Unknown cell IDs are retained rather than treated as invalid.
- The Cloud Function is deployed and ACTIVE in `europe-west2`, with the landing-bucket finalized-event trigger and required environment variables configured. The `vendor_a_smoke_test.csv` event loaded one row into `bronze.raw_counters`. The backfill runner processed 39 objects (the 38 assessment feeds plus the smoke test) with zero failures. A BigQuery check found no duplicate rows for the same object generation and source row number.
- The Silver tables are created: `silver.counters` contains 17,246 valid unique intervals, and `silver.quarantine_counters` contains 36 invalid source rows. Silver retains 13 valid rows for unknown cell `C99999`; a check found no duplicate cell/interval keys and no missing quarantine reasons.
- The Gold table `gold.daily_cell_kpis` contains 184 cell-day rows across November 2–5, including the one-row November 5 smoke test. Daily counts, sample cells, duplicate keys, and traffic conversion were checked; recomputing traffic from Silver returned zero mismatched Gold rows. Gold converts normalized MB to GB by dividing by 1,024.
- The persisted data-quality snapshot was refreshed at 2026-11-29 04:52 UTC: seven checks pass and the incomplete-coverage check warns on 45 cell-days; no checks failed. A follow-up audit of the 41 incomplete reference-cell days across Nov 2–4 found 48 missing interval slots: 14 have invalid Bronze row(s) and no valid Silver replacement (15 source rows, because one slot has two invalid versions), while 34 have no exact Bronze `(cell_id, period_start)` key. Inspection of the generated source files and their deterministic generator order attributes these 34 to 13 blank cell IDs, 7 malformed `BST` timestamps, and 14 cell IDs overwritten as `C99999`; one `C99999` row also has a negative volume, and a resend duplicates one of the 14 unique intervals. Unaffected source IDs and timestamps match the generator's row ordering. No source records were repaired. The one-row Nov 5 smoke test and three sparse `C99999` days account for the other four warned cell-days.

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
- [x] Deploy `main.py` as a Cloud Functions (2nd gen) service using Python 3.11 in `europe-west2`, triggered by objects finalized in the landing bucket.
- [x] Set and verify deployment configuration: `RAW_TABLE_ID=arcinsight-de-assess-hitesh.bronze.raw_counters` and `BIGQUERY_LOCATION=europe-west2`.
- [x] Upload one small test feed after deployment and verify that the function runs and creates/loads `bronze.raw_counters`.
- [x] Inspect function logs and BigQuery rows, including source metadata and validation errors.
- [x] Add a one-time backfill command/script that lists existing `landing/` objects and calls the same processing logic for each generation.
- [x] Run the backfill for all 38 existing feed files (the run also included the smoke-test file); it reported 39 objects processed and zero failures.
- [x] Verify retries do not duplicate rows for the same object generation.

## 4. Build the Silver layer and quarantine

- [x] Load `reference/cells.csv` into BigQuery as `bronze.cells`.
- [x] Create SQL files under `sql/` for the Silver transformations.
- [x] Build one standardized Silver schema with UTC timestamps and consistent metric names/units.
- [x] Route invalid rows to a quarantine table with a readable reason for each failure.
- [x] Keep unknown cell IDs in the valid reporting data; flag them as missing from the reference instead of quarantining them.
- [x] Deduplicate valid rows by `(cell_id, period_start)`, choosing the greatest `generated_at`.
- [x] Add deterministic tie-breakers for equal export timestamps, such as load time and source URI.
- [x] Document the selected policy: quarantine invalid versions and use the newest valid version, falling back to an older valid version when a newer correction is invalid.
- [x] Add a focused test for falling back to an older valid version when a newer correction is invalid.
- [x] Verify the same file event does not inflate Silver or downstream counts.

## 5. Build the Gold daily KPI table

- [x] Create one Gold row per cell and UTC date.
- [x] Include the cell reference attributes using a left join so unknown cells remain present.
- [x] Calculate setup success rate as `SUM(rrc_success) / SUM(rrc_attempts)`, with safe handling for a zero denominator.
- [x] Calculate drop rate as `SUM(erab_drops) / SUM(rrc_success)`, with safe handling for a zero denominator.
- [x] Convert and sum downlink and uplink traffic into GB using one documented unit convention.
- [x] Calculate average availability and peak average active users.
- [x] Partition by report date and cluster by useful filters such as `cell_id` and `region`.
- [x] Query the table and verify sample cells, unknown-cell behavior, and daily totals.

## 6. Add data quality checks and tests

- [x] Add pytest coverage for vendor normalization, KB-to-MB conversion, invalid values, unknown cells, and idempotent job IDs.
- [x] Add tests for malformed/missing fields, availability boundaries, negative counters, and correction/deduplication behavior.
- [x] Add at least four readable checks, such as file-to-row counts, duplicate keys, null keys, invalid/quarantined rows, and freshness.
- [x] Store or display check results in BigQuery so a reviewer can inspect them.
- [x] Run the full test suite and verify the deployed function and Bronze/Silver/Gold/DQ outputs.

## 7. Document, capture evidence, and submit

- [ ] Update `SUBMISSION.md` with name, Core track, time spent, architecture, and how to run/deploy the pipeline.
- [ ] Explain trigger choice, file-level retries, restatements, validation/quarantine, table partitioning/clustering, and SQL/Python responsibilities.
- [ ] Record actual data-quality results and counts from BigQuery.
- [ ] Measure bytes scanned for a typical query before and after the Gold table's partitioning/clustering.
- [ ] Estimate monthly costs from the actual resources and usage; distinguish gross usage from free-trial credits.
- [ ] Disclose AI tools used and what they helped with; be prepared to explain and modify every submitted part without an assistant.
- [x] Add screenshots to `docs/screenshots/`: BigQuery datasets, a Gold sample, quarantine rows, and data-quality results.
- [ ] Keep the README run/deploy instructions accurate and tested.
- [ ] Commit work in small steps and push all required commits to the private repository before **Monday, 30 November 2026, 2:00 PM**.
- [ ] Confirm the `arcinsights` collaborator can access the pushed work.
- [ ] Book the 20-minute walkthrough for Monday afternoon or Tuesday morning and prepare the interview walkthrough.

## 8. After the interview

- [ ] Keep the GCP project available until after the walkthrough.
- [ ] Delete the assessment project/resources after the call to avoid ongoing charges.

## Optional only after Core works end to end

- [ ] Consider Terraform, GitHub Actions, Dataform/dbt, Looker Studio, or a streaming-design note only if time remains.
