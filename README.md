# Creality K1 Maxout

Creality K1 Maxout is a community-oriented reverse-engineering and firmware research project for the Creality K1 Max. The long-term goal is a reproducible, recoverable, independently maintainable firmware stack that preserves the printer's hardware features, including AI LiDAR, while improving transparency and user control.

## Project status

Early research. **There is no flashable Maxout firmware yet.** Do not write experimental images to a printer without a verified recovery procedure and a device-specific backup.

Verified starting point:

- Printer: Creality K1 Max
- Main board: `CR4CU220812S11`
- Live reference firmware: `1.3.3.46`
- Published comparison firmware: `1.3.3.5`
- SoC/OS: Ingenic X2000, MIPS, Buildroot, Linux 4.4.94
- Storage: eMMC with read-only SquashFS root and writable overlay

## Initial objectives

1. Document the boot chain, eMMC partition map, OTA format, services, and hardware interfaces.
2. Build reproducible tools that inspect vendor packages without redistributing them.
3. Compare published firmware with legally obtained device snapshots using hashes and manifests.
4. Establish a tested recovery path before producing any flashable artifact.
5. Replace components incrementally, keeping motion and thermal safety boundaries explicit.
6. Preserve or reimplement K1 Max hardware support, including LiDAR calibration and motion advance.

## Repository policy

This repository contains original documentation, tooling, patches, manifests, and independently written code. It does **not** contain Creality firmware images, proprietary executables, cloud credentials, printer serial numbers, Wi-Fi configuration, or user print files.

Obtain vendor firmware directly from the [official Creality release](https://github.com/CrealityOfficial/K1_Series_Klipper/releases/tag/V1.3.3.5), then use the tools in this repository locally.

## Layout

- `docs/` — architecture, recovery requirements, research method, and roadmap
- `research/manifests/` — hashes and non-copyrightable metadata for reference artifacts
- `tools/` — read-only inspection and inventory utilities
- `.github/` — contribution and safety templates

## Safety

The K1 Max controls heaters, high-current motors, and moving mechanisms. A software defect can damage hardware or cause fire or injury. Research tools should default to read-only operation. Flashing support will not be marked usable until recovery and thermal shutdown behavior are tested on the target board.

## Legal

Creality and K1 Max are trademarks of their respective owner. This independent project is not affiliated with or endorsed by Creality. Contributors must not submit proprietary firmware blobs, leaked source, credentials, or material they are not permitted to redistribute. See [docs/LEGAL.md](docs/LEGAL.md).

## License

Original project code and documentation are licensed under GPL-3.0-or-later. Third-party components retain their own licenses.

Current OTA findings and the planned independent update architecture are documented in [docs/OTA.md](docs/OTA.md).

The first reproducible compatibility build is described in [docs/DEVELOPER_IMAGE.md](docs/DEVELOPER_IMAGE.md). It is a build target only and is not yet approved for flashing.
