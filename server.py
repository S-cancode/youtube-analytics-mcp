"""MCP server exposing your own YouTube channel's analytics (read-only).

Run by Claude over stdio:  uv run --directory <this folder> server.py
Sign in first with:        uv run yt_auth.py login
"""
from __future__ import annotations

import datetime as dt
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcp.server.fastmcp import FastMCP  # noqa: E402

import yt_auth  # noqa: E402
import yt_reach  # noqa: E402

ANALYTICS_URL = "https://youtubeanalytics.googleapis.com/v2/reports"
DATA_URL = "https://www.googleapis.com/youtube/v3"

mcp = FastMCP(
    "youtube-analytics",
    instructions=(
        "Read-only access to the signed-in user's own YouTube channel: channel info, "
        "their uploads, and YouTube Analytics reports. Analytics data lags real time by "
        "about 2-3 days. Dates are YYYY-MM-DD in Pacific time."
    ),
)


def _api_get(url: str, params: dict) -> dict:
    query = urllib.parse.urlencode({k: v for k, v in params.items() if v not in (None, "")})
    for attempt in (1, 2):
        token = yt_auth.get_access_token(force_refresh=attempt == 2)
        req = urllib.request.Request(f"{url}?{query}", headers={"Authorization": f"Bearer {token}"})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            raw = e.read().decode(errors="replace")
            if e.code == 401 and attempt == 1:
                continue
            try:
                message = json.loads(raw)["error"]["message"]
            except (json.JSONDecodeError, KeyError, TypeError):
                message = raw[:500]
            raise RuntimeError(f"Google API error {e.code}: {message}") from None
    raise RuntimeError("unreachable")


def _dates(start_date: str | None, end_date: str | None) -> tuple[str, str]:
    end = dt.date.fromisoformat(end_date) if end_date else dt.date.today()
    start = dt.date.fromisoformat(start_date) if start_date else end - dt.timedelta(days=27)
    return start.isoformat(), end.isoformat()


def _video_titles(video_ids: list[str]) -> dict[str, dict]:
    info: dict[str, dict] = {}
    unique = list(dict.fromkeys(video_ids))
    for i in range(0, len(unique), 50):
        data = _api_get(
            f"{DATA_URL}/videos",
            {"part": "snippet", "id": ",".join(unique[i : i + 50]), "maxResults": 50},
        )
        for item in data.get("items", []):
            info[item["id"]] = {
                "title": item["snippet"]["title"],
                "publishedAt": item["snippet"]["publishedAt"],
            }
    return info


def _report(params: dict) -> dict:
    data = _api_get(ANALYTICS_URL, {"ids": "channel==MINE", **params})
    headers = [h["name"] for h in data.get("columnHeaders", [])]
    rows = [dict(zip(headers, row)) for row in data.get("rows", [])]
    if "video" in headers and rows:
        try:
            titles = _video_titles([r["video"] for r in rows])
            for r in rows:
                meta = titles.get(r["video"], {})
                r["title"] = meta.get("title")
                r["publishedAt"] = meta.get("publishedAt")
        except RuntimeError:
            pass  # titles are a nicety; the report itself still stands
    return {
        "startDate": params.get("startDate"),
        "endDate": params.get("endDate"),
        "columns": headers,
        "rowCount": len(rows),
        "rows": rows,
    }


@mcp.tool()
def get_channel() -> dict:
    """Get the signed-in channel's name, ID, creation date and lifetime totals
    (subscribers, total views, video count)."""
    data = _api_get(
        f"{DATA_URL}/channels",
        {"part": "snippet,statistics,contentDetails", "mine": "true"},
    )
    items = data.get("items", [])
    if not items:
        raise RuntimeError("The signed-in Google account has no YouTube channel.")
    ch = items[0]
    return {
        "id": ch["id"],
        "title": ch["snippet"]["title"],
        "customUrl": ch["snippet"].get("customUrl"),
        "createdAt": ch["snippet"]["publishedAt"],
        "country": ch["snippet"].get("country"),
        "statistics": ch.get("statistics", {}),
        "uploadsPlaylistId": ch["contentDetails"]["relatedPlaylists"]["uploads"],
        "revenueAccess": yt_auth.has_revenue_scope(),
    }


@mcp.tool()
def list_videos(max_results: int = 25, page_token: str | None = None) -> dict:
    """List the channel's uploads, newest first, with title, publish date, duration
    and lifetime views/likes/comments. Use next_page_token to page further back.

    max_results: 1-50 per page.
    """
    uploads = get_channel()["uploadsPlaylistId"]
    page = _api_get(
        f"{DATA_URL}/playlistItems",
        {
            "part": "contentDetails",
            "playlistId": uploads,
            "maxResults": max(1, min(max_results, 50)),
            "pageToken": page_token,
        },
    )
    ids = [it["contentDetails"]["videoId"] for it in page.get("items", [])]
    videos = []
    if ids:
        details = _api_get(
            f"{DATA_URL}/videos",
            {"part": "snippet,statistics,contentDetails,status", "id": ",".join(ids), "maxResults": 50},
        )
        by_id = {v["id"]: v for v in details.get("items", [])}
        for vid in ids:
            v = by_id.get(vid)
            if not v:
                continue
            stats = v.get("statistics", {})
            videos.append(
                {
                    "id": vid,
                    "title": v["snippet"]["title"],
                    "publishedAt": v["snippet"]["publishedAt"],
                    "duration": v["contentDetails"].get("duration"),
                    "privacy": v.get("status", {}).get("privacyStatus"),
                    "views": int(stats.get("viewCount", 0)),
                    "likes": int(stats.get("likeCount", 0)),
                    "comments": int(stats.get("commentCount", 0)),
                }
            )
    return {
        "videos": videos,
        "next_page_token": page.get("nextPageToken"),
        "total_uploads": page.get("pageInfo", {}).get("totalResults"),
    }


