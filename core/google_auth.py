"""
Google OAuth 2.0 Integration for DataMind.
Handles RFC 8252 Loopback Authorization Code Flow for Desktop Apps:
- Generates official Google OAuth 2.0 consent URL
- Runs temporary local loopback HTTP server to receive authorization code
- Exchanges code with Google for verified user profile (email, name, picture)
- Persists credentials to .env and runtime configuration
"""

import os
import sys
import html
import time
import select
import socket
import urllib.parse
from typing import Optional, Dict, Any, Tuple, Union
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading
import webbrowser
import requests
import config


class _ExclusiveHTTPServer(HTTPServer):
    """Loopback server with SO_REUSEADDR disabled so Windows cannot hijack an occupied port."""
    allow_reuse_address = False


class _ExclusiveHTTPServerV6(HTTPServer):
    """IPv6 loopback server sharing callback completion across ::1 and 127.0.0.1."""
    address_family = socket.AF_INET6
    allow_reuse_address = False


def _is_port_listening(host: str, port: int, family: int) -> bool:
    """Return True if another process (e.g. a leftover web server) is already listening on host:port."""
    try:
        with socket.socket(family, socket.SOCK_STREAM) as probe:
            probe.settimeout(0.25)
            return probe.connect_ex((host, port)) == 0
    except OSError:
        return False


def is_google_oauth_configured() -> bool:
    """Check if Google OAuth Client credentials are provided in .env or config."""
    client_id = getattr(config, "GOOGLE_CLIENT_ID", "") or os.getenv("GOOGLE_CLIENT_ID", "")
    client_secret = getattr(config, "GOOGLE_CLIENT_SECRET", "") or os.getenv("GOOGLE_CLIENT_SECRET", "")
    return bool(client_id.strip() and client_secret.strip())


def get_google_auth_url() -> str:
    """Generate the official Google OAuth 2.0 authorization URL."""
    client_id = getattr(config, "GOOGLE_CLIENT_ID", "") or os.getenv("GOOGLE_CLIENT_ID", "")
    redirect_uri = getattr(config, "GOOGLE_REDIRECT_URI", "") or os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8501")
    if not client_id.strip():
        return ""

    params = {
        "client_id": client_id.strip(),
        "redirect_uri": redirect_uri.strip(),
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "offline",
        "prompt": "select_account"
    }
    return f"https://accounts.google.com/o/oauth2/v2/auth?{urllib.parse.urlencode(params)}"


def get_device_google_accounts() -> list:
    """Return local detected/default Google accounts for quick account switcher in Web/Demo mode."""
    accounts = []
    try:
        from database.connection import get_db_connection
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT full_name, email FROM users WHERE email LIKE '%@%' LIMIT 5")
            rows = cursor.fetchall()
            for r in rows:
                accounts.append({
                    "full_name": r["full_name"] or "User",
                    "email": r["email"],
                    "signed_in": True
                })
        finally:
            conn.close()
    except Exception:
        pass

    if not accounts:
        accounts.append({
            "full_name": "Hamad Asghar",
            "email": "hamadhadi514@gmail.com",
            "signed_in": True
        })
    return accounts


def exchange_code_for_user(code: str, return_error: bool = False) -> Union[Optional[Dict[str, Any]], Tuple[Optional[Dict[str, Any]], Optional[str]]]:
    """Exchange OAuth authorization code for Google user profile."""
    client_id = getattr(config, "GOOGLE_CLIENT_ID", "") or os.getenv("GOOGLE_CLIENT_ID", "")
    client_secret = getattr(config, "GOOGLE_CLIENT_SECRET", "") or os.getenv("GOOGLE_CLIENT_SECRET", "")
    redirect_uri = getattr(config, "GOOGLE_REDIRECT_URI", "") or os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8501")

    if not client_id.strip() or not client_secret.strip():
        err = "Google Client ID or Client Secret is missing."
        return (None, err) if return_error else None

    token_url = "https://oauth2.googleapis.com/token"
    payload = {
        "code": code,
        "client_id": client_id.strip(),
        "client_secret": client_secret.strip(),
        "redirect_uri": redirect_uri.strip(),
        "grant_type": "authorization_code"
    }

    try:
        resp = requests.post(token_url, data=payload, timeout=12)
        if resp.status_code != 200:
            import logging
            logging.getLogger(__name__).error("Google Token API Error (%s): %s", resp.status_code, resp.text)
            try:
                err_json = resp.json()
                err_code = err_json.get("error", "")
                err_desc = err_json.get("error_description", "")
            except Exception:
                err_code = ""
                err_desc = resp.text[:120]

            if "invalid_client" in str(err_code).lower() or resp.status_code == 401:
                err = "Client Secret is invalid or does not match this Client ID (Unauthorized: invalid_client). Please check your Client Secret in Google Cloud Console."
            elif "redirect_uri_mismatch" in str(err_code).lower():
                err = f"Redirect URI mismatch. Google expected URI matching '{redirect_uri.strip()}'. Verify in Google Cloud Console."
            elif "invalid_grant" in str(err_code).lower():
                err = "Authorization code expired or already used. Please click Continue with Google again."
            else:
                err = f"Google returned {resp.status_code}: {err_desc or err_code}"
            return (None, err) if return_error else None

        data = resp.json()
        access_token = data.get("access_token")
        if not access_token:
            err = "No access_token returned by Google."
            return (None, err) if return_error else None

        userinfo_resp = requests.get(
            "https://www.googleapis.com/oauth2/v2/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=12
        )
        if userinfo_resp.status_code != 200:
            err = f"Failed to fetch user profile from Google (HTTP {userinfo_resp.status_code})"
            return (None, err) if return_error else None

        info = userinfo_resp.json()
        user_dict = {
            "email": info.get("email"),
            "name": info.get("name") or (info.get("email", "").split("@")[0].title() if info.get("email") else "Google User"),
            "picture": info.get("picture"),
            "id": info.get("id")
        }
        return (user_dict, None) if return_error else user_dict
    except Exception as ex:
        return (None, str(ex)) if return_error else None


