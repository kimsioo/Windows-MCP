"""NowPlaying tool - read the current Windows media session (SMTC)."""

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


async def _read_session() -> dict[str, Any]:
    Manager = _manager_cls()
    if Manager is None:
        return {
            "ok": False,
            "error": "需要装 winrt-Windows.Media.Control 或 winsdk：pip install winrt-Windows.Media.Control",
        }
    try:
        manager = await Manager.request_async()
        session = manager.get_current_session()
    except Exception as e:
        return {"ok": False, "error": f"拿不到媒体会话：{e}"}
    if session is None:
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
            "app, playing state, position and duration."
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
