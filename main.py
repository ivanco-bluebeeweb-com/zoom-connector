"""Entrypoint for the web-kernel and CLI tools (imperal validate/build).

Sets up sys.path, purges stale module cache, then imports ext/chat and all
handler modules so their decorators register on the same Extension instance
-- same pattern as Klaviyo Connector's main.py.
"""

import os
import sys

_EXT_DIR = os.path.dirname(os.path.abspath(__file__))
if _EXT_DIR not in sys.path:
    sys.path.insert(0, _EXT_DIR)

_LOCAL = (
    "app", "models", "zoom_client", "accounts",
    "handlers_meetings", "handlers_users", "handlers_webinars",
    "handlers_recordings", "handlers_reports", "handlers_groups",
    "handlers_webhooks", "panels", "panels_settings",
)
for _mod in _LOCAL:
    sys.modules.pop(_mod, None)

from app import ext, chat  # noqa: E402,F401
import accounts  # noqa: E402,F401
import handlers_meetings  # noqa: E402,F401
import handlers_users  # noqa: E402,F401
import handlers_webinars  # noqa: E402,F401
import handlers_recordings  # noqa: E402,F401
import handlers_reports  # noqa: E402,F401
import handlers_groups  # noqa: E402,F401
import handlers_webhooks  # noqa: E402,F401
import panels  # noqa: E402,F401
import panels_settings  # noqa: E402,F401
