"""Sign in with ChatGPT for local open-source use."""

from __future__ import annotations

import base64
import hashlib
import json
import secrets
import threading
import time
import urllib.parse
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import httpx
import jwt

from nukta_cheen.paths import config_dir, write_private
from nukta_cheen.providers.base import ProviderError
from nukta_cheen.providers.openai_provider import complete_responses

ISSUER = "https://auth.openai.com"
AUTHORIZE_URL = "https://auth.openai.com/api/accounts/authorize"
TOKEN_URL = "https://auth.openai.com/api/accounts/oauth/token"
JWKS_URL = "https://auth.openai.com/.well-known/jwks.json"
RESOURCE = "https://api.openai.com/v1"
SCOPES = "openid profile email offline_access resource.invoke chatgpt.tokens.use.direct"
AGENT_NAME = "Nukta Cheen"
CALLBACK_PATH = "/auth/callback"


def _host_id() -> str:
    path = config_dir() / "host_id"
    if path.exists():
        return path.read_text(encoding="utf-8").strip()
    host_id = f"urn:uuid:{__import__('uuid').uuid4()}"
    write_private(path, host_id + "\n")
    return host_id


def credentials_path() -> Path:
    return config_dir() / "chatgpt.json"


def load_credentials() -> dict | None:
    path = credentials_path()
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def save_credentials(record: dict) -> None:
    write_private(credentials_path(), json.dumps(record, indent=2) + "\n")


def _pkce() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(64)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


def _validate_id_token(id_token: str, client_id: str, nonce: str) -> dict:
    jwk_client = jwt.PyJWKClient(JWKS_URL)
    signing_key = jwk_client.get_signing_key_from_jwt(id_token)
    claims = jwt.decode(
        id_token,
        signing_key.key,
        algorithms=["RS256"],
        audience=client_id,
        issuer=ISSUER,
    )
    if claims.get("nonce") != nonce:
        raise ProviderError("ChatGPT sign-in returned a mismatched nonce.")
    if not claims.get("sub"):
        raise ProviderError("ChatGPT sign-in did not return an account identity.")
    return claims


