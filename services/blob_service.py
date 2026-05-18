from azure.storage.blob import (
    BlobServiceClient,
    ContentSettings,
    generate_blob_sas,
    BlobSasPermissions
)

from datetime import datetime, timedelta, timezone

from core.config import settings


class BlobService:

    def __init__(self):

        self.blob_service_client = BlobServiceClient.from_connection_string(
            settings.AZURE_STORAGE_CONNECTION_STRING
        )

        self.container_client = (
            self.blob_service_client.get_container_client(
                settings.AZURE_STORAGE_CONTAINER
            )
        )

    async def upload_file(
        self,
        file_data: bytes,
        file_name: str,
        content_type: str
    ) -> str:
        
        print("CONTAINER:", settings.AZURE_STORAGE_CONTAINER)

        print("ACCOUNT:", settings.AZURE_STORAGE_ACCOUNT_NAME)

        print("CONNECTION:", settings.AZURE_STORAGE_CONNECTION_STRING[:50])

        print("ACCOUNT KEY:", settings.AZURE_STORAGE_ACCOUNT_KEY[:10])

        blob_client = self.container_client.get_blob_client(file_name)

        blob_client.upload_blob(
            file_data,
            overwrite=True,
            content_settings=ContentSettings(
                content_type=content_type
            )
        )

        sas_token = generate_blob_sas(
            account_name=settings.AZURE_STORAGE_ACCOUNT_NAME,
            container_name=blob_client.container_name,
            blob_name=blob_client.blob_name,
            account_key=settings.AZURE_STORAGE_ACCOUNT_KEY,
            permission=BlobSasPermissions(read=True),
            expiry=datetime.now(timezone.utc) + timedelta(hours=1)
        )

        return f"{blob_client.url}?{sas_token}"


blob_service = BlobService()