"""Webinar CRUD, registrants, and panelists for Zoom Connector.

WHY WEBINARS ARE A SEPARATE MODULE FROM MEETINGS.

Zoom's own API treats webinars as a structurally different resource
(`/webinars` vs `/meetings`, different settings shape, registration
approval flow, panelist concept with no meeting equivalent) -- mirroring
that split here keeps each handler file focused on one Zoom resource
family, same convention as handlers_meetings.py / handlers_users.py.
"""
from __future__ import annotations

from imperal_sdk import ActionResult, sdl

import zoom_client as zc
from app import chat
from accounts import _get_creds
from models import (
    CreateWebinarParams, UpdateWebinarParams, GetWebinarParams,
    DeleteWebinarParams, ListWebinarsParams, Webinar,
    AddWebinarRegistrantParams, ListWebinarRegistrantsParams, WebinarRegistrant,
    AddWebinarPanelistParams, ListWebinarPanelistsParams, WebinarPanelist,
)


async def _creds_or_error(ctx):
    account_id, client_id, client_secret = await _get_creds(ctx)
    if not (account_id and client_id and client_secret):
        return None, ActionResult.error("Zoom is not connected yet. Call connect_zoom first.")
    return (account_id, client_id, client_secret), None


def _to_webinar(row: dict) -> Webinar:
    return Webinar(
        id=str(row.get("id", "")),
        uuid=row.get("uuid", ""),
        topic=row.get("topic", ""),
        status=row.get("status", ""),
        start_time=row.get("start_time", ""),
        duration_minutes=int(row.get("duration", 0) or 0),
        timezone=row.get("timezone", ""),
        join_url=row.get("join_url", ""),
        start_url=row.get("start_url", ""),
        host_id=row.get("host_id", ""),
    )


