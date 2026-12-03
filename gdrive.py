"""مزامنة ebo clipboard عبر Google Drive (الفولدر المخفي الخاص بالبرنامج).

تسجيل الدخول بيتم في المتصفح (OAuth لتطبيقات سطح المكتب مع PKCE وعنوان
localhost مؤقت). البرنامج بياخد صلاحية drive.appdata بس، فمش بيشوف أي ملف
تاني في الدرايف. الـ refresh token بيتحفظ في Windows Credential Manager.
"""
import base64
import hashlib
import http.server
import json
import os
import secrets
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import webbrowser

from sync import NetworkError, Remote, SyncConflict, SyncError

SCOPES = "openid email https://www.googleapis.com/auth/drive.appdata"
DRIVE_API = "https://www.googleapis.com/drive/v3"
UPLOAD_API = "https://www.googleapis.com/upload/drive/v3"
FILE_NAME = "data.json"
KEYRING_SERVICE = "ClipMaster"
KEYRING_USER = "google-refresh-token"
CLIENT_FILE = "google_client.json"


# ---------------------------------------------------------------- إعدادات العميل
def _base_dir():
    return getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))


def load_client():
    path = os.path.join(_base_dir(), CLIENT_FILE)
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return None
    info = data.get("installed") or data.get("web") or {}
    if not info.get("client_id"):
        return None
    return info


def available():
    return load_client() is not None


# ---------------------------------------------------------------- التوكن
def load_refresh_token(store):
    try:
        import keyring
        token = keyring.get_password(KEYRING_SERVICE, KEYRING_USER)
        if token:
            return token
    except Exception:  # noqa: BLE001
        pass
    return store.get_setting("google_token_fallback") or ""


def save_refresh_token(store, token):
    try:
        import keyring
        keyring.set_password(KEYRING_SERVICE, KEYRING_USER, token)
        store.set_setting("google_token_fallback", None)
        return True
    except Exception:  # noqa: BLE001
        store.set_setting("google_token_fallback", token)
        return False


def clear_refresh_token(store):
    token = load_refresh_token(store)
    try:
        import keyring
        keyring.delete_password(KEYRING_SERVICE, KEYRING_USER)
    except Exception:  # noqa: BLE001
        pass
    store.set_setting("google_token_fallback", None)
    return token


def revoke(token, timeout=10):
    """إلغاء الصلاحية عند جوجل (بيتجاهل الأخطاء)."""
    if not token:
        return
    try:
        body = urllib.parse.urlencode({"token": token}).encode()
        request = urllib.request.Request("https://oauth2.googleapis.com/revoke", data=body, method="POST")
        urllib.request.urlopen(request, timeout=timeout).close()
    except Exception:  # noqa: BLE001
        pass


# ---------------------------------------------------------------- HTTP
def _request(method, url, *, data=None, headers=None, timeout=20):
    """بيرجع (status, bytes). أخطاء الشبكة بتطلع NetworkError."""
    request = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()
    except (urllib.error.URLError, OSError, TimeoutError) as error:
        reason = getattr(error, "reason", error)
        raise NetworkError(f"تعذر الاتصال بجوجل: {reason}") from error


def _json(raw):
    try:
        return json.loads(raw) if raw else {}
    except ValueError:
        return {}


def _token_request(client, fields, timeout=20):
    body = dict(fields, client_id=client["client_id"])
    if client.get("client_secret"):
        body["client_secret"] = client["client_secret"]
    status, raw = _request(
        "POST", client.get("token_uri") or "https://oauth2.googleapis.com/token",
        data=urllib.parse.urlencode(body).encode(),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=timeout,
    )
    payload = _json(raw)
    if status != 200:
        if payload.get("error") == "invalid_grant":
            raise SyncError("صلاحية جوجل انتهت أو اتلغت، سجّل دخول تاني من الإعدادات")
        raise SyncError(f"جوجل رفض الطلب: {payload.get('error_description') or payload.get('error') or status}")
    return payload


def _email_from_id_token(id_token):
    try:
        part = id_token.split(".")[1]
        part += "=" * (-len(part) % 4)
        return json.loads(base64.urlsafe_b64decode(part)).get("email") or ""
    except Exception:  # noqa: BLE001
        return ""


