CREATE OR REPLACE TABLE `arcinsight-de-assess-hitesh.gold.daily_cell_kpis`
PARTITION BY report_date
CLUSTER BY cell_id, region
AS
SELECT
  DATE(period_start, "UTC") AS report_date,
  cell_id,
  is_reference_cell,
  site_id,
  reference_vendor,
  region,
  technology,
  latitude,
  longitude,
  COUNT(*) AS valid_interval_count,
  96 AS expected_interval_count,
  SAFE_DIVIDE(COUNT(*), 96) * 100 AS interval_coverage_pct,
  SAFE_DIVIDE(SUM(rrc_success), SUM(rrc_attempts)) * 100
    AS setup_success_rate_pct,
  SAFE_DIVIDE(SUM(erab_drops), SUM(rrc_success)) * 100
    AS drop_rate_pct,
  SAFE_DIVIDE(SUM(dl_volume_mb), 1024 * 1024) AS downlink_gb,
  SAFE_DIVIDE(SUM(ul_volume_mb), 1024 * 1024) AS uplink_gb,
  AVG(availability_pct) AS avg_availability_pct,
  MAX(avg_active_users) AS peak_avg_active_users
FROM `arcinsight-de-assess-hitesh.silver.counters`
GROUP BY
  report_date,
  cell_id,
  is_reference_cell,
  site_id,
  reference_vendor,
  region,
  technology,
  latitude,
  longitude;
