---
name: sync-trip-markdown-to-notes-maps
description: Convert an already-organized travel Markdown archive into a simple Apple Notes itinerary and synchronize normalized places into user-specified Google Maps saved lists. Use when Codex needs to turn Markdown travel notes, exported social-media posts, transcripts, or an existing trip collection into one-place-per-line Apple Notes content; classify places by any user-defined theme, region, or place type; create or incrementally update map collections from supplied Google Maps list names and share links; reconcile additions, duplicates, branches, unmappable areas, and confirmed removals; or repeat this workflow after the Markdown archive gains new content.
---

# Sync Trip Markdown to Notes and Maps

Turn prepared Markdown into the user's final trip-viewing format: one simple Apple Note plus one or more Google Maps saved lists. Support any city, theme, category, or source-post type.

## Required inputs

Discover these from the request and workspace before asking questions:

- Markdown file or folder to process
- Desired categories, or permission to infer them
- Apple Note title and optional Notes folder
- Google Maps mapping as `category -> exact list name -> share URL`
- Whether this is a new build or an incremental update

Ask only for information that cannot be discovered. For existing Google Maps lists, tell the user to send each exact list name with its share link, for example:

```text
TaipeiEats: https://maps.app.goo.gl/...
TaipeiPlaces: https://maps.app.goo.gl/...
```

Do not require cookies when the signed-in in-app browser can access the lists. Do not create or rename map lists unless the user explicitly requests it.

## Use supporting skills

- Read and follow `computer-use:computer-use` before operating Apple Notes.
- Read and follow `browser:control-in-app-browser` before operating Google Maps.
- Prefer the signed-in in-app browser and browser code for Google Maps saved-list work. Do not assume the public Google Maps or Places APIs can edit a user's Saved lists.

## Workflow

### 1. Inventory the Markdown

Use `rg --files` and `rg` to locate relevant files and place mentions. Read every relevant Markdown file, including extracted captions, OCR, and video transcript sections.

Build an internal manifest with at least:

```text
display_name | normalized_name | city/region | category | branch/address | source_files | confidence | notes
```

Treat headings and post prose as context, not automatically as places. Preserve evidence tying each place to its source file.

### 2. Normalize and classify

- Merge spelling, language, and transliteration variants of the same place.
- Keep different branches separate when the branch is explicit.
- Use the user's categories when supplied; otherwise infer a small practical taxonomy from the content.
- Prefer categories that match how the user will consume the plan, such as city plus `吃的`, `逛的`, `酒吧`, `住宿`, or a custom theme.
- Keep one canonical display name per place, preserving proper-name characters.
- Record ambiguous names, unspecified branches, closed businesses, geographic areas, and non-place recommendations separately.

Do not choose an arbitrary branch merely because it is the first map result.

### 3. Prepare the Apple Note body

Use a deliberately simple structure:

```text
台北的吃的
地点一
地点二

台北的逛的
地点三
```

Requirements:

- One category heading, then one place per line
- No tables, nested bullets, long descriptions, or complex Markdown
- Include unmappable or ambiguous places so the Note remains complete
- Deduplicate against an existing note during incremental updates
- Preserve the user's requested ordering; otherwise group by region, then category, then source order

Save a local plain-text backup next to the Markdown collection before writing the Note.

### 4. Create or update Apple Notes

Prefer a reliable automation path available on the Mac:

1. Use AppleScript/Shortcuts when permitted and it can target the exact Notes account, folder, and title safely.
2. Otherwise use Computer Use to operate Apple Notes.

For incremental sync, search for the exact note title, read its current content, add only missing lines, and avoid overwriting unrelated user edits. If multiple notes share the title, stop and ask which one to use.

Verify the final title, category headings, place count, and several first/last entries.

### 5. Validate Google Maps destinations

For every supplied share URL:

1. Open the link in the signed-in in-app browser.
2. Verify the account and exact list name before editing.
3. Record the current list count and visible entries.
4. Match only the category mapped to that list.

Never edit similarly named lists or any list not included in the user's mapping.

### 6. Match places safely

Search in this order:

1. Exact place name plus explicit branch
2. Exact place name plus city/district
3. Verified street address from the Markdown
4. Web verification from an authoritative business or government source, then retry with the verified name/address

Before selecting a suggestion, inspect its name, city, district, address, and type. Accept only a unique, high-confidence match.

If no safe match exists:

- Keep the item in Apple Notes.
- Mark it unresolved in the audit record.
- Do not substitute a random branch.
- Use an address pin or representative anchor only when the source verifies it and the substitution is clearly documented; ask the user when the choice is material.
- If Maps refuses a geographic region such as an island or neighborhood, report that result rather than silently replacing it with an attraction.

### 7. Synchronize incrementally

For each high-confidence candidate:

1. Check whether the normalized place or exact branch already exists in the target list.
2. Skip duplicates.
3. Add missing places through the list's `Add a place` flow.
4. Re-read the suggestion state before each click or keypress.
5. Wait for Google Maps to finish saving; list counts may update several seconds late.
6. Verify the saved item by list membership or final list count, not by a stale toast alone.

Batch additions only when every iteration refreshes page state and validates the first suggestion. Throttle batches when Google Maps begins returning delayed or failed additions.

Additions to the exact lists explicitly supplied by the user are authorized. Any removal from a cloud list requires confirmation immediately before executing it. If an incorrect place was added, finish safe additions first, name the exact wrong item and list, then request one deletion confirmation.

### 8. Write an audit record

Create or update a local `Google Maps同步记录.md` beside the source collection. Include:

- Update date
- Apple Note title and local backup path
- Each map list name, share URL, and final verified count
- Added and skipped totals
- Unresolved or unmappable places
- Address anchors and representative substitutions
- Ambiguous branches kept or skipped
- Pending or completed removals

This record is the resume point for future incremental runs. Preserve it and compare it with the live lists instead of trusting it blindly.

### 9. Final QA

Confirm all of the following:

- Every relevant Markdown file was considered
- Apple Notes contains every normalized place exactly once in the intended category
- Each Google Maps list received only its mapped category
- Correct branches are retained and wrong branches are absent
- Final live counts are recorded after delayed updates settle
- Unresolved items remain visible in Apple Notes and are explained in the audit record
- No unrelated Apple Notes or Google Maps lists were modified

Report the outcome first, followed by final counts and a short unresolved-items list. Link the local backup and audit record.

## Default behavior for new themes

Apply the same workflow without assuming Taiwan-specific categories. Derive the mapping from the user's Markdown and supplied list names. Examples include museums versus restaurants, one list per city, kid-friendly places, architecture, shopping, hiking, or any future topic.

