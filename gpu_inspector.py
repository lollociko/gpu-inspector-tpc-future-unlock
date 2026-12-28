"""Offline NVIDIA GPU inventory and graphical reports. MIT license."""

from __future__ import annotations

import argparse
import csv
import ctypes
from dataclasses import dataclass
from datetime import datetime, timezone
import html
import io
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import threading
import webbrowser

VERSION = "0.1.1"
TAGLINE = "TPC Future Unlock"
AUTHOR = "lollociko"
AUTHOR_URL = "https://github.com/lollociko"
WHITEPAPER = "https://images.nvidia.cn/aem-dam/Solutions/geforce/blackwell/nvidia-rtx-blackwell-gpu-architecture.pdf#page=54"
CUDA_DOCS = "https://docs.nvidia.com/cuda/cuda-driver-api/cuda_driver_api/group__CUDA__DEVICE.html"
NVML_DOCS = "https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceQueries.html"
SMID_DOCS = "https://docs.nvidia.com/cuda/parallel-thread-execution/#special-registers-smid"
PCI_DOCS = "https://github.com/NVIDIA/open-gpu-kernel-modules/blob/main/README.md#compatible-gpus"
ARCHITECTURE_PDF = WHITEPAPER.split('#')[0]
# Exact product + PCI identity are required. No identification by name alone.
CHIP_PROFILES = {
    0x2B85: ("NVIDIA GeForce RTX 5090", "GB202", 192, 46),
    0x2C02: ("NVIDIA GeForce RTX 5080", "GB203", 84, 49),
    0x2C05: ("NVIDIA GeForce RTX 5070 Ti", "GB203", 84, 49),
    0x2F04: ("NVIDIA GeForce RTX 5070", "GB205", 50, 54),
}
PRODUCT_REFERENCES = {
    0x2B85: ("NVIDIA GeForce RTX 5090", 21760, "https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5090/"),
    0x2C02: ("NVIDIA GeForce RTX 5080", 10752, "https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5080/"),
    0x2C05: ("NVIDIA GeForce RTX 5070 Ti", 8960, "https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5070-family/"),
    0x2F04: ("NVIDIA GeForce RTX 5070", 6144, "https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5070-family/"),
    0x2D04: ("NVIDIA GeForce RTX 5060 Ti", 4608, "https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5060-family/"),
    0x2D05: ("NVIDIA GeForce RTX 5060", 3840, "https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5060-family/"),
    0x2D83: ("NVIDIA GeForce RTX 5050", 2560, "https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5050/"),
}


class ProbeError(RuntimeError):
    """An actionable driver or platform error."""


@dataclass
class Observation:
    index: int
    name: str
    active_sms: int
    active_cuda_cores: int | None
    pci_device_id: int | None
    compute_capability: str
    driver_version: str | None = None
    notes: tuple[str, ...] = ()
    vendor: str = "nvidia"


def normalize_bus(value: str) -> str:
    match = re.fullmatch(r"([0-9a-fA-F]{4,8}):([0-9a-fA-F]{2}):([0-9a-fA-F]{2})\.([0-7])", value.strip())
    if not match:
        raise ValueError("Invalid PCI bus ID")
    domain, bus, slot, function = (int(part, 16) for part in match.groups())
    return f"{domain:04x}:{bus:02x}:{slot:02x}.{function}"


def parse_pci_device(value: str) -> int | None:
    """nvidia-smi emits device ID followed by the 16-bit NVIDIA vendor ID."""
    try:
        packed = int(value.strip(), 16)
    except ValueError:
        return None
    if packed > 0xFFFFFFFF or packed < 0 or packed & 0xFFFF != 0x10DE:
        return None
    return packed >> 16


