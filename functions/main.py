from firebase_functions import scheduler_fn, https_fn, options
from firebase_admin import initialize_app
from datetime import datetime
import json

from functions.services.perplexity_service import PerplexityService
from functions.services.image_service import ImageService
from functions.services.storage_service import StorageService
from functions.services.instagram_service import InstagramService
from functions.utils.database import Database

# Initialize Firebase Admin
initialize_app()

@scheduler_fn.on_schedule(
    schedule="0 10 * * 1",  # Every Monday at 10 AM
    timezone=scheduler_fn.Timezone("America/New_York"),
    memory=options.MemoryOption.GB_1,
    timeout_sec=540
)
def generate_weekly_content(req: scheduler_fn.ScheduledEvent) -> None:
    """
    Scheduled function to generate Instagram content weekly
    """

    try:
        # Initialize services
        perplexity = PerplexityService()
        image_service = ImageService()
        storage = StorageService()
        db = Database()

        # Get recent captions to avoid repetition
        recent_posts = db.get_recent_posts(10)
        recent_captions = [post.get('caption', '') for post in recent_posts]

        # Generate new caption
        caption_data = perplexity.generate_caption(
            previous_captions=recent_captions
        )

        # Generate image
        image_bytes = image_service.generate_image(
            caption_data['image_prompt']
        )

        # Save to Google Drive
        storage_data = storage.save_content(
            image_bytes=image_bytes,
            caption=caption_data['caption'],
            metadata={
                'hashtags': caption_data['hashtags'],
                'image_prompt': caption_data['image_prompt'],
                'generation_date': datetime.now().isoformat()
            }
        )

        # Save to Firestore
        post_id = db.save_post({
            'caption': caption_data['caption'],
            'image_prompt': caption_data['image_prompt'],
            'hashtags': caption_data['hashtags'],
            'storage_data': storage_data,
            'scheduled_for': 'immediate'
        })

        print(f"Content generated successfully. Post ID: {post_id}")

        # Optionally auto-post immediately
        settings = db.get_settings()
        if settings.get('auto_post', False):
            post_to_instagram(post_id)

    except Exception as e:
        print(f"Error in content generation: {str(e)}")
        raise

@scheduler_fn.on_schedule(
    schedule="0 18 * * *",  # Every day at 6 PM
    timezone=scheduler_fn.Timezone("America/New_York"),
    memory=options.MemoryOption.MB_512,
    timeout_sec=300
)
def post_scheduled_content(req: scheduler_fn.ScheduledEvent) -> None:
    """
    Check for pending posts and publish them
    """

    try:
        db = Database()
        instagram = InstagramService()
        storage = StorageService()

        # Get pending posts
        pending_posts = db.get_pending_posts()

        if pending_posts:
            # Post the oldest pending post
            post = pending_posts[0]

            # Download image from Drive
            drive_service = storage.service
            image_content = drive_service.files().get_media(
                fileId=post['storage_data']['image_id']
            ).execute()

            # Post to Instagram
            result = instagram.post_content(
                image_bytes=image_content,
                caption=post['caption']
            )

            # Update database
            db.update_post_status(post['id'], result)

            print(f"Posted to Instagram: {result}")

    except Exception as e:
        print(f"Error posting content: {str(e)}")
        raise

@https_fn.on_request(
    cors=options.CorsOptions(
        cors_origins="*",
        cors_methods=["GET", "POST"]
    )
)
def manual_generate(req: https_fn.Request) -> https_fn.Response:
    """
    Manually trigger content generation via HTTP
    """

    try:
        # Reuse the logic from scheduled function
        generate_weekly_content(None)

        return https_fn.Response(
            json.dumps({
                'success': True,
                'message': 'Content generated successfully'
            }),
            status=200,
            headers={'Content-Type': 'application/json'}
        )

    except Exception as e:
        return https_fn.Response(
            json.dumps({
                'success': False,
                'error': str(e)
            }),
            status=500,
            headers={'Content-Type': 'application/json'}
        )

@https_fn.on_request(
    cors=options.CorsOptions(
        cors_origins="*",
        cors_methods=["GET", "POST"]
    )
)
def manual_post(req: https_fn.Request) -> https_fn.Response:
    """
    Manually trigger posting via HTTP
    """

    try:
        post_id = req.get_json().get('post_id') if req.method == 'POST' else None

        if post_id:
            post_to_instagram(post_id)
        else:
            post_scheduled_content(None)

        return https_fn.Response(
            json.dumps({
                'success': True,
                'message': 'Content posted successfully'
            }),
            status=200,
            headers={'Content-Type': 'application/json'}
        )

    except Exception as e:
        return https_fn.Response(
            json.dumps({
                'success': False,
                'error': str(e)
            }),
            status=500,
            headers={'Content-Type': 'application/json'}
        )

def post_to_instagram(post_id: str):
    """Helper function to post specific content to Instagram"""

    db = Database()
    instagram = InstagramService()
    storage = StorageService()

    # Get post data
    post_doc = db.posts_collection.document(post_id).get()

    if not post_doc.exists:
        raise ValueError(f"Post {post_id} not found")

    post = post_doc.to_dict()

    # Download image from Drive
    drive_service = storage.service
    image_content = drive_service.files().get_media(
        fileId=post['storage_data']['image_id']
    ).execute()

    # Post to Instagram
    result = instagram.post_content(
        image_bytes=image_content,
        caption=post['caption']
    )

    # Update database
    db.update_post_status(post_id, result)

    return result

if __name__ == "__main__":
    # For local testing
    print("Firebase Functions loaded successfully")
