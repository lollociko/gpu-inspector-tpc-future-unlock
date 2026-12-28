# Command-line reference

Created by [lollociko](https://github.com/lollociko). English is the default.

Run the portable `gpu-inspector.exe` from its folder, prefixing commands with `.\`. After optional `--install`, use `gpu-inspector` from a new PowerShell window. From a Git checkout, replace the executable with `python gpu_cli.py`.

Double-clicking the v0.1.1 console executable shows the summary and waits for Enter before closing its own window. Use an existing PowerShell window for command options. Console output is UTF-8, including redirected output.

## All public options

| Command | Behavior |
|---|---|
| `-help`, `--help`, `-h` | Complete help and examples; no GPU query. |
| `--version` | Version and public attribution. |
| `--list` | JSON device indexes, vendors and names. |
| `--vendor all\|nvidia\|amd` | Vendor filter; default `all`. A single-vendor CLI request does not query the other reader. |
| `--gpu INDEX` | Index from `--list` with the same vendor selection. Default: first matching device. |
| `--summary` | Model and available counts/unknowns; default output. |
| `--json` | Machine-readable JSON without colors. |
| `--report PATH` | Save self-contained HTML and open it in the default browser. |
| `--no-open` | Save HTML without opening the browser. |
| `--force` | Explicitly permit replacing an existing report. |
| `-language`, `--choose-language`, `--language` | Interactive language selector. |
| `--lang CODE`, `--language CODE` | Choose `en`, `it` or `zh-Hant` directly. |
| `--languages` | List languages without reading hardware. |
| `--test` | Optional FP32 arithmetic check, NVIDIA RTX 50 / compute capability 12.0 only. |
| `--demo` | Clearly simulated data; never reads/tests hardware. Use `--vendor amd` for AMD demo. |
| `--color auto\|always\|never` | ANSI color policy; `auto` respects `NO_COLOR`. |
| `--plain` | Plain summary without decorative banner. |
| `--install --dry-run` | Preview frozen Windows CLI installation; no writes. |
| `--install` | Install the frozen Windows CLI for the current user and add its command to user PATH. |

## Reports, opening and export

```powershell
.\gpu-inspector.exe -help
.\gpu-inspector.exe --list
.\gpu-inspector.exe --vendor nvidia --summary --lang en
.\gpu-inspector.exe --vendor amd --summary --lang en
.\gpu-inspector.exe --vendor nvidia --report .\gpu-report.html --lang en
.\gpu-inspector.exe --vendor amd --report .\radeon-report.html --lang it
.\gpu-inspector.exe --gpu 0 --report .\gpu-report-zh.html --lang zh-Hant --no-open
.\gpu-inspector.exe --vendor nvidia --test --report .\checked-report.html --no-open
.\gpu-inspector.exe --report .\gpu-report.html --force --no-open
.\gpu-inspector.exe --json | Set-Content -Encoding utf8 .\gpu-report.json
Invoke-Item .\gpu-report.html
```

Reports open automatically unless `--no-open` is supplied. They can be reopened later by double-click or `Invoke-Item`. They include language selection, JSON export and Print / PDF. Local JavaScript is required for the graphical view. Inspect technical model/driver information and timestamps before sharing a real report.

## Language, simulation and appearance

```powershell
.\gpu-inspector.exe -language
.\gpu-inspector.exe --languages
.\gpu-inspector.exe --summary --language zh-Hant
.\gpu-inspector.exe --summary --color always
.\gpu-inspector.exe --summary --plain
.\gpu-inspector.exe --demo --report .\demo-nvidia.html --no-open
.\gpu-inspector.exe --demo --vendor amd --report .\demo-amd.html --no-open
```

Desktop has its own language selector in the main window, before report generation. The selected language controls both the window and the generated HTML. JSON keys and some backend diagnostics remain English. Language preference stays in memory.

## Optional installation and source use

```powershell
.\gpu-inspector.exe --install --dry-run
.\gpu-inspector.exe --install
# Open a new PowerShell window afterwards:
gpu-inspector -help
gpu-inspector --vendor amd --report .\radeon-report.html --lang en
```

The installer is offline, current-user only and needs no administrator privileges. It creates no services/startup tasks. The file hash used for its version directory identifies the application binary, not a machine. Source mode refuses to copy the Python interpreter as the application.

In a cloned repository:

```powershell
python gpu_cli.py -help
python gpu_cli.py --list
python gpu_cli.py --vendor amd --report .\radeon-report.html --lang en
python gpu_desktop.py
python -m pip install -r requirements-build.txt
.\build-windows.ps1 -Edition Both
```

Source needs 64-bit Python 3.10+ and the relevant GPU driver. Desktop also needs Tkinter. Build-only dependencies are separate from runtime.

Exit codes: `0` success; `1` acquisition/setup/incomplete or unsupported test; `2` arithmetic mismatch or invalid syntax. `--summary` and `--json` are mutually exclusive. `--demo` cannot be combined with `--test` or `--list`. Installation is a separate operation. `--report` can accompany `--summary` or `--json`.

AMD acquisition is experimental: OpenCL execution units are not physical CU/WGP/shader counts. AMD compute testing, physical topology, excluded-unit totals and reactivation are not implemented. Re-run `--list` with the same vendor selection before choosing an index; indexes are not permanent identifiers.
