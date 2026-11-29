CREATE OR REPLACE TABLE `arcinsight-de-assess-hitesh.silver.quarantine_counters` AS
SELECT
  raw.*,
  ARRAY_TO_STRING(raw.validation_errors, '; ') AS quarantine_reason
FROM `arcinsight-de-assess-hitesh.bronze.raw_counters` AS raw
WHERE ARRAY_LENGTH(raw.validation_errors) > 0;

-- Bronze already has normalized columns, MB units, and UTC timestamps.
-- Filter invalid rows before ranking so the newest valid version wins.
CREATE OR REPLACE TABLE `arcinsight-de-assess-hitesh.silver.counters` AS
WITH valid_versions AS (
  SELECT *
  FROM `arcinsight-de-assess-hitesh.bronze.raw_counters`
  WHERE ARRAY_LENGTH(validation_errors) = 0
    AND cell_id IS NOT NULL
    AND period_start IS NOT NULL
),
latest_valid AS (
  SELECT *
  FROM valid_versions
  QUALIFY ROW_NUMBER() OVER (
    PARTITION BY cell_id, period_start
    ORDER BY
      generated_at DESC,
      loaded_at DESC,
      source_uri DESC,
      source_generation DESC,
      source_row_number DESC
  ) = 1
)
SELECT
  counters.source_uri,
  counters.source_generation,
  counters.loaded_at,
  counters.source_row_number,
  counters.vendor,
  counters.period_start,
  counters.period_start_raw,
  counters.cell_id,
  counters.rrc_attempts,
  counters.rrc_success,
  counters.erab_drops,
  counters.dl_volume_mb,
  counters.ul_volume_mb,
  counters.avg_active_users,
  counters.availability_pct,
  counters.generated_at,
  counters.generated_at_raw,
  counters.raw_payload,
  cell_ref.cell_id IS NOT NULL AS is_reference_cell,
  cell_ref.site_id,
  cell_ref.vendor AS reference_vendor,
  cell_ref.region,
  cell_ref.technology,
  cell_ref.latitude,
  cell_ref.longitude
FROM latest_valid AS counters
LEFT JOIN `arcinsight-de-assess-hitesh.bronze.cells` AS cell_ref
  ON counters.cell_id = cell_ref.cell_id;
