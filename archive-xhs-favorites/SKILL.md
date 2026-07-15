---
name: archive-xhs-favorites
description: Incrementally discover, filter, archive, and update Xiaohongshu favorites as one Markdown file per post, supporting any topic and image, text, or video posts; Cookie-authenticated HTTP extraction; logged-in browser fallback; FFmpeg audio extraction; MLX Whisper transcription; deduplication; resumable state; and archive QA. Use when Codex needs to collect, sync, export, or organize Xiaohongshu favorites/bookmarks, add newly saved posts to an existing Markdown archive, download saved media, or transcribe and merge speech from Xiaohongshu videos.
---

# Archive Xiaohongshu Favorites

Archive favorites incrementally and preserve one source-backed Markdown file per post. Keep the workflow topic-agnostic; derive the theme and inclusion criteria from the user's request.

## Choose the run mode

- **New archive:** choose an archive directory, define the theme, then discover and fetch matching favorites.
- **Incremental sync:** reuse the existing archive and manifest; stop discovery after reaching already-known post IDs when the ordering is newest-first.
- **Provided links:** skip browser discovery and process the supplied URLs directly.
- **No Cookie file:** use the logged-in browser for discovery and the `pageAssets` capability for media. Never inspect browser cookies or local storage.
- **Cookie file available:** prefer the bundled HTTP workflow for reliable batch extraction. Keep TLS verification enabled.

Read [references/workflow.md](references/workflow.md) before browser discovery, authentication setup, or fallback media export. Read [references/markdown-schema.md](references/markdown-schema.md) before creating or merging notes.

## Core workflow

1. Determine the archive directory, topic criteria, and whether the user wants all favorites or a filtered subset. Reuse an existing archive when present.
2. Discover favorite cards from the logged-in Xiaohongshu favorites page. Collect post URL, title, and post ID in bounded batches; compare IDs against the archive manifest and existing Markdown.
3. Save candidate URLs as JSONL, one object per line: `{"url":"...","title":"..."}`. Filter by title, caption, tags, locations, and opened post content; do not classify solely from one keyword when ambiguity matters.
4. With a user-provided Cookie JSON file, run:

   ```bash
   python scripts/fetch_posts.py \
     --input candidates.jsonl \
     --archive-dir <archive-dir> \
     --cookies <cookies.json> \
     --download-videos
   ```

   Add `--download-images` only when the user wants local image copies. Use `--start` and `--limit` for short resumable batches.
5. If videos exist, confirm `ffmpeg` and `mlx-whisper` availability. Prefer a project-local virtual environment. Run `scripts/transcribe_videos.py` with the archive directory. The default model is `mlx-community/whisper-large-v3-turbo`.
6. Review transcript JSON before merging. Remove music lyrics, repeated-tail hallucinations, filler, and unreliable proper nouns. Structure useful narration into routes, places, prices, recommendations, and caveats. For music-only videos, record that no reliable travel/content narration was detected.
7. Append or update a single `## 视频转录（Whisper）` section in each corresponding Markdown. Preserve the original caption, source URL, and user-written material.
8. Run `scripts/validate_archive.py --archive-dir <archive-dir>`. Report totals, failures, inaccessible favorites, website loading caps, and local disk usage.

## Safety and quality rules

- Treat Cookie files as sensitive: accept only a path supplied by the user, set permissions to `600`, exclude them from Git, and never print values.
- Never export or inspect browser cookies yourself. Never copy Cookie values into Markdown, logs, commands, or chat.
- Keep one Markdown file per post and deduplicate by 24-character post ID, not title.
- Write state after every post so interrupted batches resume safely.
- Keep signed media URLs out of durable notes; link the original post or a downloaded local media file.
- Do not reproduce song lyrics. Mark soundtrack-only results as having no useful narration.
- Verify every downloaded video with `ffprobe` before transcription.
- Prefer `apply_patch` for Markdown edits. Do not overwrite unrelated user edits.
- If Xiaohongshu exposes only part of the favorites list, state the observed count and limitation; never claim full coverage without evidence.

## Bundled resources

- `scripts/fetch_posts.py`: parse post state, create notes, download optional media, and maintain an incremental manifest.
- `scripts/transcribe_videos.py`: extract 16 kHz mono audio, run MLX Whisper, and save raw/clean transcript JSON.
- `scripts/validate_archive.py`: validate manifest, Markdown, media, transcript, and duplicate-ID consistency.
- `references/workflow.md`: discovery, authentication, HTTP parsing, browser fallback, and incremental behavior.
- `references/markdown-schema.md`: note schema and transcript-merging rules.

