# Changelog

All notable changes to **Void Pro-Config** are documented in this file.

## [1.0.0] - 2026-12-31

### Added
- Add-only config installers for **PasarGuard** (`install-pasarguard.sh`), **Rebecca** (`install-rebecca.sh`), and **3x-ui** (`install-3xui.sh`) with unified entry script (`install.sh`).
- Automatic 20 conflict-free TCP/UDP port scanner and local Xray connection benchmark (`★ BEST`).
- Full Iran National Network (`--national`) mode: ArvanCDN detection & clean IP list (`arvan-ips.txt`), 10-year Origin certificate fallback, Iranian SNI & HTTP Host spoofing, and domestic DNS resolver injection.
- Zero-dependency Persian RTL web panel (`web-panel.py`) using Python 3 standard library.
- Automated CI checks (LF line endings, Bash syntax, Python AST) and GitHub Release packaging workflow.
