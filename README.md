# Voyager Skills

[English](#english) · [中文](#中文)

Two Codex skills for turning saved travel inspiration into a practical trip-planning workflow:

1. Archive Xiaohongshu favorites as structured, source-backed Markdown.
2. Convert the resulting travel archive into Apple Notes and Google Maps saved lists.

---

## English

### Included skills

#### `archive-xhs-favorites`

Incrementally discovers, filters, and archives Xiaohongshu favorites, with one Markdown file per post.

Key features:

- Supports image, text, and video posts on any topic.
- Handles new archives, incremental updates, and user-provided post links.
- Uses a signed-in browser when no Cookie file is available.
- Supports Cookie-authenticated batch extraction when the user supplies a Cookie JSON file.
- Optionally downloads images and videos.
- Extracts video audio with FFmpeg and transcribes speech with MLX Whisper.
- Deduplicates posts by their 24-character post ID and saves progress after every post.
- Validates Markdown, manifests, media, transcripts, and duplicate IDs.

Bundled resources:

```text
archive-xhs-favorites/
├── SKILL.md
├── agents/openai.yaml
├── references/
│   ├── markdown-schema.md
│   └── workflow.md
└── scripts/
    ├── fetch_posts.py
    ├── transcribe_videos.py
    └── validate_archive.py
```

Optional video-processing requirements:

- macOS with Apple Silicon for MLX Whisper
- Python 3
- FFmpeg and `ffprobe`
- `mlx-whisper`

Example request:

> Archive my Xiaohongshu favorites about Taipei food into a new Markdown collection. Download videos, transcribe useful narration, and make the process resumable.

Security notes:

- Cookie files must be supplied explicitly by the user and treated as sensitive.
- Never inspect or export browser cookies or local storage.
- Never commit Cookie files, signed media URLs, or authentication values.
- Keep TLS certificate verification enabled.

#### `sync-trip-markdown-to-notes-maps`

Converts an organized travel Markdown archive into a simple Apple Note and synchronizes normalized places to user-specified Google Maps saved lists.

Key features:

- Reads captions, OCR text, notes, and video transcripts from Markdown collections.
- Normalizes place-name variants while preserving explicit branches.
- Classifies places using user-defined or inferred categories.
- Builds an Apple Note with one category heading and one place per line.
- Adds only high-confidence matches to the exact Google Maps lists supplied by the user.
- Supports incremental updates and skips existing places.
- Keeps ambiguous or unmappable places in Apple Notes instead of choosing arbitrary map results.
- Writes a local backup and a resumable Google Maps synchronization audit record.

Bundled resources:

```text
sync-trip-markdown-to-notes-maps/
├── SKILL.md
└── agents/openai.yaml
```

Requirements:

- macOS with Apple Notes
- A signed-in Google Maps session in the in-app browser
- Codex Computer Use support for Apple Notes
- Codex in-app Browser support for Google Maps
- Exact Google Maps list names and share URLs supplied by the user

Example request:

> Read my Taipei travel Markdown archive. Create an Apple Note titled “Taipei Trip” and add restaurants to my `TaipeiEats` Google Maps list and attractions to `TaipeiPlaces`. Skip duplicates and record unresolved places.

Safety notes:

- Verify the exact Apple Note title and Google Maps list names before editing.
- Do not select an arbitrary branch when the source is ambiguous.
- Adding places to explicitly supplied lists is allowed; removing a saved place requires confirmation immediately before deletion.
- Do not modify unrelated notes or map lists.

### Installation

Clone the repository and copy either or both skill folders into your Codex skills directory:

```bash
git clone https://github.com/Eason-Qin/Voyager-Skills.git
CODEX_SKILLS_DIR="${CODEX_HOME:-$HOME/.codex}/skills"
mkdir -p "$CODEX_SKILLS_DIR"
cp -R Voyager-Skills/archive-xhs-favorites "$CODEX_SKILLS_DIR/"
cp -R Voyager-Skills/sync-trip-markdown-to-notes-maps "$CODEX_SKILLS_DIR/"
```

Each skill is self-contained in its own top-level folder. Read its `SKILL.md` for the complete workflow and operating rules.

### Recommended workflow

```text
Xiaohongshu favorites
        ↓
archive-xhs-favorites
        ↓
One source-backed Markdown file per post
        ↓
sync-trip-markdown-to-notes-maps
        ↓
Apple Notes itinerary + Google Maps saved lists + sync audit
```

The skills can also be used independently. The synchronization skill accepts any already-organized travel Markdown collection, regardless of how it was created.

---

## 中文

### 包含的技能

#### `archive-xhs-favorites`

增量发现、筛选并归档小红书收藏，每篇帖子保存为一个独立、可追溯来源的 Markdown 文件。

主要功能：

- 支持任意主题的图文、纯文字和视频帖子。
- 支持新建归档、增量更新和处理用户直接提供的帖子链接。
- 没有 Cookie 文件时，使用已登录的浏览器进行发现和媒体导出。
- 用户主动提供 Cookie JSON 文件时，支持经过身份验证的批量提取。
- 可选下载图片和视频。
- 使用 FFmpeg 提取视频音频，并通过 MLX Whisper 转录语音。
- 按 24 位帖子 ID 去重，每处理一篇帖子就保存进度，便于中断后继续。
- 检查 Markdown、清单、媒体、转录结果和重复 ID 的一致性。

内置资源：

```text
archive-xhs-favorites/
├── SKILL.md
├── agents/openai.yaml
├── references/
│   ├── markdown-schema.md
│   └── workflow.md
└── scripts/
    ├── fetch_posts.py
    ├── transcribe_videos.py
    └── validate_archive.py
```

视频处理的可选环境要求：

- 配备 Apple 芯片的 macOS，用于运行 MLX Whisper
- Python 3
- FFmpeg 和 `ffprobe`
- `mlx-whisper`

示例请求：

> 把我收藏的小红书台北美食内容归档成一个新的 Markdown 合集。下载视频，转录其中有价值的旁白，并确保任务中断后可以继续。

安全说明：

- Cookie 文件必须由用户主动提供，并按敏感文件处理。
- 不得检查或导出浏览器 Cookie 和本地存储。
- 不得将 Cookie 文件、带签名的媒体链接或身份验证信息提交到 Git。
- 必须保持 TLS 证书验证开启。

#### `sync-trip-markdown-to-notes-maps`

将整理好的旅行 Markdown 归档转换为简洁的 Apple 备忘录，并把标准化后的地点同步到用户指定的 Google 地图已保存列表。

主要功能：

- 读取 Markdown 合集中的正文、OCR、补充笔记和视频转录内容。
- 合并同一地点的不同写法，同时保留明确的不同分店。
- 使用用户提供的分类，或根据内容推断少量实用分类。
- 生成“一个分类标题、一行一个地点”的 Apple 备忘录。
- 只把高置信度匹配添加到用户明确提供的 Google 地图列表。
- 支持增量更新并跳过已经存在的地点。
- 对于有歧义或无法定位的地点，保留在备忘录中，不随意选择地图结果。
- 保存本地文本备份和可继续同步的 Google 地图审计记录。

内置资源：

```text
sync-trip-markdown-to-notes-maps/
├── SKILL.md
└── agents/openai.yaml
```

环境要求：

- 安装 Apple 备忘录的 macOS
- 在应用内浏览器中登录 Google 地图
- 可用于操作 Apple 备忘录的 Codex Computer Use 支持
- 可用于操作 Google 地图的 Codex 应用内浏览器支持
- 用户提供准确的 Google 地图列表名称和分享链接

示例请求：

> 读取我的台北旅行 Markdown 归档，创建标题为“台北旅行”的 Apple 备忘录；把餐厅添加到 `TaipeiEats` Google 地图列表，把景点添加到 `TaipeiPlaces`。跳过重复地点，并记录无法确认的地点。

安全说明：

- 编辑前必须确认准确的 Apple 备忘录标题和 Google 地图列表名称。
- 来源信息不明确时，不得随意选择某个分店。
- 可以向用户明确提供的列表添加地点；从云端列表删除地点前，必须立即再次获得确认。
- 不得修改无关的备忘录或地图列表。

### 安装

克隆仓库，然后将其中一个或两个技能文件夹复制到 Codex 技能目录：

```bash
git clone https://github.com/Eason-Qin/Voyager-Skills.git
CODEX_SKILLS_DIR="${CODEX_HOME:-$HOME/.codex}/skills"
mkdir -p "$CODEX_SKILLS_DIR"
cp -R Voyager-Skills/archive-xhs-favorites "$CODEX_SKILLS_DIR/"
cp -R Voyager-Skills/sync-trip-markdown-to-notes-maps "$CODEX_SKILLS_DIR/"
```

每个技能都完整保存在独立的顶层文件夹中。完整流程和操作规则请阅读对应的 `SKILL.md`。

### 推荐工作流

```text
小红书收藏
    ↓
archive-xhs-favorites
    ↓
每篇帖子一个可追溯来源的 Markdown 文件
    ↓
sync-trip-markdown-to-notes-maps
    ↓
Apple 备忘录行程 + Google 地图列表 + 同步审计记录
```

两个技能也可以独立使用。同步技能可以处理任何已经整理好的旅行 Markdown 合集，不要求内容必须由第一个技能生成。
