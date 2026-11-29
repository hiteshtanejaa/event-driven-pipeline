"""Backfill existing Cloud Storage feed objects into the Bronze table."""

import argparse
import logging
import os

from google.cloud import storage

from pipeline.ingest import process_gcs_object

_LANDING_PREFIX = "landing/"


def backfill_landing_bucket(
    bucket_name: str, project_id: str
) -> tuple[int, int, int]:
    os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
    client = storage.Client(project=project_id)
    objects_seen = 0
    objects_processed = 0
    objects_failed = 0

    for blob in client.list_blobs(bucket_name, prefix=_LANDING_PREFIX):
        if blob.name.endswith("/"):
            continue

        objects_seen += 1
        if blob.generation is None:
            logging.error(
                "Skipping gs://%s/%s: object generation is missing",
                bucket_name,
                blob.name,
            )
            objects_failed += 1
            continue

        generation = str(blob.generation)
        try:
            process_gcs_object(bucket_name, blob.name, generation)
        except Exception:
            logging.exception(
                "Failed processing gs://%s/%s generation %s",
                bucket_name,
                blob.name,
                generation,
            )
            objects_failed += 1
        else:
            logging.info(
                "Processed gs://%s/%s generation %s",
                bucket_name,
                blob.name,
                generation,
            )
            objects_processed += 1

    return objects_seen, objects_processed, objects_failed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Backfill existing feed objects under the landing/ prefix."
    )
    parser.add_argument("--project", required=True, help="Google Cloud project ID")
    parser.add_argument("--bucket", required=True, help="Cloud Storage landing bucket")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    seen, processed, failed = backfill_landing_bucket(args.bucket, args.project)
    if seen == 0:
        logging.error("No objects found under gs://%s/%s", args.bucket, _LANDING_PREFIX)
        return 1

    logging.info(
        "Backfill finished: %s objects seen, %s processed, %s failed",
        seen,
        processed,
        failed,
    )
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