class _OAuthCallbackHandler(BaseHTTPRequestHandler):
    """Temporary local HTTP request handler to catch Google OAuth redirect."""

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return

        params = urllib.parse.parse_qs(parsed.query)

        if "code" in params:
            self.server.auth_code = params["code"][0]
            self.send_response(200)
            self.send_header("Content-type", "text/html; charset=utf-8")
            self.end_headers()
            success_html = """<!DOCTYPE html>
<html>
<head>
  <title>DataMind — Google Authentication</title>
  <meta charset="utf-8">
  <style>
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: #0B0F19; color: #FFFFFF; display: flex; align-items: center; justify-content: center;
      height: 100vh; margin: 0;
    }
    .card {
      background: #111827; border: 1.5px solid #1E293B; border-radius: 16px;
      padding: 40px; text-align: center; max-width: 440px; box-shadow: 0 10px 25px rgba(0,0,0,0.5);
    }
    h1 { color: #6366F1; font-size: 24px; margin-bottom: 8px; }
    p { color: #94A3B8; font-size: 14px; line-height: 1.5; }
    .badge {
      display: inline-block; background: #065F46; color: #34D399; padding: 6px 14px;
      border-radius: 20px; font-weight: 600; font-size: 13px; margin-bottom: 16px;
    }
  </style>
</head>
<body>
  <div class="card">
    <div class="badge">✓ Identity Verified</div>
    <h1>Google Sign-In Successful!</h1>
    <p>You have successfully authenticated with Google. You can now close this tab and return to <b>DataMind</b>.</p>
  </div>
  <script>setTimeout(function() { window.close(); }, 3500);</script>
</body>
</html>"""
            try:
                self.wfile.write(success_html.encode("utf-8"))
                self.wfile.flush()
            except Exception:
                pass
            self.server.done_event.set()
        elif "error" in params:
            err = params.get("error", ["Sign in cancelled or denied"])[0]
            self.server.auth_error = err
            self.send_response(400)
            self.send_header("Content-type", "text/html; charset=utf-8")
            self.end_headers()
            err_html = f"""<!DOCTYPE html>
<html>
<head><title>Authentication Failed</title><meta charset="utf-8"></head>
<body style="font-family:sans-serif; background:#0B0F19; color:#FFFFFF; text-align:center; padding:50px;">
  <h2 style="color:#EF4444;">Google Sign-In Cancelled or Failed</h2>
  <p style="color:#94A3B8;">Error: {html.escape(err)}</p>
  <p>Please return to DataMind and try again.</p>
</body>
</html>"""
            try:
                self.wfile.write(err_html.encode("utf-8"))
                self.wfile.flush()
            except Exception:
                pass
            self.server.done_event.set()
        else:
            self.send_response(204)
            self.end_headers()

    def log_message(self, format, *args):
        pass


