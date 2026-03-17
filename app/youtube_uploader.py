"""YouTube upload module using the YouTube Data API v3.

Handles OAuth2 authentication and video upload with metadata.
"""

import logging
from pathlib import Path

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from app.config import Config

logger = logging.getLogger("sleep_story")

_SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def upload_to_youtube(
    config: Config,
    video_path: Path,
    metadata: dict[str, str],
) -> str | None:
    """Upload a video to YouTube.

    Args:
        config: Application configuration.
        video_path: Path to the MP4 video file.
        metadata: Dict with 'title', 'description', 'tags' keys.

    Returns:
        The YouTube video ID on success, or None on failure.
    """
    if not config.enable_youtube_upload:
        logger.info("YouTube upload is disabled. Skipping.")
        return None

    if not config.youtube_client_secrets_file:
        logger.error("YOUTUBE_CLIENT_SECRETS_FILE is not configured.")
        return None

    try:
        credentials = _get_credentials(config)
        youtube = build("youtube", "v3", credentials=credentials)

        tags = [t.strip() for t in metadata.get("tags", "").split(",") if t.strip()]

        body = {
            "snippet": {
                "title": metadata.get("title", "Sleep Story"),
                "description": metadata.get("description", ""),
                "tags": tags,
                "categoryId": config.youtube_category_id,
            },
            "status": {
                "privacyStatus": config.youtube_privacy_status,
                "selfDeclaredMadeForKids": False,
            },
        }

        media = MediaFileUpload(
            str(video_path),
            mimetype="video/mp4",
            resumable=True,
            chunksize=10 * 1024 * 1024,  # 10 MB chunks
        )

        logger.info("Uploading video to YouTube: %s", metadata.get("title", ""))

        request = youtube.videos().insert(
            part="snippet,status",
            body=body,
            media_body=media,
        )

        response = None
        while response is None:
            status, response = request.next_chunk()
            if status:
                logger.info("Upload progress: %d%%", int(status.progress() * 100))

        video_id = response["id"]
        logger.info(
            "Upload complete! Video ID: %s — https://youtu.be/%s",
            video_id,
            video_id,
        )
        return video_id

    except Exception:
        logger.error("YouTube upload failed.", exc_info=True)
        return None


def _get_credentials(config: Config) -> Credentials:
    """Obtain YouTube API credentials via OAuth2.

    Uses a saved token file if available, otherwise initiates the OAuth flow.

    Args:
        config: Application configuration.

    Returns:
        Valid OAuth2 credentials.
    """
    token_path = Path(config.youtube_token_file) if config.youtube_token_file else None

    # Try loading existing token
    if token_path and token_path.exists():
        credentials = Credentials.from_authorized_user_file(str(token_path), _SCOPES)
        if credentials and credentials.valid:
            logger.info("Using saved YouTube credentials.")
            return credentials

    # Run OAuth flow
    secrets_path = Path(config.youtube_client_secrets_file)
    if not secrets_path.exists():
        raise FileNotFoundError(
            f"YouTube client secrets file not found: {secrets_path}"
        )

    flow = InstalledAppFlow.from_client_secrets_file(str(secrets_path), _SCOPES)
    credentials = flow.run_local_server(port=0)

    # Save token for future use
    if token_path:
        token_path.parent.mkdir(parents=True, exist_ok=True)
        token_path.write_text(credentials.to_json())
        logger.info("Saved YouTube credentials to %s", token_path)

    return credentials
