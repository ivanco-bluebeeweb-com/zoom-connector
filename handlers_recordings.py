"""Cloud recording management for Zoom Connector."""
from __future__ import annotations

from imperal_sdk import ActionResult, sdl

import zoom_client as zc
from app import chat
from accounts import _get_creds
from models import (
    ListRecordingsParams, GetRecordingParams, DeleteRecordingParams,
    Recording, RecordingFile,
)


async def _creds_or_error(ctx):
    account_id, client_id, client_secret = await _get_creds(ctx)
    if not (account_id and client_id and client_secret):
        return None, ActionResult.error("Zoom is not connected yet. Call connect_zoom first.")
    return (account_id, client_id, client_secret), None


def _to_recording(row: dict) -> Recording:
    files = [
        RecordingFile(
            id=f.get("id", ""),
            file_type=f.get("file_type", ""),
            file_size=int(f.get("file_size", 0) or 0),
            download_url=f.get("download_url", ""),
            recording_type=f.get("recording_type", ""),
        )
        for f in (row.get("recording_files") or [])
    ]
    return Recording(
        id=str(row.get("id", row.get("uuid", ""))),
        uuid=row.get("uuid", ""),
        meeting_id=str(row.get("id", "")),
        topic=row.get("topic", ""),
        start_time=row.get("start_time", ""),
        duration_minutes=int(row.get("duration", 0) or 0),
        total_size=int(row.get("total_size", 0) or 0),
        files=files,
    )


@chat.function(
    name="list_zoom_recordings", data_model=sdl.EntityList[Recording],
    description="List cloud recordings for a user within a date range.",
)
async def list_zoom_recordings(ctx, params: ListRecordingsParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    query = zc.page_params(params.cursor)
    if params.from_date:
        query["from"] = params.from_date
    if params.to_date:
        query["to"] = params.to_date
    payload = await zc.request(ctx, *creds, "GET", f"/users/{params.user_id}/recordings", params=query)
    rows = payload.get("meetings") or []
    items = [_to_recording(r) for r in rows]
    return ActionResult.success(
        sdl.EntityList(items=items, total=payload.get("total_records", len(items)), next_cursor=payload.get("next_page_token", "")),
        summary=f"Found {len(items)} recorded meeting(s).",
    )


@chat.function(
    name="get_zoom_recording", data_model=Recording,
    description="Read one meeting's cloud recording in full, including every file's download URL, by meeting id or UUID.",
)
async def get_zoom_recording(ctx, params: GetRecordingParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    row = await zc.request(ctx, *creds, "GET", f"/meetings/{params.meeting_id}/recordings")
    return ActionResult.success(_to_recording(row), summary=f"Read recording for meeting {params.meeting_id}.")


@chat.function(
    name="delete_zoom_recording", action_type="destructive",
    description="Permanently delete (or move to trash) a meeting's cloud recording. Cannot be undone once purged from trash.",
)
async def delete_zoom_recording(ctx, params: DeleteRecordingParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    query = {"action": "trash" if not params.permanent else "delete"}
    await zc.request(ctx, *creds, "DELETE", f"/meetings/{params.meeting_id}/recordings", params=query)
    return ActionResult.success(None, summary=f"Deleted recording for meeting {params.meeting_id}.")
