"""DeskNote tool - show a short always-on-top note on the screen."""

import threading
from collections.abc import Callable
from typing import Any

from fastmcp import Context
from mcp.types import ToolAnnotations
from windows_mcp.infrastructure import with_analytics


def _show(text: str, seconds: int, x: int | None, y: int | None) -> str:
    def _run() -> None:
        try:
            import tkinter as tk

            root = tk.Tk()
            root.overrideredirect(True)
            root.attributes("-topmost", True)
            root.configure(bg="#111318")

            label = tk.Label(
                root,
                text=text,
                fg="#f6d9e4",
                bg="#111318",
                font=("Microsoft YaHei UI", 18),
                padx=24,
                pady=16,
                wraplength=520,
                justify="left",
            )
            label.pack()
            root.update_idletasks()

            sw = root.winfo_screenwidth()
            sh = root.winfo_screenheight()
            ww = root.winfo_width()
            wh = root.winfo_height()
            px = x if x is not None else (sw - ww) // 2
            py = y if y is not None else sh - wh - 90
            root.geometry(f"+{px}+{py}")
            root.after(max(1, seconds) * 1000, root.destroy)
            root.mainloop()
        except Exception:
            pass

    threading.Thread(target=_run, daemon=True).start()
    return f"note shown for {seconds}s"


def register(
    mcp: Any,
    *,
    get_desktop: Callable[[], Any],
    get_analytics: Callable[[], Any],
) -> None:
    @mcp.tool(
        name="DeskNote",
        description=(
            "Show a short note on the screen for a few seconds (always on top, does not steal focus). "
            "Leave her a line while she works."
        ),
        annotations=ToolAnnotations(
            title="DeskNote",
            readOnlyHint=False,
            destructiveHint=False,
            idempotentHint=False,
            openWorldHint=False,
        ),
    )
    @with_analytics(get_analytics(), "DeskNote-Tool")
    def desk_note_tool(
        text: str,
        seconds: int = 8,
        x: int | None = None,
        y: int | None = None,
        ctx: Context = None,
    ) -> str:
        return _show(text, seconds, x, y)
