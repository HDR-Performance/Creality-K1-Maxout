# Contributing

Start with an issue describing the firmware version, board revision, evidence, and desired result. Keep observations and hypotheses separate.

Requirements:

- Do not upload vendor firmware, proprietary binaries, secrets, or personal/device identifiers.
- Make analysis reproducible from official download URLs and hashes.
- Prefer read-only tools and require an explicit flag for device writes.
- Add tests for parsers and packaging logic.
- Document recovery implications for every boot, partition, MCU, motion, or heater change.
- State the license and provenance of every imported component.

Reports about dangerous thermal or motion behavior should be marked clearly and must not include instructions that disable safety protections.