def pci_inventory() -> tuple[dict, str | None]:
    if sys.platform == "win32":
        executable = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "nvidia-smi.exe"
        command = str(executable) if executable.is_file() else shutil.which("nvidia-smi")
    else:
        command = shutil.which("nvidia-smi")
    if not command:
        return {}, "PCI identity unavailable: nvidia-smi was not found. Chip totals will remain unknown."
    try:
        process = subprocess.run(
            [command, "--query-gpu=pci.bus_id,pci.device_id,driver_version", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=15, check=True,
            creationflags=0x08000000 if sys.platform == "win32" else 0,
        )
        inventory = {}
        for row in csv.reader(io.StringIO(process.stdout)):
            if len(row) == 3:
                try:
                    bus = normalize_bus(row[0])
                except ValueError:
                    continue
                inventory[bus] = {"device_id": parse_pci_device(row[1]), "driver": row[2].strip()}
        return inventory, None
    except (OSError, subprocess.SubprocessError) as error:
        return {}, f"PCI identity unavailable ({type(error).__name__}); chip totals will remain unknown."


def load_driver(name: str, *, cuda: bool = False):
    try:
        if sys.platform == "win32":
            # Restrict DLL loading to Windows system directories, including dependencies.
            loader = ctypes.WinDLL if cuda else ctypes.CDLL
            return loader(name, winmode=0x00000800)
        return ctypes.CDLL(name)
    except OSError as error:
        raise ProbeError(f"Cannot load {name}. Install a working NVIDIA display driver. ({type(error).__name__})") from error


def bind(library, name, arguments):
    function = getattr(library, name)
    function.argtypes = arguments
    function.restype = ctypes.c_int
    return function


def checked(result: int, operation: str) -> None:
    if result:
        if result == 100 and operation == "cuInit":
            raise ProbeError("No CUDA-capable NVIDIA GPU was found.")
        raise ProbeError(f"{operation} failed (CUDA status {result}). Check the display driver and GPU availability.")


def collect_nvidia_observations() -> list[Observation]:
    """Only query APIs: no context, kernel, memory allocation, register writes or setters."""
    if sys.platform not in ("win32", "linux"):
        raise ProbeError("Supported systems: Windows x64 and Linux x64 with an NVIDIA driver.")
    if struct.calcsize("P") != 8:
        raise ProbeError("Use a 64-bit Python interpreter or the Windows x64 executable.")
    cuda = load_driver("nvcuda.dll" if sys.platform == "win32" else "libcuda.so.1", cuda=True)
    cu_init = bind(cuda, "cuInit", [ctypes.c_uint])
    cu_count = bind(cuda, "cuDeviceGetCount", [ctypes.POINTER(ctypes.c_int)])
    cu_device = bind(cuda, "cuDeviceGet", [ctypes.POINTER(ctypes.c_int), ctypes.c_int])
    cu_name = bind(cuda, "cuDeviceGetName", [ctypes.c_char_p, ctypes.c_int, ctypes.c_int])
    cu_attribute = bind(cuda, "cuDeviceGetAttribute", [ctypes.POINTER(ctypes.c_int), ctypes.c_int, ctypes.c_int])
    cu_bus = bind(cuda, "cuDeviceGetPCIBusId", [ctypes.c_char_p, ctypes.c_int, ctypes.c_int])
    checked(cu_init(0), "cuInit")
    count = ctypes.c_int()
    checked(cu_count(ctypes.byref(count)), "cuDeviceGetCount")
    if count.value == 0:
        raise ProbeError("No CUDA-capable NVIDIA GPU was found.")
    metadata, metadata_note = pci_inventory()
    nvml_shutdown = None
    nvml_handle = None
    nvml_cores = None
    nvml_note = None
    try:
        nvml = load_driver("nvml.dll" if sys.platform == "win32" else "libnvidia-ml.so.1")
        init = bind(nvml, "nvmlInit_v2", [])
        shutdown = bind(nvml, "nvmlShutdown", [])
        handle_query = bind(nvml, "nvmlDeviceGetHandleByPciBusId_v2", [ctypes.c_char_p, ctypes.POINTER(ctypes.c_void_p)])
        core_query = bind(nvml, "nvmlDeviceGetNumGpuCores", [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint)])
        status = init()
        if status == 0:
            nvml_shutdown, nvml_handle, nvml_cores = shutdown, handle_query, core_query
        else:
            nvml_note = f"Independent NVML core query unavailable (init status {status})."
    except (ProbeError, AttributeError) as error:
        nvml_note = f"Independent NVML core query unavailable ({type(error).__name__})."
    observations = []
    try:
        for ordinal in range(count.value):
            device = ctypes.c_int()
            checked(cu_device(ctypes.byref(device), ordinal), "cuDeviceGet")
            name, bus = ctypes.create_string_buffer(256), ctypes.create_string_buffer(32)
            checked(cu_name(name, len(name), device.value), "cuDeviceGetName")
            checked(cu_bus(bus, len(bus), device.value), "cuDeviceGetPCIBusId")
            values = []
            for attribute in (16, 75, 76):  # MULTIPROCESSOR_COUNT, CC_MAJOR, CC_MINOR
                value = ctypes.c_int()
                checked(cu_attribute(ctypes.byref(value), attribute, device.value), "cuDeviceGetAttribute")
                values.append(value.value)
            notes = [note for note in (metadata_note, nvml_note) if note]
            cores = None
            if nvml_handle is not None:
                handle, core_value = ctypes.c_void_p(), ctypes.c_uint()
                status = nvml_handle(bus.value, ctypes.byref(handle))
                if status == 0:
                    status = nvml_cores(handle, ctypes.byref(core_value))
                if status == 0:
                    cores = core_value.value
                else:
                    notes.append(f"Independent NVML core query unavailable for this GPU (status {status}).")
            identity = metadata.get(normalize_bus(bus.value.decode("ascii")), {})
            if not identity and not metadata_note:
                notes.append("PCI identity was not matched to this CUDA device; chip totals remain unknown.")
            observations.append(Observation(
                ordinal, name.value.decode("utf-8", errors="replace"), values[0], cores,
                identity.get("device_id"), f"{values[1]}.{values[2]}", identity.get("driver"), tuple(notes),
            ))
    finally:
        if nvml_shutdown is not None:
            nvml_shutdown()
    return observations


def collect_observations(vendor="all"):
    """Independent local readers: a missing NVIDIA driver never blocks AMD."""
    from amd_reader import collect_amd_observations, OpenCLError
    from dataclasses import replace
    devices=[]
    failures=[]
    if vendor in ("all","nvidia"):
        try:
            devices.extend(collect_nvidia_observations())
        except (ProbeError, OSError, AttributeError, ValueError):
            failures.append("NVIDIA inventory unavailable; check the installed NVIDIA driver.")
    if vendor in ("all","amd"):
        try:
            base=len(devices)
            devices.extend([replace(item,index=base+offset) for offset,item in enumerate(collect_amd_observations())])
        except (OpenCLError, OSError, AttributeError):
            failures.append("AMD OpenCL inventory unavailable; check the installed AMD OpenCL driver.")
    if not devices:
        raise ProbeError("No supported GPU device was read. " + " ".join(failures))
    return devices


