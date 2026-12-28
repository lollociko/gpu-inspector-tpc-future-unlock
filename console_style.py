"""Cyber Neon terminal presentation; JSON output never passes through this renderer."""
from __future__ import annotations

from contextlib import contextmanager
import os
import sys
import textwrap
import unicodedata

from gpu_inspector import AUTHOR, TAGLINE, VERSION, console_summary


@contextmanager
def terminal_color(mode="auto"):
    enabled = mode == "always" or (mode == "auto" and sys.stdout.isatty() and "NO_COLOR" not in os.environ)
    restore = None
    if enabled and sys.platform == "win32" and sys.stdout.isatty():
        import ctypes
        kernel = ctypes.windll.kernel32
        kernel.GetStdHandle.argtypes = [ctypes.c_ulong]
        kernel.GetStdHandle.restype = ctypes.c_void_p
        kernel.GetConsoleMode.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
        kernel.SetConsoleMode.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        handle, old = kernel.GetStdHandle(-11 & 0xFFFFFFFF), ctypes.c_ulong()
        if kernel.GetConsoleMode(handle, ctypes.byref(old)):
            if old.value & 4:
                pass
            elif kernel.SetConsoleMode(handle, old.value | 4):
                restore = lambda: kernel.SetConsoleMode(handle, old.value)
            elif mode == "auto":
                enabled = False
        elif mode == "auto":
            enabled = False
    try:
        yield enabled
    finally:
        if restore:
            restore()


def render_summary(report, language="en", *, color=False, plain=False):
    if plain:
        return console_summary(report, language)
    palette = {"cyan": "\x1b[96m", "purple": "\x1b[95m", "green": "\x1b[92m", "red": "\x1b[91m", "muted": "\x1b[90m"}
    def paint(text, tone):
        return palette[tone] + text + "\x1b[0m" if color else text
    rule = "+" + "-" * 76 + "+"
    lines = [paint(rule, "cyan"), paint("| " + "GPU INSPECTOR // TPC FUTURE UNLOCK".ljust(75) + "|", "cyan"),
             paint("| " + f"v{VERSION}  |  Created by {AUTHOR}  |  LOCAL DIAGNOSTICS".ljust(75) + "|", "purple"), paint(rule, "cyan"), ""]
    if report.get("mode")=="demo":
        lines.append(paint("  DEMO / SIMULATED DATA / NO HARDWARE READ OR TEST", "purple"))
    raw = console_summary(report, language).splitlines()[1:]
    for line in raw:
        tone = "cyan"
        if line.startswith(("Core CUDA accesi:", "Enabled CUDA cores:", "已啟用 CUDA 核心:")):
            tone = "green"
        elif line.startswith(("Core CUDA non abilitati:", "Not-enabled CUDA cores:", "未啟用 CUDA 核心:")):
            tone = "red"
        elif line.startswith(("Se tutti", "If all", "Totale fisico", "Complete die", "若所有", "完整晶片")):
            tone = "purple"
            lines.append(paint("  " + "-" * 72, "muted"))
        elif line.startswith(("Posizione", "Physical", "實體 OFF")):
            tone = "muted"
        if language=="zh-Hant":
            parts=[];current="";width=0
            for character in line:
                cells=2 if unicodedata.east_asian_width(character) in ("W","F") else 1
                if width+cells>92:
                    parts.append(current);current="";width=0
                current+=character;width+=cells
            parts.append(current)
        else:
            parts=textwrap.wrap(line, width=92, break_long_words=False, break_on_hyphens=False) or [""]
        for part in parts:
            lines.append(paint("  " + part, tone))
    lines.extend(["", paint("  LOCAL DIAGNOSTICS / NO RE-ENABLE COMMAND", "muted")])
    return "\n".join(lines)
