# Browser: BrowserOS neo

Skills and agents drive web pages through the BrowserOS neo MCP server (`mcp__browseros-neo__*`), a dedicated agent browser that keeps the user's logins. Prefer it over other browser tools. For a plain public page, `WebFetch` is faster; use the browser for pages that need JavaScript, a login or a form.

## Basics
- Call `name_session` once per task with a short PII-free label.
- Open your own tab with `tabs` action `new`; leave the user's tabs alone. Close tabs you opened for a quick read.
- Loop: `snapshot` (refs like `e12`) → `act` (fill a whole form with `fields[]`) → check the returned diff. Refs go stale after the page changes; take a new snapshot.
- `run` executes a short script against the browser SDK and is the fastest way to do several steps at once. Keep each call under about 30 seconds; split long work.
- `read` returns the page as markdown; `grep` searches it. Avoid reading whole job-board result pages into context; extract only the rows you need.
- Uploads: `upload` with the file input's ref (or the pending chooser) and an absolute path.
- Screenshots: `screenshot` with `fullPage` for review pages.

## When the person must act
Sign-in, captcha, one-time codes, account creation and unexpected terms go to the user: call `request_human_help` with the page and a one-line reason, then `await_human_help` until it resolves. Do not work around it.

## If the browser is not connected
If the `mcp__browseros-neo__*` tools are missing, ask the user to start BrowserOS neo and connect it (its MCP address is shown in the app, typically `http://127.0.0.1:9010/mcp`):
```
claude mcp add --transport http --scope user browseros-neo http://127.0.0.1:9010/mcp
```
then restart the session. A `browser session not connected` error means the app is closed. Retry once after the user fixes it; otherwise ask them to paste the content.
