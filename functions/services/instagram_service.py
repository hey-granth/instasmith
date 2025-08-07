from instagrapi import Client
import tempfile
import os
from typing import Dict
from functions.config import Config

class InstagramService:
    def __init__(self):
        self.client = Client()
        self._login()

    def _login(self):
        """Login to Instagram"""
        try:
            # Try to load session
            session_file = "instagram_session.json"
            if os.path.exists(session_file):
                self.client.load_settings(session_file)
                self.client.login(Config.INSTAGRAM_USERNAME, Config.INSTAGRAM_PASSWORD)
            else:
                self.client.login(Config.INSTAGRAM_USERNAME, Config.INSTAGRAM_PASSWORD)
                self.client.dump_settings(session_file)

        except Exception as e:
            print(f"Error logging into Instagram: {str(e)}")
            # Try fresh login
            self.client.login(Config.INSTAGRAM_USERNAME, Config.INSTAGRAM_PASSWORD)

    def post_content(self, image_bytes: bytes, caption: str) -> Dict:
        """Post content to Instagram"""

        try:
            # Save image temporarily
            with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp_file:
                tmp_file.write(image_bytes)
                tmp_file_path = tmp_file.name

            # Upload photo
            media = self.client.photo_upload(
                tmp_file_path,
                caption=caption
            )

            # Clean up temp file
            os.unlink(tmp_file_path)

            return {
                'success': True,
                'media_id': media.dict().get('id'),
                'url': f"https://www.instagram.com/p/{media.dict().get('code')}/"
            }

        except Exception as e:
            print(f"Error posting to Instagram: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }