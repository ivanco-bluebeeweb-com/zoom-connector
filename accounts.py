"""Connect/disconnect Zoom, account profile -- validate-before-save pattern:
mints a real Server-to-Server OAuth token AND calls /users/me before saving
any of the three credential values, so a bad paste is rejected immediately.
"""
from __future__ import annotations

from imperal_sdk import ActionResult, sdl

import zoom_client as zc
from app import ext, chat
from models import (
    NoParams,
    ConnectZoomParams, ProviderConnection, ZoomUserProfile,
)

_ACCOUNT_ID = "zoom_account_id"
_CLIENT_ID = "zoom_client_id"
_CLIENT_SECRET = "zoom_client_secret"


async def _get_creds(ctx) -> tuple[str, str, str]:
    account_id = (await ctx.secrets.get(_ACCOUNT_ID)) or ""
    client_id = (await ctx.secrets.get(_CLIENT_ID)) or ""
    client_secret = (await ctx.secrets.get(_CLIENT_SECRET)) or ""
    return account_id, client_id, client_secret


@chat.function(
    name="connect_zoom", data_model=ProviderConnection,
    description=(
        "Connect your own Zoom account via Server-to-Server OAuth, after "
        "checking the credentials actually work. Create a Server-to-Server "
        "OAuth app at marketplace.zoom.us (Develop > Build App) to get "
        "your Account ID, Client ID, and Client Secret."
    ),
)
async def connect_zoom(ctx, params: ConnectZoomParams) -> ActionResult:
    account_id = (params.account_id or "").strip()
    client_id = (params.client_id or "").strip()
    client_secret = (params.client_secret or "").strip()
    if not (account_id and client_id and client_secret):
        return ActionResult.error("Account ID, Client ID, and Client Secret are all required.")
    try:
        payload = await zc.request(ctx, account_id, client_id, client_secret, "GET", "/users/me")
    except zc.ZoomError as exc:
        return ActionResult.error(f"Zoom rejected these credentials: {exc.detail}")
    except Exception as exc:  # network/timeout etc.
        return ActionResult.error(f"Could not reach Zoom to verify the credentials: {exc}")

    detail = payload.get("email", "") or payload.get("display_name", "")
    await ctx.secrets.set(_ACCOUNT_ID, account_id)
    await ctx.secrets.set(_CLIENT_ID, client_id)
    await ctx.secrets.set(_CLIENT_SECRET, client_secret)
    return ActionResult.success(
        ProviderConnection(id="zoom", title="Zoom", connected=True, detail=detail),
        summary=f"Zoom connected{f' ({detail})' if detail else ''}.",
    )


@chat.function(
    name="disconnect_zoom", data_model=ProviderConnection,
    description=(
        "Disconnect Zoom: deletes the saved Server-to-Server OAuth "
        "credentials. Nothing in your Zoom account is changed -- meetings, "
        "webinars, recordings, and users all stay exactly as they are; "
        "only this connector's access to them stops."
    ),
)
async def disconnect_zoom(ctx, params: NoParams) -> ActionResult:
    await ctx.secrets.delete(_ACCOUNT_ID)
    await ctx.secrets.delete(_CLIENT_ID)
    await ctx.secrets.delete(_CLIENT_SECRET)
    return ActionResult.success(
        ProviderConnection(id="zoom", title="Zoom", connected=False),
        summary="Zoom disconnected.",
    )


@chat.function(
    name="get_zoom_connection", data_model=ProviderConnection,
    description="Check whether Zoom is currently connected (does not reveal the saved credentials).",
)
async def get_zoom_connection(ctx, params: NoParams) -> ActionResult:
    account_id, client_id, client_secret = await _get_creds(ctx)
    connected = bool(account_id and client_id and client_secret)
    return ActionResult.success(
        ProviderConnection(id="zoom", title="Zoom", connected=connected),
        summary="Zoom is connected." if connected else "Zoom is not connected yet.",
    )


@chat.function(
    name="get_zoom_profile", data_model=ZoomUserProfile,
    description="Read the connected Zoom account's own user profile: email, display name, account id, and plan type.",
)
async def get_zoom_profile(ctx, params: NoParams) -> ActionResult:
    account_id, client_id, client_secret = await _get_creds(ctx)
    if not (account_id and client_id and client_secret):
        return ActionResult.error("Zoom is not connected yet. Call connect_zoom first.")
    payload = await zc.request(ctx, account_id, client_id, client_secret, "GET", "/users/me")
    return ActionResult.success(
        ZoomUserProfile(
            id=payload.get("id", ""),
            email=payload.get("email", ""),
            display_name=(f"{payload.get('first_name','')} {payload.get('last_name','')}").strip(),
            account_id=payload.get("account_id", ""),
            plan_type=str(payload.get("type", "")),
        ),
        summary="Read Zoom profile.",
    )
