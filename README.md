# Zoom Connector

Video meetings and webinars over the [Zoom](https://zoom.us/) REST API v2:
create/manage meetings and webinars, registrants and panelists, users and
license assignment, cloud recordings, participant/usage reports, groups and
roles, and webhook event subscriptions with signature verification.
Bring-your-own-account (BYOK) via **Server-to-Server OAuth** -- you connect
your own Zoom account, every call runs against your own account, your own
meetings, your own plan limits.

## Connecting

1. Create a **Server-to-Server OAuth** app at
   [marketplace.zoom.us](https://marketplace.zoom.us/) (Develop > Build App).
   An account admin authorizes the scopes this app can use.
2. Copy the three values from the app's detail page: **Account ID**,
   **Client ID**, **Client Secret**.
3. Paste them into the right-hand panel's "Connect Zoom" form, or call
   `connect_zoom` from chat. The credentials are **verified against Zoom
   before being saved** (a real token mint + `GET /users/me` call) -- a bad
   paste is rejected immediately instead of failing silently on first real
   use.
4. `disconnect_zoom` deletes the stored credentials. Nothing in Zoom itself
   changes.

## Why Server-to-Server OAuth, not a single API key or 3-legged OAuth

Per `developers.zoom.us/docs/internal-apps/s2s-oauth/`, Zoom retired simple
JWT apps in favor of two OAuth models: a "General App" (Authorization Code,
requires Zoom Marketplace publish + review, acts on behalf of an installing
user) and a "Server-to-Server OAuth" internal app (`account_credentials`
grant, no user interaction, account admin authorizes scopes once). This
connector targets the account-level Server-to-Server model -- the same
"the user owns their own account, we call it as them" shape as every other
BYOK connector in this portfolio, without requiring a public Marketplace
listing/review of Zoom's own to use it.

## Why the access token is minted fresh on every call, not cached

Server-to-Server tokens live 1 hour and have no refresh token (per Zoom's
own docs). The only sane model is "mint a fresh token right before use,
every call" rather than trying to persist/refresh one across calls. This
costs one extra HTTP round trip per tool call but avoids an entire class of
stale-token bugs (expired token used, no refresh path, silent 401s).

## Coverage

- **Meetings**: create/get/update/delete/list, registrants
- **Webinars**: create/get/update/delete/list, registrants, panelists
- **Users**: list/get/create/update/deactivate
- **Cloud Recordings**: list/get/delete
- **Reports**: meeting/webinar participant reports, usage reports
- **Groups**: list/get/list members
- **Webhooks**: signature verification (`x-zm-signature` HMAC-SHA256) and
  the one-time `endpoint.url_validation` handshake

Some report endpoints (e.g. telephone reports) require a Business/
Enterprise plan or add-on -- calls against an account without access return
a clear error message rather than a silent empty list.
