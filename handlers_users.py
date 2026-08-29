"""User management (list/get/create/update/deactivate, license assignment)
for Zoom Connector.
"""
from __future__ import annotations

from imperal_sdk import ActionResult, sdl

import zoom_client as zc
from app import chat
from accounts import _get_creds
from models import (
    ListUsersParams, GetUserParams, CreateUserParams, UpdateUserParams,
    DeactivateUserParams, ZoomUser,
)


async def _creds_or_error(ctx):
    account_id, client_id, client_secret = await _get_creds(ctx)
    if not (account_id and client_id and client_secret):
        return None, ActionResult.error("Zoom is not connected yet. Call connect_zoom first.")
    return (account_id, client_id, client_secret), None


def _to_user(row: dict) -> ZoomUser:
    return ZoomUser(
        id=row.get("id", ""),
        email=row.get("email", ""),
        first_name=row.get("first_name", ""),
        last_name=row.get("last_name", ""),
        user_type=int(row.get("type", 0) or 0),
        status=row.get("status", ""),
        role_id=row.get("role_id", ""),
    )


@chat.function(
    name="list_zoom_users", data_model=sdl.EntityList[ZoomUser],
    description="List users on the connected Zoom account, optionally filtered by status (active/inactive/pending).",
)
async def list_zoom_users(ctx, params: ListUsersParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    query = zc.page_params(params.cursor)
    if params.status:
        query["status"] = params.status
    payload = await zc.request(ctx, *creds, "GET", "/users", params=query)
    rows = payload.get("users") or []
    items = [_to_user(r) for r in rows]
    return ActionResult.success(
        sdl.EntityList(items=items, total=payload.get("total_records", len(items)), next_cursor=payload.get("next_page_token", "")),
        summary=f"Found {len(items)} user(s).",
    )


@chat.function(
    name="get_zoom_user", data_model=ZoomUser,
    description="Read one Zoom user in full by id or email.",
)
async def get_zoom_user(ctx, params: GetUserParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    row = await zc.request(ctx, *creds, "GET", f"/users/{params.user_id}")
    return ActionResult.success(_to_user(row), summary=f"Read user {row.get('email','')}.")


@chat.function(
    name="create_zoom_user", data_model=ZoomUser,
    description="Create (invite) a new user on the connected Zoom account.",
)
async def create_zoom_user(ctx, params: CreateUserParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    body = {
        "action": "create",
        "user_info": {
            "email": params.email,
            "first_name": params.first_name,
            "last_name": params.last_name,
            "type": params.user_type,
        },
    }
    row = await zc.request(ctx, *creds, "POST", "/users", json_body=body)
    return ActionResult.success(_to_user(row), summary=f"Created user {params.email}.")


@chat.function(
    name="update_zoom_user", data_model=ActionResult,
    description="Update selected fields of an existing Zoom user. Only given fields change.",
)
async def update_zoom_user(ctx, params: UpdateUserParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    body: dict = {}
    if params.first_name:
        body["first_name"] = params.first_name
    if params.last_name:
        body["last_name"] = params.last_name
    if params.user_type:
        body["type"] = params.user_type
    if not body:
        return ActionResult.error("Nothing to update -- pass at least one field.")
    await zc.request(ctx, *creds, "PATCH", f"/users/{params.user_id}", json_body=body)
    return ActionResult.success(None, summary=f"Updated user {params.user_id}.")


@chat.function(
    name="deactivate_zoom_user", data_model=ActionResult,
    description="Deactivate a Zoom user, freeing their license seat. The user's data is kept -- this does not delete the account.",
)
async def deactivate_zoom_user(ctx, params: DeactivateUserParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    await zc.request(ctx, *creds, "PUT", f"/users/{params.user_id}/status", json_body={"action": "deactivate"})
    return ActionResult.success(None, summary=f"Deactivated user {params.user_id}.")
