#!/usr/bin/env bash
# Real session locking and PAM remain inside Hyprlock; no pre-lock overlay.
exec python3 "$(dirname -- "${BASH_SOURCE[0]}")/lock_session.py" "$@"
