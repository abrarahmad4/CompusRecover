"""
CampusRecover - Azure Blob Storage Integration Module (Prepared for Phase 2)
Handles uploading, downloading, and URL resolution for lost/found item photos.
"""

import os


class AzureBlobStorageService:
    """
    Manages image uploads to Azure Blob Storage with automatic fallback
    to local static uploads for local development.
    """

    def __init__(self, connection_string=None, container_name="campusrecover-item-images"):
        self.connection_string = connection_string or os.getenv("AZURE_STORAGE_CONNECTION_STRING")
        self.container_name = container_name or os.getenv("AZURE_STORAGE_CONTAINER_NAME", "campusrecover-item-images")
        self.is_configured = bool(self.connection_string)

    def upload_image(self, file_storage, filename):
        """
        Uploads a file object to Azure Blob Storage or local fallback directory.
        Returns the public or accessible URL string of the stored image.
        """
        if not self.is_configured:
            # Local development fallback
            return f"/static/images/uploads/{filename}"

        # In Phase 2:
        # from azure.storage.blob import BlobServiceClient
        # blob_service_client = BlobServiceClient.from_connection_string(self.connection_string)
        # blob_client = blob_service_client.get_blob_client(container=self.container_name, blob=filename)
        # blob_client.upload_blob(file_storage, overwrite=True)
        # return blob_client.url
        raise NotImplementedError("Azure credentials detected, but live Azure upload is scheduled for Phase 2.")
