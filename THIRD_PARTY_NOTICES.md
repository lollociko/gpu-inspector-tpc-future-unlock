# Third-party notices

The original GPU Inspector source is licensed under MIT; see LICENSE. Bundled runtimes and tools retain their own licenses.

- Python runtime: upstream Python/PSF and incorporated-component notices, copied from the installed distribution into third_party_licenses/Python-LICENSE.txt. [Official license](https://docs.python.org/3/license.html).
- PyInstaller packaging/bootloader: upstream COPYING notice, including its applicable exception, in third_party_licenses/PyInstaller-COPYING.txt. [Official license information](https://pyinstaller.org/en/stable/license.html).
- The Desktop build bundles Tcl/Tk resources under their upstream terms; included license files are in third_party_licenses.
- NVIDIA driver libraries and nvidia-smi are loaded from the user's driver installation, not bundled by this repository. NVIDIA trademarks remain with their owners.
- Pillow is used only to generate the project's console-preview image; it is not a runtime dependency of either executable. The illustration is derived from the application's output and contains no third-party screenshot.

The project is independent and is not endorsed by NVIDIA, AMD, Microsoft, Python or PyInstaller maintainers.
