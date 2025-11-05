import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # Perplexity AI
    SD_WEBUI_URL = os.getenv("SD_WEBUI_URL")
    HUGGINGFACE_API_TOKEN = os.getenv("HUGGINGFACE_API_TOKEN")
    STABLE_HORDE_API_KEY = os.getenv("STABLE_HORDE_API_KEY")
    IMAGE_SERVICE = os.getenv("IMAGE_SERVICE", "pollinations")
    PERPLEXITY_API_KEY = os.getenv("PERPLEXITY_API_KEY")
    PERPLEXITY_API_URL = "https://api.perplexity.ai/chat/completions"

    # Image Generation (using DALL-E as example, can be replaced)
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

    # Instagram
    INSTAGRAM_USERNAME = os.getenv("INSTAGRAM_USERNAME")
    INSTAGRAM_PASSWORD = os.getenv("INSTAGRAM_PASSWORD")

    # Google Drive
    GOOGLE_DRIVE_FOLDER_ID = os.getenv("GOOGLE_DRIVE_FOLDER_ID")
    GOOGLE_SERVICE_ACCOUNT_FILE = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE")

    # Firebase
    FIREBASE_PROJECT_ID = os.getenv("FIREBASE_PROJECT_ID")
    FIREBASE_DATABASE_URL = os.getenv("FIREBASE_DATABASE_URL")

    # Content Settings
    CONTENT_THEME = os.getenv("CONTENT_THEME", "trendy topics")
    POST_FREQUENCY = os.getenv("POST_FREQUENCY", "weekly")
