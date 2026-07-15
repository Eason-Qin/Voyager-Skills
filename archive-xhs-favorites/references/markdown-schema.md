# Markdown schema and transcript QA

## Base note

```markdown
---
title: "Original title"
author: "Author"
post_id: "24-character-id"
source: "https://www.xiaohongshu.com/..."
type: "normal|video|other"
published_at: "YYYY-MM-DD"
collected_at: "YYYY-MM-DD"
---

# Original title

- 作者：Author
- 原帖链接：[打开原帖](https://...)

## 帖子内容

Original caption and tags.

## 图片

![图 1](remote-or-local-url)
```

Do not invent missing addresses, prices, opening hours, or dates. Label inference explicitly.

## Video transcript section

Use one section only:

```markdown
## 视频转录（Whisper）

> 使用本地 `whisper-large-v3-turbo` 转录并整理；专有名词可能有少量误差。

- 本地视频：[video.mp4](media/video.mp4)

### 整理后的口述内容

Organized content.
```

For no useful narration:

```markdown
## 视频转录（Whisper）

> 视频主要是背景音乐或环境声，未识别到可用于本主题的可靠口述内容。
```

## Transcript QA

1. Compare transcript with the post caption and tags for names and places.
2. Remove repeated suffixes, subtitle-credit hallucinations, and filler.
3. Do not copy song lyrics; treat soundtrack-only videos as no useful narration.
4. Preserve actionable facts: route order, transport, price, address, opening-time caveats, dish/item names, recommendations, and negative reviews.
5. Add paragraphs and bullets by meaning. Do not claim the result is verbatim after editorial cleanup.
6. Keep uncertain proper nouns close to the raw transcription or label them uncertain.
7. Store raw transcript JSON for audit, but keep Markdown readable.

