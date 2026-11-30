# Preparing for a GCP data engineering interview

Your interviewer will usually be an architect or a lead data engineer. Expect a conversation about what you've built, plus questions that test whether you understand why things are done a certain way. Some interviews include a short SQL or Python exercise.

## 1. Know your CV line by line

Every bullet is fair game. For each recent role, be ready to answer:

- What was the business problem, and who used what you built?
- What did *you* build, as opposed to the team?
- Which services and tools did you use, and why those?
- What went wrong, and how did you fix it?
- What would you do differently now?

Prepare two or three stories in that shape. Keep each one to about two minutes.

## 2. The GCP data stack

Be able to say what each is for and when you would *not* use it:

| Area | Services |
|---|---|
| Storage and warehouse | Cloud Storage, BigQuery |
| Ingestion and events | Pub/Sub, Eventarc, Storage Transfer, Datastream |
| Processing | Dataflow (Apache Beam), Dataproc and Dataproc Serverless (Spark), Data Fusion |
| Orchestration | Cloud Composer (Airflow), Workflows, Cloud Scheduler |
| Compute for code | Cloud Run, Cloud Functions |
| Transformation | BigQuery SQL, Dataform, dbt |
| Governance | IAM and service accounts, Dataplex, data catalogues such as Collibra |
| Infrastructure | Terraform, Cloud Build, GitHub Actions |

If you've worked mostly on Azure, AWS or Snowflake, map what you know: ADF to Composer or Data Fusion, Databricks to Dataproc, Snowpipe to Pub/Sub plus a load job, Synapse or Snowflake to BigQuery. Interviewers respect a clear mapping more than a bluff.

## 3. Questions worth practising

**SQL**
- A table has several rows per key. How do you keep only the latest? (Window functions, `QUALIFY`.)
- Compute a rate per day per cell, then the cells in the worst 5%.

**BigQuery**
- A daily query on a very large table has become expensive. What do you check?
- How do partitioning and clustering differ, and how do you choose the columns?

**Pipelines**
- A file lands in a bucket. How does it get into BigQuery? What happens if it arrives twice?
- A task fails at 3am. How does your pipeline recover, and how do you find out?
- Why would you choose Parquet over CSV?
- When would you use Cloud Run rather than a Cloud Function? Dataflow rather than BigQuery SQL?

**Engineering practice**
- How does your code get from your laptop to production?
- What do you test in a data pipeline, and how?
- Your branch has a conflict with main. What do you do?
- How does a service get permission to read a bucket? (Service accounts, least privilege, no key files.)

**How you work**
- Tell us about a task you were given with very little detail.
- What did you last document, and who used it?
- What in this job description have you not done yet?

## 4. On the day

- Test your camera, microphone and screen sharing beforehand.
- Have your CV and your assessment repository open.
- If you don't know something, say so, then explain how you would find out or approach it. That counts in your favour.
- Ask the interviewer a question or two about the team, the data and how they deliver.

## 5. When ARC Insights represents you

- Leave rates, start dates and contract terms to ARC. If asked, say ARC is handling them.
- Don't contact the client or their end customer directly about this role.
- Tell us straight after the interview how it went and what you were asked.

## 6. Tailored answer bank

Use these as speaking notes, not scripts to recite. The CV is the source of truth. Do not invent a client, incident, design decision, or metric to fill a gap. Where a note says to prepare a real example, add one before the interview.

### CV and experience questions

**Give me an overview of your experience.**

> I'm a data engineer with about three years of experience across GCP, Azure, AWS, and data platforms. In my current contract at ClickF12, I own the design and implementation of cloud data solutions, including GCP ingestion and processing platforms, REST APIs, event-driven services, and BigQuery data products. One integration effort connected more than ten systems and reduced manual processing by 70%. Before that, at Accenture, I worked on regulated banking data, including migration pipelines for more than 1.9 million accounts from over 25 sources, as well as Kafka and Spark Streaming pipelines. I'm strongest in Python, SQL, PySpark, data quality, and making pipelines reliable and understandable.

Be ready to explain exactly which work produced each metric, how it was measured, and what you personally did.

