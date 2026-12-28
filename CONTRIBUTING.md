# Contributing

Thank you for helping improve GPU Inspector. Contributions are welcome from developers, hardware testers, translators and documentation contributors.

## Useful contributions

- Reproducible bugs in acquisition, arithmetic checks, reports or packaging.
- Exact hardware profiles with authoritative sources and clearly described real-GPU validation.
- Validation of the experimental Radeon reader, especially discrete GPUs and driver execution units versus physical CU/WGPs.
- Community hardware reports with minimal sanitized measurements and authoritative documentation.
- UI readability, accessibility, localization and source documentation.

## Workflow

1. Describe a focused issue or proposal before a large change.
2. Fork the repository and create a descriptive branch.
3. Keep changes scoped; update the relevant documentation.
4. Run `python -m unittest discover -s tests -v` and `node --test tests/report_ui.test.cjs`.
5. Open a pull request using the template, stating whether validation used real hardware or fixtures.

## Evidence rules

Keep measured values, documented totals, arithmetic differences and unknowns distinct. A commercial name is not enough to identify a complete die. A missing unit is not automatically defective or recoverable. Runtime SM IDs must not be presented as physical OFF positions. Do not promise activation or performance gains that have not been demonstrated.

Keep the console usable without Tkinter, preserve machine-readable JSON and avoid network calls during acquisition. Read the [roadmap](ROADMAP.md) before proposing a future feature.

## Privacy

Share the minimum needed. Do not post serials, UUIDs, host/user names, local paths, disk/partition identifiers, credentials or full hardware dumps. Use `--demo` for public examples. If sharing selected real measurements, review driver versions, timestamps and other technical metadata yourself. See [PRIVACY.md](PRIVACY.md).

## Licensing and community

Original contributions are made under the project's [MIT license](LICENSE). Identify the origin and license of any third-party material before proposing it; do not copy code or assets without permission. Follow the [community guidelines](CODE_OF_CONDUCT.md). The maintainer is [lollociko](https://github.com/lollociko).
