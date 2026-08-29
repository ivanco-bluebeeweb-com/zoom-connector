"""Reports: meeting/webinar participants, usage, and telephone reports for
Zoom Connector.

WHY REPORTS ARE READ-ONLY (Ingress only, per CONNECTOR_DISCOVERY.md).

Zoom's Report API (/report/*) has no write operations of its own -- it is
purely a reporting layer over meetings/webinars/users that already exist.
Some report endpoints require a Business/Enterprise plan or a specific
add-on (e.g. telephone reports need a Zoom Phone or audio conferencing
plan) -- callers get a clear ZoomError message rather than a silent empty
list when the account lacks access, same graceful-degradation approach
CONNECTOR_DISCOVERY.md calls for.
"""
from __future__ import annotations

from imperal_sdk import ActionResult, sdl

import zoom_client as zc
from app import chat
from accounts import _get_creds
from models import (
    GetMeetingParticipantReportParams, GetWebinarParticipantReportParams,
    GetUsageReportParams, ReportParticipant,
)


async def _creds_or_error(ctx):
    account_id, client_id, client_secret = await _get_creds(ctx)
    if not (account_id and client_id and client_secret):
        return None, ActionResult.error("Zoom is not connected yet. Call connect_zoom first.")
    return (account_id, client_id, client_secret), None


def _to_participant(row: dict) -> ReportParticipant:
    return ReportParticipant(
        id=row.get("id", "") or row.get("user_id", ""),
        name=row.get("name", ""),
        user_email=row.get("user_email", ""),
        join_time=row.get("join_time", ""),
        leave_time=row.get("leave_time", ""),
        duration_seconds=int(row.get("duration", 0) or 0),
    )


@chat.function(
    name="get_meeting_participant_report", data_model=sdl.EntityList[ReportParticipant],
    description="Read the participant report for a past meeting -- who joined, when, and for how long.",
)
async def get_meeting_participant_report(ctx, params: GetMeetingParticipantReportParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    query = zc.page_params(params.cursor)
    try:
        payload = await zc.request(ctx, *creds, "GET", f"/report/meetings/{params.meeting_id}/participants", params=query)
    except zc.ZoomError as exc:
        return ActionResult.error(f"Zoom could not return this report: {exc.detail}")
    rows = payload.get("participants") or []
    items = [_to_participant(r) for r in rows]
    return ActionResult.success(
        sdl.EntityList(items=items, total=payload.get("total_records", len(items)), next_cursor=payload.get("next_page_token", "")),
        summary=f"{len(items)} participant(s) in this meeting.",
    )


@chat.function(
    name="get_webinar_participant_report", data_model=sdl.EntityList[ReportParticipant],
    description="Read the participant report for a past webinar -- who attended, when, and for how long.",
)
async def get_webinar_participant_report(ctx, params: GetWebinarParticipantReportParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    query = zc.page_params(params.cursor)
    try:
        payload = await zc.request(ctx, *creds, "GET", f"/report/webinars/{params.webinar_id}/participants", params=query)
    except zc.ZoomError as exc:
        return ActionResult.error(f"Zoom could not return this report: {exc.detail}")
    rows = payload.get("participants") or []
    items = [_to_participant(r) for r in rows]
    return ActionResult.success(
        sdl.EntityList(items=items, total=payload.get("total_records", len(items)), next_cursor=payload.get("next_page_token", "")),
        summary=f"{len(items)} attendee(s) in this webinar.",
    )


@chat.function(
    name="get_usage_report", data_model=sdl.Entity,
    description="Read the account-level daily usage report (meetings hosted, participants, meeting minutes) for a month.",
)
async def get_usage_report(ctx, params: GetUsageReportParams) -> ActionResult:
    creds, err = await _creds_or_error(ctx)
    if err:
        return err
    query = {"year": params.year, "month": params.month}
    try:
        payload = await zc.request(ctx, *creds, "GET", "/report/daily", params=query)
    except zc.ZoomError as exc:
        return ActionResult.error(f"Zoom could not return this usage report: {exc.detail} (daily usage reports typically require a Business+ plan)")
    entity = sdl.Entity()
    entity.data = payload.get("dates") or []
    return ActionResult.success(entity, summary=f"Usage report for {params.year}-{params.month:02d}.")
