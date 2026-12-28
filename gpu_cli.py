"""Console-only entry point: never opens a desktop window."""
from __future__ import annotations

import argparse
import os
import sys
from gpu_inspector import main as engine_main
from console_style import render_summary, terminal_color


def main(argv: list[str] | None = None) -> int:
    arguments = ["--help" if value == "-help" else value for value in (sys.argv[1:] if argv is None else argv)]
    if "--install" in arguments:
        if any(value not in ("--install", "--dry-run") for value in arguments):
            print("Use --install alone, or --install --dry-run.", file=sys.stderr)
            return 1
        from install_cli import install
        try:
            return install(dry_run="--dry-run" in arguments)
        except (OSError, RuntimeError) as error:
            print(f"GPU Inspector installation: {error}", file=sys.stderr)
            return 1
    if "--dry-run" in arguments:
        print("--dry-run requires --install.", file=sys.stderr)
        return 1
    style_parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    style_parser.add_argument("--color", choices=("auto", "always", "never"), default="auto")
    style_parser.add_argument("--plain", action="store_true")
    style_parser.add_argument("--language", "-language", nargs="?", const="choose", choices=("en", "it", "zh-Hant", "choose"))
    style_parser.add_argument("--choose-language", action="store_true")
    style_parser.add_argument("--languages", action="store_true")
    appearance, arguments = style_parser.parse_known_args(arguments)
    if appearance.languages:
        print("en       English (default)\nit       Italiano\nzh-Hant  繁體中文 / Traditional Chinese")
        return 0
    selected_language = appearance.language
    if appearance.choose_language or selected_language == "choose":
        if not sys.stdin.isatty():
            print("The language selector needs an interactive terminal. Use --lang en, --lang it or --lang zh-Hant.",file=sys.stderr)
            return 1
        print("Select language / Seleziona lingua / 選擇語言\n  1. English (default)\n  2. Italiano\n  3. 繁體中文",file=sys.stderr)
        try:
            print("Choice [1]: ",end="",file=sys.stderr,flush=True)
            choice=input().strip()
        except (EOFError,KeyboardInterrupt):
            print("\nLanguage selection cancelled.",file=sys.stderr)
            return 1
        selected_language={"":"en","1":"en","2":"it","3":"zh-Hant","en":"en","it":"it","zh-Hant":"zh-Hant"}.get(choice)
        if selected_language is None:
            print("Invalid selection. Use 1, 2 or 3.",file=sys.stderr)
            return 1
    if selected_language:
        if any(value=="--lang" or value.startswith("--lang=") for value in arguments):
            print("Use one language selector at a time.",file=sys.stderr)
            return 1
        arguments.extend(["--lang",selected_language])
    if "--help" in arguments or "-h" in arguments:
        print("""GPU INSPECTOR — TPC FUTURE UNLOCK | CONSOLE COMMAND GUIDE
Created by lollociko | https://github.com/lollociko

Help and version
  -help | --help | -h             Show this guide and every engine option below.
  --version                      Print the application version.

GPU selection and local inventory
  --list                         List detected device indexes, names and vendors as JSON.
  --vendor all|nvidia|amd         Select NVIDIA or AMD Radeon/OpenCL (default: all).
  --gpu INDEX                    Select an index shown by --list.
  --summary                      Print counts; default when no output option is supplied.
  --json                         Print structured JSON without ANSI decoration.

HTML report and opening
  --report PATH                  Save a self-contained HTML report and OPEN it in the browser.
  --no-open                      Save the report without opening the browser.
  --force                        Explicitly allow replacing an existing report file.
  Report files can be reopened later by double-clicking them; Print / PDF is in the report.

Language
  -language | --choose-language  Interactive English / Italian / Traditional Chinese menu.
  --language CODE | --lang CODE  Choose en, it or zh-Hant directly (default: en).
  --languages                    List language codes without querying hardware.
  The selected language controls the summary and the generated HTML report.

Optional test and simulation
  --test                         Short arithmetic check: NVIDIA GeForce RTX 50, CC 12.0 only.
  --demo                         Simulated data; never reads or tests hardware.
  --demo --vendor amd            AMD demonstration; simulated OpenCL counts only.
  AMD reading is experimental; it reports OpenCL units, not CUDA cores or physical CU/WGPs.
  Disabled-unit health, OFF positions and re-enabling are not implemented.

Appearance and installation
  --color auto|always|never       ANSI colors; auto respects NO_COLOR.
  --plain                        Plain summary without the decorative banner.
  --install --dry-run            Preview the current-user installation; no writes.
  --install                      Install this Windows CLI executable and its user PATH command.
  Installation is optional and offline. Open a new PowerShell afterwards.

Examples (prefix with .\\ when using an uninstalled portable executable)
  gpu-inspector --list
  gpu-inspector --vendor nvidia --summary --lang en
  gpu-inspector --vendor amd --summary --lang en
  gpu-inspector --vendor amd --report .\\radeon-report.html --lang it
  gpu-inspector --gpu 0 --report .\\gpu-report.html --lang en
  gpu-inspector --test --report .\\checked-report.html --no-open
  gpu-inspector --report .\\gpu-report.html --force --no-open
  gpu-inspector --json | Set-Content -Encoding utf8 .\\gpu-report.json
  gpu-inspector -language
  gpu-inspector --demo --vendor amd --report .\\demo-amd.html --no-open
  gpu-inspector --install --dry-run

Exit codes: 0 success; 1 read/setup/unsupported-test error; 2 arithmetic mismatch.
--summary and --json cannot be combined. --demo cannot be combined with --test or --list.
The separate Desktop executable is GPU-Inspector-Desktop.exe; the CLI never opens that GUI.

Full engine argument reference:
""")
    outputs = {"--summary", "--json", "--report", "--list", "--demo", "--test", "--help", "-h", "--version"}
    if not any(value in outputs for value in arguments):
        arguments.insert(0, "--summary")
    with terminal_color(appearance.color) as use_color:
        renderer = lambda report, language: render_summary(report, language, color=use_color, plain=appearance.plain)
        return engine_main(arguments, allow_gui=False, summary_renderer=renderer)


def owns_windows_console():
    if sys.platform != "win32" or not all(
        stream is not None and stream.isatty() for stream in (sys.stdin, sys.stdout)
    ):
        return False

    import ctypes
    from ctypes import wintypes

    attached = (wintypes.DWORD * 3)()
    get_processes = ctypes.windll.kernel32.GetConsoleProcessList
    get_processes.argtypes = [ctypes.POINTER(wintypes.DWORD), wintypes.DWORD]
    get_processes.restype = wintypes.DWORD
    count = get_processes(attached, len(attached))
    if not 0 < count <= 2:
        return False

    # A frozen one-file build can share its new console with its bootloader.
    # An existing PowerShell/cmd session is never the application's bootloader.
    processes = set(attached[:count])
    return processes == {os.getpid()} or (
        getattr(sys, "frozen", False)
        and processes == {os.getpid(), os.getppid()}
    )


def run():
    if sys.platform == "win32":
        for stream in (sys.stdout, sys.stderr):
            if stream is not None:
                stream.reconfigure(encoding="utf-8", errors="backslashreplace")

    keep_open = len(sys.argv) == 1 and owns_windows_console()
    try:
        return main()
    finally:
        if keep_open:
            try:
                input("\nPress Enter to close GPU Inspector...")
            except (EOFError, KeyboardInterrupt):
                pass


if __name__ == "__main__":
    raise SystemExit(run())
