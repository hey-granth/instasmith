import firebase_admin
from firebase_admin import credentials, firestore
from datetime import datetime
from typing import Dict, List
from functions.config import Config


class Database:
    def __init__(self):
        if not firebase_admin._apps:
            cred = credentials.Certificate(Config.GOOGLE_SERVICE_ACCOUNT_FILE)
            firebase_admin.initialize_app(
                cred,
                {
                    "projectId": Config.FIREBASE_PROJECT_ID,
                },
            )

        self.db = firestore.client()
        self.posts_collection = self.db.collection("instagram_posts")
        self.settings_collection = self.db.collection("settings")

    def save_post(self, post_data: Dict) -> str:
        """Save post data to Firestore"""

        post_data["created_at"] = datetime.now()
        post_data["posted"] = False

        doc_ref = self.posts_collection.add(post_data)
        return doc_ref[1].id

    def update_post_status(self, post_id: str, status: Dict):
        """Update post status after posting"""

        self.posts_collection.document(post_id).update(
            {"posted": True, "posted_at": datetime.now(), "instagram_response": status}
        )

    def get_pending_posts(self) -> List[Dict]:
        """Get posts that haven't been posted yet"""

        posts = self.posts_collection.where("posted", "==", False).limit(10).stream()
        return [{"id": post.id, **post.to_dict()} for post in posts]

    def get_recent_posts(self, limit: int = 10) -> List[Dict]:
        """Get recent posts for context"""

        posts = (
            self.posts_collection.order_by(
                "created_at", direction=firestore.Query.DESCENDING
            )
            .limit(limit)
            .stream()
        )

        return [post.to_dict() for post in posts]

    def save_settings(self, settings: Dict):
        """Save automation settings"""

        self.settings_collection.document("config").set(settings, merge=True)

    def get_settings(self) -> Dict:
        """Get automation settings"""

        doc = self.settings_collection.document("config").get()
        return doc.to_dict() if doc.exists else {}
