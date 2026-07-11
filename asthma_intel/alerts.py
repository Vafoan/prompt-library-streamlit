"""Desktop notifications for high-signal items (--alert mode)."""

from __future__ import annotations

import shutil
import subprocess
import sys

from .models import IntelItem


def notify(title: str, message: str) -> bool:
    """Best-effort desktop notification: notify-send (Linux), osascript
    (macOS), plyer (any) — falling back to a terminal bell + stderr line."""
    if shutil.which("notify-send"):
        subprocess.run(["notify-send", title, message], check=False)
        return True
    if sys.platform == "darwin" and shutil.which("osascript"):
        script = f'display notification "{message}" with title "{title}"'
        subprocess.run(["osascript", "-e", script], check=False)
        return True
    try:
        from plyer import notification  # type: ignore

        notification.notify(title=title, message=message, timeout=10)
        return True
    except Exception:  # noqa: BLE001 — plyer missing or backend unavailable
        sys.stderr.write(f"\a[ALERT] {title}: {message}\n")
        return False


def alert_high_signal(items: list[IntelItem], threshold: float, seen_ids: set[str]) -> set[str]:
    """Notify once per new item at/above threshold; returns updated seen set."""
    for item in items:
        if item.signal_score >= threshold and item.id not in seen_ids:
            notify(
                f"{item.badge} Asthma Intel — signal {item.signal_score:.0f}",
                f"{item.title[:120]}\n{item.url}",
            )
            seen_ids.add(item.id)
    return seen_ids
