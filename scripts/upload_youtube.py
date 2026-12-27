#!/usr/bin/env python3
"""Reusable YouTube Data API v3 uploader for Donke Finance episodes.

Uploads MP4 (resumable), sets custom 16:9 thumbnail, attaches .srt captions,
and optionally adds the video to a playlist. Uses OAuth 2.0 refresh token
stored in environment variables:

  YOUTUBE_CLIENT_ID
  YOUTUBE_CLIENT_SECRET
  YOUTUBE_REFRESH_TOKEN
"""
import argparse
import json
import mimetypes
import os
import sys
from pathlib import Path

import requests

TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_VIDEO_URL = "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status"
THUMBNAIL_URL = "https://www.googleapis.com/upload/youtube/v3/thumbnails/set"
CAPTION_URL = "https://www.googleapis.com/upload/youtube/v3/captions?uploadType=multipart&part=snippet"
PLAYLIST_ITEM_URL = "https://www.googleapis.com/youtube/v3/playlistItems?part=snippet"
CHUNK_SIZE = 8 * 1024 * 1024  # 8 MB


def get_access_token() -> str:
    cid = os.environ.get("YOUTUBE_CLIENT_ID")
    csec = os.environ.get("YOUTUBE_CLIENT_SECRET")
    rtok = os.environ.get("YOUTUBE_REFRESH_TOKEN")
    missing = [k for k, v in [("YOUTUBE_CLIENT_ID", cid), ("YOUTUBE_CLIENT_SECRET", csec), ("YOUTUBE_REFRESH_TOKEN", rtok)] if not v]
    if missing:
        raise SystemExit(f"Missing environment variable(s): {', '.join(missing)}")
    r = requests.post(
        TOKEN_URL,
        data={
            "client_id": cid,
            "client_secret": csec,
            "refresh_token": rtok,
            "grant_type": "refresh_token",
        },
        timeout=30,
    )
    if not r.ok:
        raise SystemExit(f"Token refresh failed ({r.status_code}): {r.text}")
    return r.json()["access_token"]


def upload_video(token: str, video_path: Path, meta: dict) -> str:
    body = {
        "snippet": {
            "title": meta["title"],
            "description": meta["description"],
            "tags": meta.get("tags", []),
            "defaultLanguage": meta.get("defaultLanguage", "en"),
            "defaultAudioLanguage": meta.get("defaultAudioLanguage", meta.get("defaultLanguage", "en")),
        },
        "status": {
            "privacyStatus": meta.get("privacyStatus", "private"),
            "selfDeclaredMadeForKids": bool(meta.get("madeForKids", False)),
            "containsSyntheticMedia": bool(meta.get("containsSyntheticMedia", True)),
        },
    }
    if meta.get("categoryId"):
        body["snippet"]["categoryId"] = str(meta["categoryId"])
    if meta.get("publishAt") and body["status"]["privacyStatus"] == "private":
        body["status"]["publishAt"] = meta["publishAt"]

    size = video_path.stat().st_size
    init = requests.post(
        UPLOAD_VIDEO_URL,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(size),
            "X-Upload-Content-Type": "video/mp4",
        },
        json=body,
        timeout=60,
    )
    if not init.ok:
        raise SystemExit(f"Video upload init failed ({init.status_code}): {init.text}")
    session_url = init.headers["Location"]

    sent = 0
    with video_path.open("rb") as f:
        while sent < size:
            chunk = f.read(CHUNK_SIZE)
            end = sent + len(chunk) - 1
            r = requests.put(
                session_url,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "video/mp4",
                    "Content-Length": str(len(chunk)),
                    "Content-Range": f"bytes {sent}-{end}/{size}",
                },
                data=chunk,
                timeout=300,
            )
            sent += len(chunk)
            pct = (sent / size) * 100
            print(f"  Upload progress: {sent / 1e6:.1f} / {size / 1e6:.1f} MB ({pct:.0f}%)", flush=True)
            if r.status_code in (200, 201):
                vid = r.json()["id"]
                print(f"Uploaded video ID: {vid} -> https://youtu.be/{vid}")
                return vid
            if r.status_code != 308:
                raise SystemExit(f"Chunk upload failed ({r.status_code}): {r.text}")
    raise SystemExit("Upload finished without receiving video ID")


