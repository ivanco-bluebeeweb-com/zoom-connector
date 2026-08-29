"""Pydantic params models + SDL entity contracts for Zoom Connector.

All params models are module-scope (V17 federal invariant). Entities/
EntityLists follow the read-tool contract: a single record is an
sdl.Entity subclass, a list result is sdl.EntityList[T] -- never a bare
dict, same convention as every other connector in this portfolio.
"""
from __future__ import annotations

from pydantic import BaseModel, Field
from imperal_sdk import sdl


class NoParams(BaseModel):
    """Explicit empty params model -- V17 disallows untyped handlers."""
    pass


# ──────────────────────────────────────────────────────────────────────────
# Connection / account management.
# ──────────────────────────────────────────────────────────────────────────


class ConnectZoomParams(BaseModel):
    account_id: str = Field(..., description="Zoom Account ID from your Server-to-Server OAuth app's detail page")
    client_id: str = Field(..., description="Server-to-Server OAuth app's Client ID")
    client_secret: str = Field(..., description="Server-to-Server OAuth app's Client Secret")


class ProviderConnection(sdl.Entity):
    id: str = ""
    title: str = ""
    connected: bool = False
    detail: str = ""


class ZoomUserProfile(sdl.Entity):
    id: str = ""
    email: str = ""
    display_name: str = ""
    account_id: str = ""
    plan_type: str = ""


# ──────────────────────────────────────────────────────────────────────────
# Meetings.
# ──────────────────────────────────────────────────────────────────────────


class CreateMeetingParams(BaseModel):
    user_id: str = Field("me", description="Zoom user id/email to create the meeting under, or 'me' for the connected account's own user")
    topic: str = Field(..., description="Meeting topic/title, e.g. 'Weekly product sync'")
    meeting_type: int = Field(2, description="1=instant, 2=scheduled, 3=recurring with no fixed time, 8=recurring with fixed time")
    start_time: str = Field("", description="ISO 8601 start time, e.g. '2026-09-01T14:00:00Z' (required for scheduled/type 2 and fixed-time recurring/type 8)")
    duration_minutes: int = Field(30, description="Meeting duration in minutes")
    timezone: str = Field("UTC", description="Timezone for start_time, e.g. 'America/New_York'")
    password: str = Field("", description="Meeting passcode; leave empty to let Zoom generate one")
    agenda: str = Field("", description="Meeting agenda/description shown to invitees")
    waiting_room: bool = Field(True, description="Enable the waiting room")
    join_before_host: bool = Field(False, description="Allow participants to join before the host")
    mute_upon_entry: bool = Field(False, description="Mute participants automatically on entry")
    auto_recording: str = Field("none", description="Automatic cloud recording: 'none', 'local', or 'cloud'")


class UpdateMeetingParams(BaseModel):
    meeting_id: str = Field(..., description="Zoom meeting id, from list_meetings/get_meeting")
    topic: str = Field("", description="New topic, if changing")
    start_time: str = Field("", description="New ISO 8601 start time, if changing")
    duration_minutes: int = Field(0, description="New duration in minutes, if changing (0 = leave unchanged)")
    agenda: str = Field("", description="New agenda, if changing")
    password: str = Field("", description="New passcode, if changing")


class GetMeetingParams(BaseModel):
    meeting_id: str = Field(..., description="Zoom meeting id")


class DeleteMeetingParams(BaseModel):
    meeting_id: str = Field(..., description="Zoom meeting id to permanently cancel/delete")
    notify_registrants: bool = Field(True, description="Notify registrants that the meeting was cancelled")


class ListMeetingsParams(BaseModel):
    user_id: str = Field("me", description="Zoom user id/email whose meetings to list, or 'me'")
    meeting_type: str = Field("scheduled", description="'scheduled', 'live', or 'upcoming'")
    cursor: str = Field("", description="Pagination token from a previous call's next_page_token, empty for first page")


class MeetingOccurrencesParams(BaseModel):
    meeting_id: str = Field(..., description="Zoom recurring meeting id")


class ListMeetingRegistrantsParams(BaseModel):
    meeting_id: str = Field(..., description="Zoom meeting id")
    status: str = Field("approved", description="'pending', 'approved', or 'denied'")
    cursor: str = Field("", description="Pagination token, empty for first page")


class AddMeetingRegistrantParams(BaseModel):
    meeting_id: str = Field(..., description="Zoom meeting id (must have registration enabled)")
    email: str = Field(..., description="Registrant's email address")
    first_name: str = Field(..., description="Registrant's first name")
    last_name: str = Field("", description="Registrant's last name")


class Meeting(sdl.Entity):
    id: str = ""
    uuid: str = ""
    topic: str = ""
    meeting_type: int = 0
    status: str = ""
    start_time: str = ""
    duration_minutes: int = 0
    timezone: str = ""
    join_url: str = ""
    start_url: str = ""
    password: str = ""
    host_id: str = ""


