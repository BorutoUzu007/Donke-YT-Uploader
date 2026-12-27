# YouTube Data API v3 — OAuth 2.0 Setup (Reusable Refresh Token)

One-time setup (~5 minutes) so `scripts/upload_youtube.py` can upload videos, custom thumbnails, `.srt` captions, and playlist entries automatically for every episode.

## 1. Enable YouTube Data API v3
1. Open [Google Cloud Console](https://console.cloud.google.com/) and select/create a project.
2. Go to **APIs & Services → Library** → search **YouTube Data API v3** → click **Enable**.

## 2. Configure Branding & Publish App (prevents 7-day token expiry)
1. Go to **Google Auth Platform → Branding**.
2. Fill in:
   - **App name:** `Donke Finance Uploader`
   - **User support email:** your Gmail
   - **Application home page:** your YouTube channel URL (e.g. `https://www.youtube.com/@YourHandle`) or this repo URL
   - **Application privacy policy link:** raw or GitHub URL to `Privacy.md` in this repository
   - **Developer contact email:** your Gmail
3. Click **Save**.
4. Go to **Google Auth Platform → Audience** → click **Publish app** (External Production mode).
   - You do **not** need to submit for Google verification for personal single-user use.
   - Note: unaudited apps keep API uploads locked to **Private** until you review and click Publish in YouTube Studio.

## 3. Create OAuth 2.0 Client ID
1. Go to **Google Auth Platform → Clients → Create client** (or **Credentials → Create Credentials → OAuth client ID**).
2. Type: **Web application**.
3. **Authorized redirect URIs:**
   ```text
   https://developers.google.com/oauthplayground
   ```
4. Save and copy your **Client ID** and **Client Secret**.

## 4. Generate a Refresh Token via OAuth 2.0 Playground
1. Open [OAuth 2.0 Playground](https://developers.google.com/oauthplayground).
2. Click the **⚙️ gear icon** → check **Use your own OAuth credentials** → paste your **Client ID** and **Client Secret**.
3. Under **Step 1**, paste both scopes (space-separated) and click **Authorize APIs**:
   ```text
   https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.force-ssl
   ```
4. Sign in with the Google account owning your YouTube channel (click **Continue** past the "unverified app" warning).
5. Under **Step 2**, click **Exchange authorization code for tokens**.
6. Copy the **Refresh token** (`1//...`).

## 5. Store Credentials Securely (never commit!)
```bash
export YOUTUBE_CLIENT_ID="your-client-id.apps.googleusercontent.com"
export YOUTUBE_CLIENT_SECRET="GOCSPX-..."
export YOUTUBE_REFRESH_TOKEN="1//..."
```

## API Quota Reference
- `videos.insert` (resumable MP4 upload): **1,600 units**
- `captions.insert` (`.srt` track): **400 units**
- `thumbnails.set` (16:9 JPG/PNG ≤ 2 MB): **50 units**
- `playlistItems.insert` (optional): **50 units**
- **Total per episode:** ~**2,100** of the default **10,000 units/day** free quota.

> Custom thumbnails require a phone-verified YouTube channel.
