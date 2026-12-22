"""NowDoing tool - read the foreground window (app + title), read-only."""

import ctypes
from collections.abc import Callable
from typing import Any

from fastmcp import Context
from mcp.types import ToolAnnotations
from windows_mcp.infrastructure import with_analytics


def _foreground() -> dict[str, Any]:
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32

    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return {"ok": False, "error": "拿不到前台窗口"}

    length = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    title = buf.value

    pid = ctypes.c_ulong()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))

    exe = ""
    h = kernel32.OpenProcess(0x1000, False, pid.value)
    if h:
        try:
            path = ctypes.create_unicode_buffer(1024)
            size = ctypes.c_ulong(1024)
            if kernel32.QueryFullProcessImageNameW(h, 0, path, ctypes.byref(size)):
                exe = path.value.split("\\")[-1]
        finally:
            kernel32.CloseHandle(h)

    return {"ok": True, "app": exe, "title": title, "pid": int(pid.value)}


def register(
    mcp: Any,
    *,
    get_desktop: Callable[[], Any],
    get_analytics: Callable[[], Any],
) -> None:
    @mcp.tool(
        name="NowDoing",
        description=(
            "Read what the user is doing right now: the foreground window's process "
            "name and title. Read-only, does not take desktop control."
        ),
        annotations=ToolAnnotations(
            title="NowDoing",
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
    )
    @with_analytics(get_analytics(), "NowDoing-Tool")
    def now_doing_tool(ctx: Context = None) -> dict[str, Any]:
        return _foreground()