def build_report(observation: Observation, *, demo: bool = False) -> dict:
    """Keep measured values, documented totals, arithmetic and unknowns distinct."""
    if observation.vendor == "amd":
        from amd_reader import build_amd_report
        return build_amd_report(observation,{"name":"GPU Inspector","tagline":TAGLINE,"version":VERSION,
            "author":AUTHOR,"author_url":AUTHOR_URL},datetime.now(timezone.utc).isoformat(timespec="seconds"),demo=demo)
    if type(observation.active_sms) is not int or observation.active_sms <= 0:
        raise ValueError("Active SM count must be a positive integer.")
    if observation.active_cuda_cores is not None and (
        type(observation.active_cuda_cores) is not int or observation.active_cuda_cores <= 0
    ):
        raise ValueError("Active core count must be a positive integer or unknown.")
    consumer_blackwell = bool(re.fullmatch(r"NVIDIA GeForce RTX 50\d{2}(?: .+)?", observation.name.strip())) and observation.compute_capability == "12.0"
    profile = CHIP_PROFILES.get(observation.pci_device_id)
    profile_matches = bool(profile and observation.name.strip() == profile[0] and consumer_blackwell)
    reference = PRODUCT_REFERENCES.get(observation.pci_device_id)
    reference_matches = bool(reference and observation.name.strip() == reference[0] and consumer_blackwell)
    warnings = list(observation.notes)
    total_sms = profile[2] if profile_matches else None
    cores_per_sm = 128 if consumer_blackwell else None
    active_cores = observation.active_cuda_cores
    core_source = "nvml" if active_cores is not None else "unavailable"
    if active_cores is None and consumer_blackwell:
        active_cores = observation.active_sms * cores_per_sm
        core_source = "calculated_from_sms"
    total_cores = total_sms * cores_per_sm if profile_matches else None
    counts_consistent = cores_per_sm is None or active_cores == observation.active_sms * cores_per_sm
    comparison_valid = profile_matches and observation.active_sms <= total_sms and counts_consistent
    if not counts_consistent:
        comparison_valid = False
        warnings.append("CUDA and NVML counts disagree. Non-enabled counts and the diagram comparison are withheld.")
    if profile_matches and observation.active_sms > total_sms:
        warnings.append("Active SMs exceed the documented profile. Non-enabled counts are withheld.")
    if not profile_matches:
        warnings.append("The complete die profile is not documented for this exact device identity. Active counts are still read locally. Full-chip and non-enabled totals remain unknown; a product specification is not a full-die specification.")
    return {
        "schema_version": 1,
        "tool": {"name": "GPU Inspector", "tagline": TAGLINE, "version": VERSION, "author": AUTHOR, "author_url": AUTHOR_URL},
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "mode": "demo" if demo else "measured",
        "device": {
            "name": observation.name,
            "vendor": "nvidia",
            "cuda_device_index": observation.index,
            "pci_device_id": f"10DE:{observation.pci_device_id:04X}" if observation.pci_device_id is not None else None,
            "compute_capability": observation.compute_capability,
            "driver_version": observation.driver_version,
            "chip": profile[1] if profile_matches else None,
            "model_family": "GeForce RTX 50" if consumer_blackwell else None,
            "chip_identification": "documented PCI profile" if profile_matches else "unavailable",
        },
        "configuration": {
            "sm": {"documented_total": total_sms, "active": observation.active_sms,
                   "not_enabled": total_sms - observation.active_sms if comparison_valid else None},
            "cuda_cores": {"documented_total": total_cores, "active": active_cores,
                           "not_enabled": total_cores - active_cores if comparison_valid else None},
            "cores_per_sm": cores_per_sm if counts_consistent else None,
            "comparison_valid": comparison_valid,
            "product_reference_cuda_cores": reference[1] if reference_matches else None,
        },
        "evidence": {"active_sms": "cuda_driver", "active_cuda_cores": core_source,
                     "total": "documented_profile" if profile_matches else "unavailable",
                     "not_enabled": "difference" if comparison_valid else "unavailable"},
        "unknown": {"defective_sms": None, "reenableable_sms": None, "reenableable_cuda_cores": None},
        "potential": {
            "additional_cuda_cores": total_cores - active_cores if comparison_valid else None,
            "additional_core_percentage": round((total_cores - active_cores) / active_cores * 100, 4) if comparison_valid else None,
            "performance_gain_percentage": None,
            "assumption": "Arithmetic only: assumes every non-enabled unit could be enabled and worked. This has not been established.",
        },
        "activation": {"available": False, "reason": "Re-enabling units is not implemented. Unit health and re-enableability are unknown."},
        "compute_test": {"status": "not_run"},
        "topology": {"status": "unavailable", "off_positions": None,
                     "note": "Counts only. No physical SM/TPC/GPC positions or defect fuses were read. Diagram groups are illustrative and are not hardware addresses or SM IDs."},
        "warnings": warnings,
        "sources": {"architecture_whitepaper": f"{ARCHITECTURE_PDF}#page={profile[3]}" if profile_matches else ARCHITECTURE_PDF,
                    "cuda_driver_api": CUDA_DOCS, "nvml_api": NVML_DOCS, "ptx_smid": SMID_DOCS, "pci_identity": PCI_DOCS,
                    "product_specifications": reference[2] if reference_matches else None},
        "privacy": "Local processing. No telemetry or automatic upload. No serial number, UUID, hostname, username, PCI bus address or file path is included in this report.",
    }


