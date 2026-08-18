# Recovery requirements

No experimental image should be flashed until every item in the minimum recovery gate is demonstrated.

## Minimum recovery gate

- [x] Record the exact board revision and eMMC geometry.
- [x] Capture and validate the GPT/partition table.
- [x] Hash each boot-critical reference partition and store the manifest off-device.
- [ ] Determine whether the inactive root/kernel slots are bootable.
- [ ] Obtain and test the official USB recovery package.
- [ ] Identify serial/UART pads, voltage, pinout, and boot log.
- [ ] Verify an unbrick path that does not depend on the normal root filesystem.
- [x] Preserve printer-specific calibration data and identifiers separately.
- [ ] Test heater shutdown when Klipper, the host, or the MCU fails.
- [ ] Test watchdog and emergency-stop behavior.

## Backup boundaries

Raw backups can contain Wi-Fi credentials, cloud tokens, serial numbers, print history, camera images, and proprietary software. Keep them private and encrypted. Commit only hashes, partition metadata, and intentionally sanitized configuration fragments.

## Current state

Read-only SSH inventory and raw backups are complete for one K1 Max running firmware `1.3.3.46`. GPT edges, both eMMC boot areas, partitions 1 through 9, mount metadata, the kernel command line, and OTA metadata were captured. Every transferred file matches the SHA-256 manifest generated on the printer. No partition write or reboot has been performed.

The large `userdata` partition was not cloned because it contains personal G-code, cloud records, logs, and camera data. Relevant configuration was captured separately with private credentials excluded. RPMB was not captured because it is an authenticated eMMC region rather than a normal restorable partition image.