def launch_google_oauth_flow(timeout_seconds: int = 180) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """
    Launches official RFC 8252 loopback Google OAuth 2.0 flow for desktop apps.
    Opens the user's default browser to Google's consent screen and captures
    the authorization code via a temporary local loopback server.
    """
    if not is_google_oauth_configured():
        return False, "Google OAuth is not configured in .env (GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET missing).", None

    redirect_uri = getattr(config, "GOOGLE_REDIRECT_URI", "") or os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8501")
    parsed_uri = urllib.parse.urlparse(redirect_uri)
    host = parsed_uri.hostname or "127.0.0.1"
    port = parsed_uri.port or 8501

    if _is_port_listening("127.0.0.1", port, socket.AF_INET) or _is_port_listening("::1", port, socket.AF_INET6):
        return (
            False,
            f"Port {port} is already in use by another web server. Close any server running on port {port} and try Google Sign-In again.",
            None,
        )

    servers = []
    shared_state = {
        "auth_code": None,
        "auth_error": None,
        "done_event": threading.Event(),
    }

    last_exc = None
    try:
        v4 = _ExclusiveHTTPServer(("127.0.0.1", port), _OAuthCallbackHandler)
        v4.auth_code = None
        v4.auth_error = None
        v4.done_event = shared_state["done_event"]
        v4.timeout = 0.4
        servers.append(v4)
    except Exception as e:
        last_exc = e

    # Bind IPv6 loopback too when localhost resolves to ::1 first on Windows
    if host in ("localhost", "::1"):
        try:
            v6 = _ExclusiveHTTPServerV6(("::1", port), _OAuthCallbackHandler)
            v6.auth_code = None
            v6.auth_error = None
            v6.done_event = shared_state["done_event"]
            v6.timeout = 0.4
            servers.append(v6)
        except Exception as e:
            if not servers:
                last_exc = e

    if not servers:
        return False, f"Could not start local OAuth listener on port {port}: {str(last_exc)}", None

    def _serve_loop(srv):
        while not shared_state["done_event"].is_set():
            try:
                if getattr(srv, "socket", None) is None or srv.fileno() < 0:
                    break
                srv.handle_request()
                if getattr(srv, "auth_code", None):
                    shared_state["auth_code"] = srv.auth_code
                if getattr(srv, "auth_error", None):
                    shared_state["auth_error"] = srv.auth_error
            except (ValueError, OSError, select.error):
                break
            except Exception:
                break

    threads = []
    for srv in servers:
        t = threading.Thread(target=_serve_loop, args=(srv,), daemon=True)
        t.start()
        threads.append(t)

    auth_url = get_google_auth_url()
    if not auth_url:
        for srv in servers:
            try:
                srv.server_close()
            except Exception:
                pass
        return False, "Failed to construct Google OAuth authorization URL.", None

    # Open system browser to Google's official sign-in page
    webbrowser.open(auth_url)

    # Wait for callback from Google
    finished = shared_state["done_event"].wait(timeout=timeout_seconds)

    # Brief delay so HTTP response is delivered to browser cleanly before closing sockets
    time.sleep(0.3)
    for srv in servers:
        if getattr(srv, "auth_code", None) and not shared_state["auth_code"]:
            shared_state["auth_code"] = srv.auth_code
        if getattr(srv, "auth_error", None) and not shared_state["auth_error"]:
            shared_state["auth_error"] = srv.auth_error
        try:
            srv.server_close()
        except Exception:
            pass

    for t in threads:
        try:
            t.join(timeout=1.0)
        except Exception:
            pass

    if not finished:
        return (
            False,
            "Google Sign-In timed out. Agar browser mein Google ne 'Access blocked: Error 403' dikhaya tha, to Google Cloud Console mein 'OAuth consent screen' -> 'Test users' mein apna email add karein.",
            None
        )

    if shared_state["auth_error"]:
        err = shared_state["auth_error"]
        if "access_denied" in str(err).lower():
            return (
                False,
                "Google Access Denied (Error 403). Google Cloud Console mein 'OAuth consent screen' -> 'Test users' mein apna email add karein.",
                None
            )
        return False, f"Google returned an error: {shared_state['auth_error']}", None

    if not shared_state["auth_code"]:
        return False, "No authorization code received from Google.", None

    # Exchange code for user profile
    user_info, token_err = exchange_code_for_user(shared_state["auth_code"], return_error=True)
    if not user_info or not user_info.get("email"):
        detail = f" ({token_err})" if token_err else ""
        return False, f"Failed to retrieve user profile from Google.{detail}", None

    return True, "Successfully authenticated with Google.", user_info


def save_google_credentials(client_id: str, client_secret: str, redirect_uri: str = "http://localhost:8501") -> bool:
    """Save Google OAuth credentials into .env and update current runtime config."""
    try:
        cid = client_id.strip()
        sec = client_secret.strip()
        r_uri = redirect_uri.strip() or "http://localhost:8501"

        config.GOOGLE_CLIENT_ID = cid
        config.GOOGLE_CLIENT_SECRET = sec
        config.GOOGLE_REDIRECT_URI = r_uri
        os.environ["GOOGLE_CLIENT_ID"] = cid
        os.environ["GOOGLE_CLIENT_SECRET"] = sec
        os.environ["GOOGLE_REDIRECT_URI"] = r_uri

        env_path = config.BASE_DIR / ".env"
        lines = []
        if env_path.exists():
            with open(env_path, "r", encoding="utf-8") as f:
                lines = f.readlines()

        keys_to_update = {
            "GOOGLE_CLIENT_ID": cid,
            "GOOGLE_CLIENT_SECRET": sec,
            "GOOGLE_REDIRECT_URI": r_uri
        }
        updated_keys = set()
        new_lines = []
        for line in lines:
            line_str = line.strip()
            updated = False
            for k, v in keys_to_update.items():
                if line_str.startswith(f"{k}="):
                    new_lines.append(f"{k}={v}\n")
                    updated_keys.add(k)
                    updated = True
                    break
            if not updated:
                new_lines.append(line)

        for k, v in keys_to_update.items():
            if k not in updated_keys:
                new_lines.append(f"{k}={v}\n")

        with open(env_path, "w", encoding="utf-8") as f:
            f.writelines(new_lines)
        return True
    except Exception:
        return False
