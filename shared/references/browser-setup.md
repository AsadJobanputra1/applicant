# Browser Automation Setup

Standard sequence for skills that use Claude in Chrome MCP tools to fetch web pages.

## Tab Setup

```
1. tabs_context_mcp → get browser state
2. tabs_create_mcp → create a new tab
3. navigate → target URL
4. get_page_text → extract page content
```

## Context Window Safety

**Avoid `get_page_text` on large or dynamic pages** (job boards, search results, listing pages, dashboards). It returns the entire page and can blow out the context window, making the conversation unrecoverable.

Instead, use targeted extraction:
- `javascript_tool` with a selector to extract only the content you need
- `read_page` to get structured element refs
- `get_page_text` is safe only for simple pages with a single article/posting

## Error Handling

### Browser won't connect (`tabs_context_mcp` errors, e.g. "Browser extension is not connected")

This is a connection problem, not a page problem. Do **not** silently retry. Ask the user these two questions first:

> 1. **Is Chrome running?**
> 2. **Are you signed in to the Claude Chrome extension with the same account as Claude Code?**

If they confirm both and it still fails, walk them through the official checklist (https://support.claude.com/en/articles/12902405-claude-in-chrome-troubleshooting):

- The extension is **installed and enabled**, and you **granted it permission for this site** (refresh the page after granting).
- You are on an **active paid plan** (Pro, Max, Team, or Enterprise); on Team/Enterprise the admin must enable the extension.
- **First-time setup:** restart Chrome so the native host registers.
- **Conflicting tools:** Claude Desktop's "Cowork" feature silently breaks Claude Code's Chrome integration (and vice versa) — close it. Disable other extensions that interfere with page interaction.
- Make sure Chrome is up to date.

**Retry at most once** after the user confirms a fix. If it still won't connect, **fall back immediately**: ask the user to paste the content (job posting text, etc.) directly so the skill can continue without the browser. Never loop on "please connect Chrome."

### Page problems (browser is connected)

- If `navigate` fails or the page doesn't load, ask the user to paste the content directly.
- If `get_page_text` returns empty or unusable content, try `read_page` as a fallback, then ask the user to paste if that also fails. (Heavily client-side pages — e.g. Airtable/Notion forms — often yield nothing; go straight to paste.)
- Do not retry a failing page more than once. Move on and ask the user for the content.

## Uploading Files

To attach a resume/cover-letter file to a form, use `file_upload` (handles PDF and DOCX, not just images):

```
1. read_page or find → locate the file <input> element ref (do NOT click it; that opens a native picker you can't see)
2. file_upload → pass the file path + the input ref
```

`upload_image` is only for screenshots/captured images and drag-and-drop targets.

**Caveat:** `file_upload` only accepts files the session has been shared (attachments, the session's output/upload folders, or folders the user has connected). A path under the user's data directory (e.g. `~/.applicant/...`) may be rejected. If the upload is rejected, fall back to surfacing the file path and asking the user to upload it manually.