# ---------------------------------------------------------------- تسجيل الدخول
_DONE_PAGE = """<!doctype html><html dir="rtl" lang="ar"><meta charset="utf-8">
<title>ebo clipboard</title>
<body style="margin:0;height:100vh;display:flex;align-items:center;justify-content:center;
background:#03101A;color:#E6EAF2;font-family:Segoe UI,Tahoma,sans-serif;text-align:center">
<div><div style="font-size:42px;color:%s">%s</div><h2>%s</h2>
<p style="color:#8A93AD">%s</p></div></body></html>"""


class SignInCancelled(SyncError):
    pass


class SignInFlow:
    """تسجيل دخول في المتصفح. شغّل run() في thread، و cancel() لإلغائه."""

    def __init__(self, timeout=300):
        self.timeout = timeout
        self._server = None
        self._cancelled = False

    def cancel(self):
        self._cancelled = True
        server = self._server
        if server is not None:
            threading.Thread(target=server.shutdown, daemon=True).start()

    def run(self):
        client = load_client()
        if client is None:
            raise SyncError("ملف إعدادات جوجل مش موجود في البرنامج")
        verifier = secrets.token_urlsafe(64)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        state = secrets.token_urlsafe(24)
        result = {}

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                query = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
                if "code" not in query and "error" not in query:
                    self.send_response(404)
                    self.end_headers()
                    return
                if query.get("state", [""])[0] != state:
                    result["error"] = "state"
                elif "error" in query:
                    result["error"] = query["error"][0]
                else:
                    result["code"] = query["code"][0]
                ok = "code" in result
                page = _DONE_PAGE % (
                    ("#34D399", "✓", "تم تسجيل الدخول", "تقدر تقفل الصفحة دي وترجع للبرنامج")
                    if ok else
                    ("#F87171", "✕", "ماتمش تسجيل الدخول", "ارجع للبرنامج وجرّب تاني")
                )
                body = page.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                threading.Thread(target=self.server.shutdown, daemon=True).start()

            def log_message(self, *args):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        server.timeout = 1
        self._server = server
        redirect_uri = f"http://127.0.0.1:{server.server_address[1]}"
        params = {
            "client_id": client["client_id"],
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": SCOPES,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "state": state,
            "access_type": "offline",
            "prompt": "consent select_account",
        }
        auth_url = (client.get("auth_uri") or "https://accounts.google.com/o/oauth2/auth") + "?" + urllib.parse.urlencode(params)
        timer = threading.Timer(self.timeout, self.cancel)
        timer.daemon = True
        timer.start()
        try:
            if not self._cancelled:
                webbrowser.open(auth_url)
                server.serve_forever(poll_interval=0.3)
        finally:
            timer.cancel()
            server.server_close()
            self._server = None
        if "code" not in result:
            if self._cancelled or not result:
                raise SignInCancelled("اتلغى تسجيل الدخول")
            if result.get("error") == "access_denied":
                raise SignInCancelled("رفضت الصلاحية في صفحة جوجل")
            raise SyncError(f"فشل تسجيل الدخول: {result.get('error')}")
        tokens = _token_request(client, {
            "grant_type": "authorization_code",
            "code": result["code"],
            "code_verifier": verifier,
            "redirect_uri": redirect_uri,
        })
        refresh = tokens.get("refresh_token")
        if not refresh:
            raise SyncError("جوجل مارجعش refresh token، جرّب تاني")
        granted = tokens.get("scope", "")
        if "drive.appdata" not in granted:
            raise SyncError("لازم توافق على صلاحية حفظ بيانات البرنامج في درايف")
        return {"refresh_token": refresh, "email": _email_from_id_token(tokens.get("id_token", ""))}


