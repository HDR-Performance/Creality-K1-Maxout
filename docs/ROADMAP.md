# Roadmap

## Phase 0: Preserve and recover

- Inventory the live system without modification
- Map eMMC partitions and boot selection
- Document official USB recovery
- Back up device-specific calibration data
- Demonstrate an unbrick procedure
- Capture the live OTA entrypoint scripts and boot environment read-only

## Phase 1: Reproducible analysis

- Extract official packages with documented hashes
- Generate filesystem and binary manifests
- Diff published 1.3.3.5 against live 1.3.3.46
- Document IPC, device nodes, and service startup order

## Phase 2: Rebuild the open components

- Reproduce the Buildroot toolchain
- Build the published Creality Klipper fork
- Rebuild kernel and open-source userspace components
- Establish deterministic packaging and CI checks

## Phase 3: Compatibility layer

- Define stable interfaces for display, Moonraker, camera, and LiDAR
- Replace proprietary orchestration incrementally
- Preserve stock binaries only as optional user-supplied compatibility components

## Phase 4: Maxout firmware

- Produce a development image for an inactive slot
- Add signed/hash-verified release manifests
- Validate thermal, motion, watchdog, and rollback behavior
- Publish an alpha only after recovery testing succeeds
