#!/usr/bin/env python3
"""
Local runner script for Instagram automation
Run this directly to generate and post content without Firebase
"""

import argparse
import os
import sys
import time
from datetime import datetime
from pathlib import Path

# Add the functions directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "functions"))

# Import all services
from functions.services.perplexity_service import PerplexityService
from functions.services.image_service import ImageService
from functions.services.storage_service import StorageService
from functions.services.instagram_service import InstagramService
from functions.utils.database import Database
from functions.config import Config


class InstagramAutomationRunner:
    def __init__(self):
        """Initialize all services"""
        print("🚀 Initializing Instagram Automation Runner...")

        # Check for required environment variables
        self._check_config()

        # Initialize services
        try:
            print("📝 Initializing Perplexity service...")
            self.perplexity = PerplexityService()

            print("🎨 Initializing Image service...")
            self.image_service = ImageService()

            print("💾 Initializing Storage service...")
            self.storage = StorageService()

            print("📊 Initializing Database...")
            try:
                self.db = Database()
            except Exception as e:
                print(f"⚠️  Warning: Database initialization failed: {e}")
                print("   Workflow will continue without database functionality.")
                self.db = None

            print("📱 Initializing Instagram service...")
            self.instagram = InstagramService()

            print("✅ All services initialized successfully!\n")

        except Exception as e:
            print(f"❌ Error initializing services: {e}")
            sys.exit(1)

    def _check_config(self):
        """Check if required configuration is present"""
        required_vars = [
            ("PERPLEXITY_API_KEY", "Perplexity AI API key"),
            ("INSTAGRAM_USERNAME", "Instagram username"),
            ("INSTAGRAM_PASSWORD", "Instagram password"),
            ("GOOGLE_DRIVE_FOLDER_ID", "Google Drive folder ID"),
            ("GOOGLE_SERVICE_ACCOUNT_FILE", "Google service account file"),
        ]

        missing = []
        for var, description in required_vars:
            if not getattr(Config, var, None):
                missing.append(f"  - {var}: {description}")

        if missing:
            print("❌ Missing required configuration:")
            print("\n".join(missing))
            print("\n📝 Please add these to your .env file in the functions directory")
            sys.exit(1)

    def generate_content(self, theme=None):
        """Generate new content (caption and image)"""
        print("=" * 60)
        print("📝 GENERATING NEW CONTENT")
        print("=" * 60)

        try:
            recent_posts = []
            if self.db:
                try:
                    print("📚 Fetching recent posts for context...")
                    recent_posts = self.db.get_recent_posts(10)
                    print(f"  Found {len(recent_posts)} recent posts")
                except Exception as e:
                    print(f"⚠️  Warning: Could not fetch recent posts: {e}")
            else:
                print("ℹ️  Skipping fetching recent posts (database not available).")

            recent_captions = [post.get("caption", "") for post in recent_posts]

            # Generate caption
            print("\n🤖 Generating caption with Perplexity AI...")
            print(f"  Theme: {theme or Config.CONTENT_THEME}")

            caption_data = self.perplexity.generate_caption(
                theme=theme, previous_captions=recent_captions
            )

            print("✅ Caption generated successfully!")
            print(f"  Preview: {caption_data['caption'][:100]}...")
            print(f"  Hashtags: {', '.join(caption_data['hashtags'][:5])}")

            # Generate image
            print(
                f"\n🎨 Generating image with {Config.IMAGE_SERVICE or 'pollinations'}..."
            )
            print(f"  Prompt: {caption_data['image_prompt'][:100]}...")

            image_bytes = self.image_service.generate_image(
                caption_data["image_prompt"]
            )

            print("✅ Image generated successfully!")
            print(f"  Size: {len(image_bytes):,} bytes")

            # Save locally for preview
            preview_path = Path("preview_image.jpg")
            with open(preview_path, "wb") as f:
                f.write(image_bytes)
            print(f"  Preview saved to: {preview_path.absolute()}")

            return {
                "caption": caption_data["caption"],
                "image_bytes": image_bytes,
                "hashtags": caption_data["hashtags"],
                "image_prompt": caption_data["image_prompt"],
            }

        except Exception as e:
            print(f"\n❌ Error generating content: {e}")
            return None

    def save_content(self, content_data):
        """Save content to Google Drive and Firestore"""
        print("\n" + "=" * 60)
        print("💾 SAVING CONTENT")
        print("=" * 60)

        try:
            # Save to Google Drive
            print("☁️ Saving to Google Drive...")
            storage_data = {}
            try:
                storage_data = self.storage.save_content(
                    image_bytes=content_data["image_bytes"],
                    caption=content_data["caption"],
                    metadata={
                        "hashtags": content_data["hashtags"],
                        "image_prompt": content_data["image_prompt"],
                        "generation_date": datetime.now().isoformat(),
                    },
                )
                print("✅ Saved to Google Drive!")
                print(f"  Image URL: {storage_data.get('image_url', 'N/A')}")
            except Exception as e:
                print(f"⚠️  Warning: Failed to save to Google Drive: {e}")
                print("   Workflow will continue without Google Drive storage.")

            # Save to Firestore
            if self.db:
                try:
                    print("\n📊 Saving to Firestore database...")
                    post_id = self.db.save_post(
                        {
                            "caption": content_data["caption"],
                            "image_prompt": content_data["image_prompt"],
                            "hashtags": content_data["hashtags"],
                            "storage_data": storage_data,
                            "scheduled_for": "immediate",
                        }
                    )
                    print("✅ Saved to Firestore!")
                    print(f"  Post ID: {post_id}")
                    content_data["post_id"] = post_id
                except Exception as e:
                    print(f"⚠️  Warning: Failed to save post to database: {e}")
            else:
                print("\nℹ️  Skipping database save (database not available).")

            content_data["storage_data"] = storage_data

            return True

        except Exception as e:
            print(f"\n❌ Error saving content: {e}")
            return False

    def post_to_instagram(self, content_data):
        """Post content to Instagram"""
        print("\n" + "=" * 60)
        print("📱 POSTING TO INSTAGRAM")
        print("=" * 60)

        try:
            print("📸 Uploading to Instagram...")
            print(f"  Caption length: {len(content_data['caption'])} characters")
            print(f"  Hashtags: {len(content_data['hashtags'])}")

            result = self.instagram.post_content(
                image_bytes=content_data["image_bytes"], caption=content_data["caption"]
            )

            if result["success"]:
                print("✅ Posted successfully to Instagram!")
                print(f"  Media ID: {result.get('media_id', 'N/A')}")
                print(f"  URL: {result.get('url', 'N/A')}")

                # Update database
                if self.db and "post_id" in content_data:
                    try:
                        print("\n📊 Updating post status in database...")
                        self.db.update_post_status(content_data["post_id"], result)
                        print("✅ Database updated!")
                    except Exception as e:
                        print(
                            f"⚠️  Warning: Failed to update post status in database: {e}"
                        )

                return True
            else:
                print(f"❌ Failed to post: {result.get('error', 'Unknown error')}")
                return False

        except Exception as e:
            print(f"\n❌ Error posting to Instagram: {e}")
            return False

    def post_pending_content(self):
        """Post the oldest pending content"""
        print("=" * 60)
        print("📋 CHECKING FOR PENDING POSTS")
        print("=" * 60)

        if not self.db:
            print("ℹ️  Skipping pending post check (database not available).")
            return False

        try:
            pending_posts = self.db.get_pending_posts()

            if not pending_posts:
                print("ℹ️ No pending posts found")
                return False

            print(f"📝 Found {len(pending_posts)} pending posts")

            # Get the oldest post
            post = pending_posts[0]
            print(f"\n📌 Processing post: {post['id']}")
            print(f"  Created: {post.get('created_at', 'Unknown')}")

            # Download image from Drive
            print("\n☁️ Downloading image from Google Drive...")
            drive_service = self.storage.service
            image_content = (
                drive_service.files()
                .get_media(fileId=post["storage_data"]["image_id"])
                .execute()
            )

            print(f"✅ Image downloaded ({len(image_content):,} bytes)")

            # Post to Instagram
            result = self.instagram.post_content(
                image_bytes=image_content, caption=post["caption"]
            )

            if result["success"]:
                print("✅ Posted successfully to Instagram!")
                print(f"  URL: {result.get('url', 'N/A')}")

                # Update database
                self.db.update_post_status(post["id"], result)
                print("✅ Database updated!")
                return True
            else:
                print(f"❌ Failed to post: {result.get('error', 'Unknown error')}")
                return False

        except Exception as e:
            print(f"\n❌ Error posting pending content: {e}")
            return False

    def run_full_workflow(self, skip_posting=False):
        """Run the complete workflow"""
        print("\n" + "🎯" * 30)
        print(" RUNNING FULL INSTAGRAM AUTOMATION WORKFLOW")
        print("🎯" * 30 + "\n")

        start_time = time.time()

        # Step 1: Generate content
        content = self.generate_content()
        if not content:
            print("\n❌ Workflow stopped: Content generation failed")
            return False

        # Step 2: Save content
        if not self.save_content(content):
            print("\n❌ Workflow stopped: Failed to save content")
            return False

        # Step 3: Post to Instagram (optional)
        if not skip_posting:
            if not self.post_to_instagram(content):
                print("\n⚠️ Content saved but not posted to Instagram")
                print(
                    "  You can manually post it later using: python run_local.py --post-pending"
                )
        else:
            print("\n⏸️ Skipping Instagram posting (--skip-posting flag used)")
            print("  Content has been saved and can be posted later")

        # Summary
        elapsed_time = time.time() - start_time
        print("\n" + "=" * 60)
        print("✨ WORKFLOW COMPLETE!")
        print("=" * 60)
        print(f"⏱️ Total time: {elapsed_time:.2f} seconds")
        print("📁 Preview image: preview_image.jpg")

        return True