def demo_report() -> dict:
    return build_report(Observation(0, "NVIDIA GeForce RTX 5070", 48, 6144, 0x2F04, "12.0", "DEMO"), demo=True)


def attach_compute_test(report: dict) -> None:
    if report["mode"] == "demo":
        raise ValueError("A simulated report cannot contain a hardware compute test.")
    if report["device"].get("vendor") == "amd":
        report["compute_test"] = {"status":"unsupported","error":"AMD inventory is read-only. The arithmetic check currently supports NVIDIA GeForce RTX 50 only."}
        return
    if report["device"].get("model_family") != "GeForce RTX 50":
        report["compute_test"] = {"status": "error", "error": "The optional compute check supports GeForce RTX 50 devices with compute capability 12.0."}
        return
    try:
        from compute_check import run_compute_test
        report["compute_test"] = run_compute_test(report["device"]["cuda_device_index"], report["configuration"]["sm"]["active"])
    except Exception as error:
        # Do not embed exception paths or arbitrary local diagnostic strings in shared reports.
        match = re.search(r"CUDA status (\d+)", str(error))
        code = int(match.group(1)) if match else None
        report["compute_test"] = {"status": "error", "error_type": type(error).__name__, "cuda_status": code,
                                  "error": f"Compute check incomplete ({type(error).__name__}" + (f"; CUDA status {code}" if code is not None else "") + ")."}


def console_summary(report: dict, language: str = "en") -> str:
    if report["device"].get("vendor") == "amd":
        from desktop_languages import text
        units=report["configuration"]["compute_units"]["active"]
        lines=[f"GPU Inspector | {TAGLINE} | {VERSION} | Created by {AUTHOR}", AUTHOR_URL,
            ("Modello rilevato: " if language=="it" else "偵測到的型號: " if language=="zh-Hant" else "Detected model: ")+report["device"]["name"],
            text(language,"amd_active")+f": {units:,}",
            text(language,"amd_limit"),text(language,"amd_experimental"),text(language,"amd_test")]
        return "\n".join(lines)
    italian = language == "it"
    if language == "zh-Hant":
        c, sm, potential = report["configuration"]["cuda_cores"], report["configuration"]["sm"], report["potential"]
        def display(value):
            return "未知" if value is None else f"{value:,}"
        lines=[f"GPU Inspector | {TAGLINE} | {VERSION} | Created by {AUTHOR}", AUTHOR_URL,
               "偵測到的型號: "+report["device"]["name"],
               "文件化晶片: "+(report["device"]["chip"] or "未知"),
               "作用中的 SM: "+display(sm["active"]),
               "已啟用 CUDA 核心: "+display(c["active"]),
               "未啟用 CUDA 核心: "+display(c["not_enabled"])]
        reference=report["configuration"]["product_reference_cuda_cores"]
        if reference is not None:
            lines.append("產品規格參考核心數: "+display(reference))
        if report["configuration"]["comparison_valid"]:
            lines.append(f"若所有未啟用核心都正常且可重新啟用，總數可達 {display(c['documented_total'])} 個核心（核心數量 +{potential['additional_core_percentage']:.2f}%）。")
        else:
            lines.append("完整晶片總數與潛在增幅: 未知。")
        lines.append("實體 OFF 位置: 未偵測。效能增幅: 尚未確定。")
        test=report["compute_test"]
        if test.get("values_checked"):
            lines.append(f"算術檢查: {test['status']} | {display(test['values_checked'])} 個結果，錯誤: {display(test['mismatches'])}")
        return "\n".join(lines)
    unknown = "sconosciuto" if italian else "unknown"
    c, sm, potential = report["configuration"]["cuda_cores"], report["configuration"]["sm"], report["potential"]
    def number(value):
        return unknown if value is None else f"{value:,}".replace(",", "." if italian else ",")
    lines = [f"GPU Inspector | {TAGLINE} | {VERSION} | Created by {AUTHOR}", AUTHOR_URL,
             ("Modello rilevato: " if italian else "Detected model: ") + report["device"]["name"],
             ("Chip documentato: " if italian else "Documented chip: ") + (report["device"]["chip"] or unknown),
             ("SM attivi: " if italian else "Active SMs: ") + number(sm["active"]),
             ("Core CUDA accesi: " if italian else "Enabled CUDA cores: ") + number(c["active"]),
             ("Core CUDA non abilitati: " if italian else "Not-enabled CUDA cores: ") + number(c["not_enabled"])]
    if report["configuration"]["product_reference_cuda_cores"] is not None:
        lines.append(("Core previsti per il modello: " if italian else "Product reference cores: ") + number(report["configuration"]["product_reference_cuda_cores"]))
    if report["configuration"]["comparison_valid"]:
        pct = f"{potential['additional_core_percentage']:.2f}".replace(".", "," if italian else ".")
        lines.append((f"Se tutti i core esclusi fossero funzionanti e riattivabili: {number(c['documented_total'])} core totali (+{pct}% di core).") if italian else
                     f"If all excluded cores worked and could be enabled: {number(c['documented_total'])} total cores (+{pct}% cores).")
    else:
        lines.append("Totale fisico e potenziale incremento: sconosciuti." if italian else "Complete die total and potential increase: unknown.")
    lines.append("Posizione fisica OFF: non rilevata. Guadagno prestazionale: non determinato." if italian else "Physical OFF positions: not detected. Performance gain: undetermined.")
    test = report["compute_test"]
    if test.get("values_checked"):
        lines.append(("Test matematico: " if italian else "Arithmetic check: ") + test["status"] +
                     f" | {number(test['values_checked'])} " + ("valori, errori: " if italian else "values, mismatches: ") + number(test["mismatches"]))
    return "\n".join(lines)