@chat.function(
    name="create_webinar", data_model=Webinar,
    description="Create a new Zoom webinar under a user (requires the account to have a webinar license/add-on).",
)
async def create_webinar(ctx, params: CreateWebinarParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    body: dict = {
        "topic": params.topic,
        "type": params.webinar_type,
        "start_time": params.start_time,
        "duration": params.duration_minutes,
        "timezone": params.timezone,
        "agenda": params.agenda,
        "settings": {
            "approval_type": params.approval_type,
            "practice_session": params.practice_session,
            "hd_video": params.hd_video,
            "auto_recording": params.auto_recording,
        },
    }
    if params.password:
        body["password"] = params.password
    row = await zc.request(ctx, *creds, "POST", f"/users/{params.user_id}/webinars", json_body=body)
    return ActionResult.success(_to_webinar(row), summary=f"Created webinar '{params.topic}'.")


@chat.function(
    name="update_webinar", data_model=ActionResult,
    description="Update selected fields of an existing Zoom webinar. Only given fields change.",
)
async def update_webinar(ctx, params: UpdateWebinarParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    body: dict = {}
    if params.topic:
        body["topic"] = params.topic
    if params.start_time:
        body["start_time"] = params.start_time
    if params.duration_minutes:
        body["duration"] = params.duration_minutes
    if params.agenda:
        body["agenda"] = params.agenda
    if not body:
        return ActionResult.error("Nothing to update -- pass at least one field.")
    await zc.request(ctx, *creds, "PATCH", f"/webinars/{params.webinar_id}", json_body=body)
    return ActionResult.success(None, summary=f"Updated webinar {params.webinar_id}.")


@chat.function(
    name="get_webinar", data_model=Webinar,
    description="Read one Zoom webinar in full by id.",
)
async def get_webinar(ctx, params: GetWebinarParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    row = await zc.request(ctx, *creds, "GET", f"/webinars/{params.webinar_id}")
    return ActionResult.success(_to_webinar(row), summary=f"Read webinar '{row.get('topic','')}'.")


@chat.function(
    name="delete_webinar", data_model=ActionResult,
    description="Permanently cancel/delete a Zoom webinar.",
)
async def delete_webinar(ctx, params: DeleteWebinarParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    await zc.request(ctx, *creds, "DELETE", f"/webinars/{params.webinar_id}")
    return ActionResult.success(None, summary=f"Deleted webinar {params.webinar_id}.")


@chat.function(
    name="list_webinars", data_model=sdl.EntityList[Webinar],
    description="List webinars scheduled under a Zoom user.",
)
async def list_webinars(ctx, params: ListWebinarsParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    payload = await zc.request(
        ctx, *creds, "GET", f"/users/{params.user_id}/webinars",
        params=zc.page_params(params.cursor),
    )
    rows = payload.get("webinars") or []
    items = [_to_webinar(r) for r in rows]
    return ActionResult.success(
        sdl.EntityList(items=items, total=payload.get("total_records", len(items)), next_cursor=payload.get("next_page_token", "")),
        summary=f"Found {len(items)} webinar(s).",
    )


@chat.function(
    name="add_webinar_registrant", data_model=WebinarRegistrant,
    description="Register a person for a Zoom webinar (if registration is required).",
)
async def add_webinar_registrant(ctx, params: AddWebinarRegistrantParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    body = {
        "email": params.email,
        "first_name": params.first_name,
        "last_name": params.last_name,
    }
    row = await zc.request(ctx, *creds, "POST", f"/webinars/{params.webinar_id}/registrants", json_body=body)
    return ActionResult.success(
        WebinarRegistrant(
            id=row.get("registrant_id", ""), webinar_id=str(params.webinar_id),
            email=params.email, first_name=params.first_name, last_name=params.last_name,
            status="approved", join_url=row.get("join_url", ""),
        ),
        summary=f"Registered {params.email} for webinar {params.webinar_id}.",
    )


@chat.function(
    name="list_webinar_registrants", data_model=sdl.EntityList[WebinarRegistrant],
    description="List registrants for a Zoom webinar.",
)
async def list_webinar_registrants(ctx, params: ListWebinarRegistrantsParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    payload = await zc.request(
        ctx, *creds, "GET", f"/webinars/{params.webinar_id}/registrants",
        params=zc.page_params(params.cursor),
    )
    rows = payload.get("registrants") or []
    items = [
        WebinarRegistrant(
            id=r.get("id", ""), webinar_id=str(params.webinar_id),
            email=r.get("email", ""), first_name=r.get("first_name", ""),
            last_name=r.get("last_name", ""), status=r.get("status", ""),
            join_url=r.get("join_url", ""),
        )
        for r in rows
    ]
    return ActionResult.success(
        sdl.EntityList(items=items, total=payload.get("total_records", len(items)), next_cursor=payload.get("next_page_token", "")),
        summary=f"Found {len(items)} registrant(s).",
    )


@chat.function(
    name="add_webinar_panelist", data_model=ActionResult,
    description="Invite a panelist (co-presenter) to a Zoom webinar.",
)
async def add_webinar_panelist(ctx, params: AddWebinarPanelistParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    body = {"panelists": [{"email": params.email, "name": params.name}]}
    await zc.request(ctx, *creds, "POST", f"/webinars/{params.webinar_id}/panelists", json_body=body)
    return ActionResult.success(None, summary=f"Invited panelist {params.email} to webinar {params.webinar_id}.")


@chat.function(
    name="list_webinar_panelists", data_model=sdl.EntityList[WebinarPanelist],
    description="List panelists invited to a Zoom webinar.",
)
async def list_webinar_panelists(ctx, params: ListWebinarPanelistsParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    payload = await zc.request(ctx, *creds, "GET", f"/webinars/{params.webinar_id}/panelists")
    rows = payload.get("panelists") or []
    items = [
        WebinarPanelist(id=r.get("id", ""), webinar_id=str(params.webinar_id), email=r.get("email", ""), name=r.get("name", ""))
        for r in rows
    ]
    return ActionResult.success(sdl.EntityList(items=items, total=len(items)), summary=f"Found {len(items)} panelist(s).")
