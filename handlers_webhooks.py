"""Webhook event subscriptions for Zoom Connector.

WHY WEBHOOK VALIDATION IS A SEPARATE VERIFY FUNCTION, NOT AUTOMATIC.

Per developers.zoom.us/docs/api/rest/webhook-reference/ (Zoom's own event
subscription docs), Zoom sends a one-time `endpoint.url_validation` event
when a webhook URL is first registered -- the endpoint must echo back a
plainToken plus an HMAC-SHA256 encryptedToken computed with the app's own
Secret Token, or Zoom refuses to activate the subscription. Every
subsequent real event also carries an `x-zm-signature` header computed the
same way, which callers MUST verify before trusting a payload (Zoom's docs
are explicit that unverified payloads should be rejected). Exposing this
as its own tool/helper (verify_zoom_webhook_signature) mirrors how DocuSign
Connector and PandaDoc Connector expose signature verification rather than
silently trusting inbound bodies.
"""
from __future__ import annotations

import hashlib
import hmac

from imperal_sdk import ActionResult, sdl

from app import chat
from models import VerifyWebhookParams, WebhookVerification


@chat.function(
    name="verify_zoom_webhook_signature", data_model=WebhookVerification,
    description=(
        "Verify a Zoom webhook payload's x-zm-signature header against your "
        "app's Secret Token, so you only trust genuine Zoom events. Also "
        "answers the one-time endpoint.url_validation handshake Zoom sends "
        "when a webhook URL is first registered."
    ),
)
async def verify_zoom_webhook_signature(ctx, params: VerifyWebhookParams) -> ActionResult:
    secret_token = (params.secret_token or "").strip()
    if not secret_token:
        return ActionResult.error("secret_token is required (from your Zoom app's Feature > Event Subscriptions page).")

    if params.plain_token:
        # endpoint.url_validation handshake: echo plainToken + HMAC-SHA256(plainToken).
        encrypted = hmac.new(secret_token.encode(), params.plain_token.encode(), hashlib.sha256).hexdigest()
        return ActionResult.success(
            WebhookVerification(valid=True, plain_token=params.plain_token, encrypted_token=encrypted),
            summary="URL validation response computed -- return {plainToken, encryptedToken} as your endpoint's reply.",
        )

    if not (params.signature_header and params.timestamp and params.raw_body):
        return ActionResult.error("signature_header, timestamp, and raw_body are all required to verify a real event.")

    message = f"v0:{params.timestamp}:{params.raw_body}"
    computed = "v0=" + hmac.new(secret_token.encode(), message.encode(), hashlib.sha256).hexdigest()
    valid = hmac.compare_digest(computed, params.signature_header)
    return ActionResult.success(
        WebhookVerification(valid=valid, plain_token="", encrypted_token=computed),
        summary="Signature valid -- this event genuinely came from Zoom." if valid else "Signature MISMATCH -- do not trust this payload.",
    )
