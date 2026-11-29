# ARC Insights – GCP data engineering assessment

Thank you for taking this on. You'll build a small but complete data pipeline on Google Cloud, then walk us through it on a 20-minute call. The deadline is in the email we sent you.

There's no trick. We want to see how you structure a pipeline, how you handle messy data, how much Python and SQL you write yourself, and how clearly you explain your choices.

## The scenario

A mobile network operator receives performance counters from its radio cells every 15 minutes. Three equipment vendors send them as files into a landing area. The network team wants one trusted table of daily KPIs per cell, so they can spot cells that are failing or overloaded.

The feeds are not clean. Expect what real feeds do: the same data arriving more than once, corrections sent after the fact, late files, rows that make no sense, and vendors that don't agree on column names or units. [DATA.md](DATA.md) describes the files.

## Before you start

1. **Make your own copy of this repository.**
   - Click **Use this template → Create a new repository** (top right of this page).
   - Create it in your own GitHub account, name it `gcp-de-assessment-<your first name>` and set it to **Private**.
   - In your new repository, go to **Settings → Collaborators → Add people** and add **`arcinsights`**. That's how we see your work.
   - Do all your work there. Don't fork this repository or open pull requests against it.
2. **Create your own Google Cloud project.** New accounts get free credit, which is far more than this needs.
3. **Set a budget alert** (Billing → Budgets & alerts) at £10, so nothing surprises you.
4. **Use one region throughout:** `europe-west2` (London) for buckets, BigQuery and services.
5. **Generate the data** (Cloud Shell has Python ready):
   ```bash
   pip install -r requirements.txt
   python data/generate_data.py --out output
   ```
6. **Never commit service-account key files.** The `.gitignore` blocks the common ones; use your own login or the service's identity instead.

Do not create a Cloud Composer environment or leave Dataproc clusters running. They charge by the hour even when idle, and you don't need them here.

## Choose your track

Your email tells you which track we'd like you to take. If it doesn't, take the **Core** track.

### Core track (everyone except the SQL track)

1. **Landing.** Create a Cloud Storage bucket and upload the files from `output/landing/` and `output/reference/`.
2. **Ingestion.** Write a Python service on Cloud Run or Cloud Functions that is triggered when a file lands, reads it (CSV or Parquet) and loads it into a raw BigQuery table. Keep the file name and load time with every row. Loading the same file twice must not double-count anything.
3. **Staging.** Standardise the vendors into one schema (names, types, units). Keep only the latest version of each cell and 15-minute interval. Send rows that fail validation to a quarantine table, with the reason.
4. **Curated.** Build a daily KPI table per cell, joined to the cell reference data, with at least:
   - RRC setup success rate (`rrc_success / rrc_attempts`)
   - drop rate (`erab_drops / rrc_success`)
   - downlink and uplink traffic in GB
   - average availability and peak average active users

   Partition and cluster it sensibly, and note the bytes scanned by a typical query before and after.
5. **Data quality.** At least four checks, for example row counts against files received, duplicates, nulls in keys, freshness. Show their results somewhere a person could read them.
6. **Tests.** pytest tests for your parsing and validation logic.
7. **Write-up.** Fill in [SUBMISSION.md](SUBMISSION.md).

You can build the staging and curated layers in BigQuery SQL, Dataform or dbt. Your choice, but explain it.

### Lead track

Everything in the Core track, plus a low-level design in `docs/LLD.md` (two pages at most) for taking this to production at 10,000 cells and a few hundred files an hour. Cover:

- orchestration choice and why (e.g. Composer, Workflows, event-driven)
- environments, CI/CD and how changes are promoted
- IAM and service accounts
- monitoring, alerting and how a failed or late file is handled at 3am
- backfills and reprocessing
- cost: what drives it and how you'd control it
- how you'd split the work into user stories for a team of three engineers

### SQL and data quality track

1. Upload the files to Cloud Storage and load them into BigQuery raw tables (the `bq` command line or the console is fine).
2. Steps 3, 4 and 5 of the Core track in BigQuery SQL. You can use scheduled queries.
3. A one-page Looker Studio report on your curated table.
4. Fill in [SUBMISSION.md](SUBMISSION.md).

Python is optional on this track, but using it to load files counts in your favour.

## Optional extras

Only once your track is working end to end:

