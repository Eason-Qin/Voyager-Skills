#!/usr/bin/env python3
"""Transcribe downloaded Xiaohongshu videos with MLX Whisper."""

from __future__ import annotations

import argparse
from collections import Counter
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any


DEFAULT_MODEL = "mlx-community/whisper-large-v3-turbo"


def clean_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    if re.search(
        r"优优独播剧场|YoYo Television Series Exclusive|字幕志愿者|\bbwd\d*\b",
        text,
        flags=re.IGNORECASE,
    ):
        return ""
    if re.fullmatch(
        r"(?:字幕志愿者\s*)?(?:杨茜茜|李宗盛)|作词\s*作曲\s*李宗盛|感谢观看[。！!]?",
        text,
    ):
        return ""
    previous = None
    while previous != text:
        previous = text
        text = re.sub(r"(.{1,12}?)(?:\1){5,}\s*$", "", text).strip()
    compact = re.sub(r"\s+", "", text)
    if len(compact) >= 40:
        for unit_length in range(1, min(20, len(compact) // 6) + 1):
            unit = compact[:unit_length]
            rebuilt = (unit * ((len(compact) // unit_length) + 1))[: len(compact)]
            if rebuilt == compact:
                return ""
        if not re.search(r"[\u3400-\u9fff]", compact) and len(set(compact)) <= 6:
            return ""
    sentences = re.split(r"(?<=[。！？!?])\s*", text)
    cleaned: list[str] = []
    for sentence in sentences:
        sentence = sentence.strip()
        if sentence and (not cleaned or sentence != cleaned[-1]):
            cleaned.append(sentence)
    return "\n\n".join(cleaned)


def looks_like_repetitive_lyrics(segments: list[dict[str, Any]]) -> bool:
    """Conservatively reject short, highly repetitive song-like segments."""
    normalized = [
        re.sub(r"[^0-9a-z\u3400-\u9fff]+", "", str(segment.get("text", "")).lower())
        for segment in segments
    ]
    normalized = [text for text in normalized if text]
    if len(normalized) < 4:
        return False
    counts = Counter(normalized)
    unique_ratio = len(counts) / len(normalized)
    short_ratio = sum(len(text) <= 40 for text in normalized) / len(normalized)
    return max(counts.values()) >= 2 and unique_ratio <= 0.75 and short_ratio >= 0.75


def prepare_transcript(
    raw_text: str, segments: list[dict[str, Any]]
) -> tuple[str, str | None]:
    cleaned = clean_text(raw_text)
    if raw_text.strip() and not cleaned:
        return "", "no-useful-narration"
    if cleaned and looks_like_repetitive_lyrics(segments):
        return "", "repetitive-song-lyrics"
    return cleaned, None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive-dir", required=True, type=Path)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument(
        "--model-cache",
        type=Path,
        help="Optional Hugging Face cache directory; defaults to <archive>/.xhs-archive/model-cache.",
    )
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    archive = args.archive_dir.resolve()
    state_dir = archive / ".xhs-archive"
    manifest_path = state_dir / "manifest.json"
    transcript_dir = state_dir / "transcripts"
    transcript_dir.mkdir(parents=True, exist_ok=True)
    model_cache = args.model_cache or (state_dir / "model-cache")
    os.environ.setdefault("HF_HOME", str(model_cache.resolve()))

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    videos = [item for item in manifest if item.get("video_file")]
    videos = videos[args.start :]
    if args.limit is not None:
        videos = videos[: args.limit]

    for index, item in enumerate(videos, start=1):
        output = transcript_dir / f"{item['post_id']}.json"
        if output.exists() and not args.force:
            cached = json.loads(output.read_text(encoding="utf-8"))
            cached_segments = cached.get("segments", [])
            cached_clean, discard_reason = prepare_transcript(
                cached.get("text_raw", ""), cached_segments
            )
            cached["text_clean"] = cached_clean
            cached["speech_status"] = (
                "transcribed" if cached_clean else "no-intelligible-speech"
            )
            if discard_reason:
                cached["text_raw"] = ""
                for segment in cached_segments:
                    segment["text"] = ""
                cached["discarded_reason"] = discard_reason
            output.write_text(json.dumps(cached, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"[{index}/{len(videos)}] cached: {item['title']}", flush=True)
            continue

        video = archive / item["video_file"]
        print(f"[{index}/{len(videos)}] transcribing: {item['title']}", flush=True)
        import mlx_whisper

        with tempfile.TemporaryDirectory(prefix="xhs-whisper-") as temp_dir:
            wav = Path(temp_dir) / "audio.wav"
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-i",
                    str(video),
                    "-vn",
                    "-acodec",
                    "pcm_s16le",
                    "-ar",
                    "16000",
                    "-ac",
                    "1",
                    str(wav),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            result: dict[str, Any] = mlx_whisper.transcribe(
                str(wav), path_or_hf_repo=args.model, language="zh", verbose=False
            )

        raw_text = str(result.get("text", "")).strip()
        result_segments = list(result.get("segments", []))
        cleaned, discard_reason = prepare_transcript(raw_text, result_segments)
        keep_text = discard_reason is None
        payload = {
            "post_id": item["post_id"],
            "title": item["title"],
            "markdown": item["markdown"],
            "video_file": item["video_file"],
            "model": args.model,
            "language": result.get("language", "zh"),
            "speech_status": "transcribed" if cleaned else "no-intelligible-speech",
            "text_raw": raw_text if keep_text else "",
            "text_clean": cleaned,
            "segments": [
                {
                    "start": segment.get("start"),
                    "end": segment.get("end"),
                    "text": str(segment.get("text", "")).strip() if keep_text else "",
                    "avg_logprob": segment.get("avg_logprob"),
                    "no_speech_prob": segment.get("no_speech_prob"),
                }
                for segment in result_segments
            ],
        }
        if discard_reason:
            payload["discarded_reason"] = discard_reason
        output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Completed: {len(videos)} transcript records")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
