"""Google OAuth for the YouTube Analytics connector. Standard library only.

Sign in once:   uv run yt_auth.py login [--revenue] [--client-secret PATH]
Check status:   uv run yt_auth.py status

Credentials live outside the project, in ~/.config/youtube-analytics-mcp/
(client_secret.json and token.json, both readable only by you).
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import http.server
import json
import os
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

CONFIG_DIR = Path(
    os.environ.get("YT_ANALYTICS_CONFIG_DIR")
    or Path.home() / ".config" / "youtube-analytics-mcp"
)
CLIENT_FILE = CONFIG_DIR / "client_secret.json"
TOKEN_FILE = CONFIG_DIR / "token.json"

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"

BASE_SCOPES = [
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    "https://www.googleapis.com/auth/youtube.readonly",
]
REVENUE_SCOPE = "https://www.googleapis.com/auth/yt-analytics-monetary.readonly"

LOGIN_HINT = (
    "Run `uv run yt_auth.py login` in the youtube-analytics-mcp folder to sign in."
)


class AuthError(RuntimeError):
    pass


def _write_private(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    os.chmod(path.parent, 0o700)
    tmp = path.with_suffix(path.suffix + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(text)
    os.replace(tmp, path)


def load_client() -> tuple[str, str]:
    if not CLIENT_FILE.exists():
        raise AuthError(f"No OAuth client file at {CLIENT_FILE}. {LOGIN_HINT}")
    data = json.loads(CLIENT_FILE.read_text())
    if "installed" not in data:
        raise AuthError(
            "The OAuth client file is not a 'Desktop app' client. "
            "Create one in Google Cloud Console > Credentials and download its JSON."
        )
    client = data["installed"]
    return client["client_id"], client["client_secret"]


def _post_form(url: str, fields: dict[str, str]) -> dict:
    body = urllib.parse.urlencode(fields).encode()
    req = urllib.request.Request(url, data=body, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        raw = e.read().decode(errors="replace")
        try:
            err = json.loads(raw)
            detail = err.get("error_description") or err.get("error") or raw
            code = err.get("error", "")
        except json.JSONDecodeError:
            detail, code = raw, ""
        if code == "invalid_grant":
            raise AuthError(
                f"Google rejected the saved sign-in ({detail}). {LOGIN_HINT}"
            ) from None
        raise AuthError(f"Google token endpoint error {e.code}: {detail}") from None


def load_token() -> dict:
    if not TOKEN_FILE.exists():
        raise AuthError(f"Not signed in to Google yet. {LOGIN_HINT}")
    return json.loads(TOKEN_FILE.read_text())


def get_access_token(force_refresh: bool = False) -> str:
    """Return a valid access token, refreshing it when it is about to expire."""
    token = load_token()
    if not force_refresh and token.get("expires_at", 0) - time.time() > 60:
        return token["access_token"]
    if not token.get("refresh_token"):
        raise AuthError(f"The saved sign-in has no refresh token. {LOGIN_HINT}")
    client_id, client_secret = load_client()
    fresh = _post_form(
        TOKEN_URL,
        {
            "grant_type": "refresh_token",
            "refresh_token": token["refresh_token"],
            "client_id": client_id,
            "client_secret": client_secret,
        },
    )
    token["access_token"] = fresh["access_token"]
    token["expires_at"] = time.time() + int(fresh.get("expires_in", 3600))
    if fresh.get("scope"):
        token["scope"] = fresh["scope"]
    _write_private(TOKEN_FILE, json.dumps(token, indent=2))
    return token["access_token"]


def granted_scopes() -> list[str]:
    return load_token().get("scope", "").split()


def has_revenue_scope() -> bool:
    return REVENUE_SCOPE in granted_scopes()


def login(revenue: bool, client_secret_path: str | None, open_browser: bool = True) -> None:
    if client_secret_path:
        src = Path(client_secret_path).expanduser()
        data = json.loads(src.read_text())
        if "installed" not in data:
            raise AuthError(f"{src.name} is not a 'Desktop app' OAuth client.")
        _write_private(CLIENT_FILE, json.dumps(data))
    client_id, client_secret = load_client()

    scopes = BASE_SCOPES + ([REVENUE_SCOPE] if revenue else [])
    state = secrets.token_urlsafe(24)
    verifier = secrets.token_urlsafe(64)
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
        .rstrip(b"=")
        .decode()
    )
    result: dict[str, str] = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if "code" not in query and "error" not in query:
                self.send_response(404)
                self.end_headers()
                return
            if query.get("state", [""])[0] != state:
                result["error"] = "state mismatch"
            elif "error" in query:
                result["error"] = query["error"][0]
            else:
                result["code"] = query["code"][0]
            ok = "code" in result
            self.send_response(200 if ok else 400)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            message = (
                "Signed in. You can close this tab and go back to Claude."
                if ok
                else f"Sign-in failed: {result.get('error')}"
            )
            self.wfile.write(
                f"<html><body style='font-family:system-ui;padding:3rem'>"
                f"<h2>YouTube Analytics connector</h2><p>{message}</p></body></html>".encode()
            )

        def log_message(self, *args):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    server.timeout = 1
    redirect_uri = f"http://127.0.0.1:{server.server_address[1]}"
    url = AUTH_URL + "?" + urllib.parse.urlencode(
        {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": " ".join(scopes),
            "access_type": "offline",
            "prompt": "consent",
            "state": state,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
        }
    )
    print("Opening Google sign-in in your browser. If it does not open, visit:\n")
    print(url + "\n", flush=True)
    if open_browser:
        webbrowser.open(url)

    deadline = time.time() + 600
    try:
        while not result and time.time() < deadline:
            server.handle_request()
    finally:
        server.server_close()
    if "code" not in result:
        raise AuthError(f"Sign-in did not complete: {result.get('error', 'timed out')}")

    token = _post_form(
        TOKEN_URL,
        {
            "grant_type": "authorization_code",
            "code": result["code"],
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": redirect_uri,
            "code_verifier": verifier,
        },
    )
    if not token.get("refresh_token"):
        raise AuthError("Google did not return a refresh token; try signing in again.")
    saved = {
        "access_token": token["access_token"],
        "refresh_token": token["refresh_token"],
        "expires_at": time.time() + int(token.get("expires_in", 3600)),
        "scope": token.get("scope", " ".join(scopes)),
    }
    _write_private(TOKEN_FILE, json.dumps(saved, indent=2))
    print("Signed in. Token saved to", TOKEN_FILE)


def status() -> None:
    print("Client file:", "present" if CLIENT_FILE.exists() else "missing", f"({CLIENT_FILE})")
    if not TOKEN_FILE.exists():
        print("Token: not signed in")
        return
    token = load_token()
    print("Token: present")
    print("Revenue access:", "yes" if REVENUE_SCOPE in token.get("scope", "") else "no")
    for scope in token.get("scope", "").split():
        print("  scope:", scope)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p_login = sub.add_parser("login", help="Sign in with Google in your browser")
    p_login.add_argument("--revenue", action="store_true", help="Also request read-only revenue data")
    p_login.add_argument("--client-secret", help="Path to the Desktop OAuth client JSON (copied into the config folder)")
    p_login.add_argument("--no-browser", action="store_true", help="Print the sign-in URL instead of opening it")
    sub.add_parser("status", help="Show what is saved")
    args = parser.parse_args()
    try:
        if args.command == "login":
            login(args.revenue, args.client_secret, open_browser=not args.no_browser)
        else:
            status()
    except AuthError as e:
        sys.exit(f"Error: {e}")


if __name__ == "__main__":
    main()