# ---------------------------------------------------------------- الـ backend
class GoogleDriveBackend:
    """نفس واجهة GitHubBackend: check / head_commit / fetch / push / close.

    النسخة (commit) هي رقم الـ version بتاع الملف في درايف، وبيزيد مع كل تعديل.
    """

    def __init__(self, refresh_token, timeout=20, client=None):
        self.client = client or load_client()
        if self.client is None:
            raise SyncError("ملف إعدادات جوجل مش موجود في البرنامج")
        self.refresh_token = refresh_token
        self.timeout = timeout
        self._access = None
        self._expires = 0
        self.email = ""

    RETRY_DELAYS = (1, 3)

    def close(self):
        pass

    def _token(self):
        if self._access is None or time.time() > self._expires - 60:
            payload = _token_request(self.client, {
                "grant_type": "refresh_token",
                "refresh_token": self.refresh_token,
            }, timeout=self.timeout)
            self._access = payload["access_token"]
            self.email = _email_from_id_token(payload.get("id_token", "")) or self.email
            self._expires = time.time() + int(payload.get("expires_in", 3600))
        return self._access

    def _call(self, method, url, data=None, content_type=None):
        last_error = None
        for attempt in range(len(self.RETRY_DELAYS) + 1):
            if attempt:
                time.sleep(self.RETRY_DELAYS[attempt - 1])
            headers = {"Authorization": f"Bearer {self._token()}"}
            if content_type:
                headers["Content-Type"] = content_type
            try:
                status, raw = _request(method, url, data=data, headers=headers, timeout=self.timeout)
            except NetworkError as error:
                last_error = error
                continue
            if status == 401 and attempt == 0:
                self._access = None
                last_error = SyncError("Google 401")
                continue
            if status >= 500 or status == 429:
                last_error = SyncError(f"Google {status}")
                continue
            return status, raw
        if isinstance(last_error, NetworkError):
            raise last_error
        raise SyncError(f"جوجل درايف مش متاح دلوقتي ({last_error})")

    def _expect(self, status, raw, ok=(200,)):
        if status in ok:
            return _json(raw)
        payload = _json(raw)
        message = (payload.get("error") or {}).get("message", "") if isinstance(payload.get("error"), dict) else ""
        if status == 403:
            raise SyncError(f"جوجل درايف رفض الطلب: {message or 'صلاحية ناقصة'}")
        raise SyncError(f"Google Drive {status}: {message}")

    def _find(self):
        query = urllib.parse.urlencode({
            "spaces": "appDataFolder",
            "q": f"name = '{FILE_NAME}' and trashed = false",
            "fields": "files(id,version,modifiedTime)",
            "orderBy": "modifiedTime desc",
            "pageSize": "10",
        })
        status, raw = self._call("GET", f"{DRIVE_API}/files?{query}")
        files = self._expect(status, raw).get("files") or []
        return files[0] if files else None

    def check(self):
        status, raw = self._call("GET", f"{DRIVE_API}/about?fields=user(emailAddress)")
        user = (self._expect(status, raw).get("user") or {})
        return {"email": user.get("emailAddress", "")}

    def head_commit(self):
        meta = self._find()
        return str(meta["version"]) if meta else None

    def fetch(self):
        meta = self._find()
        if meta is None:
            return Remote(None, None, None)
        status, raw = self._call("GET", f"{DRIVE_API}/files/{meta['id']}?alt=media")
        if status == 404:
            return Remote(None, None, None)
        if status != 200:
            self._expect(status, raw)
        try:
            data = json.loads(raw.decode("utf-8")) if raw else None
        except ValueError:
            data = None
        return Remote(str(meta["version"]), meta["id"], data)

    def push(self, remote, state):
        text = json.dumps(state, ensure_ascii=False, indent=1, sort_keys=True).encode("utf-8")
        # درايف مافيهوش قفل للتعارض، فبنتأكد إن النسخة لسه زي ما سحبناها قبل الرفع.
        current = self._find()
        if remote.commit is None:
            if current is not None:
                raise SyncConflict("جهاز تاني أنشأ ملف المزامنة في نفس الوقت")
            boundary = "ebo" + uuid.uuid4().hex
            metadata = json.dumps({"name": FILE_NAME, "parents": ["appDataFolder"], "mimeType": "application/json"})
            body = (
                f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{metadata}\r\n"
                f"--{boundary}\r\nContent-Type: application/json\r\n\r\n"
            ).encode("utf-8") + text + f"\r\n--{boundary}--\r\n".encode("utf-8")
            status, raw = self._call("POST", f"{UPLOAD_API}/files?uploadType=multipart&fields=id,version",
                                     data=body, content_type=f"multipart/related; boundary={boundary}")
            return str(self._expect(status, raw)["version"])
        if current is None or str(current["version"]) != remote.commit or current["id"] != remote.tree:
            raise SyncConflict("جهاز تاني رفع تعديلات في نفس الوقت")
        status, raw = self._call("PATCH", f"{UPLOAD_API}/files/{remote.tree}?uploadType=media&fields=id,version",
                                 data=text, content_type="application/json")
        return str(self._expect(status, raw)["version"])