**What business problem did your GCP platform solve, and who used it?**

> On a supply-chain engagement, data came from Oracle/POS, a legacy system, and CSV files on the client's server. I owned the proof of concept and implementation of a GCP data platform using Cloud Storage, Pub/Sub, Dataflow, Dataproc/PySpark, Cloud Composer, and BigQuery, with monitoring and alerting. The goal was to bring those source types into a more reusable platform for vendor data.

Before the interview, be ready to name the actual users of the data and the exact onboarding workflow. Only call it "self-service" if users could genuinely onboard data themselves; otherwise describe it as a reusable platform designed to make onboarding easier. The CV does not give a measured outcome for this specific bullet, so do not attach the 70% result unless you confirm it came from this same work.

**What did you build yourself versus what did the team build?**

> For the supply-chain GCP proof of concept, I owned the technical design and implementation. I would walk through the components I personally designed or coded, then clearly identify any shared work such as source access, business rules, or production approvals.

Prepare one concrete example of a decision you owned and one part another person or team owned. Do not imply you built an entire client platform alone if the delivery was shared.

**Why did you use those services?**

> I used Cloud Storage for file landing, Pub/Sub and event-driven services to react to data arrival, Dataflow or Dataproc/PySpark for processing, Cloud Composer for dependent scheduled workflows, and BigQuery for analytical models. The exact service-to-source mapping depended on the source and workload. I would avoid adding a processing service when a simpler BigQuery SQL transformation meets the latency and complexity requirements.

Use the service comparison table below to explain alternatives and trade-offs.

**What went wrong, and how did you fix it?**

The CV does not name a specific client incident, so prepare a real one from ClickF12 or Accenture. Use this structure:

> The symptom was **[what failed or was late]**. I checked **[logs, metrics, data, or code]** and found **[root cause]**. I changed **[specific fix]**, then verified it by **[test or measurement]**. The result was **[observed outcome]**. I also added **[monitor, validation, or documentation]** to reduce recurrence.

A separate, verified example from your GCP assessment is the incomplete-coverage warning: source rows contained blank cell IDs, malformed timestamps, and IDs changed to `C99999`. You traced the causes, kept invalid rows quarantined, retained unknown IDs with a reference flag, and reported the gap rather than silently rewriting source data. Describe this as an assessment example, not a client incident.

**What would you do differently now?**

> I would define source contracts, acceptance criteria, and operational expectations early: schema and timestamp rules, late-file handling, retry and replay behavior, data-quality thresholds, and ownership of alerts. I would also automate the path from tests to deployment and make recovery steps easy to follow in a runbook. I would prioritize these based on project scale rather than introduce extra services by default.

For the assessment specifically, the ingestion function is event-driven, but Silver, Gold, and data-quality SQL are run separately. A natural next step would be to orchestrate those SQL stages, add deployment automation, and alert on stale or failed outputs. Do not claim that this orchestration is already implemented.

**Tell me about the Accenture migration.**

> At Accenture, I worked on a regulated banking migration involving more than 1.9 million accounts from over 25 sources, including Oracle, AWS S3, and legacy files. I built ingestion pipelines using Python, PySpark, and SQL, orchestrated with Airflow. The important engineering concerns were preserving correctness across source systems, validating and reconciling data, and operating within a regulated environment.

The CV does not specify your exact reconciliation rules, security controls, or division of work. Prepare one real example for each area you plan to discuss; don't guess at banking controls you did not personally handle.

**How did your streaming work improve data lag?**

> I built Kafka and Spark Streaming pipelines, and the reported result was a 45% reduction in data lag. I would explain the previous and new lag measurement, how the pipeline processed events, and which change contributed to the improvement.

Before using the 45% figure, prepare its baseline, measurement window, and your individual contribution. Those details are not stated in the CV.

**How did you improve SQL Server query latency?**

> I tuned SQL Server queries using partitioning and indexing, and the reported latency reduction was 35%. I would start with the query plan and the workload, identify the expensive scans or lookups, make the targeted change, and compare performance under equivalent conditions.

