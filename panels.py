"""Panel UI -- connect form + upcoming meetings dashboard.

SIDEBAR CONTENT -- NO CARDS ANYWHERE, per ~/UI_INTERFACE_STANDARD.md's
"left sidebar, no decorated cards" rule (same convention as Klaviyo
Connector's / MuleSoft Connector's panels.py).

Every section is a plain ui.Stack, content stacked vertically and
left-aligned, sections separated by ui.Divider() -- no Card
border/background/shadow anywhere in this slot. The connect form is
forced full-width (full_width=True) and its inputs stretch to fill it
(align="stretch"), every input has a real label (not just a
placeholder), and placeholders are contextual examples -- not
instructions, since instructions live in the button's own modal, not
duplicated here.

CENTER SLOT -- a real post-connect dashboard (upcoming meetings), not the
canonical "Nothing to show here" placeholder, per POST_CONNECT_EXPERIENCE.md
for this app.
"""
from __future__ import annotations

from imperal_sdk import ui

from app import ext
from accounts import _get_creds
import zoom_client as zc


def _connect_section(connected: bool, detail: str) -> ui.UINode:
    if connected:
        return ui.Stack(direction="v", gap=2, align="start", children=[
            ui.Text("Zoom", variant="subtitle"),
            ui.Text(f"Connected{f' — {detail}' if detail else ''}", variant="caption"),
            ui.Button("Disconnect", variant="danger", size="sm",
                      on_click=ui.Call("disconnect_zoom")),
        ])
    return ui.Stack(direction="v", gap=2, align="stretch", children=[
        ui.Text("Connect Zoom", variant="subtitle"),
        ui.Text(
            "Create a Server-to-Server OAuth app at marketplace.zoom.us "
            "(Develop > Build App) to get these three values. Verified "
            "before saving.",
            variant="caption",
        ),
        ui.Link(label="Open marketplace.zoom.us", href="https://marketplace.zoom.us/"),
        ui.Form(
            action="connect_zoom",
            submit_label="Verify and connect",
            children=[
                ui.Stack(direction="v", gap=3, align="stretch", children=[
                    ui.Text("Account ID", variant="caption"),
                    ui.Input(param_name="account_id", placeholder="e.g. Abc123XyZ9dEfGhIjK"),
                    ui.Text("Client ID", variant="caption"),
                    ui.Input(param_name="client_id", placeholder="e.g. QwErTy1234567890"),
                    ui.Text("Client Secret", variant="caption"),
                    ui.Password(param_name="client_secret", placeholder="Paste your app's Client Secret"),
                ]),
            ],
        ),
    ])


@ext.panel("zoom_sidebar", slot="left", title="Zoom", icon="📹")
async def sidebar(ctx) -> ui.UINode:
    account_id, client_id, client_secret = await _get_creds(ctx)
    connected = bool(account_id and client_id and client_secret)
    detail = ""
    if connected:
        try:
            me = await zc.request(ctx, account_id, client_id, client_secret, "GET", "/users/me")
            detail = me.get("email", "")
        except Exception:
            detail = ""
    return ui.Stack(direction="v", gap=4, align="stretch", children=[
        _connect_section(connected, detail),
        ui.Divider(),
        ui.Button(
            "App settings", variant="secondary", size="sm", full_width=True,
            icon="settings", on_click=ui.Call("__panel__zoom_settings"),
        ),
    ])


@ext.panel("zoom_main", slot="center", title="Zoom", icon="📹")
async def main_panel(ctx) -> ui.UINode:
    account_id, client_id, client_secret = await _get_creds(ctx)
    if not (account_id and client_id and client_secret):
        return ui.Stack(direction="v", gap=2, align="center", children=[
            ui.Text("Connect Zoom in the sidebar to see your upcoming meetings.", variant="body"),
        ])
    try:
        payload = await zc.request(ctx, account_id, client_id, client_secret, "GET", "/users/me/meetings", params={"type": "upcoming", "page_size": 20})
        rows = payload.get("meetings") or []
    except Exception as exc:
        return ui.Stack(direction="v", gap=2, align="start", children=[
            ui.Text(f"Could not load meetings: {exc}", variant="body"),
        ])
    if not rows:
        return ui.Stack(direction="v", gap=2, align="center", children=[
            ui.Text("No upcoming meetings.", variant="body"),
        ])
    items = [
        ui.Stack(direction="v", gap=1, align="start", children=[
            ui.Text(m.get("topic", "(untitled)"), variant="subtitle"),
            ui.Text(f"{m.get('start_time', '')} · {m.get('duration', 0)} min", variant="caption"),
        ])
        for m in rows
    ]
    return ui.Stack(direction="v", gap=3, align="stretch", children=[
        ui.Text("Upcoming meetings", variant="subtitle"),
        *items,
    ])
