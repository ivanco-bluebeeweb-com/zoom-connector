"""Groups and roles for Zoom Connector."""
from __future__ import annotations

from imperal_sdk import ActionResult, sdl

import zoom_client as zc
from app import chat
from accounts import _get_creds
from models import (
    ListGroupsParams, GetGroupParams, ListGroupMembersParams,
    ZoomGroup, ZoomGroupMember, ListRolesParams, ZoomRole,
)


async def _creds_or_error(ctx):
    account_id, client_id, client_secret = await _get_creds(ctx)
    if not (account_id and client_id and client_secret):
        return None, ActionResult.error("Zoom is not connected yet. Call connect_zoom first.")
    return (account_id, client_id, client_secret), None


@chat.function(
    name="list_zoom_groups", data_model=sdl.EntityList[ZoomGroup],
    description="List groups configured on the connected Zoom account.",
)
async def list_zoom_groups(ctx, params: ListGroupsParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    payload = await zc.request(ctx, *creds, "GET", "/groups")
    rows = payload.get("groups") or []
    items = [ZoomGroup(id=r.get("id", ""), name=r.get("name", ""), total_members=int(r.get("total_members", 0) or 0)) for r in rows]
    return ActionResult.success(sdl.EntityList(items=items, total=len(items)), summary=f"Found {len(items)} group(s).")


@chat.function(
    name="get_zoom_group", data_model=ZoomGroup,
    description="Read one Zoom group in full by id.",
)
async def get_zoom_group(ctx, params: GetGroupParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    row = await zc.request(ctx, *creds, "GET", f"/groups/{params.group_id}")
    return ActionResult.success(ZoomGroup(id=row.get("id", ""), name=row.get("name", ""), total_members=int(row.get("total_members", 0) or 0)), summary="Zoom group retrieved.")


@chat.function(
    name="list_zoom_group_members", data_model=sdl.EntityList[ZoomGroupMember],
    description="List the members of a Zoom group.",
)
async def list_zoom_group_members(ctx, params: ListGroupMembersParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    query = zc.page_params(params.cursor)
    payload = await zc.request(ctx, *creds, "GET", f"/groups/{params.group_id}/members", params=query)
    rows = payload.get("members") or []
    items = [ZoomGroupMember(id=r.get("id", ""), email=r.get("email", ""), first_name=r.get("first_name", ""), last_name=r.get("last_name", "")) for r in rows]
    return ActionResult.success(
        sdl.EntityList(items=items, total=payload.get("total_records", len(items)), next_cursor=payload.get("next_page_token", "")),
        summary=f"{len(items)} member(s) in this group.",
    )


@chat.function(
    name="list_zoom_roles", data_model=sdl.EntityList[ZoomRole],
    description="List roles configured on the connected Zoom account (built-in and custom).",
)
async def list_zoom_roles(ctx, params: ListRolesParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    payload = await zc.request(ctx, *creds, "GET", "/roles")
    rows = payload.get("roles") or []
    items = [ZoomRole(id=r.get("id", ""), name=r.get("name", ""), description=r.get("description", ""), total_members=int(r.get("total_members", 0) or 0)) for r in rows]
    return ActionResult.success(sdl.EntityList(items=items, total=len(items)), summary=f"Found {len(items)} role(s).")
