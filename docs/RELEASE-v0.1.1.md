# GPU Inspector v0.1.1

This Windows maintenance release fixes Traditional Chinese output in PowerShell sessions with legacy encoding and in redirected output. The console now keeps its own window open for the summary when launched by double-click without arguments. Commands in an existing shell and pipelines return normally.

Open PowerShell in the executable's folder and run:

```powershell
.\gpu-inspector.exe -help
.\gpu-inspector.exe --summary --lang it
```

The Windows builds are unsigned, so downloaded files can still trigger a Microsoft Defender SmartScreen reputation warning. SHA-256 checksums in this release identify the exact download bytes. They do not replace a publisher's signature. See [Microsoft's SmartScreen guidance](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation).

Both standalone executables and their license notices are attached directly. The GPU inventory, report formats and optional NVIDIA arithmetic check are unchanged. AMD OpenCL inventory remains experimental.