class _CallbackHandler(BaseHTTPRequestHandler):
    result: dict = {}
    expected_state = ""

    def do_GET(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path != CALLBACK_PATH:
            self.send_response(404)
            self.end_headers()
            return
        query = urllib.parse.parse_qs(parsed.query)
        _CallbackHandler.result = {key: values[0] for key, values in query.items()}
        body = b"Nukta Cheen sign-in finished. You can return to the terminal."
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:  # noqa: A003
        return


def login(timeout_seconds: int = 300) -> dict:
    saved = load_credentials()
    verifier, challenge = _pkce()
    state = secrets.token_urlsafe(24)
    nonce = secrets.token_urlsafe(24)
    host_id = _host_id()

    server = HTTPServer(("127.0.0.1", 0), _CallbackHandler)
    port = server.server_address[1]
    redirect_uri = f"http://127.0.0.1:{port}{CALLBACK_PATH}"
    _CallbackHandler.result = {}

    thread = threading.Thread(target=server.handle_request, daemon=True)
    thread.start()

    params = {
        "response_type": "code",
        "redirect_uri": redirect_uri,
        "scope": SCOPES,
        "resource": RESOURCE,
        "state": state,
        "nonce": nonce,
        "code_challenge_method": "S256",
        "code_challenge": challenge,
        "ext_agent_host_id": host_id,
    }
    if saved and saved.get("client_id"):
        params["client_id"] = saved["client_id"]
        if saved.get("id_token"):
            params["id_token_hint"] = saved["id_token"]
        if saved.get("email"):
            params["login_hint"] = saved["email"]
    else:
        params["client_id"] = "dynamic_agent_client"
        params["agent_name_hint"] = AGENT_NAME

    url = AUTHORIZE_URL + "?" + urllib.parse.urlencode(params)
    print("Open this URL to sign in with ChatGPT:")
    print(url)
    webbrowser.open(url)

    deadline = time.time() + timeout_seconds
    while time.time() < deadline and not _CallbackHandler.result:
        time.sleep(0.2)
    server.server_close()
    callback = _CallbackHandler.result
    if not callback:
        raise ProviderError("ChatGPT sign-in timed out before the browser returned.")
    if callback.get("state") != state:
        raise ProviderError("ChatGPT sign-in returned an unexpected state.")
    if callback.get("error"):
        raise ProviderError(f"ChatGPT sign-in failed: {callback['error']}")
    if not callback.get("code"):
        raise ProviderError("ChatGPT sign-in did not return an authorization code.")

    client_id = callback.get("client_id") or (saved or {}).get("client_id")
    if not client_id or client_id == "dynamic_agent_client":
        raise ProviderError("ChatGPT sign-in did not return an issued client id.")
    if saved and saved.get("client_id") and callback.get("client_id") and callback["client_id"] != saved["client_id"]:
        raise ProviderError("ChatGPT sign-in returned a different client id.")

    token = _exchange(
        {
            "grant_type": "authorization_code",
            "client_id": client_id,
            "code": callback["code"],
            "code_verifier": verifier,
            "redirect_uri": redirect_uri,
            "resource": RESOURCE,
        }
    )
    claims = _validate_id_token(token["id_token"], client_id, nonce)
    if saved and saved.get("subject") and claims["sub"] != saved["subject"]:
        raise ProviderError("ChatGPT sign-in returned a different account.")

    scopes = token.get("scope", "").split()
    record = {
        "email": claims.get("email", ""),
        "issuer": ISSUER,
        "subject": claims["sub"],
        "client_id": client_id,
        "ext_agent_host_id": host_id,
        "id_token": token["id_token"],
        "access_token": token["access_token"],
        "refresh_token": token.get("refresh_token", ""),
        "token_type": token.get("token_type", "Bearer"),
        "expires_in": token.get("expires_in", 3600),
        "expires_at": int(time.time()) + int(token.get("expires_in", 3600)),
        "scopes": scopes,
        "saved_at": datetime.now(timezone.utc).isoformat(),
    }
    save_credentials(record)
    return record


def _exchange(form: dict) -> dict:
    response = httpx.post(TOKEN_URL, data=form, timeout=30)
    if response.status_code != 200:
        raise ProviderError(f"ChatGPT token request failed: {response.status_code}")
    return response.json()


def refresh_credentials(record: dict) -> dict:
    if not record.get("refresh_token"):
        raise ProviderError("ChatGPT sign-in has no refresh token. Run /login again.")
    try:
        token = _exchange(
            {
                "grant_type": "refresh_token",
                "client_id": record["client_id"],
                "refresh_token": record["refresh_token"],
                "resource": RESOURCE,
            }
        )
    except ProviderError as exc:
        raise ProviderError("ChatGPT session expired. Run /login again.") from exc
    record["access_token"] = token["access_token"]
    record["refresh_token"] = token.get("refresh_token", record["refresh_token"])
    record["expires_in"] = token.get("expires_in", 3600)
    record["expires_at"] = int(time.time()) + int(record["expires_in"])
    if token.get("id_token"):
        record["id_token"] = token["id_token"]
    if token.get("scope"):
        record["scopes"] = token["scope"].split()
    save_credentials(record)
    return record


def current_access_token() -> str:
    record = load_credentials()
    if not record:
        raise ProviderError("Sign in with ChatGPT first. Run /login.")
    if "chatgpt.tokens.use.direct" not in record.get("scopes", []):
        raise ProviderError("This ChatGPT sign-in did not grant plan usage. Run /login and allow plan usage.")
    if int(record.get("expires_at", 0)) <= int(time.time()) + 60:
        record = refresh_credentials(record)
    return record["access_token"]


class ChatGPTProvider:
    name = "chatgpt"

    def ready(self) -> tuple[bool, str]:
        record = load_credentials()
        if not record:
            return False, "Sign in with ChatGPT first. Run /login."
        if "chatgpt.tokens.use.direct" not in record.get("scopes", []):
            return False, "ChatGPT plan usage is not granted. Run /login and allow plan usage."
        return True, f"Signed in with ChatGPT as {record.get('email') or record.get('subject')}."

    def list_models(self) -> list[str]:
        token = current_access_token()
        response = httpx.get(
            "https://api.openai.com/v1/models",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        if response.status_code != 200:
            raise ProviderError(f"Could not list ChatGPT models: {response.status_code}")
        payload = response.json()
        models = payload.get("models") or payload.get("data") or []
        names = []
        for model in models:
            if model.get("visibility") and model.get("visibility") != "list":
                continue
            slug = model.get("slug") or model.get("id")
            if slug:
                names.append(slug)
        return names

    def complete(self, messages: list[dict[str, str]], model: str) -> str:
        from openai import OpenAI

        if not model:
            models = self.list_models()
            if not models:
                raise ProviderError("No ChatGPT model is available for this account.")
            model = models[0]
        client = OpenAI(
            api_key=current_access_token(),
            base_url="https://api.openai.com/v1",
            max_retries=0,
        )
        try:
            return complete_responses(client, model, messages)
        except ProviderError:
            raise
        except Exception as exc:
            raise ProviderError(f"ChatGPT request failed: {exc}") from exc
