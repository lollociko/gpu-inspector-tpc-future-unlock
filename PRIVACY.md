# Privacy and publication boundaries

Created by [lollociko](https://github.com/lollociko). This requested public attribution is intentional.

The application has no telemetry, credential collection or automatic upload. NVIDIA uses local CUDA Driver API/NVML/nvidia-smi; AMD uses local OpenCL enumeration/device-info calls. Author and documentation links use the internet only when chosen. HTML generation may launch the user's browser to open that local file.

No disk/partition inventory, network-interface/IP/MAC collection, serials, GPU UUIDs, host/user names or machine-derived fingerprint/hash. NVIDIA temporarily uses PCI bus addresses to match its APIs to the same GPU; these addresses are not exported. AMD does not query serials, UUIDs or PCI topology. It queries only vendor ID, reported compute units, generic device/board name and driver/API versions.

Reports may contain generic GPU model/vendor, nonunique NVIDIA product ID, driver/API version, UTC timestamp, warnings and selected arithmetic results/timings. They describe a configuration: inspect real reports before sharing. Local paths are excluded from report data; arithmetic exceptions are sanitized to type/status rather than exporting arbitrary exception strings. Language choice stays in memory.

Only explicit `--install` copies the Windows CLI into the user's LocalAppData Programs folder and adds its bin folder to the user PATH (HKCU). It downloads nothing, requires no administrator privileges and creates no services or startup tasks. `--install --dry-run` performs no writes. The printed local installation path naturally belongs to the current user and must not be copied into public examples.

The optional NVIDIA check uses a temporary GPU context and scratch memory. It does not change firmware, clocks, voltage or enable masks. AMD inventory executes no kernels.

The public repository contains project source, documentation, tests, graphics, license notices and simulated demos only. Real reports, machine dumps, historical tests, caches, build logs, `.env`, private paths and credentials are excluded. Public demo timestamps are fixed synthetic values. Public image metadata is stripped. Review executables' raw and decompressed embedded contents for personal paths/identifiers before publication. Use the public nickname and GitHub noreply address for commits.

SHA-256 checksums of public application downloads verify the file contents, not a machine. Git object/commit IDs identify public code content. Neither is derived from hardware serials, machine dumps or private test reports. No private-report hashes are distributed.

Publication review is targeted, not an absolute security certification or an audit of every driver/runtime dependency. Browsers and operating systems have their own behavior outside the application's control.
