"""Explicit, offline, current-user installation for the frozen Windows CLI."""
from __future__ import annotations

import ctypes
import hashlib
import os
from pathlib import Path
import shutil
import sys
from gpu_inspector import AUTHOR, VERSION


def installation_plan(executable: Path, local_appdata: Path) -> dict:
    digest = hashlib.sha256(executable.read_bytes()).hexdigest()
    base = local_appdata / "Programs" / "GPUInspector"
    target = base / "versions" / f"{VERSION}-{digest[:12]}" / "gpu-inspector.exe"
    return {"base": base, "target": target, "bin": base / "bin", "digest": digest}


def install(*, dry_run: bool = False) -> int:
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        raise RuntimeError("Run --install from the packaged Windows console executable. Source users can run python gpu_cli.py directly.")
    import winreg
    source = Path(sys.executable).resolve()
    data = os.environ.get("LOCALAPPDATA")
    if not data:
        raise RuntimeError("LOCALAPPDATA is unavailable; no files were changed.")
    plan = installation_plan(source, Path(data))
    target, bin_dir = plan["target"], plan["bin"]
    print(f"GPU Inspector CLI {VERSION} | Author: {AUTHOR}")
    print(f"Executable: {target}\nCommand folder: {bin_dir}")
    if dry_run:
        print("DRY RUN: no files, registry entries or environment variables changed.")
        return 0
    target.parent.mkdir(parents=True, exist_ok=True)
    bin_dir.mkdir(parents=True, exist_ok=True)
    if target.exists():
        if hashlib.sha256(target.read_bytes()).hexdigest() != plan["digest"]:
            raise RuntimeError("An unexpected file already occupies the installation target; it was not replaced.")
    else:
        shutil.copy2(source, target)
    if hashlib.sha256(target.read_bytes()).hexdigest() != plan["digest"]:
        raise RuntimeError("Installed executable verification failed; PATH was not changed.")
    launcher = bin_dir / "gpu-inspector.cmd"
    temporary = bin_dir / "gpu-inspector.cmd.new"
    relative_target = str(target.relative_to(Path(data)))
    temporary.write_text(f'@echo off\n"%LOCALAPPDATA%\\{relative_target}" %*\n', encoding="ascii", newline="\r\n")
    os.replace(temporary, launcher)
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as key:
        try:
            current, kind = winreg.QueryValueEx(key, "Path")
        except FileNotFoundError:
            current, kind = "", winreg.REG_EXPAND_SZ
        if kind not in (winreg.REG_SZ, winreg.REG_EXPAND_SZ) or not isinstance(current, str):
            raise RuntimeError("Unexpected user PATH format. Files are installed, but PATH was left unchanged.")
        existing = {os.path.normcase(os.path.expandvars(part.strip().strip('"'))).rstrip("\\/") for part in current.split(";") if part.strip()}
        if os.path.normcase(str(bin_dir)).rstrip("\\/") not in existing:
            updated = current.rstrip(";") + (";" if current.rstrip(";") else "") + str(bin_dir)
            winreg.SetValueEx(key, "Path", 0, kind, updated)
    try:
        send = ctypes.windll.user32.SendMessageTimeoutW
        send.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_wchar_p,
                         ctypes.c_uint, ctypes.c_uint, ctypes.POINTER(ctypes.c_size_t)]
        send.restype = ctypes.c_ssize_t
        result = ctypes.c_size_t()
        send(0xFFFF, 0x001A, 0, "Environment", 0x0002, 2000, ctypes.byref(result))
    except (OSError, AttributeError):
        pass
    print("Installed for the current user. No admin privileges or network access were used.")
    print("Open a NEW PowerShell window, then run: gpu-inspector --summary --lang it")
    print('For the current window: $env:Path += ";$env:LOCALAPPDATA\\Programs\\GPUInspector\\bin"')
    return 0
