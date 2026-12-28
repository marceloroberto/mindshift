"""Native Linux notifications via notify-send (libnotify)."""

from __future__ import annotations

import shutil
import subprocess


def notify(
    title: str,
    body: str = "",
    *,
    urgency: str = "normal",
    timeout_ms: int = 5000,
    enabled: bool = True,
) -> bool:
    """Send a desktop notification with notify-send.

    Returns True if the notification command was invoked successfully.
    """
    if not enabled:
        return False
    binary = shutil.which("notify-send")
    if not binary:
        return False

    cmd = [
        binary,
        "--app-name=Mindshift",
        f"--urgency={urgency}",
        f"--expire-time={timeout_ms}",
        title,
    ]
    if body:
        cmd.append(body)

    try:
        subprocess.run(cmd, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except OSError:
        return False
