"""Thumbnail impressions and click-through rate, from the YouTube Reporting API.

These two numbers are not in the YouTube Analytics API the rest of the connector
uses. They come as daily CSV files from "reach" report jobs, which have to be
created once and then run on YouTube's side:

  Create the jobs:   uv run yt_reach.py setup
  See what exists:   uv run yt_reach.py status
  Remove the jobs:   uv run yt_reach.py remove

The first files arrive up to 48 hours after setup, with about 30 days of history.
Data runs 2-3 days behind. Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import io
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import yt_auth  # noqa: E402

API = "https://youtubereporting.googleapis.com/v1"
REPORT_TYPES = {
    "basic": "channel_reach_basic_a1",  # per video per day
    "combined": "channel_reach_combined_a1",  # + traffic source, device, OS
}
CACHE_DIR = yt_auth.CONFIG_DIR / "cache" / "reach"
SETUP_HINT = "Run `uv run yt_reach.py setup` in the youtube-analytics-mcp folder."

TRAFFIC_SOURCES = {
    "0": "Direct or unknown",
    "1": "YouTube advertising",
    "3": "Browse features",
    "4": "YouTube channels",
    "5": "YouTube search",
    "7": "Suggested videos",
    "8": "Other YouTube features",
    "9": "External",
    "11": "Video cards and annotations",
    "14": "Playlists",
    "17": "Notifications",
    "18": "Playlist pages",
    "20": "End screens",
    "23": "Stories",
    "24": "Shorts",
    "25": "Product pages",
    "26": "Hashtag pages",
    "27": "Sound pages",
    "28": "Live redirect",
    "29": "Podcasts",
    "30": "Remixed video",
    "31": "Vertical live feed",
    "32": "Related video",
}
DEVICE_TYPES = {
    "100": "Unknown",
    "101": "Computer",
    "102": "TV",
    "103": "Game console",
    "104": "Mobile phone",
    "105": "Tablet",
}

# group_by -> (report kind, CSV column to group on, code-to-label map)
GROUPINGS = {
    "total": ("basic", None, None),
    "video": ("basic", "video_id", None),
    "day": ("basic", "date", None),
    "traffic_source": ("combined", "traffic_source_type", TRAFFIC_SOURCES),
    "device": ("combined", "device_type", DEVICE_TYPES),
}


def _request(method: str, url: str, body: dict | None = None, raw: bool = False):
    data = json.dumps(body).encode() if body is not None else None
    for attempt in (1, 2):
        headers = {
            "Authorization": f"Bearer {yt_auth.get_access_token(force_refresh=attempt == 2)}",
            "Accept-Encoding": "gzip",
        }
        if data is not None:
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                payload = resp.read()
                if resp.headers.get("Content-Encoding") == "gzip" or payload[:2] == b"\x1f\x8b":
                    payload = gzip.decompress(payload)
                if raw:
                    return payload
                return json.loads(payload) if payload.strip() else {}
        except urllib.error.HTTPError as e:
            text = e.read()
            if text[:2] == b"\x1f\x8b":
                text = gzip.decompress(text)
            text = text.decode(errors="replace")
            if e.code == 401 and attempt == 1:
                continue
            try:
                message = json.loads(text)["error"]["message"]
            except (json.JSONDecodeError, KeyError, TypeError):
                message = text[:500]
            raise RuntimeError(f"YouTube Reporting API error {e.code}: {message}") from None
    raise RuntimeError("unreachable")


def list_jobs() -> dict[str, dict]:
    """Existing reach jobs, keyed by 'basic' / 'combined'."""
    jobs: dict[str, dict] = {}
    token = None
    while True:
        query = urllib.parse.urlencode({"pageToken": token} if token else {})
        page = _request("GET", f"{API}/jobs" + (f"?{query}" if query else ""))
        for job in page.get("jobs", []):
            for kind, type_id in REPORT_TYPES.items():
                if job.get("reportTypeId") == type_id and kind not in jobs:
                    jobs[kind] = job
        token = page.get("nextPageToken")
        if not token:
            return jobs


def ensure_jobs() -> dict[str, dict]:
    """Create whichever reach jobs do not exist yet. Safe to run again."""
    jobs = list_jobs()
    for kind, type_id in REPORT_TYPES.items():
        if kind not in jobs:
            jobs[kind] = _request(
                "POST",
                f"{API}/jobs",
                {"reportTypeId": type_id, "name": f"youtube-analytics-mcp reach {kind}"},
            )
    return jobs


def remove_jobs() -> list[str]:
    removed = []
    for kind, job in list_jobs().items():
        _request("DELETE", f"{API}/jobs/{job['id']}")
        removed.append(REPORT_TYPES[kind])
    return removed


def list_reports(job_id: str, start: dt.date | None = None, end: dt.date | None = None) -> list[dict]:
    """One report per day of data: where a day was re-generated, keep the newest."""
    params = {"pageSize": 500}
    if start:
        params["startTimeAtOrAfter"] = f"{(start - dt.timedelta(days=1)).isoformat()}T00:00:00Z"
    if end:
        params["startTimeBefore"] = f"{(end + dt.timedelta(days=2)).isoformat()}T00:00:00Z"
    newest: dict[str, dict] = {}
    token = None
    while True:
        query = urllib.parse.urlencode({**params, **({"pageToken": token} if token else {})})
        page = _request("GET", f"{API}/jobs/{job_id}/reports?{query}")
        for report in page.get("reports", []):
            key = report.get("startTime", "")
            if key not in newest or report.get("createTime", "") > newest[key].get("createTime", ""):
                newest[key] = report
        token = page.get("nextPageToken")
        if not token:
            return [newest[k] for k in sorted(newest)]


def _report_rows(report: dict) -> list[dict]:
    """Download a report's CSV (cached by report id; reports never change)."""
    path = CACHE_DIR / f"{report['id']}.csv"
    if path.exists():
        text = path.read_text()
    else:
        text = _request("GET", report["downloadUrl"], raw=True).decode("utf-8-sig")
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    return list(csv.DictReader(io.StringIO(text)))


