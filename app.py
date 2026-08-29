"""Extension declaration, secrets, lifecycle hooks for Zoom Connector.

WHY SERVER-TO-SERVER OAUTH (THREE SECRETS), NOT A SINGLE API KEY.

Per developers.zoom.us/docs/internal-apps/s2s-oauth/ (checked 2026-08-29),
Zoom retired simple JWT apps in favor of Server-to-Server OAuth: an account
admin creates an "Server-to-Server OAuth" app in the Zoom Marketplace and
gets three values -- Account ID, Client ID, Client Secret. All three are
required to mint an access token (account_credentials grant) -- there is no
single API key shape here, unlike Klaviyo/DataForSEO. The user brings their
own Zoom account (BYOK): every call runs against their own account, their
own meetings/users/recordings, their own plan limits.

WHY write_mode="both", SAME REASONING AS EVERY OTHER BYOK CONNECTOR HERE.

Keeps the platform's generic Secrets screen working AND lets connect_zoom
validate all three values against Zoom's own token endpoint + /users/me
before saving, so a bad paste is rejected immediately instead of failing
silently on first real tool call.
"""

from imperal_sdk import Extension, ChatExtension

ext = Extension(
    "zoom-connector",
    version="0.1.0",
    display_name="Zoom Connector",
    description=(
        "Video meetings and webinars via your own Zoom account -- create/"
        "manage meetings and webinars, registrants, users and licenses, "
        "cloud recordings, participant/usage reports, groups/roles, and "
        "webhooks. Bring-your-own-account (BYOK) via Server-to-Server "
        "OAuth: connect your own Zoom account credentials, every call "
        "runs against your own account and your own plan."
    ),
    icon="icon.svg",
    actions_explicit=True,
    capabilities=["zoom:read", "zoom:write"],
)

chat = ChatExtension(
    ext,
    tool_name="zoom-connector",
    description="Meetings, webinars, users, recordings, reports and webhooks via your own Zoom account",
)

ext.secret(
    name="zoom_account_id",
    description=(
        "Your Zoom Account ID, from the Server-to-Server OAuth app's "
        "detail page in the Zoom App Marketplace (marketplace.zoom.us > "
        "Develop > Build App > Server-to-Server OAuth)."
    ),
    write_mode="both",
)
ext.secret(
    name="zoom_client_id",
    description="Your Server-to-Server OAuth app's Client ID, from the same app detail page.",
    write_mode="both",
)
ext.secret(
    name="zoom_client_secret",
    description="Your Server-to-Server OAuth app's Client Secret, from the same app detail page.",
    write_mode="both",
)


@ext.health_check
async def health_check(ctx) -> bool:
    """Basic liveness check -- confirms the secrets surface is reachable.

    Deliberately does NOT call out to Zoom itself: a health check should
    verify OUR OWN plumbing works, not mint a real access token (and spend
    the user's rate-limit budget) on every kernel liveness probe.
    """
    await ctx.secrets.get("zoom_account_id")


@ext.on_install
async def on_install(ctx):
    """A fresh install is inert until all three Server-to-Server OAuth
    values are pasted via connect_zoom -- recording that at install time
    makes "nothing works yet" an expected, logged state, not a silent gap.
    """
    await ctx.log(
        "Zoom Connector installed -- awaiting Server-to-Server OAuth "
        "credentials (account ID, client ID, client secret); call "
        "connect_zoom to activate."
    )