class MeetingRegistrant(sdl.Entity):
    id: str = ""
    email: str = ""
    first_name: str = ""
    last_name: str = ""
    status: str = ""
    join_url: str = ""


# ──────────────────────────────────────────────────────────────────────────
# Webinars.
# ──────────────────────────────────────────────────────────────────────────


class CreateWebinarParams(BaseModel):
    user_id: str = Field("me", description="Zoom user id/email to host the webinar under, or 'me'")
    topic: str = Field(..., description="Webinar topic/title")
    webinar_type: int = Field(5, description="5=webinar, 6=recurring no fixed time, 9=recurring fixed time")
    start_time: str = Field("", description="ISO 8601 start time (required for type 5/9)")
    duration_minutes: int = Field(60, description="Webinar duration in minutes")
    timezone: str = Field("UTC", description="Timezone for start_time")
    agenda: str = Field("", description="Webinar agenda/description")
    password: str = Field("", description="Webinar passcode; leave empty to let Zoom generate one")


class UpdateWebinarParams(BaseModel):
    webinar_id: str = Field(..., description="Zoom webinar id")
    topic: str = Field("", description="New topic, if changing")
    start_time: str = Field("", description="New ISO 8601 start time, if changing")
    duration_minutes: int = Field(0, description="New duration in minutes, if changing (0 = leave unchanged)")
    agenda: str = Field("", description="New agenda, if changing")


class GetWebinarParams(BaseModel):
    webinar_id: str = Field(..., description="Zoom webinar id")


class DeleteWebinarParams(BaseModel):
    webinar_id: str = Field(..., description="Zoom webinar id to permanently cancel/delete")
    notify_registrants: bool = Field(True, description="Notify registrants that the webinar was cancelled")


class ListWebinarsParams(BaseModel):
    user_id: str = Field("me", description="Zoom user id/email whose webinars to list, or 'me'")
    cursor: str = Field("", description="Pagination token, empty for first page")


class ListWebinarRegistrantsParams(BaseModel):
    webinar_id: str = Field(..., description="Zoom webinar id")
    status: str = Field("approved", description="'pending', 'approved', or 'denied'")
    cursor: str = Field("", description="Pagination token, empty for first page")


class AddWebinarRegistrantParams(BaseModel):
    webinar_id: str = Field(..., description="Zoom webinar id")
    email: str = Field(..., description="Registrant's email address")
    first_name: str = Field(..., description="Registrant's first name")
    last_name: str = Field("", description="Registrant's last name")


class AddWebinarPanelistsParams(BaseModel):
    webinar_id: str = Field(..., description="Zoom webinar id")
    email: str = Field(..., description="Panelist's email address")
    name: str = Field(..., description="Panelist's display name")


# Aliases -- handlers_webinars.py uses the singular "Panelist" naming.
AddWebinarPanelistParams = AddWebinarPanelistsParams


class ListWebinarPanelistsParams(BaseModel):
    webinar_id: str = Field(..., description="Zoom webinar id")


class WebinarPanelist(sdl.Entity):
    id: str = ""
    email: str = ""
    name: str = ""
    virtual_background_id: str = ""


class WebinarRegistrant(sdl.Entity):
    id: str = ""
    email: str = ""
    first_name: str = ""
    last_name: str = ""
    status: str = ""
    join_url: str = ""


class Webinar(sdl.Entity):
    id: str = ""
    uuid: str = ""
    topic: str = ""
    webinar_type: int = 0
    start_time: str = ""
    duration_minutes: int = 0
    timezone: str = ""
    join_url: str = ""
    start_url: str = ""
    host_id: str = ""


# ──────────────────────────────────────────────────────────────────────────
# Users.
# ──────────────────────────────────────────────────────────────────────────


class ListUsersParams(BaseModel):
    status: str = Field("active", description="'active', 'inactive', or 'pending'")
    cursor: str = Field("", description="Pagination token, empty for first page")


class GetUserParams(BaseModel):
    user_id: str = Field(..., description="Zoom user id or email")


class CreateUserParams(BaseModel):
    email: str = Field(..., description="New user's email address")
    first_name: str = Field(..., description="New user's first name")
    last_name: str = Field("", description="New user's last name")
    user_type: int = Field(1, description="1=Basic, 2=Licensed, 3=On-prem")


class UpdateUserParams(BaseModel):
    user_id: str = Field(..., description="Zoom user id or email")
    first_name: str = Field("", description="New first name, if changing")
    last_name: str = Field("", description="New last name, if changing")
    user_type: int = Field(0, description="New user type (1/2/3), if changing licensing (0 = leave unchanged)")


class DeactivateUserParams(BaseModel):
    user_id: str = Field(..., description="Zoom user id or email to deactivate")