def set_thumbnail(token: str, video_id: str, thumb_path: Path):
    if thumb_path.stat().st_size > 2 * 1024 * 1024:
        print(f"WARN: Thumbnail exceeds 2 MB YouTube limit ({thumb_path.stat().st_size} bytes)")
    mime = mimetypes.guess_type(str(thumb_path))[0] or "image/jpeg"
    r = requests.post(
        THUMBNAIL_URL,
        params={"videoId": video_id, "uploadType": "media"},
        headers={"Authorization": f"Bearer {token}", "Content-Type": mime},
        data=thumb_path.read_bytes(),
        timeout=60,
    )
    if not r.ok:
        raise SystemExit(f"Thumbnail upload failed ({r.status_code}): {r.text}")
    print(f"Thumbnail set from {thumb_path.name}")


def upload_captions(token: str, video_id: str, srt_path: Path, lang: str = "en", name: str = "English"):
    meta = json.dumps({
        "snippet": {"videoId": video_id, "language": lang, "name": name, "isDraft": False}
    })
    boundary = "===donke_srt_boundary==="
    body = (
        f"--{boundary}\r\n"
        "Content-Type: application/json; charset=UTF-8\r\n\r\n"
        f"{meta}\r\n"
        f"--{boundary}\r\n"
        "Content-Type: application/x-subrip\r\n\r\n"
    ).encode("utf-8") + srt_path.read_bytes() + f"\r\n--{boundary}--\r\n".encode("utf-8")
    r = requests.post(
        CAPTION_URL,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": f'multipart/related; boundary="{boundary}"',
        },
        data=body,
        timeout=60,
    )
    if not r.ok:
        raise SystemExit(f"Caption upload failed ({r.status_code}): {r.text}")
    print(f"Captions uploaded from {srt_path.name} ({lang})")


def add_to_playlist(token: str, video_id: str, playlist_id: str):
    r = requests.post(
        PLAYLIST_ITEM_URL,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={
            "snippet": {
                "playlistId": playlist_id,
                "resourceId": {"kind": "youtube#video", "videoId": video_id},
            }
        },
        timeout=30,
    )
    if not r.ok:
        raise SystemExit(f"Playlist insert failed ({r.status_code}): {r.text}")
    print(f"Added {video_id} to playlist {playlist_id}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True, type=Path)
    ap.add_argument("--metadata", required=True, type=Path)
    ap.add_argument("--thumbnail", type=Path)
    ap.add_argument("--captions", type=Path)
    ap.add_argument("--playlist-id", default="")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    meta = json.loads(args.metadata.read_text(encoding="utf-8"))
    tags = meta.get("tags", [])
    total_tag_chars = len(",".join(f'"{t}"' if " " in t else t for t in tags))
    if total_tag_chars > 500:
        raise SystemExit(f"Tags exceed YouTube 500-char limit ({total_tag_chars} chars including quotes)")
    if not args.video.is_file():
        raise SystemExit(f"Video not found: {args.video}")

    playlist_id = args.playlist_id or meta.get("playlistId", "")
    print(f"Title: {meta['title']}")
    print(f"Privacy: {meta.get('privacyStatus', 'private')} | Tags: {total_tag_chars}/500 chars | Video: {args.video.stat().st_size / 1e6:.1f} MB")
    if args.dry_run:
        print("Dry run OK — no API calls made.")
        return

    token = get_access_token()
    video_id = upload_video(token, args.video, meta)
    if args.thumbnail and args.thumbnail.is_file():
        set_thumbnail(token, video_id, args.thumbnail)
    if args.captions and args.captions.is_file():
        upload_captions(token, video_id, args.captions, lang=meta.get("defaultLanguage", "en"))
    if playlist_id:
        add_to_playlist(token, video_id, playlist_id)
    print(f"\nDone! Review in YouTube Studio: https://studio.youtube.com/video/{video_id}/edit")


if __name__ == "__main__":
    main()
