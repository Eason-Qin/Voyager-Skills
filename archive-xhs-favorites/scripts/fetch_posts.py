#!/usr/bin/env python3
"""Fetch Xiaohongshu posts into an incremental Markdown archive."""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def load_cookie_header(path: Path) -> str:
    cookies = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(cookies, list) or not cookies:
        raise ValueError("Cookie file must contain a non-empty JSON array")
    pairs = [
        f"{item['name']}={item['value']}"
        for item in cookies
        if isinstance(item, dict) and item.get("name") and item.get("value") is not None
    ]
    if not pairs:
        raise ValueError("Cookie file contains no usable name/value pairs")
    return "; ".join(pairs)


def request_bytes(url: str, cookie: str, referer: str | None = None) -> bytes:
    headers = {"User-Agent": USER_AGENT, "Cookie": cookie}
    if referer:
        headers["Referer"] = referer
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def extract_initial_state(html: str) -> dict[str, Any]:
    marker = "window.__INITIAL_STATE__"
    marker_index = html.find(marker)
    if marker_index < 0:
        raise ValueError("window.__INITIAL_STATE__ not found; Cookie may be expired")
    start = html.find("{", marker_index + len(marker))
    if start < 0:
        raise ValueError("initial-state object start not found")
    depth = 0
    in_string = False
    escaped = False
    for index in range(start, len(html)):
        char = html[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return json.loads(html[start : index + 1].replace("undefined", "null"))
    raise ValueError("initial-state object end not found")


def post_id_from_url(url: str) -> str:
    match = re.search(r"/([0-9a-f]{24})(?:\?|$)", url)
    if not match:
        raise ValueError(f"No 24-character post ID in URL: {url}")
    return match.group(1)


def find_note(state: dict[str, Any], post_id: str) -> dict[str, Any]:
    detail_map = state.get("note", {}).get("noteDetailMap", {})
    if not isinstance(detail_map, dict):
        raise ValueError("noteDetailMap missing")
    direct = detail_map.get(post_id)
    if isinstance(direct, dict) and isinstance(direct.get("note"), dict):
        return direct["note"]
    for value in detail_map.values():
        if isinstance(value, dict) and isinstance(value.get("note"), dict):
            note = value["note"]
            if str(note.get("noteId", "")) == post_id:
                return note
    raise ValueError(f"Post {post_id} absent from initial state")


def select_video_url(note: dict[str, Any]) -> tuple[str, str]:
    stream = note.get("video", {}).get("media", {}).get("stream", {})
    if not isinstance(stream, dict):
        raise ValueError("video stream map missing")
    for codec in ("h264", "h265", "av1"):
        variants = stream.get(codec) or []
        if not isinstance(variants, list):
            continue
        for variant in variants:
            if not isinstance(variant, dict):
                continue
            url = variant.get("masterUrl") or variant.get("backupUrls")
            if isinstance(url, list):
                url = url[0] if url else None
            if isinstance(url, str) and url:
                return codec, url
    raise ValueError("no downloadable video stream found")


def load_candidates(path: Path) -> list[dict[str, str]]:
    candidates: list[dict[str, str]] = []
    seen: set[str] = set()
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        item = json.loads(line) if line.startswith("{") else {"url": line}
        url = str(item.get("url", "")).strip()
        post_id = post_id_from_url(url)
        if post_id in seen:
            continue
        seen.add(post_id)
        candidates.append({"url": url, "title": str(item.get("title", "")), "post_id": post_id})
    return candidates


def safe_filename(value: str, limit: int = 54) -> str:
    value = re.sub(r'[\\/:*?"<>|#\n\r]+', "-", value)
    value = re.sub(r"\s+", " ", value).strip(" .-")
    return (value or "untitled")[:limit].rstrip(" .-")


def yaml_string(value: Any) -> str:
    return str(value or "").replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")


def published_date(note: dict[str, Any]) -> str:
    stamp = note.get("time") or note.get("lastUpdateTime")
    if isinstance(stamp, (int, float)):
        seconds = stamp / 1000 if stamp > 10_000_000_000 else stamp
        return datetime.fromtimestamp(seconds, tz=timezone.utc).date().isoformat()
    return ""


def image_urls(note: dict[str, Any]) -> list[str]:
    urls: list[str] = []
    for image in note.get("imageList", []) or []:
        if not isinstance(image, dict):
            continue
        url = image.get("urlDefault") or image.get("urlPre")
        if isinstance(url, str) and url:
            urls.append(url)
    return urls


def tag_names(note: dict[str, Any]) -> list[str]:
    names: list[str] = []
    for tag in note.get("tagList", []) or []:
        if isinstance(tag, dict):
            name = tag.get("name")
            if isinstance(name, str) and name:
                names.append(name)
    return names


def write_note(path: Path, record: dict[str, Any], local_images: list[str]) -> None:
    if path.exists():
        return
    title = record["title"]
    lines = [
        "---",
        f'title: "{yaml_string(title)}"',
        f'author: "{yaml_string(record["author"])}"',
        f'post_id: "{record["post_id"]}"',
        f'source: "{yaml_string(record["source"])}"',
        f'type: "{yaml_string(record["type"])}"',
        f'published_at: "{record["published_at"]}"',
        f'collected_at: "{record["collected_at"]}"',
        "---",
        "",
        f"# {title}",
        "",
        f'- 作者：{record["author"] or "未读取"}',
        f'- 原帖链接：[打开原帖]({record["source"]})',
        "",
        "## 帖子内容",
        "",
        record["description"] or "（未读取到文字正文，请查看原帖媒体。）",
        "",
    ]
    images = local_images or record["image_urls"]
    if images:
        lines.extend(["## 图片", ""])
        lines.extend(f"![图 {index}]({url})" for index, url in enumerate(images, start=1))
        lines.append("")
    if record.get("video_file"):
        lines.extend(["## 视频", "", f'[本地视频]({record["video_file"]})', ""])
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--archive-dir", required=True, type=Path)
    parser.add_argument("--cookies", required=True, type=Path)
    parser.add_argument("--download-videos", action="store_true")
    parser.add_argument("--download-images", action="store_true")
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--delay", type=float, default=1.0)
    args = parser.parse_args()

    archive = args.archive_dir.resolve()
    state_dir = archive / ".xhs-archive"
    media_dir = archive / "media"
    manifest_path = state_dir / "manifest.json"
    archive.mkdir(parents=True, exist_ok=True)
    state_dir.mkdir(parents=True, exist_ok=True)
    media_dir.mkdir(parents=True, exist_ok=True)
    cookie = load_cookie_header(args.cookies.resolve())
    candidates = load_candidates(args.input.resolve())
    candidates = candidates[args.start :]
    if args.limit is not None:
        candidates = candidates[: args.limit]

    existing = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else []
    records = {item["post_id"]: item for item in existing if item.get("post_id")}
    order = [item["post_id"] for item in existing if item.get("post_id")]

    def save() -> None:
        manifest_path.write_text(
            json.dumps([records[post_id] for post_id in order], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    errors = 0
    for index, candidate in enumerate(candidates, start=1):
        post_id = candidate["post_id"]
        if post_id in records and records[post_id].get("status") == "archived" and not args.refresh:
            print(f"[{index}/{len(candidates)}] cached: {records[post_id].get('title', post_id)}")
            continue
        if post_id not in order:
            order.append(post_id)
        try:
            html = request_bytes(candidate["url"], cookie).decode("utf-8", errors="ignore")
            note = find_note(extract_initial_state(html), post_id)
            title = str(note.get("title") or candidate.get("title") or post_id)
            author = str(note.get("user", {}).get("nickname") or "")
            post_type = str(note.get("type") or "unknown")
            published = published_date(note)
            filename = f"{published or 'undated'} {safe_filename(title)} {post_id[-6:]}.md"
            previous_markdown = records.get(post_id, {}).get("markdown")
            markdown_name = previous_markdown or filename
            record: dict[str, Any] = {
                "post_id": post_id,
                "source": candidate["url"],
                "title": title,
                "author": author,
                "description": str(note.get("desc") or "").strip(),
                "type": post_type,
                "published_at": published,
                "collected_at": datetime.now().date().isoformat(),
                "ip_location": str(note.get("ipLocation") or ""),
                "tags": tag_names(note),
                "image_urls": image_urls(note),
                "markdown": markdown_name,
                "status": "archived",
            }

            local_images: list[str] = []
            if args.download_images and record["image_urls"]:
                image_dir = media_dir / post_id
                image_dir.mkdir(parents=True, exist_ok=True)
                for image_index, url in enumerate(record["image_urls"], start=1):
                    output = image_dir / f"{image_index:02d}.jpg"
                    if not output.exists() or output.stat().st_size == 0:
                        output.write_bytes(request_bytes(url, cookie, "https://www.xiaohongshu.com/"))
                    local_images.append(str(output.relative_to(archive)))

            if post_type == "video" and args.download_videos:
                codec, video_url = select_video_url(note)
                output = media_dir / f"{post_id}.mp4"
                if not output.exists() or output.stat().st_size == 0:
                    output.write_bytes(
                        request_bytes(video_url, cookie, "https://www.xiaohongshu.com/")
                    )
                record.update(
                    {
                        "video_codec": codec,
                        "video_file": str(output.relative_to(archive)),
                        "video_bytes": output.stat().st_size,
                    }
                )

            write_note(archive / markdown_name, record, local_images)
            records[post_id] = record
            print(f"[{index}/{len(candidates)}] archived: {title}", flush=True)
        except Exception as exc:
            errors += 1
            records[post_id] = {
                **candidate,
                "status": "error",
                "error": str(exc),
            }
            print(f"[{index}/{len(candidates)}] ERROR {post_id}: {exc}", file=sys.stderr, flush=True)
        save()
        if index < len(candidates):
            time.sleep(args.delay)
    print(f"Manifest: {len(records)} posts, {errors} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())