Only describe a specific index, partition key, or benchmark if you remember what was actually used.

**How did your dashboard affect business outcomes?**

> I built a Tableau dashboard tracking account closures and customer satisfaction. The CV reports that it supported a 20% customer migration to partner banks and a 15% increase in commission revenue. I would explain who used the dashboard, what decision it informed, and how those outcomes were attributed and measured.

Be precise about whether the dashboard directly caused the change or provided information used in a wider business initiative.

**How did your engineering standards affect delivery?**

> At Accenture, I worked with Git, PyTest, and Jenkins CI/CD standards. The CV reports releases moving from three days to 45 minutes, and 95% of incidents being resolved within SLA. I would explain the release steps that were automated, what the tests covered, and how the incident metric was calculated.

The CV also reports that data-quality documentation reduced pipeline failures by 40%. Prepare a real example of a documented check or runbook and how the team used it.

### GCP services: purpose and when not to use them

| Service | Interview answer |
|---|---|
| Cloud Storage | Durable object storage for landing files, archives, and data-lake objects. It is not a relational database or a transformation engine. |
| BigQuery | Serverless analytical warehouse for SQL, large-scale aggregation, and reporting. It is not intended for high-volume transactional row-by-row application updates. |
| Pub/Sub | Managed messaging that decouples producers and consumers for event or streaming workloads. It is not a long-term data lake or a substitute for an archive. |
| Eventarc | Routes supported events, such as a finalized Storage object, to a destination service. It is not the place to implement complex transformations or multi-step workflow logic. |
| Storage Transfer Service | Managed bulk or scheduled transfer between storage systems. It is not usually the right choice for reacting to each newly landed object. |
| Datastream | Managed change-data-capture replication from supported databases. It is not needed when the source is only a periodic file feed. |
| Dataflow (Apache Beam) | Managed batch and streaming processing, useful for complex transforms, event-time windows, and high-scale pipelines. Avoid it when a straightforward BigQuery SQL query is simpler. |
| Dataproc / Dataproc Serverless | Managed Spark and Hadoop, useful for existing PySpark/Spark workloads or libraries that fit that ecosystem. Avoid operating Spark when the job is a simple warehouse transformation. |
| Data Fusion | Managed visual data integration with connectors and pipeline design. It can help teams that want low-code integration; it may be unnecessary when code or SQL gives better control and maintainability. |
| Cloud Composer (Airflow) | Managed orchestration for DAGs with dependencies, schedules, retries, and backfills. It has operational overhead; do not use it just to trigger one small function. |
| Workflows | Serverless orchestration of service/API calls and conditional steps. It is not a data processing engine for large datasets. |
| Cloud Scheduler | Cron-style trigger for a service or workflow. It does not manage a complex DAG by itself. |
| Cloud Run | Runs containerized HTTP services or jobs with control over the runtime and dependencies. Choose it over a function when you need a custom container, broader application behavior, or a job model. |
| Cloud Functions | Suits a small event-driven handler, such as reacting to a Storage event. Choose a fuller Cloud Run service when the application needs more runtime or container control. |
| BigQuery SQL | Best for relational transformations close to warehouse data. It is not a replacement for a stateful streaming processor when event-time handling or custom per-event logic is required. |
| Dataform / dbt | Manages SQL models, dependencies, tests, and documentation in an analytics workflow. It may be excessive for a very small one-off SQL script. |
| IAM and service accounts | Give workloads and users specific identities and least-privilege permissions. Avoid shared user credentials and downloaded service-account keys. |
| Dataplex / data catalogues | Help organize, discover, govern, and understand data assets. They do not replace data quality enforcement in the pipeline itself. |
| Terraform | Defines infrastructure as code so environments can be reviewed and reproduced. It does not process runtime data. |
| Cloud Build / GitHub Actions | Automates build, test, and deployment steps. These are CI/CD tools, not runtime data orchestration. |

### SQL

**A table has several rows per key. How do you keep only the latest?**