def main():
    parser = argparse.ArgumentParser(
        description="Run Instagram automation locally",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_local.py --generate          # Generate content only
  python run_local.py --post              # Generate and post content
  python run_local.py --post-pending      # Post oldest pending content
  python run_local.py --skip-posting      # Generate and save without posting
  python run_local.py --theme "nature"    # Generate with specific theme
        """,
    )

    parser.add_argument(
        "--generate", action="store_true", help="Generate new content only (no posting)"
    )

    parser.add_argument(
        "--post", action="store_true", help="Generate and post new content immediately"
    )

    parser.add_argument(
        "--post-pending", action="store_true", help="Post the oldest pending content"
    )

    parser.add_argument(
        "--skip-posting",
        action="store_true",
        help="Generate and save content without posting to Instagram",
    )

    parser.add_argument(
        "--theme", type=str, help="Specific theme for content generation"
    )

    args = parser.parse_args()

    # Default action if no flags provided
    if not any([args.generate, args.post, args.post_pending]):
        args.post = True  # Default to full workflow

    # Initialize runner
    runner = InstagramAutomationRunner()

    # Execute based on arguments
    if args.post_pending:
        runner.post_pending_content()
    elif args.generate:
        content = runner.generate_content(theme=args.theme)
        if content:
            runner.save_content(content)
            print("\n✅ Content generated and saved (not posted)")
    elif args.post:
        runner.run_full_workflow(skip_posting=args.skip_posting)

    print("\n👋 Done!")


if __name__ == "__main__":
    main()