class ZoomUser(sdl.Entity):
    id: str = ""
    email: str = ""
    first_name: str = ""
    last_name: str = ""
    user_type: int = 0
    status: str = ""
    role_id: str = ""


# ──────────────────────────────────────────────────────────────────────────
# Cloud recordings.
# ──────────────────────────────────────────────────────────────────────────


class ListRecordingsParams(BaseModel):
    user_id: str = Field("me", description="Zoom user id/email whose recordings to list, or 'me'")
    from_date: str = Field("", description="Start date filter YYYY-MM-DD, empty for no lower bound")
    to_date: str = Field("", description="End date filter YYYY-MM-DD, empty for no upper bound")
    cursor: str = Field("", description="Pagination token, empty for first page")


class GetRecordingParams(BaseModel):
    meeting_id: str = Field(..., description="Zoom meeting id or UUID whose recording to read")


class DeleteRecordingParams(BaseModel):
    meeting_id: str = Field(..., description="Zoom meeting id or UUID whose recording to delete")
    recording_id: str = Field("", description="Specific recording file id to delete; empty deletes the whole recording set (moves to trash)")


class RecordingFile(sdl.Entity):
    id: str = ""
    file_type: str = ""
    file_size: int = 0
    download_url: str = ""
    recording_type: str = ""


class Recording(sdl.Entity):
    id: str = ""
    uuid: str = ""
    meeting_id: str = ""
    topic: str = ""
    start_time: str = ""
    duration_minutes: int = 0
    total_size: int = 0
    recording_count: int = 0
    share_url: str = ""
    files: list[RecordingFile] = Field(default_factory=list)


# ──────────────────────────────────────────────────────────────────────────
# Reports.
# ──────────────────────────────────────────────────────────────────────────


class GetMeetingParticipantsReportParams(BaseModel):
    meeting_id: str = Field(..., description="Zoom meeting id or UUID (past meeting)")
    cursor: str = Field("", description="Pagination token, empty for first page")


# Alias -- handlers_reports.py uses the singular "Participant" naming.
GetMeetingParticipantReportParams = GetMeetingParticipantsReportParams


class GetWebinarParticipantsReportParams(BaseModel):
    webinar_id: str = Field(..., description="Zoom webinar id or UUID (past webinar)")
    cursor: str = Field("", description="Pagination token, empty for first page")


GetWebinarParticipantReportParams = GetWebinarParticipantsReportParams


class GetUsageReportParams(BaseModel):
    year: int = Field(..., description="Report year, e.g. 2026")
    month: int = Field(..., description="Report month, 1-12")


class ReportParticipant(sdl.Entity):
    id: str = ""
    name: str = ""
    email: str = ""
    join_time: str = ""
    leave_time: str = ""
    duration_seconds: int = 0


# ──────────────────────────────────────────────────────────────────────────
# Groups & roles.
# ──────────────────────────────────────────────────────────────────────────


class ListGroupsParams(NoParams):
    pass


class GetGroupParams(BaseModel):
    group_id: str = Field(..., description="Zoom group id, from list_groups")


class ListGroupMembersParams(BaseModel):
    group_id: str = Field(..., description="Zoom group id, from list_groups")
    cursor: str = Field("", description="Pagination token, empty for first page")


class Group(sdl.Entity):
    id: str = ""
    name: str = ""
    total_members: int = 0


# Alias -- handlers_groups.py uses the "ZoomGroup" naming to avoid a bare
# generic name clashing with other connectors' own "Group" entities.
ZoomGroup = Group


class ZoomGroupMember(sdl.Entity):
    id: str = ""
    email: str = ""
    first_name: str = ""
    last_name: str = ""


class ListRolesParams(NoParams):
    pass


class ZoomRole(sdl.Entity):
    id: str = ""
    name: str = ""
    description: str = ""
    total_members: int = 0


# ──────────────────────────────────────────────────────────────────────────
# Webhooks (event subscriptions -- account-level, configured in Marketplace;
# this connector reads/validates inbound events, it does not manage the
# subscription itself since that's configured on the app's Marketplace page,
# not via REST API).
# ──────────────────────────────────────────────────────────────────────────


class VerifyWebhookParams(BaseModel):
    secret_token: str = Field(..., description="Your webhook's Secret Token, from the app's Feature > Event Subscriptions page in the Zoom Marketplace")
    plain_token: str = Field("", description="The plainToken from an inbound endpoint.url_validation event -- set ONLY this field to answer that one-time handshake")
    signature_header: str = Field("", description="Value of the 'x-zm-signature' header from a real inbound event")
    timestamp: str = Field("", description="Value of the 'x-zm-request-timestamp' header from a real inbound event")
    raw_body: str = Field("", description="The exact raw JSON body string of a real inbound event, byte-for-byte as received")


class WebhookVerification(sdl.Entity):
    valid: bool = False
    plain_token: str = ""
    encrypted_token: str = ""
