from datetime import datetime, timedelta, timezone

from azure.storage.blob.aio import BlobServiceClient

from core.config import settings
from core.logger import get_logger

logger = get_logger(__name__)


async def purge_old_blobs():

    try:
        logger.info("BLOB PURGE JOB STARTED")

        blob_service_client = BlobServiceClient.from_connection_string(
            settings.AZURE_STORAGE_CONNECTION_STRING
        )

        logger.info("Blob service client created")

        container_client = blob_service_client.get_container_client(
            settings.AZURE_STORAGE_CONTAINER
        )

        logger.info(f"Connected to container: {settings.AZURE_STORAGE_CONTAINER}")

        cutoff_date = datetime.now(timezone.utc) - timedelta(days=30)

        logger.info(f"Cutoff time: {cutoff_date}")

        async for blob in container_client.list_blobs():

            logger.info(
                f"Blob found: {blob.name}, last modified: {blob.last_modified}"
            )

            if blob.last_modified < cutoff_date:

                logger.info(f"Deleting blob: {blob.name}")

                await container_client.delete_blob(blob.name)

                logger.info(f"Deleted blob: {blob.name}")

        logger.info("Blob purge completed")

    except Exception as e:
        logger.error(f"Blob purge failed: {e}", exc_info=True)