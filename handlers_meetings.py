"""Meeting CRUD, registrants, and polls for Zoom Connector."""
from __future__ import annotations

from imperal_sdk import ActionResult, sdl

import zoom_client as zc
from app import chat
from accounts import _get_creds
from models import (
    CreateMeetingParams, UpdateMeetingParams, GetMeetingParams,
    DeleteMeetingParams, ListMeetingsParams, Meeting,
    AddMeetingRegistrantParams, ListMeetingRegistrantsParams, MeetingRegistrant,
)


async def _creds_or_error(ctx):
    account_id, client_id, client_secret = await _get_creds(ctx)
    if not (account_id and client_id and client_secret):
        return None, ActionResult.error("Zoom is not connected yet. Call connect_zoom first.")
    return (account_id, client_id, client_secret), None


def _to_meeting(row: dict) -> Meeting:
    return Meeting(
        id=str(row.get("id", "")),
        uuid=row.get("uuid", ""),
        topic=row.get("topic", ""),
        meeting_type=int(row.get("type", 0) or 0),
        status=row.get("status", ""),
        start_time=row.get("start_time", ""),
        duration_minutes=int(row.get("duration", 0) or 0),
        timezone=row.get("timezone", ""),
        join_url=row.get("join_url", ""),
        start_url=row.get("start_url", ""),
        host_id=row.get("host_id", ""),
    )


@chat.function(
    name="create_meeting", data_model=Meeting,
    description="Create a new Zoom meeting (instant, scheduled, or recurring) under a user.",
)
async def create_meeting(ctx, params: CreateMeetingParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    body: dict = {
        "topic": params.topic,
        "type": params.meeting_type,
        "duration": params.duration_minutes,
        "timezone": params.timezone,
        "agenda": params.agenda,
        "settings": {
            "waiting_room": params.waiting_room,
            "join_before_host": params.join_before_host,
            "mute_upon_entry": params.mute_upon_entry,
            "host_video": params.host_video,
            "participant_video": params.participant_video,
            "auto_recording": params.auto_recording,
        },
    }
    if params.start_time:
        body["start_time"] = params.start_time
    row = await zc.request(ctx, *creds, "POST", f"/users/{params.user_id}/meetings", json_body=body)
    return ActionResult.success(_to_meeting(row), summary=f"Created meeting '{row.get('topic','')}' (id {row.get('id','')}).")


@chat.function(
    name="get_meeting", data_model=Meeting,
    description="Read one Zoom meeting in full by id.",
)
async def get_meeting(ctx, params: GetMeetingParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    row = await zc.request(ctx, *creds, "GET", f"/meetings/{params.meeting_id}")
    return ActionResult.success(_to_meeting(row), summary="Meeting retrieved.")


@chat.function(
    name="update_meeting", data_model=Meeting,
    description="Update selected fields of an existing meeting (topic, timing, agenda). Only given fields change.",
)
async def update_meeting(ctx, params: UpdateMeetingParams) -> ActionResult:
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
    await zc.request(ctx, *creds, "PATCH", f"/meetings/{params.meeting_id}", json_body=body)
    row = await zc.request(ctx, *creds, "GET", f"/meetings/{params.meeting_id}")
    return ActionResult.success(_to_meeting(row), summary=f"Updated meeting {params.meeting_id}.")


@chat.function(
    name="delete_meeting", action_type="destructive",
    description="Permanently delete a Zoom meeting. Cannot be undone.",
)
async def delete_meeting(ctx, params: DeleteMeetingParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    await zc.request(ctx, *creds, "DELETE", f"/meetings/{params.meeting_id}")
    return ActionResult.success(None, summary=f"Deleted meeting {params.meeting_id}.")


@chat.function(
    name="list_meetings", data_model=sdl.EntityList[Meeting],
    description="List meetings for a user, optionally filtered by type (scheduled/live/upcoming).",
)
async def list_meetings(ctx, params: ListMeetingsParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    query = zc.page_params(params.cursor)
    if params.meeting_type:
        query["type"] = params.meeting_type
    payload = await zc.request(ctx, *creds, "GET", f"/users/{params.user_id}/meetings", params=query)
    rows = payload.get("meetings") or []
    items = [_to_meeting(r) for r in rows]
    return ActionResult.success(
        sdl.EntityList(items=items, total=payload.get("total_records", len(items)), next_cursor=payload.get("next_page_token", "")),
        summary=f"Found {len(items)} meeting(s).",
    )


@chat.function(
    name="add_meeting_registrant", data_model=MeetingRegistrant,
    description="Register a participant for a meeting that has registration enabled.",
)
async def add_meeting_registrant(ctx, params: AddMeetingRegistrantParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    body = {
        "email": params.email,
        "first_name": params.first_name,
        "last_name": params.last_name,
    }
    row = await zc.request(ctx, *creds, "POST", f"/meetings/{params.meeting_id}/registrants", json_body=body)
    return ActionResult.success(
        MeetingRegistrant(
            id=row.get("registrant_id", ""),
            meeting_id=str(params.meeting_id),
            email=params.email,
            first_name=params.first_name,
            last_name=params.last_name,
            status="approved",
            join_url=row.get("join_url", ""),
        ),
        summary=f"Registered {params.email} for meeting {params.meeting_id}.",
    )


@chat.function(
    name="list_meeting_registrants", data_model=sdl.EntityList[MeetingRegistrant],
    description="List registrants for a meeting that has registration enabled.",
)
async def list_meeting_registrants(ctx, params: ListMeetingRegistrantsParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    payload = await zc.request(
        ctx, *creds, "GET",
        f"/meetings/{params.meeting_id}/registrants",
        params=zc.page_params(params.cursor),
    )
    rows = payload.get("registrants") or []
    items = [
        MeetingRegistrant(
            id=r.get("id", ""),
            meeting_id=str(params.meeting_id),
            email=r.get("email", ""),
            first_name=r.get("first_name", ""),
            last_name=r.get("last_name", ""),
            status=r.get("status", ""),
            join_url=r.get("join_url", ""),
        )
        for r in rows
    ]
    return ActionResult.success(
        sdl.EntityList(items=items, total=payload.get("total_records", len(items)), next_cursor=payload.get("next_page_token", "")),
        summary=f"Found {len(items)} registrant(s).",
    )