> I use `ROW_NUMBER()` over the business key, order newest first with deterministic tie-breakers, and filter to row 1 with `QUALIFY`. I filter invalid rows before ranking if the desired policy is to keep the newest valid version; otherwise an invalid newer record could win and then be removed.

```sql
SELECT *
FROM `project.dataset.records`
WHERE ARRAY_LENGTH(validation_errors) = 0
  AND cell_id IS NOT NULL
  AND period_start IS NOT NULL
QUALIFY ROW_NUMBER() OVER (
  PARTITION BY cell_id, period_start
  ORDER BY generated_at DESC, loaded_at DESC, source_uri DESC
) = 1;
```

In the assessment Silver SQL, the key is `(cell_id, period_start)`. Invalid rows are separately retained in quarantine.

**Compute a rate per day per cell, then return the worst 5%.**

> First aggregate the numerator and denominator at the requested grain. Use `SAFE_DIVIDE` to handle a zero denominator. Then rank cells within each day in the adverse direction and take the bottom five percent. For setup success, lower is worse; for drop rate, higher is worse.

```sql
WITH daily_rates AS (
  SELECT
    DATE(period_start) AS report_date,
    cell_id,
    SAFE_DIVIDE(SUM(rrc_success), SUM(rrc_attempts)) AS setup_rate
  FROM `project.dataset.counters`
  GROUP BY report_date, cell_id
),
ranked AS (
  SELECT
    *,
    ROW_NUMBER() OVER (
      PARTITION BY report_date ORDER BY setup_rate ASC NULLS LAST, cell_id
    ) AS position,
    COUNT(*) OVER (PARTITION BY report_date) AS cell_count
  FROM daily_rates
)
SELECT report_date, cell_id, setup_rate
FROM ranked
WHERE position <= CEIL(cell_count * 0.05);
```

The `cell_id` tie-break makes the selected set deterministic. State whether the business wants exactly five percent or all ties at the cutoff.

### BigQuery

**A daily query on a very large table has become expensive. What do you check?**

> I check the query's bytes processed and billed, execution details, and the job history first. Then I look for `SELECT *`, missing partition filters, filters that do not use clustered columns, repeated scans, and joins or aggregations that shuffle excessive data. I verify the table's partitioning and clustering match actual query patterns. I would use dry runs and compare equivalent queries. I would not claim a cost saving from fewer bytes processed if both queries are still billed at BigQuery's minimum.

In the assessment benchmark, the Gold query processed fewer bytes than the Silver query, but both were billed at 10 MB. That showed reduced bytes scanned, not a reduction in billed bytes for that small query.

**How do partitioning and clustering differ?**

> Partitioning divides a table into segments, often by date. A query that filters on the partition column can skip unrelated partitions. Clustering organizes data within partitions into blocks based on selected columns, which can help BigQuery skip blocks for common filters. I choose partition keys for predictable coarse filters such as reporting date, then cluster by frequently filtered or joined columns such as cell ID or region. I check query patterns and table size rather than adding either feature automatically.

### Pipelines

**A file lands in a bucket. How does it get into BigQuery, and what if it arrives twice?**

> In my assessment, a Cloud Storage object-finalized event is routed through Eventarc to a second-generation Cloud Function. The function reads and normalizes the object and loads rows into the Bronze BigQuery table with source metadata. A stable load-job ID based on bucket, object name, and generation makes a retry of the same object version idempotent. Silver SQL separates invalid rows into quarantine and deduplicates valid cell/interval versions.

> The Silver, Gold, and data-quality SQL are separate steps in this assessment; I would not describe them as automatically orchestrated. In a production version I would add an orchestrator or scheduled workflow, explicit failure alerts, and a documented replay/backfill path.

**A task fails at 3 a.m. How do you recover and find out?**

> I want an alert tied to a failed run or a missed freshness target, with enough context to identify the object, generation, job, and error. I check Cloud Logging and the function or job status, determine whether the failure is transient or data-related, and retry transient failures using the same idempotency key. I quarantine malformed records with reasons instead of repeatedly retrying poison data. After fixing the cause, I replay or backfill the affected object and verify row counts and downstream data-quality results.

