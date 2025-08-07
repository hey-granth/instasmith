import requests
import json
from typing import Dict
from ..config import Config


class PerplexityService:
    def __init__(self):
        self.api_key = Config.PERPLEXITY_API_KEY
        self.api_url = Config.PERPLEXITY_API_URL

    def generate_caption(self, theme: str = None, previous_captions: list = None) -> Dict:
        """Generate Instagram caption using Perplexity AI"""

        theme = theme or Config.CONTENT_THEME

        # Create context to avoid repetition
        context = ""
        if previous_captions:
            context = f"Previous captions used: {', '.join(previous_captions[-5:])}. Generate something different."

        prompt = f"""Generate an engaging Instagram caption about {theme}.
        
        Requirements:
        1. Make it engaging and authentic
        2. Include 3-5 relevant hashtags
        3. Keep it under 2200 characters
        4. Add a call-to-action
        5. Make it unique and creative
        
        Return in JSON format:
        {{
            "caption": "main caption text",
            "hashtags": ["hashtag1", "hashtag2"],
            "image_prompt": "detailed description for image generation"
        }}
        """

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        data = {
            "model": "sonar",
            "messages": [
                {
                    "role": "system",
                    "content": "You are a creative social media content creator."},
                {
                    "role": "user",
                    "content": prompt}
            ],
            "temperature": 0.7,
            "max_tokens": 500
        }

        try:
            response = requests.post(self.api_url, headers=headers, json=data)
            response.raise_for_status()

            result = response.json()
            content = result['choices'][0]['message']['content']

            # Parse JSON from response
            caption_data = json.loads(content)

            # Combine caption with hashtags
            full_caption = f"{caption_data['caption']}\n\n{' '.join(['#' + tag for tag in caption_data['hashtags']])}"

            return {
                "caption": full_caption,
                "image_prompt": caption_data['image_prompt'],
                "hashtags": caption_data['hashtags']
            }

        except Exception as e:
            print(f"Error generating caption: {str(e)}")
            raise
