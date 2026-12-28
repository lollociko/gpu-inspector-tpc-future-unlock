"""Graphical edition: separate from the console program."""
from __future__ import annotations

import argparse
from gpu_inspector import AUTHOR, TAGLINE, VERSION, run_gui


def main(argv=None):
    language = "en"
    parser = argparse.ArgumentParser(description=f"GPU Inspector — {TAGLINE}: graphical edition")
    parser.add_argument("--lang", choices=("en", "it", "zh-Hant"), default=language)
    parser.add_argument("--version", action="version", version=f"GPU Inspector Desktop {VERSION} | {AUTHOR}")
    arguments = parser.parse_args(argv)
    try:
        return run_gui(arguments.lang)
    except Exception as error:
        import tkinter.messagebox
        tkinter.messagebox.showerror("GPU Inspector", f"Could not start the graphical edition: {type(error).__name__}: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
