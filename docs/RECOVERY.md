# Recovery requirements

No experimental image should be flashed until every item in the minimum recovery gate is demonstrated.

## Minimum recovery gate

- [ ] Record the exact board revision and eMMC geometry.
- [ ] Capture and validate the GPT/partition table.
- [ ] Hash each reference partition and store the manifest off-device.
- [ ] Determine whether the inactive root/kernel slots are bootable.
- [ ] Obtain and test the official USB recovery package.
- [ ] Identify serial/UART pads, voltage, pinout, and boot log.
- [ ] Verify an unbrick path that does not depend on the normal root filesystem.
- [ ] Preserve printer-specific calibration data and identifiers separately.
- [ ] Test heater shutdown when Klipper, the host, or the MCU fails.
- [ ] Test watchdog and emergency-stop behavior.

## Backup boundaries

Raw backups can contain Wi-Fi credentials, cloud tokens, serial numbers, print history, camera images, and proprietary software. Keep them private and encrypted. Commit only hashes, partition metadata, and intentionally sanitized configuration fragments.

## Current state

Read-only SSH inventory is complete for one K1 Max running firmware `1.3.3.46`. No partition has been read as a raw image and no write or reboot has been performed.

## Community-documented hard recovery

The [Creality Helper Script Wiki recovery guide](https://guilouz.github.io/Creality-Helper-Script-Wiki/firmwares/firmware-recovery-k1/) documents an out-of-band recovery route for a partially bricked K1-series motherboard:

- Connect a Windows computer to the motherboard's data-capable micro-USB port.
- Enter Ingenic USB boot mode using the motherboard `BOOT` and `RESET` buttons.
- Confirm that Windows detects `Ingenic USB BOOT DEVICE`.
- Load a matching `.ingenic` recovery image with Ingenic USB Cloner Tool.

This is strong evidence that recovery does not require the installed Linux root filesystem. Before Maxout performs any partition write, this procedure still needs to be reproduced on the exact K1 Max board revision with the correct cable, driver, recovery image hash, and physical access plan.
