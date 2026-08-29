"""The single 'App settings' screen (center slot) -- connection status for
Zoom Connector. Split out of panels.py per the same convention as Klaviyo
Connector's / MuleSoft Connector's panels_settings.py.

Per ~/UI_INTERFACE_STANDARD.md: the left sidebar never wraps the connect
form in a Card, and disconnect (never exposed twice) lives here. The one
secondary "App settings" button sits LAST at the bottom of the sidebar.
Zoom Connector has exactly one connected account (one Server-to-Server
OAuth app), like Klaviyo's single API key, so this screen has one row,
not a list.
"""
from __future__ import annotations

from imperal_sdk import ui

from app import ext
from accounts import _get_creds


@ext.panel("zoom_settings", slot="center", title="Zoom settings", center_overlay=True)
async def zoom_settings_panel(ctx, **kwargs) -> object:
    account_id, client_id, client_secret = await _get_creds(ctx)
    connected = bool(account_id and client_id and client_secret)
    if not connected:
        return ui.Stack(direction="v", gap=2, align="start", children=[
            ui.Text("Connections", variant="heading"),
            ui.Text("No Zoom account connected yet.", variant="caption"),
        ])
    return ui.Stack(direction="v", gap=3, align="start", children=[
        ui.Text("Connections", variant="heading"),
        ui.Stack(direction="v", gap=1, align="start", children=[
            ui.Text("Zoom account", variant="body"),
            ui.Text(f"Account ID {account_id} — Server-to-Server OAuth credentials saved and verified.", variant="caption"),
            ui.Button(
                "Disconnect", variant="danger", size="sm",
                on_click=ui.Call("disconnect_zoom"),
            ),
        ]),
    ])
