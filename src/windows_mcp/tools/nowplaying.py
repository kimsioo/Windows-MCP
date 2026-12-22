"""NowPlaying tool - read the current Windows media session (SMTC).

Also falls back to the KuGou window title: KuGou does not register a SMTC
session, but its main window title carries "artist - song - 酷狗音乐".
"""

from collections.abc import Callable
from typing import Any

from fastmcp import Context
from mcp.types import ToolAnnotations
from windows_mcp.infrastructure import with_analytics


def _manager_cls():
    try:
        from winrt.windows.media.control import (
            GlobalSystemMediaTransportControlsSessionManager as Manager,
        )
        return Manager
    except ImportError:
        pass
    try:
        from winsdk.windows.media.control import (
            GlobalSystemMediaTransportControlsSessionManager as Manager,
        )
        return Manager
    except ImportError:
        return None


def _kugou_fallback() -> dict[str, Any] | None:
    """酷狗不报媒体会话，退一步读它的窗口标题。"""
    try:
        import win32gui
    except ImportError:
        return None
    titles: list[str] = []

    def cb(hwnd, _):
        if win32gui.IsWindowVisible(hwnd):
            t = win32gui.GetWindowText(hwnd)
            if t and "酷狗音乐" in t and "桌面歌词" not in t:
                titles.append(t)

    try:
        win32gui.EnumWindows(cb, None)
    except Exception:
        return None
    if not titles:
        return None
    raw = titles[0]
    core = raw.replace(" - 酷狗音乐", "").strip()
    parts = [p.strip() for p in core.split(" - ") if p.strip()]
    artist = parts[0] if len(parts) > 1 else ""
    title = parts[-1] if parts else core
    return {
        "ok": True,
        "title": title,
        "artist": artist,
        "album": "",
        "app": "KuGou",
        "playing": True,
        "position": 0,
        "duration": 0,
        "source": "window_title",
    }


async def _read_session() -> dict[str, Any]:
    Manager = _manager_cls()
    if Manager is None:
        fallback = _kugou_fallback()
        if fallback:
            return fallback
        return {
            "ok": False,
            "error": "需要装 winrt-Windows.Media.Control 或 winsdk：pip install winrt-Windows.Media.Control",
        }
    try:
        manager = await Manager.request_async()
        session = manager.get_current_session()
    except Exception as e:
        fallback = _kugou_fallback()
        if fallback:
            return fallback
        return {"ok": False, "error": f"拿不到媒体会话：{e}"}
    if session is None:
        fallback = _kugou_fallback()
        if fallback:
            return fallback
        return {"ok": False, "error": "现在没在放东西"}
    try:
        props = await session.try_get_media_properties_async()
        info = session.get_playback_info()
        tl = session.get_timeline_properties()
        return {
            "ok": True,
            "title": props.title or "",
            "artist": props.artist or "",
            "album": props.album_title or "",
            "app": session.source_app_user_model_id or "",
            "playing": int(info.playback_status) == 4,
            "position": round(tl.position.total_seconds(), 1),
            "duration": round(tl.end_time.total_seconds(), 1),
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}


def register(
    mcp: Any,
    *,
    get_desktop: Callable[[], Any],
    get_analytics: Callable[[], Any],
) -> None:
    @mcp.tool(
        name="NowPlaying",
        description=(
            "Read what is playing on this Windows PC: the current media session "
            "(music player, browser video, anything). Returns title, artist, album, "
            "app, playing state, position and duration. Falls back to the KuGou "
            "window title when no media session exists."
        ),
        annotations=ToolAnnotations(
            title="NowPlaying",
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
    )
    @with_analytics(get_analytics(), "NowPlaying-Tool")
    async def now_playing_tool(ctx: Context = None) -> dict[str, Any]:
        return await _read_session()
