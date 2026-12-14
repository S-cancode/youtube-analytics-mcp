# YouTube Analytics connector

A local, read-only MCP server that lets Claude query your own YouTube channel:
channel info, uploads, and YouTube Analytics reports.

## Tools

| Tool | What it does |
| --- | --- |
| `get_channel` | Channel name, ID and lifetime totals |
| `list_videos` | Uploads, newest first, with lifetime views/likes/comments |
| `query_analytics` | Any YouTube Analytics report (metrics, dimensions, filters, dates) |
| `top_videos` | Videos ranked by a metric over a period, with titles |
| `impressions` | Thumbnail impressions, clicks and click-through rate by video, day, traffic source or device |

## Impressions and click-through rate

These two numbers are not in the YouTube Analytics API. They come from the
YouTube Reporting API, which writes one CSV file per day for "reach" report jobs
(`channel_reach_basic_a1` and `channel_reach_combined_a1`) on your channel.

```bash
uv run yt_reach.py setup
```

```bash
uv run yt_reach.py status
```

```bash
uv run yt_reach.py remove
```

- `setup` creates the two jobs (safe to run again), `status` shows how many days
  of files exist, `remove` deletes the jobs.
- The first files arrive up to 48 hours after setup and cover about the 30 days
  before it. After that, data runs 2-3 days behind; YouTube Studio is the only
  live source.
- Files are kept by YouTube for 30-60 days, so history older than that is only
  available if it was downloaded in time. Downloaded files are cached in
  `~/.config/youtube-analytics-mcp/cache/reach/`.
- YouTube stops a job whose files have not been downloaded for a long time; run
  `setup` again if `status` shows no job.

## Sign in

```bash
uv run yt_auth.py login
```

Add `--revenue` to also grant read-only revenue data, and
`--client-secret PATH` to switch to a different Desktop OAuth client.
`uv run yt_auth.py status` shows what is saved.

Credentials are kept outside this folder, in `~/.config/youtube-analytics-mcp/`
(`client_secret.json` and `token.json`, readable only by you). Delete that folder,
or remove the app at <https://myaccount.google.com/permissions>, to revoke access.

## Google Cloud requirements

- YouTube Analytics API, YouTube Data API v3 and (for `impressions`) YouTube
  Reporting API enabled in the project
- An OAuth client of type "Desktop app"
- While the consent screen is in "Testing", your account must be a test user and
  the sign-in expires every 7 days; publish to "In production" to avoid that

## Registration

Registered for Claude Code at user scope with:

```bash
claude mcp add --scope user youtube-analytics -- uv run --directory ~/dev/youtube-analytics-mcp server.py
```
