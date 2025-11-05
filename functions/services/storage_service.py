from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload
import io
import json
from datetime import datetime
from typing import Dict, List
from functions.config import Config


class StorageService:
    def __init__(self):
        self.folder_id = Config.GOOGLE_DRIVE_FOLDER_ID
        self.service = self._initialize_drive_service()

    def _initialize_drive_service(self):
        """Initialize Google Drive service"""

        # Load service account credentials
        with open(Config.GOOGLE_SERVICE_ACCOUNT_FILE, "r") as f:
            service_account_info = json.load(f)

        credentials = service_account.Credentials.from_service_account_info(
            service_account_info, scopes=["https://www.googleapis.com/auth/drive"]
        )

        return build("drive", "v3", credentials=credentials)

    def save_content(self, image_bytes: bytes, caption: str, metadata: Dict) -> Dict:
        """Save image and metadata to Google Drive"""

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Save image
        image_metadata = {
            "name": f"instagram_post_{timestamp}.jpg",
            "parents": [self.folder_id],
        }

        media = MediaIoBaseUpload(
            io.BytesIO(image_bytes), mimetype="image/jpeg", resumable=True
        )

        image_file = (
            self.service.files()
            .create(body=image_metadata, media_body=media, fields="id,webViewLink")
            .execute()
        )

        # Save metadata as JSON
        content_data = {
            "timestamp": timestamp,
            "caption": caption,
            "image_id": image_file["id"],
            "image_url": image_file["webViewLink"],
            "metadata": metadata,
            "posted": False,
            "created_at": datetime.now().isoformat(),
        }

        metadata_content = json.dumps(content_data, indent=2)
        metadata_media = MediaIoBaseUpload(
            io.BytesIO(metadata_content.encode()), mimetype="application/json"
        )

        metadata_file = (
            self.service.files()
            .create(
                body={
                    "name": f"metadata_{timestamp}.json",
                    "parents": [self.folder_id],
                },
                media_body=metadata_media,
                fields="id",
            )
            .execute()
        )

        content_data["metadata_file_id"] = metadata_file["id"]

        return content_data

    def get_recent_captions(self, limit: int = 10) -> List[str]:
        """Get recent captions to avoid repetition"""

        query = f"'{self.folder_id}' in parents and name contains 'metadata_' and mimeType='application/json'"

        results = (
            self.service.files()
            .list(
                q=query,
                orderBy="createdTime desc",
                pageSize=limit,
                fields="files(id, name)",
            )
            .execute()
        )

        captions = []
        files = results.get("files", [])

        for file in files:
            try:
                # Download file content
                content = self.service.files().get_media(fileId=file["id"]).execute()
                data = json.loads(content.decode())
                captions.append(data.get("caption", ""))
            except:
                continue

        return captions