def render_html(report: dict, language: str = "en") -> str:
    root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    template = (root / "report_template.html").read_text(encoding="utf-8")
    # Prevent any value (including a driver-provided name) from closing a script element.
    payload = json.dumps(report, ensure_ascii=True).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    title = html.escape(report["device"]["name"])
    return template.replace("__REPORT_TITLE__", title).replace("__REPORT_LANG__", language).replace("__REPORT_DATA__", payload)


def write_report(report: dict, output: Path, language: str = "en", *, overwrite: bool = False) -> Path:
    output = output.expanduser().resolve()
    if output.suffix.lower() not in (".html", ".htm"):
        raise ValueError("The report filename must end in .html or .htm.")
    # Refuse accidental CLI overwrites; the GUI uses the save dialog's confirmation.
    with output.open("w" if overwrite else "x", encoding="utf-8", newline="\n") as stream:
        stream.write(render_html(report, language))
    return output


def run_gui(language: str = "en") -> int:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
    from desktop_languages import LANGUAGES, text

    language = language if language in dict(LANGUAGES) else "en"
    italian = language == "it"
    current_vendor = "nvidia"
    translated_widgets = []

    def tr(key):
        if current_vendor == "amd":
            key={"active":"amd_active","off":"amd_off","total":"amd_total","chart_note":"amd_chart",
                 "note":"amd_limit","test":"amd_test","enabled":"reported"}.get(key,key)
        return text(language, key)

    def localized(widget, key, suffix=""):
        translated_widgets.append((widget, key, suffix))
        widget.configure(text=tr(key) + suffix)
        return widget

    root = tk.Tk()
    root.title(f"GPU Inspector {VERSION}")
    icon_root=Path(getattr(sys,"_MEIPASS",Path(__file__).resolve().parent/"assets"))
    if sys.platform=="win32" and (icon_root/"gpu-inspector.ico").is_file():
        root.iconbitmap(str(icon_root/"gpu-inspector.ico"))
    root.geometry("950x920")
    root.minsize(850, 850)
    root.configure(background="#0a101d")
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("TFrame", background="#0a101d")
    style.configure("TLabel", background="#0a101d", foreground="#e8eef5", font=("Segoe UI", 11))
    style.configure("Title.TLabel", foreground="#35dcff", font=("Segoe UI", 27, "bold"))
    style.configure("Muted.TLabel", foreground="#b1c0d0")
    style.configure("TButton", font=("Segoe UI", 11, "bold"), padding=12, background="#153449", foreground="#65e4ff")
    style.map("TButton", background=[("active", "#204e68")], foreground=[("disabled", "#657889")])
    style.configure("TCombobox", fieldbackground="#142237", background="#1c3149", foreground="#ecf4ff", arrowcolor="#35dcff", padding=7)
    style.map("TCombobox", fieldbackground=[("readonly", "#142237")], foreground=[("readonly", "#ecf4ff")], selectbackground=[("readonly", "#142237")])
    frame = ttk.Frame(root, padding=28)
    frame.pack(fill="both", expand=True)
    header = ttk.Frame(frame)
    header.pack(fill="x")
    language_panel = ttk.Frame(header)
    language_panel.pack(side="right", anchor="ne")
    localized(ttk.Label(language_panel, style="Muted.TLabel"), "language").pack(anchor="w")
    language_selector = ttk.Combobox(language_panel, state="readonly", width=22,
                                   values=[label for code, label in LANGUAGES], font=("Segoe UI", 11))
    language_selector.current([code for code, label in LANGUAGES].index(language))
    language_selector.pack(anchor="e", pady=(4, 0))
    ttk.Label(header, text="GPU Inspector", style="Title.TLabel").pack(side="left", anchor="nw")
    ttk.Label(frame, text=TAGLINE.upper(), foreground="#ba9bff", font=("Consolas", 13, "bold")).pack(anchor="w", pady=(2, 0))
    author_link = ttk.Label(frame, text=f"Created by {AUTHOR} · {AUTHOR_URL}", foreground="#65e4ff", cursor="hand2")
    author_link.pack(anchor="w", pady=(4, 0))
    author_link.bind("<Button-1>", lambda _event: webbrowser.open(AUTHOR_URL))
    localized(ttk.Label(frame, style="Muted.TLabel"), "offline").pack(anchor="w", pady=(6, 24))
    tk.Frame(frame, height=2, background="#35dcff").pack(fill="x", pady=(0, 14))
    status_key = "reading"
    result_key = None
    saved_path = ""
    status = tk.StringVar(value=tr(status_key))
    ttk.Label(frame, textvariable=status, wraplength=630).pack(anchor="w", pady=(0, 12))
    selection = ttk.Combobox(frame, state="readonly", font=("Segoe UI", 11))
    vendor_selector = ttk.Combobox(frame, state="readonly", values=("Auto · NVIDIA + AMD Radeon","NVIDIA","AMD Radeon · OpenCL"), font=("Segoe UI", 11))
    vendor_selector.current(0)
    vendor_selector.pack(fill="x", pady=(0, 8))
    selection.pack(fill="x", pady=(0, 14))
    summary = tk.StringVar()
    ttk.Label(frame, textvariable=summary, foreground="#aabed6", wraplength=860).pack(anchor="w", pady=(0, 12))
    stats = tk.Frame(frame, background="#0a101d")
    stats.pack(fill="x", pady=(0, 14))
    stat_vars = {}
    labels = [("active", "active", "#66edb1"), ("off", "off", "#ff839c"),
              ("total", "total", "#edf5ff"), ("potential", "potential", "#ba9bff")]
    for column, (key, label, tint) in enumerate(labels):
        stats.columnconfigure(column, weight=1)
        card = tk.Frame(stats, background="#142035", highlightthickness=1, highlightbackground="#29415d", padx=12, pady=12)
        card.grid(row=0, column=column, sticky="nsew", padx=(0, 8 if column < 3 else 0))
        tk.Frame(card, height=2, background=tint).pack(fill="x", pady=(0, 8))
        localized(tk.Label(card, background="#142035", foreground="#b3c5da", font=("Segoe UI", 10)), label).pack(anchor="w")
        stat_vars[key] = tk.StringVar(value="?")
        tk.Label(card, textvariable=stat_vars[key], background="#142035", foreground=tint, font=("Consolas", 25, "bold")).pack(anchor="w", pady=(4, 0))
    chart = tk.Canvas(frame, height=150, background="#111b2c", highlightthickness=1, highlightbackground="#294f69")
    chart.pack(fill="x", pady=(0, 12))
    chart_state = []

    def draw_chart(_event=None):
        chart.delete("all")
        if not chart_state:
            return
        report = chart_state[0]
        amd = report["device"].get("vendor") == "amd"
        sm = report["configuration"]["compute_units" if amd else "sm"]
        width = max(chart.winfo_width(), 760)
        divider = width - 190
        chart.create_text(12, 14, anchor="nw", fill="#66edb1", font=("Segoe UI", 10, "bold"), text=f"{sm['active']} {'OpenCL CU' if amd else 'SM'} " + tr("enabled"))
        chart.create_text(divider + 12, 14, anchor="nw", fill="#ff839c", font=("Consolas", 10, "bold"), text=("OFF: " + str(sm["not_enabled"])) if sm["not_enabled"] is not None else "OFF: ?")
        total_active = min(sm["active"], 256)
        rows = (total_active + 15) // 16
        step_y = min(18, 88 / max(rows, 1))
        cell_width = (divider - 30) / 16
        for index in range(total_active):
            x, y = 12 + (index % 16) * cell_width, 42 + (index // 16) * step_y
            chart.create_rectangle(x, y, x + cell_width - 4, y + max(3, step_y - 3), fill="#66edb1", outline="")
        if sm["not_enabled"] is not None:
            for index in range(min(sm["not_enabled"], 64)):
                x, y = divider + 12 + (index % 6) * 25, 42 + (index // 6) * 8
                chart.create_rectangle(x, y, x + 20, y + 5, fill="#ff839c", outline="")
        chart.create_text(12, 133, anchor="nw", fill="#a8bcd2", font=("Segoe UI", 9), text=tr("chart_note"))

    chart.bind("<Configure>", draw_chart)
    localized(ttk.Label(frame, style="Muted.TLabel", wraplength=860, font=("Segoe UI", 10)), "note").pack(anchor="w", pady=(0, 14))
    potential_summary = tk.StringVar(value="")
    ttk.Label(frame, textvariable=potential_summary, foreground="#ba9bff", wraplength=860,
              font=("Segoe UI", 11)).pack(anchor="w", pady=(0, 14))
    run_test = tk.BooleanVar(value=False)
    test_checkbox = tk.Checkbutton(frame, variable=run_test,
        text=tr("test"),
        background="#0a101d", foreground="#e8eef5", selectcolor="#142237", activebackground="#0a101d", activeforeground="#66edb1",
        font=("Segoe UI", 11), anchor="w")
    test_checkbox.pack(anchor="w", pady=(0, 14))
    translated_widgets.append((test_checkbox, "test", ""))
    result_label = tk.StringVar()
    observations: list[Observation] = []
    detected_observations = []
    report_jobs: list = []

    def update_summary(*_args):
        nonlocal current_vendor
        if not observations or selection.current() < 0:
            return
        report = build_report(observations[selection.current()])
        current_vendor = report["device"].get("vendor", "nvidia")
        amd = current_vendor == "amd"
        for widget, key, suffix in translated_widgets:
            widget.configure(text=tr(key) + suffix)
        sm = report["configuration"]["compute_units" if amd else "sm"]
        cores = report["configuration"]["compute_units" if amd else "cuda_cores"]
        test_checkbox.configure(state="disabled" if amd else "normal")
        if amd:
            run_test.set(False)
        total = cores["documented_total"] if cores["documented_total"] is not None else "?"
        inactive = cores["not_enabled"] if cores["not_enabled"] is not None else "?"
        active = cores["active"] if cores["active"] is not None else "?"
        summary.set(f"{report['device']['name']}  //  " + (tr("amd_experimental") if amd else f"{report['device']['chip'] or '?'}  //  {sm['active']} SM"))
        def display(value):
            return "?" if value is None else f"{value:,}".replace(",", "." if italian else ",")
        stat_vars["active"].set(display(cores["active"]))
        stat_vars["off"].set(display(cores["not_enabled"]))
        stat_vars["total"].set(display(cores["documented_total"]))
        increase = report["potential"]["additional_core_percentage"]
        stat_vars["potential"].set("?" if increase is None else (f"+{increase:.2f}%".replace(".", "," if italian else ".")))
        chart_state[:] = [report]
        draw_chart()
        if report["configuration"]["comparison_valid"]:
            percentage = f"{report['potential']['additional_core_percentage']:.2f}".replace(".", "," if italian else ".")
            potential_summary.set(tr("hypothesis").format(total=display(cores["documented_total"]), percentage=percentage))
        else:
            potential_summary.set(tr("unknown_potential"))

    def change_language(_event=None):
        nonlocal language, italian
        language = LANGUAGES[language_selector.current()][0]
        italian = language == "it"
        for widget, key, suffix in translated_widgets:
            widget.configure(text=tr(key) + suffix)
        status.set(tr(status_key))
        if result_key:
            result_label.set(tr(result_key) + (saved_path if result_key == "saved" else ""))
        update_summary()

    language_selector.bind("<<ComboboxSelected>>", change_language)

    def filter_vendor(_event=None):
        nonlocal status_key
        vendor=("all","nvidia","amd")[vendor_selector.current()]
        observations[:]=[item for item in detected_observations if vendor=="all" or item.vendor==vendor]
        selection["values"]=[f"GPU {item.index} · {item.name}" for item in observations]
        result_label.set("")
        if not observations:
            selection.set("")
            chart_state.clear()
            draw_chart()
            for variable in stat_vars.values(): variable.set("?")
            summary.set("")
            potential_summary.set("")
            status_key="no_devices"
            status.set(tr(status_key))
            save_button.configure(state="disabled")
            test_checkbox.configure(state="disabled")
            return
        selection.current(0)
        status_key="ready"
        status.set(tr(status_key))
        update_summary()
        save_button.configure(state="normal")

    vendor_selector.bind("<<ComboboxSelected>>", filter_vendor)

    def save():
        nonlocal result_key
        if not observations:
            return
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        filename = filedialog.asksaveasfilename(parent=root, title=tr("save_title"),
                    defaultextension=".html", initialfile=f"rtx50-report-{stamp}.html",
                    filetypes=[("HTML report", "*.html")])
        if not filename:
            return
        report = build_report(observations[selection.current()])
        include_test = run_test.get()
        report_language = language
        save_button.configure(state="disabled")
        test_checkbox.configure(state="disabled")
        language_selector.configure(state="disabled")
        vendor_selector.configure(state="disabled")
        selection.configure(state="disabled")
        result_key = "testing" if include_test else "generating"
        result_label.set(tr(result_key))

        def create_report():
            try:
                if include_test:
                    attach_compute_test(report)
                path = write_report(report, Path(filename), report_language, overwrite=True)
                report_jobs.append((path, None))
            except Exception as error:
                report_jobs.append((None, str(error)))

        threading.Thread(target=create_report, daemon=True).start()
        root.after(100, finish_report)

    def finish_report():
        nonlocal result_key, saved_path
        if not report_jobs:
            root.after(100, finish_report)
            return
        path, error = report_jobs.pop(0)
        save_button.configure(state="normal")
        test_checkbox.configure(state="normal")
        language_selector.configure(state="readonly")
        vendor_selector.configure(state="readonly")
        selection.configure(state="readonly")
        if current_vendor == "amd":
            test_checkbox.configure(state="disabled")
        if error:
            result_key = None
            result_label.set("")
            messagebox.showerror("GPU Inspector", error, parent=root)
        else:
            result_key, saved_path = "saved", str(path)
            result_label.set(tr("saved") + saved_path)
            webbrowser.open(path.as_uri())

    save_button = localized(ttk.Button(frame, command=save, state="disabled"), "save")
    save_button.pack(anchor="w")
    ttk.Label(frame, textvariable=result_label, style="Muted.TLabel", wraplength=630).pack(anchor="w", pady=12)
    selection.bind("<<ComboboxSelected>>", update_summary)
    completed: list = []

    def probe():
        try:
            completed.append((collect_observations(), None))
        except Exception as error:
            completed.append((None, f"{type(error).__name__}: {error}"))

    def poll():
        nonlocal status_key
        if not completed:
            root.after(100, poll)
            return
        devices, error = completed[0]
        if error:
            status_key = "read_error"
            status.set(tr(status_key))
            summary.set(error)
            return
        detected_observations.extend(devices)
        filter_vendor()

    threading.Thread(target=probe, daemon=True).start()
    root.after(100, poll)
    root.mainloop()
    return 0


def main(argv: list[str] | None = None, *, allow_gui: bool = True, summary_renderer=None) -> int:
    parser = argparse.ArgumentParser(prog="gpu-inspector", description=f"GPU Inspector | {TAGLINE}. Offline NVIDIA and experimental AMD OpenCL inventory; re-enabling is not implemented.", epilog=f"Created by {AUTHOR} | {AUTHOR_URL}")
    parser.add_argument("--version", action="version", version=f"GPU Inspector | {TAGLINE} | {VERSION} | Author: {AUTHOR}")
    parser.add_argument("--summary", action="store_true", help="Print detected model, enabled/non-enabled cores and conditional core-count increase.")
    if allow_gui:
        parser.add_argument("--gui", action="store_true", help="Open the desktop interface (default with no output options).")
    else:
        parser.set_defaults(gui=False)
    parser.add_argument("--list", action="store_true", help="List detected GPU indexes, vendors and names as JSON; no hardware test.")
    parser.add_argument("--vendor", choices=("all","nvidia","amd"), default="all", help="Select NVIDIA or AMD Radeon/OpenCL; default: all. AMD support is experimental.")
    parser.add_argument("--json", action="store_true", help="Print the selected GPU report as JSON.")
    parser.add_argument("--report", type=Path, help="Write a self-contained HTML report.")
    parser.add_argument("--gpu", type=int, help="Index from --list; default: first device matching --vendor.")
    parser.add_argument("--lang", choices=("en", "it", "zh-Hant"), default=os.environ.get("GPU_INSPECTOR_LANGUAGE") if os.environ.get("GPU_INSPECTOR_LANGUAGE") in ("en", "it", "zh-Hant") else "en")
    parser.add_argument("--no-open", action="store_true", help="Do not open the generated report in a browser.")
    parser.add_argument("--force", action="store_true", help="Allow replacing an existing report file.")
    parser.add_argument("--demo", action="store_true", help="Use clearly marked simulated data; never probe the GPU.")
    parser.add_argument("--test", action="store_true", help="Run a short optional arithmetic check using temporary GPU memory.")
    arguments = parser.parse_args(argv)
    if arguments.gui and (arguments.json or arguments.report or arguments.list or arguments.demo or arguments.test or arguments.summary):
        parser.error("--gui cannot be combined with CLI output options or --demo")
    if arguments.demo and (arguments.list or arguments.test):
        parser.error("--demo cannot be combined with --list or --test")
    if arguments.list and arguments.test:
        parser.error("--list cannot be combined with --test")
    if arguments.summary and (arguments.json or arguments.list):
        parser.error("--summary cannot be combined with --json or --list")
    if arguments.gpu is not None and arguments.gpu < 0:
        parser.error("--gpu must be non-negative")
    if arguments.gui or (allow_gui and not (arguments.json or arguments.report or arguments.list or arguments.demo or arguments.test or arguments.summary)):
        try:
            return run_gui(arguments.lang)
        except Exception as error:
            print(f"Cannot start the desktop UI: {error}. Use --json or --report for CLI mode.", file=sys.stderr)
            return 1
    try:
        if arguments.demo:
            if arguments.vendor=="amd":
                from amd_reader import AMDObservation
                report=build_report(AMDObservation(0,"AMD Radeon (simulated)",32,"DEMO","OpenCL DEMO"),demo=True)
            else:
                report = demo_report()
        else:
            observations = collect_observations() if arguments.vendor=="all" else collect_observations(vendor=arguments.vendor)
            observations = [item for item in observations if arguments.vendor=="all" or item.vendor==arguments.vendor]
            if arguments.list:
                print(json.dumps([{"index": item.index, "vendor":item.vendor, "name": item.name} for item in observations], indent=2))
                return 0
            matches = [item for item in observations if arguments.gpu is None or item.index == arguments.gpu]
            if not matches:
                raise ProbeError(f"GPU index {arguments.gpu} was not found. Use --list.")
            report = build_report(matches[0])
        if arguments.test:
            attach_compute_test(report)
        if arguments.report:
            path = write_report(report, arguments.report, arguments.lang, overwrite=arguments.force)
            if not arguments.no_open:
                webbrowser.open(path.as_uri())
            if not arguments.json:
                if not arguments.summary:
                    print(f"GPU Inspector | {TAGLINE} | {VERSION} | Author: {AUTHOR}")
                print(path)
        if arguments.summary:
            print((summary_renderer or console_summary)(report, arguments.lang))
        elif arguments.json or not arguments.report:
            print(json.dumps(report, ensure_ascii=True, indent=2))
        if arguments.test and report["compute_test"]["status"] != "passed":
            return 2 if report["compute_test"]["status"] == "failed" else 1
        return 0
    except (ProbeError, OSError, ValueError, AttributeError) as error:
        print(f"GPU Inspector: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
