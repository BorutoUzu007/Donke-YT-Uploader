# Prompt 05 — YouTube Title, Description, Chapters, Tags & Pinned Comment

Use after `scripts/align_audio.py` generates `timeline.json` so every chapter timestamp matches the rendered MP4 to the exact second.

```text
Create a complete YouTube upload pack for Donke Finance Episode [NUMBER]: "[TOPIC]".

Use these exact verified timestamps from timeline.json:
<paste mm:ss segment list from timeline.json>

Deliver:
1. **5 Title options** ranked for CTR (curiosity gap + concrete number/proof + keyword, under 70 chars when possible).
2. **Description** including:
   - Punchy 2-sentence hook matching the cold open
   - Short episode summary
   - Exact `⏱️ CHAPTERS` list starting at `0:00`
   - 3 concise actionable takeaways (`📌 Donke's 3 Lazy Rules`)
   - Next episode teaser + subscribe CTA
   - Comment question matching the video's end card
   - Short educational / non-financial-advice disclaimer
   - Top 3 hashtags at the bottom
3. **Tags** as a single comma-separated string safely under **500 characters** total.
4. **Pinned comment** designed to spark replies within the first hour.
5. Also output a `metadata.json` matching `scripts/upload_youtube.py`:
   {
     "title": "...",
     "description": "...",
     "tags": ["..."],
     "categoryId": "27",
     "defaultLanguage": "en",
     "privacyStatus": "private",
     "madeForKids": false,
     "containsSyntheticMedia": true,
     "playlistId": ""
   }
```
