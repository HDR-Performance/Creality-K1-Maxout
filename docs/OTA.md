# OTA research

## Goal

Maxout OTA should install independently produced, hash-verified releases without depending on Creality's update servers. It must retain an offline recovery path and must roll back automatically when a new system fails its health checks.

No replacement updater is ready for installation. Current work is limited to read-only discovery and local package analysis.

## Verified observations

The observations below come from the official Creality `1.3.3.5` release artifacts and an executable copied from the owner's K1 Max running `1.3.3.46`.

### Published package containers

- `CR4CU220812S11_1.3.3.5.ingenic` is ZIP-compatible.
- The Ingenic bundle contains a SquashFS root filesystem and X2000 flashing configuration.
- The separate OTA `.img` begins with a 7-Zip signature.
- Standard archive listing reports that the OTA archive header is encrypted.

### Upgrade service interfaces

Static printable strings from the `1.3.3.46` `/usr/bin/upgrade-server` identify:

- `/etc/ota_bin/get_ota_current_version.sh`
- `/etc/ota_bin/get_ota_board_name.sh`
- `/etc/ota_bin/local_ota_update.sh`
- `/usr/data/creality/upgrade`
- `upgrade_info.json`
- `system_version.json`
- `/usr/share/cert/server.key`
- Linux plus three independently reported MCU update fields: `linuxOTA`, `mcu1OTA`, `mcu2OTA`, and `mcu3OTA`
- Per-file MD5 metadata through the `fileMd5` protobuf field and a shell invocation of `md5sum`
- AES CBC encryption/decryption library calls
- A 7-Zip command used for encrypted log export; this confirms password-capable 7-Zip use but does **not** prove the OTA package uses the same password path
- SWD MCU update interfaces under `/sys/devices/platform/swd/`

The service logs an `upgradeCmd` string and invokes the local OTA shell entrypoint for system upgrades. The shell script and its helpers are therefore the next high-value artifacts to capture from the live root filesystem.

### Community-confirmed stock entrypoint

The [Creality Helper Script Wiki rollback guide](https://guilouz.github.io/Creality-Helper-Script-Wiki/firmwares/restore-previous-firmware-k1/) documents invoking the stock updater directly as:

```sh
/etc/ota_bin/local_ota_update.sh /tmp/udisk/sda1/*.img
```

The guide reports progress in the SSH console followed by a power cycle. This independently corroborates the entrypoint recovered from `upgrade-server` strings. It does not yet establish the script's validation, decryption, partition-write, or rollback behavior; Maxout must inspect the script itself before invoking it.

The wiki also documents that normal UI installation discovers a single `.img` placed at the root of a FAT32 or exFAT USB drive. That behavior is useful for compatibility testing but is not a substitute for understanding the package trust boundary.

## Evidence boundaries

Static strings establish that names and command templates exist in a binary. They do not establish which code paths are active, whether a cryptographic check is security-critical, or whether a field is trusted. Those questions require controlled tracing or code-level analysis.

## Proposed Maxout update design

1. Publish a small signed JSON manifest containing model, board, version, artifact hashes, required free space, and compatibility constraints.
2. Download packages into `/usr/data`, never directly over an active system partition.
3. Verify a Maxout release signature and SHA-256 before extraction.
4. Write only an inactive kernel/root filesystem slot.
5. Record a one-boot trial state in a minimal boot-control record.
6. Require Klipper, Moonraker, storage, MCU communication, and thermal-safety health checks before promotion.
7. Roll back automatically when the trial boot fails or the watchdog expires.
8. Keep the official Ingenic USB recovery path documented and testable.

## Next evidence collection

Run `tools/ota_inventory.sh` over pinned SSH and save its output privately. Sanitize device identifiers before committing derived notes. Do not run `local_ota_update.sh`; only collect its text and hash.
