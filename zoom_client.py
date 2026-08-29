"""Zoom API client -- Server-to-Server OAuth token handling + thin request
wrapper shared by every handler module.

WHY SERVER-TO-SERVER OAUTH, NOT USER-LEVEL OAUTH.

Per developers.zoom.us/docs/internal-apps/s2s-oauth/ (checked 2026-08-29),
Zoom offers two OAuth models: a "General App" (Authorization Code, requires
Zoom Marketplace publish + review, acts on behalf of an installing user) and
a "Server-to-Server OAuth" internal app (account_credentials grant, no user
interaction, account admin authorizes scopes once). This connector targets
the account-level Server-to-Server model -- same "the user owns their own
account, we call it as them" shape as every other BYOK-style connector in
this portfolio, without requiring a public Marketplace listing/review of
Zoom's own to use it.

WHY THE ACCESS TOKEN IS CACHED IN-MEMORY PER REQUEST, NOT PERSISTED.

Server-to-Server tokens live 1 hour and have no refresh token (per Zoom's
own docs) -- the only sane model is "mint a fresh token right before use,
every call" rather than trying to persist/refresh one across calls. This
costs one extra HTTP round trip per tool call but avoids an entire class of
stale-token bugs (expired token used, no refresh path, silent 401s).

WHY account_id / client_id / client_secret ARE THREE SEPARATE SECRETS.

Zoom's own docs list all three as required "app credentials" from the
Server-to-Server app's detail page in the Marketplace -- there is no way to
derive one from another, so all three must be collected and stored.
"""
from __future__ import annotations

import base64
from typing import Any

TOKEN_URL = "https://zoom.us/oauth/token"
BASE_URL = "https://api.zoom.us/v2"


class ZoomError(Exception):
    """Raised for any non-2xx Zoom response, with parsed detail."""

    def __init__(self, status_code: int, detail: str, raw: Any = None):
        self.status_code = status_code
        self.detail = detail
        self.raw = raw
        super().__init__(f"Zoom API error {status_code}: {detail}")


async def get_access_token(ctx, account_id: str, client_id: str, client_secret: str) -> str:
    """Mint a fresh Server-to-Server OAuth access token (account_credentials
    grant). Raises ZoomError on failure -- caller decides how to surface it.
    """
    basic = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
    headers = {
        "Authorization": f"Basic {basic}",
        "Content-Type": "application/x-www-form-urlencoded",
    }
    params = {"grant_type": "account_credentials", "account_id": account_id}
    resp = await ctx.http.post(TOKEN_URL, headers=headers, params=params)
    payload = _parse(resp)
    if resp.status_code >= 400:
        raise ZoomError(resp.status_code, _detail(payload), payload)
    token = payload.get("access_token")
    if not token:
        raise ZoomError(resp.status_code, "Zoom returned no access_token.", payload)
    return token


def _parse(resp) -> dict:
    try:
        return resp.json() if getattr(resp, "body", None) else {}
    except ValueError:
        return {"raw_text": resp.text() if hasattr(resp, "text") else ""}


def _detail(payload: Any) -> str:
    if isinstance(payload, dict):
        return str(payload.get("message") or payload.get("reason") or payload)
    return str(payload)


async def request(
    ctx,
    account_id: str,
    client_id: str,
    client_secret: str,
    method: str,
    path: str,
    *,
    params: dict | None = None,
    json_body: dict | None = None,
) -> dict:
    """Single Zoom API call: mints a fresh token, then makes the request.
    Raises ZoomError on any non-2xx. Returns parsed JSON body (or {} for 204).

    WHY `ctx.http`, NOT A DIRECT HTTPX CLIENT -- same reasoning every other
    connector in this portfolio documents (shared pool in prod, MockHTTP in
    tests via imperal_sdk.testing.MockContext).
    """
    token = await get_access_token(ctx, account_id, client_id, client_secret)
    url = f"{BASE_URL}{path}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    method_fn = getattr(ctx.http, method.lower())
    try:
        resp = await method_fn(url, headers=headers, params=params, json=json_body)
    except Exception as exc:  # pragma: no cover -- network/transport failure
        raise ZoomError(0, f"Network error calling Zoom: {exc}") from exc

    if resp.status_code == 204:
        return {}

    payload = _parse(resp)
    if resp.status_code >= 400:
        raise ZoomError(resp.status_code, _detail(payload), payload)
    return payload


def page_params(next_page_token: str = "", page_size: int = 30) -> dict:
    """Zoom's own cursor pagination: next_page_token + page_size (max 300
    on most list endpoints, but 30 is a safe conservative default)."""
    out: dict = {"page_size": max(1, min(page_size, 300))}
    if next_page_token:
        out["next_page_token"] = next_page_token
    return out
