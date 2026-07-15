#!/usr/bin/env python3
"""Validate a Xiaohongshu Markdown archive and its incremental state."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive-dir", required=True, type=Path)
    args = parser.parse_args()
    archive = args.archive_dir.resolve()
    state = archive / ".xhs-archive"
    manifest_path = state / "manifest.json"
    errors: list[str] = []
    warnings: list[str] = []

    if not manifest_path.exists():
        print(json.dumps({"errors": ["manifest.json missing"]}, ensure_ascii=False, indent=2))
        return 1
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    post_ids = [item.get("post_id") for item in manifest if item.get("post_id")]
    duplicates = [post_id for post_id, count in Counter(post_ids).items() if count > 1]
    if duplicates:
        errors.append(f"duplicate post IDs: {duplicates}")

    ffprobe = shutil.which("ffprobe")
    markdown_count = 0
    video_count = 0
    transcript_count = 0
    for item in manifest:
        post_id = item.get("post_id", "unknown")
        if item.get("status") == "error":
            warnings.append(f"{post_id}: fetch error: {item.get('error', '')}")
            continue
        markdown_name = item.get("markdown")
        if not markdown_name:
            errors.append(f"{post_id}: markdown path missing")
            continue
        markdown = archive / markdown_name
        if not markdown.exists():
            errors.append(f"{post_id}: markdown file missing: {markdown_name}")
            continue
        markdown_count += 1
        text = markdown.read_text(encoding="utf-8")
        if not re.search(rf'^post_id: "{re.escape(post_id)}"$', text, re.MULTILINE):
            errors.append(f"{post_id}: frontmatter post_id mismatch")
        if not re.search(r'^source: "https://www\.xiaohongshu\.com/', text, re.MULTILINE):
            errors.append(f"{post_id}: source URL missing")

        video_name = item.get("video_file")
        if video_name:
            video_count += 1
            video = archive / video_name
            if not video.exists() or video.stat().st_size == 0:
                errors.append(f"{post_id}: video missing or empty: {video_name}")
            elif ffprobe:
                result = subprocess.run(
                    [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                    capture_output=True,
                    text=True,
                )
                if result.returncode != 0:
                    errors.append(f"{post_id}: ffprobe rejected video")

            transcript = state / "transcripts" / f"{post_id}.json"
            if transcript.exists():
                transcript_count += 1
                transcript_data = json.loads(transcript.read_text(encoding="utf-8"))
                if transcript_data.get("post_id") != post_id:
                    errors.append(f"{post_id}: transcript post_id mismatch")
                if "## 视频转录（Whisper）" not in text:
                    warnings.append(f"{post_id}: transcript exists but Markdown section is missing")
            else:
                warnings.append(f"{post_id}: video has no transcript JSON")

    summary = {
        "manifest_records": len(manifest),
        "markdown_files": markdown_count,
        "videos": video_count,
        "transcripts": transcript_count,
        "errors": errors,
        "warnings": warnings,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())