- Terraform for the bucket, datasets and service accounts
- a GitHub Actions workflow that runs your tests on every push
- Dataform or dbt, if you used plain SQL
- a Looker Studio report (Core and Lead tracks)
- a short note on how you'd change the design for streaming, e.g. with Pub/Sub and Dataflow

## Local development (Core track)

Install the runtime and test dependencies, then run the parser and ingestion unit tests:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

`main.py` is the Cloud Functions entry point for Cloud Storage object-finalize events. It processes files under `landing/`, normalizes each feed, retains source metadata and the original row payload in `bronze.raw_counters`, and uses the object generation to make BigQuery load-job retries idempotent. The function's runtime identity needs permission to read the landing bucket and create jobs/write rows in the Bronze dataset.

To backfill objects that were uploaded before the event trigger was deployed, install the runtime dependencies and run the one-time script from the source directory:

```bash
pip install -r requirements.txt
python -m pipeline.backfill \
  --project=arcinsight-de-assess-hitesh \
  --bucket=arcinsight-de-assess-hitesh-landing
```

The script processes each non-directory object under `landing/` using its current generation and the same ingestion function as the event handler. It reports per-object failures and exits nonzero if any object fails. Reprocessing an already loaded object generation, including the smoke-test object, is safe because its BigQuery load-job ID is stable.

## Silver layer

`sql/silver.sql` creates or replaces `silver.quarantine_counters` and `silver.counters`. It keeps invalid Bronze records with readable reasons in quarantine, chooses the newest valid record per cell and 15-minute interval with deterministic tie-breakers, and left-joins the cell reference so unknown cell IDs remain in Silver with `is_reference_cell = FALSE`.

Run the script from the repository root in an authenticated Cloud Shell session:

```bash
bq query --project_id=arcinsight-de-assess-hitesh \
  --location=europe-west2 \
  --use_legacy_sql=false "$(cat sql/silver.sql)"
```

## Gold layer

`sql/gold.sql` creates or replaces `gold.daily_cell_kpis`, with one row per cell and UTC date. It calculates counter-weighted setup success and drop rates, sums traffic using the documented `1,024 MB = 1 GB` convention, averages interval availability, and records the peak interval average active users. It includes interval coverage and reference attributes, and partitions by report date while clustering by cell and region.

The current table includes the one-row `vendor_a_smoke_test.csv` upload on 2026-11-05; the generated assessment feeds cover 2026-11-02 through 2026-11-04.

Run it after the Silver tables have been created:

```bash
bq query --project_id=arcinsight-de-assess-hitesh \
  --location=europe-west2 \
  --use_legacy_sql=false "$(cat sql/gold.sql)"
```

## Data quality checks

`sql/data_quality.sql` creates or replaces `gold.data_quality_results` with a timestamped result for each check. It checks Silver uniqueness, invalid-row routing, quarantine reasons, reference flags, Gold uniqueness, interval-count limits, and incomplete coverage. Incomplete coverage is reported as a warning because quarantined intervals, sparse unknown-cell data, and the one-row smoke-test day are known contributors.

Run it after the Silver and Gold tables have been created:

```bash
bq query --project_id=arcinsight-de-assess-hitesh \
  --location=europe-west2 \
  --use_legacy_sql=false "$(cat sql/data_quality.sql)"
```

## Using AI tools

You may use Claude, Copilot, Gemini, ChatGPT or any other assistant. We use them too. Two conditions:

1. Say in SUBMISSION.md what you used and for what.
2. You must be able to explain every part of what you submit. On the call we'll ask you to share your screen and make a small change to your code without an assistant.

## How to submit

- Commit as you go and push to your private copy before the deadline. We look at the last push before the deadline, so steady commits over the weekend are better than one at the end.
- Check that `arcinsights` is a collaborator on your copy. If we can't see it, we can't review it.
- We can't see inside your Google Cloud project, so put screenshots in `docs/screenshots/`: your BigQuery datasets, a sample of the curated table, the quarantine table and your data-quality results.
- Keep the project running until after your call, then delete it.

## The call

20 minutes, booked through the link in your email, recorded with your agreement so we can review it afterwards. Roughly:

- 5 minutes: walk us through your design
- 10 minutes: questions, and one small live change
- 5 minutes: what you'd do next and anything you'd like to ask

Expect to spend 8–12 hours. A working end-to-end pipeline with a clear write-up beats a half-finished one with every extra. If you run out of time, say what's missing and how you would finish it.