def _parse_date(value: str) -> dt.date:
    digits = value.replace("-", "")
    return dt.date(int(digits[:4]), int(digits[4:6]), int(digits[6:8]))


def summary(
    start: dt.date,
    end: dt.date,
    group_by: str = "video",
    video_id: str | None = None,
) -> dict:
    """Impressions, clicks and click-through rate between two dates, grouped."""
    if group_by not in GROUPINGS:
        raise RuntimeError(f"group_by must be one of: {', '.join(GROUPINGS)}")
    kind, column, labels = GROUPINGS[group_by]
    jobs = list_jobs()
    if kind not in jobs:
        raise RuntimeError(f"There is no {REPORT_TYPES[kind]} report job on this channel yet. {SETUP_HINT}")
    job = jobs[kind]
    reports = list_reports(job["id"], start, end)
    result = {
        "startDate": start.isoformat(),
        "endDate": end.isoformat(),
        "groupBy": group_by,
        "reportType": REPORT_TYPES[kind],
        "jobCreated": job.get("createTime"),
        "reportFiles": len(reports),
        "rows": [],
    }
    if not reports:
        result["note"] = (
            "YouTube has not produced any report files for this period yet. The first files "
            "arrive up to 48 hours after the job is created, and data runs 2-3 days behind."
        )
        return result

    raw: list[tuple[str, float, float]] = []  # (group key, impressions, ctr as reported)
    days: set[dt.date] = set()
    # The CTR column is clicks / impressions as a 0-1 ratio (checked against real files:
    # impressions x ctr comes out as whole clicks). It can exceed 1 in a small slice
    # where a thumbnail was clicked more often than it was counted as shown.
    for report in reports:
        for row in _report_rows(report):
            day = _parse_date(row["date"])
            if not start <= day <= end:
                continue
            if video_id and row.get("video_id") != video_id:
                continue
            days.add(day)
            key = day.isoformat() if column == "date" else (row.get(column, "") if column else "total")
            raw.append(
                (
                    key,
                    float(row.get("video_thumbnail_impressions") or 0),
                    float(row.get("video_thumbnail_impressions_ctr") or 0),
                )
            )

    totals: dict[str, list[float]] = {}
    for key, impressions, ctr in raw:
        bucket = totals.setdefault(key, [0.0, 0.0])
        bucket[0] += impressions
        bucket[1] += impressions * ctr
    for key, (impressions, clicks) in totals.items():
        row = {group_by if column else "scope": key}
        if labels:
            row["label"] = labels.get(key, f"Code {key}")
        row["impressions"] = int(round(impressions))
        row["clicks"] = int(round(clicks))
        row["clickThroughRatePercent"] = round(100 * clicks / impressions, 2) if impressions else None
        result["rows"].append(row)
    if column == "date":
        result["rows"].sort(key=lambda r: r["day"])
    else:
        result["rows"].sort(key=lambda r: -r["impressions"])
    if days:
        result["firstDayWithData"] = min(days).isoformat()
        result["lastDayWithData"] = max(days).isoformat()
    return result


def status() -> None:
    jobs = list_jobs()
    for kind, type_id in REPORT_TYPES.items():
        job = jobs.get(kind)
        if not job:
            print(f"{type_id}: no job")
            continue
        reports = list_reports(job["id"])
        line = f"{type_id}: job created {job.get('createTime')}, {len(reports)} day(s) of reports"
        if reports:
            line += f" ({reports[0]['startTime'][:10]} to {reports[-1]['startTime'][:10]})"
        if job.get("expireTime"):
            line += f", expires {job['expireTime']}"
        print(line)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("setup", help="Create the reach report jobs on your channel")
    sub.add_parser("status", help="Show the jobs and how many report files exist")
    sub.add_parser("remove", help="Delete the reach report jobs")
    args = parser.parse_args()
    try:
        if args.command == "setup":
            for kind, job in ensure_jobs().items():
                print(f"{REPORT_TYPES[kind]}: job created {job.get('createTime')}")
            print("First report files arrive up to 48 hours from the creation time.")
        elif args.command == "remove":
            removed = remove_jobs()
            print("Removed:", ", ".join(removed) if removed else "nothing to remove")
        else:
            status()
    except (RuntimeError, yt_auth.AuthError) as e:
        sys.exit(f"Error: {e}")


if __name__ == "__main__":
    main()