@mcp.tool()
def query_analytics(
    metrics: str = "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained,subscribersLost,likes,comments,shares",
    dimensions: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    filters: str | None = None,
    sort: str | None = None,
    max_results: int | None = None,
) -> dict:
    """Run a YouTube Analytics report for the channel. Defaults to the last 28 days.

    metrics: comma-separated, e.g. views, estimatedMinutesWatched, averageViewDuration,
      averageViewPercentage, subscribersGained, subscribersLost, likes, comments, shares,
      and (only with revenue access) estimatedRevenue, estimatedAdRevenue, cpm,
      playbackBasedCpm, monetizedPlaybacks.
    dimensions: comma-separated, or omit for period totals. Common ones:
      day | month - time series
      video - per video (requires sort and max_results <= 200; titles are added)
      insightTrafficSourceType - where views came from
      country | deviceType | operatingSystem | subscribedStatus
      ageGroup,gender - audience (use metric viewerPercentage)
      elapsedVideoTimeRatio - retention curve (metric audienceWatchRatio,
        needs filters "video==VIDEO_ID")
      insightTrafficSourceDetail - search terms etc. (needs filters
        "insightTrafficSourceType==YT_SEARCH", sort and max_results <= 25)
    filters: semicolon-separated, e.g. "video==abc123" or "country==US;video==abc123".
    sort: comma-separated metrics/dimensions, prefix "-" for descending, e.g. "-views".
    start_date / end_date: YYYY-MM-DD. month dimension needs first-of-month dates.
    """
    start, end = _dates(start_date, end_date)
    return _report(
        {
            "startDate": start,
            "endDate": end,
            "metrics": metrics,
            "dimensions": dimensions,
            "filters": filters,
            "sort": sort,
            "maxResults": max_results,
        }
    )


@mcp.tool()
def top_videos(
    start_date: str | None = None,
    end_date: str | None = None,
    sort_by: str = "views",
    max_results: int = 10,
    include_revenue: bool = False,
) -> dict:
    """Rank the channel's videos over a period (default last 28 days) with titles.

    sort_by: metric to rank by, e.g. views, estimatedMinutesWatched,
      subscribersGained, likes, estimatedRevenue (needs revenue access).
    max_results: 1-200.
    include_revenue: add estimatedRevenue (needs revenue access).
    """
    start, end = _dates(start_date, end_date)
    metrics = [
        "views",
        "estimatedMinutesWatched",
        "averageViewDuration",
        "averageViewPercentage",
        "subscribersGained",
        "likes",
        "comments",
        "shares",
    ]
    if include_revenue or sort_by == "estimatedRevenue":
        metrics.append("estimatedRevenue")
    if sort_by not in metrics:
        metrics.append(sort_by)
    return _report(
        {
            "startDate": start,
            "endDate": end,
            "metrics": ",".join(metrics),
            "dimensions": "video",
            "sort": f"-{sort_by}",
            "maxResults": max(1, min(max_results, 200)),
        }
    )


@mcp.tool()
def impressions(
    start_date: str | None = None,
    end_date: str | None = None,
    group_by: str = "video",
    video_id: str | None = None,
) -> dict:
    """Thumbnail impressions, clicks and impressions click-through rate (default last
    28 days). These come from daily YouTube Reporting API files, not the Analytics
    API: data runs 2-3 days behind, history starts about 30 days before the report
    jobs were created, and nothing is returned until YouTube has produced files
    (up to 48 hours after `uv run yt_reach.py setup`).

    group_by: video (titles are added) | day | traffic_source | device | total.
    video_id: limit to one video, e.g. with group_by "day" or "traffic_source".
    Click-through rate is clicks / impressions over the whole period, in percent.
    """
    start, end = _dates(start_date, end_date)
    result = yt_reach.summary(
        dt.date.fromisoformat(start), dt.date.fromisoformat(end), group_by, video_id
    )
    if group_by == "video" and result["rows"]:
        try:
            titles = _video_titles([r["video"] for r in result["rows"]])
            for r in result["rows"]:
                meta = titles.get(r["video"], {})
                r["title"] = meta.get("title")
                r["publishedAt"] = meta.get("publishedAt")
        except RuntimeError:
            pass
    return result


if __name__ == "__main__":
    mcp.run()
