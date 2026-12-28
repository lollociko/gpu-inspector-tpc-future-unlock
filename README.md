**🇬🇧 English** · [🇮🇹 Italiano](README.it.md) · [🇹🇼 繁體中文](README.zh-Hant.md)

# **GPU Inspector — TPC Future Unlock**

![GPU Inspector](assets/project-banner.svg)

[![MIT](assets/badge-license.svg)](LICENSE) ![v0.1.1](assets/badge-version.svg) ![CLI and Desktop](assets/badge-editions.svg) ![Offline](assets/badge-offline.svg)

**Understand your GPU before making assumptions about its potential.**

Created by **[lollociko](https://github.com/lollociko)**. An independent open-source study project with two separate applications: a real command-line edition and a graphical Desktop edition.

> **v0.1:** local NVIDIA inventory and an **experimental AMD Radeon/OpenCL reader**, visual reports and an optional NVIDIA arithmetic check. **Re-enabling units is not implemented.** The subtitle describes a future objective, not an available unlock feature. This is application software, not GPU firmware.

## **Visual demo**

![Simulated CLI output](assets/console-preview.png)

*Styled illustration of CLI output from a simulated fixture, not an operating-system screenshot or a capture of a private machine. The conditional +4.17% figure concerns core count, not FPS or measured speed.*

Download/open the self-contained [NVIDIA HTML demo](docs/demo-nvidia.html) or [AMD HTML demo](docs/demo-amd.html). Both are explicitly simulated, use a fixed synthetic timestamp, and contain no real scan history. GitHub displays HTML source; download the file and open it locally to interact with the diagram. No hosted web demo is claimed.

## **What the application does**

- **Two editions:** CLI for PowerShell/automation and a separate Desktop GUI.
- **Explicit vendor selection:** NVIDIA or AMD Radeon, followed by device selection.
- **NVIDIA:** read enabled SMs and available CUDA-core counts; compare exact documented full-die profiles when supported.
- **AMD:** read the GPU/board name and the OpenCL driver's reported compute-unit count. This is an experimental inventory reader, not a physical CU/WGP/shader map.
- **Clear unknowns:** no invented OFF counts, physical coordinates, defective units or recoverable-unit totals.
- **Reports:** standalone HTML, JSON export and browser Print / PDF.
- **Languages:** English by default, Italian and Traditional Chinese in the main window, shell and reports.
- **Offline acquisition:** installed local driver interfaces; no telemetry or automatic upload.

## **Download or clone**

This is a normal source repository. Use **Code → Clone** to clone it, browse individual files, fork it and submit pull requests. Source is not published as a custom ZIP bundle.

Clone the [GitHub repository](https://github.com/lollociko/gpu-inspector-tpc-future-unlock) or download a standalone Windows x64 executable from the [latest release](https://github.com/lollociko/gpu-inspector-tpc-future-unlock/releases/latest).

| Edition | Direct application file | Use |
|---|---|---|
| Console | [gpu-inspector.exe](https://github.com/lollociko/gpu-inspector-tpc-future-unlock/releases/latest/download/gpu-inspector.exe) | PowerShell commands, JSON, optional current-user install |
| Desktop | [GPU-Inspector-Desktop.exe](https://github.com/lollociko/gpu-inspector-tpc-future-unlock/releases/latest/download/GPU-Inspector-Desktop.exe) | Mouse controls, visible unit counts and HTML generation |

The executables bundle Python and are unsigned. Windows may show a SmartScreen warning for Internet downloads. The release includes SHA-256 checksums and runtime license notices. The CLI excludes Tkinter. For the Windows warning, see [Microsoft's SmartScreen guidance](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation).

## **Quick start: PowerShell**

Double-click the v0.1.1 CLI executable to see a summary that stays open until you press Enter. To use commands and report options, open PowerShell in the folder containing the executable:

```powershell
.\gpu-inspector.exe -help
.\gpu-inspector.exe --list
.\gpu-inspector.exe --vendor nvidia --summary --lang en
.\gpu-inspector.exe --vendor amd --summary --lang en
.\gpu-inspector.exe --vendor nvidia --report .\gpu-report.html --lang en
.\gpu-inspector.exe --vendor amd --report .\radeon-report.html --lang en
```

`--report` **opens the saved HTML automatically**. Add `--no-open` to save only. Double-click the saved file or run `Invoke-Item .\gpu-report.html` to reopen it. The [complete command guide](docs/CLI.md) documents every option, examples, exit codes, optional testing and installation.

```powershell
.\gpu-inspector.exe -language
.\gpu-inspector.exe --languages
.\gpu-inspector.exe --report .\report.html --lang zh-Hant --no-open
.\gpu-inspector.exe --json | Set-Content -Encoding utf8 .\report.json
.\gpu-inspector.exe --vendor nvidia --test --report .\checked-report.html --no-open
.\gpu-inspector.exe --demo --vendor amd --report .\demo-amd.html --no-open
```

Optional offline installation of the Windows CLI for the current user:

```powershell
.\gpu-inspector.exe --install --dry-run
.\gpu-inspector.exe --install
```

The first command only previews the plan. The second explicitly copies this application into its current-user Programs folder, verifies it and adds its bin directory to the **user PATH**. It needs no administrator privileges and creates no services/startup tasks. Open a new PowerShell window, then use `gpu-inspector -help`. Scanning does not install anything.

## **Desktop and language selection**

Open `GPU-Inspector-Desktop.exe`. Choose **English, Italiano or 繁體中文 in the top-right menu before generating a report**. Choose NVIDIA or AMD Radeon in the vendor selector and select the GPU. The selected language updates the window and determines the language of the generated HTML. Reports have their own language selector as well. Language selection stays in memory; no user profile is saved.

The short compute check is available only for supported NVIDIA RTX 50 devices and is disabled for AMD. Some backend diagnostics and JSON field names remain English.

## **Compatibility and validation**

Windows x64 is the packaged target. Source supports Windows/Linux x64 with 64-bit Python 3.10+ and the relevant driver; Linux GPU acquisition has not been hardware-validated. Tkinter is required only for the Desktop source edition. No CUDA Toolkit, AMD SDK, Python GPU package or administrator privileges are required for normal packaged acquisition.

| GPU / exact PCI product ID | Product reference | Documented full-die comparison | Validation status |
|---|---|---|---|
| RTX 5090 · `10DE:2B85` | 21,760 CUDA cores | GB202: 192 SM / 24,576 CUDA cores | Profile/fixture tested; no real-board validation |
| RTX 5080 · `10DE:2C02` | 10,752 CUDA cores | GB203: 84 SM / 10,752 CUDA cores | Profile/fixture tested; no real-board validation |
| RTX 5070 Ti · `10DE:2C05` | 8,960 CUDA cores | GB203: 84 SM / 10,752 CUDA cores | Profile/fixture tested; no real-board validation |
| RTX 5070 · `10DE:2F04` | 6,144 CUDA cores | GB205: 50 SM / 6,400 CUDA cores | Windows x64 acquisition and arithmetic check hardware-tested |
| RTX 5060 Ti · `10DE:2D04` | 4,608 CUDA cores | Unknown in v0.1 | Product-reference/fixture tested only |
| RTX 5060 · `10DE:2D05` | 3,840 CUDA cores | Unknown in v0.1 | Product-reference/fixture tested only |
| RTX 5050 · `10DE:2D83` | 2,560 CUDA cores | Unknown in v0.1 | Product-reference/fixture tested only |
| Other NVIDIA IDs, Laptop, RTX 40/30/20, workstation/datacenter variants | Local active reading depends on driver support | No matching full-die profile; unknown excluded counts | No blanket family compatibility claim |
| AMD Radeon / integrated AMD graphics with an OpenCL GPU device | Driver-reported OpenCL execution units only | No full-die, physical CU/WGP, shader or excluded-unit inference | Experimental; one integrated GPU inventory path checked; discrete Radeon models need community validation |
| Intel or other vendors | Not implemented | Not implemented | Not supported |

Recognized NVIDIA comparisons require **exact model name, listed PCI device ID, compute capability 12.0 and consistent readings**. A commercial name alone is insufficient. Product specifications are not full-die specifications. Missing/unmatched IDs and inconsistent counts remain `null`; they do not become zero. An unavailable NVML count may be calculated from measured SMs × documented 128 cores/SM for matching consumer Blackwell architecture, and is labelled as calculated.

AMD RX 5000/6000/7000/9000 and other Radeon families are **not individually certified** by this project. A suitable installed OpenCL driver may expose them to the generic reader, but there are no per-family full-chip profiles or real-board validation claims. Without OpenCL, AMD inventory is unavailable; the application does not install a driver or guess counts. An OpenCL unit can correspond differently to execution resources across architectures/driver modes: **do not equate it with one physical CU or WGP, and do not multiply it into a shader/CUDA count**.

## **Interpret the diagram and potential correctly**

For supported NVIDIA profiles, green means enabled; red is the arithmetic difference from the documented complete chip. Red does not prove a defect or recoverability. The drawing is a count diagram, **not a physical GPC/TPC/SM map**. Sampled runtime SM IDs are execution identifiers, not physical OFF coordinates.

Example: 6,144 active CUDA cores versus a documented 6,400 total gives 256 additional cores, or **+4.17% if every excluded unit worked and could be enabled**. That condition is unverified. It is not a predicted FPS/throughput gain. No activation button or reactivation command is provided.

AMD diagrams show only the reported OpenCL unit count; excluded counts and hypothetical increases remain unknown. Unknown does not mean zero, defective or recoverable.

The optional NVIDIA check validates 1,048,576 FP32 arithmetic outputs against exact expectations, uses about 4.1 MiB temporary scratch VRAM and records seven timings after warm-up. It is not a factory test, peak-FLOPS benchmark or proof of every core's health. Disabled units cannot participate. AMD inventory performs no compute kernels.

## **Privacy and public materials**

No collection of disks, partitions, IP/MAC addresses, serials, GPU UUIDs, host/user names or credentials. PCI bus addresses used internally by the NVIDIA reader are excluded from reports. No machine-derived fingerprint/hash is created. Real reports include generic GPU/driver data, timestamps and optional timings: inspect them before sharing.

Public examples are simulated. Real scan reports, machine dumps, previous test records, private paths, caches and build logs are excluded. Public credits intentionally identify **lollociko**. SHA-256 checksums of public downloads identify application files for integrity, not the user's hardware. See [privacy details](PRIVACY.md) and [security reporting](SECURITY.md). No absolute security certification is claimed.

## **Run from source and build**

Clone this repository using its GitHub **Code** URL, enter its directory, then:

```powershell
python gpu_cli.py -help
python gpu_cli.py --list
python gpu_desktop.py
python -m unittest discover -s tests -v
node --test tests/report_ui.test.cjs
python -m pip install -r requirements-build.txt
.\build-windows.ps1 -Edition Both
```

Use `-Edition CLI` or `-Edition Desktop` to build one application. Outputs are `dist/CLI/` and `dist/Desktop/`. PyInstaller is build-only. The GitHub workflow tests evidence handling, languages and AMD fixtures and builds separate artifacts; CI does not contain real GPUs. GUI integration tests require a display and are skipped in headless environments.

## **Community-driven updates**

**The project will improve with its users.** Developers, hardware testers, translators and documentation contributors are welcome. Fork the repository, create a focused branch, run the tests and open a pull request. Read [CONTRIBUTING.md](CONTRIBUTING.md), the [issue templates](.github/ISSUE_TEMPLATE), [PR template](.github/pull_request_template.md), [community rules](CODE_OF_CONDUCT.md) and [roadmap](ROADMAP.md).

Useful contributions include discrete Radeon validation, additional exact NVIDIA/AMD profiles, reproducible bugs, careful CU/WGP interpretation, accessibility, translations and packaging. State whether evidence comes from real hardware, documentation or simulated fixtures. Share minimal sanitized data; never upload full machine dumps or credentials. New profiles and support claims must be reviewed before being advertised.

## **Credits**

GPU Inspector, including its PowerShell CLI, desktop app, and HTML reports, was developed by [lollociko](https://github.com/lollociko) with assistance from OpenAI Codex. Codex also helped with testing and documentation.

## **License and sources**

Original source: [MIT](LICENSE), copyright lollociko. Bundled runtimes retain their own licenses; see [third-party notices](THIRD_PARTY_NOTICES.md) and [license files](third_party_licenses). The icon is an original AI-generated project asset; previews are authored from simulated program output. No code was imported from another unlocker project.

- [NVIDIA Blackwell architecture: GB202, GB203 and GB205](https://images.nvidia.cn/aem-dam/Solutions/geforce/blackwell/nvidia-rtx-blackwell-gpu-architecture.pdf)
- [NVIDIA product specifications](https://www.nvidia.com/en-gb/geforce/graphics-cards/compare/)
- [Official NVIDIA PCI product list](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/main/README.md#compatible-gpus)
- [CUDA Driver API](https://docs.nvidia.com/cuda/cuda-driver-api/cuda_driver_api/group__CUDA__DEVICE.html)
- [NVML device queries](https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceQueries.html)
- [PTX runtime SM IDs](https://docs.nvidia.com/cuda/parallel-thread-execution/#special-registers-smid)
- [OpenCL device queries](https://registry.khronos.org/OpenCL/specs/unified/refpages/man/html/clGetDeviceInfo.html)

Independent project; not affiliated with NVIDIA, AMD or Microsoft. Future hardware-configuration research has no promised implementation or release date.
