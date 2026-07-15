# Workflow reference

## Contents

1. Archive layout
2. Favorite discovery
3. Authentication
4. HTTP extraction
5. Browser fallback
6. Incremental behavior
7. Failure handling

## 1. Archive layout

Use this default layout inside the user-selected archive directory:

```text
<archive>/
├── <date> <short-title> <post-id-suffix>.md
├── media/
│   ├── <post-id>.mp4
│   └── <post-id>/01.jpg
└── .xhs-archive/
    ├── manifest.json
    └── transcripts/<post-id>.json
```

Keep authentication and model caches outside the archive or Git-ignored.

## 2. Favorite discovery

Use the Browser skill and read its `SKILL.md` before browser actions.

1. Open `https://www.xiaohongshu.com/user/profile/<user-id>?tab=fav&subTab=note` in the user's logged-in browser.
2. Extract visible favorite-card anchors in one bounded DOM evaluation. Record only card URL and visible title; exclude author-profile URLs.
3. Scroll in moderate increments. After each load, merge by the 24-character post ID.
4. For incremental sync, stop after several rounds containing only known IDs, provided the list is newest-first.
5. For a topic filter, use titles only to build candidates. Open ambiguous candidates and classify using caption, tags, and visible content.
6. Record the number of favorites the page claims and the number actually loaded. Xiaohongshu may cap web loading.

Do not loop over broad locators with per-element browser calls. Prefer one bounded `evaluate` or DOM snapshot per batch.

## 3. Authentication

Preferred batch input is a user-created Cookie JSON array with `name` and `value` fields. The user may export it from their own logged-in browser. Codex must not inspect browser Cookie stores.

- Accept the file path from the user.
- Check only structure and count; never print values.
- Set file mode to `600`.
- Add the exact Cookie filename to `.gitignore`.
- Use the Cookie only in requests to `xiaohongshu.com` or its media CDN.
- Keep normal TLS certificate verification enabled.

If cookies expire, return the affected post IDs and ask the user to refresh the Cookie file.

## 4. HTTP extraction

For each post URL:

1. Extract the 24-character post ID and preserve `xsec_token`.
2. Send a browser-like request with the Cookie header and User-Agent.
3. Parse the balanced object assigned to `window.__INITIAL_STATE__`.
4. Read `note.noteDetailMap[post_id].note`.
5. Extract title, description, type, publication time, author, tags, images, interactions, IP location, and video metadata.
6. For video, choose the first `masterUrl` by codec priority `h264`, then `h265`, then `av1`.
7. Download media with `Referer: https://www.xiaohongshu.com/`.

Run in small resumable batches and delay between requests. Persist the manifest after every post.

## 5. Browser fallback

If Cookie HTTP extraction is unavailable:

1. Navigate to the exact post in the logged-in browser.
2. Detect video-player structure from the visible DOM.
3. Start playback only when needed to load the media resource.
4. List `pageAssets`; bundle only the observed video asset.
5. Use downloaded media with FFmpeg and Whisper.

Do not navigate directly to signed asset URLs merely to fetch them. Use the browser's media bundling capability.

## 6. Incremental behavior

- Manifest identity is `post_id`.
- Skip records already marked `archived` unless `--refresh` is explicitly requested.
- Preserve the existing Markdown filename from the manifest.
- Do not remove notes when the user unfavorites a post unless explicitly asked.
- New topic criteria may add notes from older favorites; do not assume newest-only discovery is sufficient for a brand-new filter.
- Append one transcript section idempotently; update that section instead of duplicating it.

## 7. Failure handling

- **No initial state:** Cookie expired, access denied, or page changed. Keep the record as `error` with the exact post ID.
- **Video file invalid:** retry another stream variant or browser `pageAssets`; validate with `ffprobe`.
- **Whisper repeated noise:** classify as no reliable speech when output is a repeated short unit, stock subtitle credit, or unrelated soundtrack lyric.
- **Missing page:** keep source URL and mark unavailable; do not silently drop it.
- **Browser list cap:** report loaded versus claimed totals and preserve the cursor/last known IDs for the next run.

