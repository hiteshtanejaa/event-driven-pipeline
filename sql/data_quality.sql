CREATE OR REPLACE TABLE `arcinsight-de-assess-hitesh.gold.data_quality_results` AS
WITH checks AS (
  SELECT
    "silver_duplicate_cell_intervals" AS check_name,
    (
      SELECT COUNT(*)
      FROM (
        SELECT cell_id, period_start
        FROM `arcinsight-de-assess-hitesh.silver.counters`
        GROUP BY cell_id, period_start
        HAVING COUNT(*) > 1
      )
    ) AS observed_value,
    "0" AS expected_value,
    "FAIL" AS violation_status,
    "Each Silver cell and 15-minute interval should appear once." AS details

  UNION ALL

  SELECT
    "silver_rows_from_invalid_bronze",
    (
      SELECT COUNT(*)
      FROM `arcinsight-de-assess-hitesh.silver.counters` AS silver
      JOIN `arcinsight-de-assess-hitesh.bronze.raw_counters` AS raw
        ON silver.source_uri = raw.source_uri
       AND silver.source_generation = raw.source_generation
       AND silver.source_row_number = raw.source_row_number
      WHERE ARRAY_LENGTH(raw.validation_errors) > 0
    ),
    "0",
    "FAIL",
    "Silver must not contain source rows flagged invalid in Bronze."

  UNION ALL

  SELECT
    "invalid_bronze_rows_missing_from_quarantine",
    (
      SELECT COUNT(*)
      FROM `arcinsight-de-assess-hitesh.bronze.raw_counters` AS raw
      LEFT JOIN `arcinsight-de-assess-hitesh.silver.quarantine_counters` AS quarantine
        ON raw.source_uri = quarantine.source_uri
       AND raw.source_generation = quarantine.source_generation
       AND raw.source_row_number = quarantine.source_row_number
      WHERE ARRAY_LENGTH(raw.validation_errors) > 0
        AND quarantine.source_uri IS NULL
    ),
    "0",
    "FAIL",
    "Every invalid Bronze source row should have a quarantine record."

  UNION ALL

  SELECT
    "quarantine_rows_missing_reason",
    (
      SELECT COUNTIF(
        quarantine_reason IS NULL OR TRIM(quarantine_reason) = ""
      )
      FROM `arcinsight-de-assess-hitesh.silver.quarantine_counters`
    ),
    "0",
    "FAIL",
    "Every quarantined row should have a readable validation reason."

  UNION ALL

  SELECT
    "silver_reference_flag_mismatches",
    (
      SELECT COUNTIF(
        silver.is_reference_cell IS DISTINCT FROM (cell_ref.cell_id IS NOT NULL)
      )
      FROM `arcinsight-de-assess-hitesh.silver.counters` AS silver
      LEFT JOIN `arcinsight-de-assess-hitesh.bronze.cells` AS cell_ref
        ON silver.cell_id = cell_ref.cell_id
    ),
    "0",
    "FAIL",
    "The Silver reference flag should agree with the cell lookup."

  UNION ALL

  SELECT
    "gold_duplicate_cell_days",
    (
      SELECT COUNT(*)
      FROM (
        SELECT report_date, cell_id
        FROM `arcinsight-de-assess-hitesh.gold.daily_cell_kpis`
        GROUP BY report_date, cell_id
        HAVING COUNT(*) > 1
      )
    ),
    "0",
    "FAIL",
    "Gold should contain one row per cell and UTC date."

  UNION ALL

  SELECT
    "gold_cell_days_over_expected_intervals",
    (
      SELECT COUNTIF(valid_interval_count > expected_interval_count)
      FROM `arcinsight-de-assess-hitesh.gold.daily_cell_kpis`
    ),
    "0",
    "FAIL",
    "A cell cannot have more than 96 15-minute intervals in one day."

  UNION ALL

  SELECT
    "gold_cell_days_with_incomplete_coverage",
    (
      SELECT COUNTIF(valid_interval_count < expected_interval_count)
      FROM `arcinsight-de-assess-hitesh.gold.daily_cell_kpis`
    ),
    "0 for a complete reporting day",
    "WARN",
    "Review incomplete coverage; invalid rows, sparse unknown cells, and the partial smoke-test day are known contributors."
)
SELECT
  check_name,
  CASE
    WHEN observed_value = 0 THEN "PASS"
    ELSE violation_status
  END AS status,
  observed_value,
  expected_value,
  details,
  CURRENT_TIMESTAMP() AS checked_at
FROM checks;