In the assessment, the stable object-generation job ID and one-time backfill script support safe reprocessing. Do not claim an automatic 3 a.m. alert or orchestration unless it has actually been configured.

**Why choose Parquet over CSV?**

> Parquet is a typed, compressed, columnar format. It is efficient for analytical reads that select only some columns and helps preserve schema and types. CSV is simple, portable, and easy for vendors or people to inspect, but it has weaker typing and can be larger or more ambiguous. I choose based on source compatibility, volume, schema reliability, and how the data will be read.

**When Cloud Run rather than a Cloud Function? Dataflow rather than BigQuery SQL?**

> I use a function for a small, event-driven handler with a clear trigger and limited responsibility. I use Cloud Run when I need a custom container, a broader HTTP API, more control over dependencies, or a job-style workload. I use Dataflow for streaming or complex distributed processing such as event-time windows; I use BigQuery SQL for relational batch transformations already inside the warehouse. I avoid adding a distributed processing service when SQL is sufficient.

### Engineering practice

**How does your code get from your laptop to production?**

> I keep changes in a branch, add or update tests, run formatting and static checks, and open a reviewable pull request. CI runs tests and builds an immutable artifact. Infrastructure and deployment configuration should be managed as code, deployed to a lower environment first, then promoted with environment-specific settings and least-privilege identities. After deployment I run a smoke test, check logs and data-quality signals, and keep a rollback or redeployment path.

> For this assessment I deployed the function and ran the SQL steps directly; that is not the same as having a complete automated CI/CD pipeline. My CV includes Terraform, Docker, and CI/CD experience from other work.

**What do you test in a data pipeline, and how?**

> I test parsing and normalization with unit tests, including malformed timestamps, missing values, numeric boundaries, and unit conversions. I test idempotency and error paths, then test SQL transformations against controlled data, including duplicate versions, invalid rows, and reference mismatches. I also run data-quality checks and a deployment smoke test. The assessment has Pytest coverage and an opt-in BigQuery integration test that runs Silver SQL against temporary tables.

**Your branch has a conflict with main. What do you do?**

> I first make sure my work is saved and inspect the conflict rather than choosing a side blindly. I fetch the latest main, understand both changes, resolve each file while preserving the intended behavior, and review the final diff. Then I rerun the relevant tests and ask for review if the conflict changes shared logic. I do not force-push over someone else's work or discard changes I do not understand.

**How does a service get permission to read a bucket?**

> Give the workload a dedicated service account and grant only the required bucket-level role. In my assessment, the function uses a runtime identity with Storage Object Viewer on the landing bucket, BigQuery Job User at project level, and BigQuery Data Editor on the Bronze dataset. I do not create or commit a service-account key; the deployed service uses its attached identity.

### How you work

**Tell me about a task with very little detail.**

> The GCP assessment specified the business outcome and core layers, but left implementation choices open. I broke it into landing, event-driven ingestion, standardized Silver and quarantine, daily Gold KPIs, data-quality checks, and tests. I chose an event-driven Cloud Storage trigger for ingestion and BigQuery SQL for warehouse transformations, documented assumptions such as the newest-valid-version policy, and verified the result with tests and data-quality queries.

This is an assessment example. If you have a stronger client example, use that and explain how you clarified acceptance criteria and kept stakeholders informed.

**What did you last document, and who used it?**

> A recent example is the assessment submission and run instructions. They document the architecture, how to deploy and run each SQL layer, test results, data-quality findings, and cost assumptions. The intended audience is the reviewer who needs to understand and verify the work. In a client interview, I would also give a real example from client work if asked about documentation used by a delivery team.

**What in this job description have you not done yet?**

> My dashboard experience is Tableau rather than Looker, and my React experience is a smaller web application rather than a production data-catalogue component. I would be transparent about that. I understand the underlying reporting and front-end concepts and can show how my existing experience transfers, but I would not claim production Looker or catalogue experience I do not have.

Your CV lists REST and SQL APIs. Be ready to name the exact SQL API or interface you built or used, what it exposed, and your role. Do not treat writing SQL queries as proof that you built a SQL API.
