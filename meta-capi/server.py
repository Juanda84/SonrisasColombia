"""Minimal same-origin relay for Meta Conversions API.

The access token is read only from the runtime environment. It is never returned
to the browser, written to generated assets, or included in logs.
"""
import ipaddress
import json
import os
import re
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

HOST = "0.0.0.0"
PORT = int(os.getenv("PORT", "8080"))
PIXEL_ID = os.getenv("META_PIXEL_ID", "4805018319773492").strip()
ACCESS_TOKEN = os.getenv("META_CAPI_TOKEN", "").strip()
API_VERSION = os.getenv("META_API_VERSION", "v25.0").strip()
TEST_EVENT_CODE = os.getenv("META_TEST_EVENT_CODE", "").strip()
SITE_URL = os.getenv("PUBLIC_SITE_URL", "https://sonrisascolombia.com").rstrip("/")
SITE = urlparse(SITE_URL)
ALLOWED_EVENTS = {"Contact"}
MAX_BODY = 8192

if not re.fullmatch(r"\d{8,20}", PIXEL_ID):
    raise SystemExit("META_PIXEL_ID must be numeric")
if not re.fullmatch(r"v\d+\.\d+", API_VERSION):
    raise SystemExit("META_API_VERSION must look like v25.0")
if SITE.scheme != "https" or not SITE.netloc:
    raise SystemExit("PUBLIC_SITE_URL must be an absolute HTTPS URL")


def clean_text(value, limit=300):
    return value[:limit] if isinstance(value, str) else ""


def valid_cookie(value, prefix):
    value = clean_text(value, 200)
    return value if not value or value.startswith(prefix) else ""


class Handler(BaseHTTPRequestHandler):
    server_version = "SonrisasMetaRelay/1.0"

    def log_message(self, fmt, *args):
        # Never log bodies, query strings, or secrets.
        print(f"meta-capi {self.address_string()} {fmt % args}")

    def reply(self, status, payload=None):
        body = b"" if payload is None else json.dumps(payload, separators=(",", ":")).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def do_GET(self):
        if self.path != "/health":
            return self.reply(404, {"ok": False})
        self.reply(200, {"ok": True, "configured": bool(ACCESS_TOKEN)})

    def do_POST(self):
        if self.path != "/events":
            return self.reply(404, {"ok": False})
        if not ACCESS_TOKEN:
            return self.reply(503, {"ok": False, "error": "not_configured"})
        origin = self.headers.get("Origin", "")
        if origin and origin.rstrip("/") != SITE_URL:
            return self.reply(403, {"ok": False, "error": "invalid_origin"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self.reply(400, {"ok": False, "error": "invalid_length"})
        if length < 2 or length > MAX_BODY:
            return self.reply(413, {"ok": False, "error": "invalid_size"})
        try:
            data = json.loads(self.rfile.read(length))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return self.reply(400, {"ok": False, "error": "invalid_json"})

        event_name = data.get("event_name")
        event_id = clean_text(data.get("event_id"), 160)
        source_url = clean_text(data.get("event_source_url"), 1000)
        source = urlparse(source_url)
        if event_name not in ALLOWED_EVENTS or not event_id:
            return self.reply(400, {"ok": False, "error": "invalid_event"})
        if source.scheme != "https" or source.netloc != SITE.netloc:
            return self.reply(400, {"ok": False, "error": "invalid_source"})

        user_data = {"client_user_agent": clean_text(self.headers.get("User-Agent", ""), 500)}
        raw_ip = self.headers.get("X-Real-IP", "").strip()
        try:
            user_data["client_ip_address"] = str(ipaddress.ip_address(raw_ip))
        except ValueError:
            pass
        fbp = valid_cookie(data.get("fbp"), "fb.1.")
        fbc = valid_cookie(data.get("fbc"), "fb.1.")
        if fbp:
            user_data["fbp"] = fbp
        if fbc:
            user_data["fbc"] = fbc

        custom = data.get("custom_data") if isinstance(data.get("custom_data"), dict) else {}
        custom_data = {
            key: clean_text(custom.get(key), 200)
            for key in ("content_name", "content_category")
            if clean_text(custom.get(key), 200)
        }
        event = {
            "event_name": event_name,
            "event_time": int(time.time()),
            "event_id": event_id,
            "action_source": "website",
            "event_source_url": source_url,
            "user_data": user_data,
        }
        referrer = clean_text(data.get("referrer_url"), 1000)
        if referrer:
            event["referrer_url"] = referrer
        if custom_data:
            event["custom_data"] = custom_data

        form = {"access_token": ACCESS_TOKEN, "data": json.dumps([event], separators=(",", ":"))}
        if TEST_EVENT_CODE:
            form["test_event_code"] = TEST_EVENT_CODE
        request = Request(
            f"https://graph.facebook.com/{API_VERSION}/{PIXEL_ID}/events",
            data=urlencode(form).encode(),
            headers={"Content-Type": "application/x-www-form-urlencoded", "User-Agent": "SonrisasColombia/1.0"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=6) as response:
                response.read(4096)
            self.reply(202, {"ok": True})
        except HTTPError as error:
            raw_error = error.read(4096)
            safe_error = {
                "ok": False,
                "error": "meta_rejected_event",
                "status": error.code,
            }
            try:
                meta_error = json.loads(raw_error).get("error", {})
                if isinstance(meta_error.get("code"), int):
                    safe_error["meta_code"] = meta_error["code"]
                if isinstance(meta_error.get("error_subcode"), int):
                    safe_error["meta_subcode"] = meta_error["error_subcode"]
                if isinstance(meta_error.get("type"), str):
                    safe_error["meta_type"] = clean_text(meta_error["type"], 80)
            except (UnicodeDecodeError, json.JSONDecodeError, AttributeError):
                pass
            self.reply(502, safe_error)
        except (URLError, TimeoutError):
            self.reply(502, {"ok": False, "error": "meta_unavailable"})


if __name__ == "__main__":
    print(f"meta-capi listening on {PORT}; configured={bool(ACCESS_TOKEN)}")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
