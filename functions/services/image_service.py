import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import io
import base64
import time
import random
from functions.config import Config

class ImageService:
    def __init__(self):
        # Choose your preferred service
        self.service = Config.IMAGE_SERVICE or "pollinations"  # Default to Pollinations

    def generate_image(self, prompt: str, style: str = "vibrant") -> bytes:
        """Generate image using free open-source APIs"""

        # Enhanced prompt for better results
        enhanced_prompt = f"{prompt}, {style} style, high quality, detailed, professional photography, Instagram aesthetic, 4k"

        try:
            if self.service == "pollinations":
                return self._generate_with_pollinations(enhanced_prompt)
            elif self.service == "stable_horde":
                return self._generate_with_stable_horde(enhanced_prompt)
            elif self.service == "huggingface":
                return self._generate_with_huggingface(enhanced_prompt)
            elif self.service == "stable_diffusion_api":
                return self._generate_with_sd_api(enhanced_prompt)
            else:
                # Default to Pollinations
                return self._generate_with_pollinations(enhanced_prompt)

        except Exception as e:
            print(f"Error generating image with {self.service}: {str(e)}")
            # Fallback to creating a styled branded image
            return self._create_fallback_image(prompt)

    def _generate_with_pollinations(self, prompt: str) -> bytes:
        """
        Generate image using Pollinations.ai (completely free, no API key needed)
        Fast and reliable service
        """

        # Pollinations.ai API endpoint
        base_url = "https://image.pollinations.ai/prompt"

        # URL encode the prompt
        import urllib.parse
        encoded_prompt = urllib.parse.quote(prompt)

        # Parameters for better quality
        params = {
            "width": 1024,
            "height": 1024,
            "seed": random.randint(1, 1000000),  # Random seed for variety
            "nologo": "true"  # Remove watermark
        }

        # Construct URL
        param_string = "&".join([f"{k}={v}" for k, v in params.items()])
        url = f"{base_url}/{encoded_prompt}?{param_string}"

        # Make request
        response = requests.get(url, timeout=60)
        response.raise_for_status()

        # Process image
        image = Image.open(io.BytesIO(response.content))
        image = self._process_for_instagram(image)

        # Convert to bytes
        img_byte_arr = io.BytesIO()
        image.save(img_byte_arr, format='JPEG', quality=95)
        img_byte_arr.seek(0)

        return img_byte_arr.getvalue()

    def _generate_with_stable_horde(self, prompt: str) -> bytes:
        """
        Generate image using Stable Horde (free, community-driven)
        Requires free API key from https://stablehorde.net/register
        """

        api_key = Config.STABLE_HORDE_API_KEY or "0000000000"  # Anonymous access

        # Request generation
        headers = {
            "apikey": api_key,
            "Content-Type": "application/json"
        }

        data = {
            "prompt": prompt,
            "params": {
                "cfg_scale": 7.5,
                "sampler_name": "k_euler_a",
                "height": 1024,
                "width": 1024,
                "steps": 30,
                "n": 1
            },
            "nsfw": False,
            "censor_nsfw": True,
            "models": ["stable_diffusion"]  # Use available models
        }

        # Submit request
        response = requests.post(
            "https://stablehorde.net/api/v2/generate/async",
            json=data,
            headers=headers
        )
        response.raise_for_status()

        request_id = response.json()["id"]

        # Poll for result (this can take 1-5 minutes)
        for _ in range(60):  # Max 5 minutes wait
            time.sleep(5)

            check_response = requests.get(
                f"https://stablehorde.net/api/v2/generate/check/{request_id}",
                headers=headers
            )

            if check_response.json().get("done"):
                # Get the image
                result_response = requests.get(
                    f"https://stablehorde.net/api/v2/generate/status/{request_id}",
                    headers=headers
                )

                generations = result_response.json()["generations"]
                if generations:
                    img_data = base64.b64decode(generations[0]["img"])

                    # Process image
                    image = Image.open(io.BytesIO(img_data))
                    image = self._process_for_instagram(image)

                    # Convert to bytes
                    img_byte_arr = io.BytesIO()
                    image.save(img_byte_arr, format='JPEG', quality=95)
                    img_byte_arr.seek(0)

                    return img_byte_arr.getvalue()

        raise Exception("Timeout waiting for image generation")

    def _generate_with_huggingface(self, prompt: str) -> bytes:
        """
        Generate image using Hugging Face Inference API
        Requires free API token from https://huggingface.co/settings/tokens
        """

        api_token = Config.HUGGINGFACE_API_TOKEN

        if not api_token:
            raise ValueError("Hugging Face API token required")

        # You can use different models:
        # - "stabilityai/stable-diffusion-2-1"
        # - "runwayml/stable-diffusion-v1-5"
        # - "CompVis/stable-diffusion-v1-4"
        model_id = "stabilityai/stable-diffusion-2-1"

        headers = {
            "Authorization": f"Bearer {api_token}"
        }

        data = {
            "inputs": prompt,
            "parameters": {
                "negative_prompt": "ugly, blurry, poor quality, watermark",
                "width": 1024,
                "height": 1024,
                "guidance_scale": 7.5,
                "num_inference_steps": 50
            },
            "options": {
                "wait_for_model": True
            }
        }

        response = requests.post(
            f"https://api-inference.huggingface.co/models/{model_id}",
            headers=headers,
            json=data,
            timeout=120
        )

        response.raise_for_status()

        # Process image
        image = Image.open(io.BytesIO(response.content))
        image = self._process_for_instagram(image)

        # Convert to bytes
        img_byte_arr = io.BytesIO()
        image.save(img_byte_arr, format='JPEG', quality=95)
        img_byte_arr.seek(0)

        return img_byte_arr.getvalue()

    def _generate_with_sd_api(self, prompt: str) -> bytes:
        """
        Generate image using local Stable Diffusion WebUI API
        Requires running Automatic1111's WebUI with --api flag
        """

        # Local SD WebUI endpoint (adjust if different)
        url = Config.SD_WEBUI_URL or "http://localhost:7860"

        payload = {
            "prompt": prompt,
            "negative_prompt": "ugly, blurry, poor quality, watermark, text",
            "steps": 30,
            "width": 1024,
            "height": 1024,
            "cfg_scale": 7,
            "sampler_name": "Euler a",
            "batch_size": 1,
            "n_iter": 1
        }

        response = requests.post(
            f"{url}/sdapi/v1/txt2img",
            json=payload,
            timeout=120
        )

        response.raise_for_status()

        # Get the first image
        result = response.json()
        image_data = base64.b64decode(result['images'][0])

        # Process image
        image = Image.open(io.BytesIO(image_data))
        image = self._process_for_instagram(image)

        # Convert to bytes
        img_byte_arr = io.BytesIO()
        image.save(img_byte_arr, format='JPEG', quality=95)
        img_byte_arr.seek(0)

        return img_byte_arr.getvalue()

    def _process_for_instagram(self, image: Image) -> Image:
        """Process image for Instagram requirements"""

        # Instagram optimal size is 1080x1080 for square posts
        target_size = (1080, 1080)

        # Resize maintaining aspect ratio
        image.thumbnail(target_size, Image.Resampling.LANCZOS)

        # Create new square image with white background
        new_image = Image.new('RGB', target_size, 'white')

        # Paste resized image in center
        x = (target_size[0] - image.width) // 2
        y = (target_size[1] - image.height) // 2
        new_image.paste(image, (x, y))

        return new_image

    def _create_fallback_image(self, text: str) -> bytes:
        """Create a beautiful branded image as fallback"""

        # Create gradient background with better colors
        img = Image.new('RGB', (1080, 1080), color='white')
        draw = ImageDraw.Draw(img)

        # Create a more sophisticated gradient
        colors = [
            (random.choice([(255, 94, 98), (255, 154, 139), (255, 206, 84), (237, 117, 99)]),
             random.choice([(199, 125, 255), (162, 155, 254), (146, 141, 255), (128, 147, 241)]))
        ]

        color_pair = random.choice(colors)

        # Vertical gradient
        for i in range(1080):
            ratio = i / 1080
            r = int(color_pair[0][0] * (1 - ratio) + color_pair[1][0] * ratio)
            g = int(color_pair[0][1] * (1 - ratio) + color_pair[1][1] * ratio)
            b = int(color_pair[0][2] * (1 - ratio) + color_pair[1][2] * ratio)
            draw.rectangle([0, i, 1080, i+1], fill=(r, g, b))

        # Add a subtle overlay pattern
        overlay = Image.new('RGBA', (1080, 1080), (255, 255, 255, 0))
        overlay_draw = ImageDraw.Draw(overlay)

        # Add geometric shapes for visual interest
        for _ in range(5):
            x = random.randint(0, 1080)
            y = random.randint(0, 1080)
            size = random.randint(100, 300)
            opacity = random.randint(10, 30)
            overlay_draw.ellipse(
                [x-size, y-size, x+size, y+size],
                fill=(255, 255, 255, opacity)
            )

        # Apply gaussian blur to overlay
        overlay = overlay.filter(ImageFilter.GaussianBlur(radius=50))
        img = Image.alpha_composite(img.convert('RGBA'), overlay).convert('RGB')

        # Add text with better typography
        try:
            # Try to use a better font
            font_size = 60
            font = ImageFont.truetype("arial.ttf", font_size)
        except:
            # Fallback to default
            font = ImageFont.load_default()
            font_size = 40

        # Create text overlay
        text_img = Image.new('RGBA', (1080, 1080), (255, 255, 255, 0))
        text_draw = ImageDraw.Draw(text_img)

        # Wrap text nicely
        words = text.split()
        lines = []
        current_line = ""
        max_width = 900

        for word in words[:30]:  # Limit words
            test_line = f"{current_line} {word}".strip()
            bbox = text_draw.textbbox((0, 0), test_line, font=font)
            if bbox[2] - bbox[0] <= max_width:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)
                current_line = word

        if current_line:
            lines.append(current_line)

        # Draw text with shadow effect
        y = (1080 - (len(lines) * (font_size + 20))) // 2

        for line in lines[:8]:  # Max 8 lines
            bbox = text_draw.textbbox((0, 0), line, font=font)
            x = (1080 - (bbox[2] - bbox[0])) // 2

            # Shadow
            text_draw.text((x+3, y+3), line, font=font, fill=(0, 0, 0, 80))
            # Main text
            text_draw.text((x, y), line, font=font, fill=(255, 255, 255, 255))

            y += font_size + 20

        # Composite text onto main image
        img = Image.alpha_composite(img.convert('RGBA'), text_img).convert('RGB')

        # Add subtle vignette effect
        vignette = Image.new('RGBA', (1080, 1080), (0, 0, 0, 0))
        vignette_draw = ImageDraw.Draw(vignette)

        for i in range(200):
            opacity = int(i * 0.5)
            vignette_draw.rectangle(
                [i, i, 1080-i, 1080-i],
                outline=(0, 0, 0, opacity),
                width=2
            )

        vignette = vignette.filter(ImageFilter.GaussianBlur(radius=20))
        img = Image.alpha_composite(img.convert('RGBA'), vignette).convert('RGB')

        # Convert to bytes
        img_byte_arr = io.BytesIO()
        img.save(img_byte_arr, format='JPEG', quality=95, optimize=True)
        img_byte_arr.seek(0)

        return img_byte_arr.getvalue()