"""Cloud Functions entry point for Cloud Storage object-finalize events."""

import functions_framework
from cloudevents.http import CloudEvent

from pipeline.ingest import process_gcs_object


@functions_framework.cloud_event
def ingest_gcs_object(cloud_event: CloudEvent) -> None:
    data = cloud_event.data
    object_name = data["name"]

    if not object_name.startswith("landing/") or object_name.endswith("/"):
        return

    process_gcs_object(
        bucket_name=data["bucket"],
        object_name=object_name,
        generation=str(data["generation"]),
    )
