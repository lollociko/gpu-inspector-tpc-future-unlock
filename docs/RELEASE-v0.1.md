# GPU Inspector — TPC Future Unlock v0.1

Created by [lollociko](https://github.com/lollociko).

First public preview: standalone Windows x64 Console and Desktop applications with offline diagnostics, a Cyber Neon interface, an original desktop icon and self-contained reports.

- Local NVIDIA inventory and exact documented full-die comparisons where supported.
- Experimental AMD Radeon/OpenCL inventory: reported execution units, no physical CU/WGP/shader inference.
- Explicit NVIDIA/AMD selection and English/Italian/Traditional Chinese language selectors.
- Desktop language selection before report generation; matching report language.
- Complete `-help`, report opening/export and optional current-user CLI installation.
- Optional NVIDIA RTX 50 arithmetic check; AMD compute testing is not implemented.
- Simulated public visual demos, MIT original source and contribution guidelines.

Download the Console or Desktop executable directly; no custom ZIP is required. License notices accompany the applications. Executables are unsigned. The source repository contains the complete build instructions and tests.

Validation: Windows RTX 5070 inventory/arithmetic check and one AMD integrated-GPU inventory path. Other NVIDIA profile fixtures and AMD driver-call fixtures are tested. Discrete Radeon families and Linux GPU hardware need community validation. See README for the full compatibility table.

No unit reactivation, firmware flashing, defective-unit diagnosis, physical OFF-position detection or guaranteed performance uplift. Conditional core-count arithmetic is not an FPS prediction. This release is software, not GPU firmware.

Contributions and sanitized hardware validation are welcome through issues and pull requests. Real machine dumps and private test reports are excluded from public assets.
