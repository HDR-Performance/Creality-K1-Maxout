# Offline OTA / boot / recovery review — 2026-10-15

## Scope and evidence rules

This is a bounded static audit, **not flash approval or proof of a complete recovery path**. No device access, firmware execution, updater invocation, package extraction with vendor code, or REA session change was performed. Only these new audit deliverables were written. Private partition backups, identity/calibration partitions, keys and credential contents were not inspected.

Paths below are relative to the repository unless prefixed `../work/`. `A` means `dumps/active-1.3.3.46/rootfs`; `B` means `dumps/rootfs-V1.3.5.19`; `O` means `A/etc/ota_bin`. All source line references use the files as inspected. Observations describe code, not observed execution. Bootloader semantics remain unresolved.

Reviewed OTA.md, RECOVERY.md, DEVELOPER_IMAGE.md, ARCHITECTURE.md, research manifests, local inventory/inspection/build/provision scripts and CI; all ten active OTA scripts; selected startup scripts; the two extracted vendor flashing configurations. Compared all ten OTA scripts against B byte-for-byte: **all are identical**, so the cited OTA shell behavior also exists in that extracted release. This does not establish identical proprietary binaries or runtime behavior.

## Principal findings

### F01 — “all streams finish” overstates what success markers prove (high)

`docs/OTA.md:47-48` and `docs/ARCHITECTURE.md:32` describe completed writes followed by selector change. The actual success protocol is weaker:

- `O/local_ota_update.sh:235-251` validates a chunk against one line of an MD5 list and creates its `.ok` marker.
- `O/ota_img_data_provider.sh:135-147` runs `cat $file`, **does not check cat's status**, creates `.done`, and creates the whole-image `.ok` after accumulated input length reaches **or exceeds** the declared size.
- Each writer (`ota_update_kernel.sh`, `ota_update_rootfs_squashfs.sh`, `ota_update_rtos_bin.sh:17-33`) redirects provider stdout to the destination device, checks provider exit/markers, but performs no partition readback/hash or explicit sync.
- Parent polling checks whole-image `.ok` **before** `.failed` (`local_ota_update.sh:483-490,526-533,570-577`), and does not `wait` for the background writer process.

**Static failure-path inference:** an unsuccessful `cat` can be followed by success markers and provider exit 0. This supports a missing error-propagation finding, not a claim that a real printer suffered corruption. Input-consumption markers are not proof of durable, correctly written partitions.

### F02 — selector update failures can still report success (high)

`O/ota_local_method.sh:122-134` returns failure if the selector read fails, but calls `mmc_write_str` and then unconditionally returns 0. `O/ota_utils.sh:258-262` detects redirection failure, yet its result is discarded by that caller. `O/local_ota_update.sh:597-601` ignores `local_set_next_boot_device` status entirely, emits success callback and exits 0. The same pattern occurs in `network_ota_update.sh:574-578`.

There is no selector readback, transactional control record, generation/checksum, trial counter or promotion protocol in these functions. No automatic boot rollback can be inferred from this shell implementation.

### F03 — exact shell-side selector behavior is a prefix test, not active-root detection (high)

`O/ota_utils.sh:267-283` reads the **first 256 bytes** of the GPT-named `ota` partition. Device lookup uses `/proc/partitions` plus parsed `fdisk -l` output (`:195-243`), not fixed partition numbers.

| String returned from selector read | Target names selected by scripts | Next selector written |
| --- | --- | --- |
| Starts with `ota:kernel2` | `kernel`, `rootfs`, `rtos` | `ota:kernel` plus echo newline |
| Any other successfully read value | `kernel2`, `rootfs2`, `rtos2` | `ota:kernel2` plus echo newline |
| Read failure | getter/setter returns 1 | no write in setter; parent still ignores status |

Evidence: `ota_local_method.sh:35-58,62-85,89-112,116-134`; `ota_utils.sh:246-264`. `${str#ota:kernel2}` tests removal of a leading prefix, so a longer string sharing that prefix also selects the first row. There is no check against `/proc/cmdline`, mounted root, an allowed-value enumeration or mutual exclusion with another updater. Corrupt/stale selector state can therefore cause the “inactive” assumption to be false. Actual bootloader parsing is **not** recovered here.

The captured-state partition mapping is prior research, not freshly read private media: `docs/ARCHITECTURE.md:21-30`, `research/manifests/recovery-backup-1.3.3.46.md:16-21`. For that recorded selector the shell would target slot A. A/B selection does not establish either slot is bootable.

### F04 — partial update toggles a shared selector for the whole set (high)

`local_ota_update.sh:385-398` initializes independent kernel/rootfs/RTOS flags; `:408-456` and `:464-592` act only on requested streams. `:597-601` switches the shared selector if **any** flag is set. No requirement ensures all three opposite-slot components form a compatible version set. A rootfs-only update may therefore select pre-existing opposite-slot kernel/RTOS content. This is a compatibility risk, not proof of bootloader coupling beyond the shared selector interface.

### F05 — exact verification is chunk-list MD5; chain naming is not authentication (high)

The local path checks argument existence and `.img` suffix (`local_ota_update.sh:289-304`), copies the archive and calls `ota_file e` (`:310-317`). It does not directly check copy/extractor exit status before attempting to copy extracted configuration (`:326-332`). No shell-side board/model comparison is present in this local entrypoint; `get_ota_board_name.sh:3` merely provides a separate query interface.

It reads `current_version` from package configuration (`:334-340`); compares local version using numeric `-ge` (`:342-355`); requires a copied `ota_v<version>.ok` file, without inspecting its contents (`:357-367`); and parses `ota_update.in` (`:97-184,369-405`). An `ota_version` line is compared when encountered (`:105-114`), but there is no final required-presence check for that field. Image name/size/MD5 must be nonempty for supported image types (`:14-65`), not strictly validated as safe path, positive bounded integer or hexadecimal digest.

For each payload, the manifest `img_md5` seeds the **name** of `ota_md5_<name>.<seed>` and `<name>.0000.<seed>` (`:201-222`). Each chunk's MD5 is compared to the corresponding list line (`:235-248`); its computed digest supplies the next chunk filename suffix (`:265-267`). Neither the seed nor list is independently authenticated in this shell. There is no whole reconstructed-image digest comparison here. Both downloader and provider stop at `total_size >= img_size` (`:269-281`; provider `:141-147`), not exact equality. The destination capacity check truncates to thousands of bytes (`ota_utils.sh:312-328`), so it is not an exact byte-bound check.

The shell layer exposes integrity checks, not a cryptographic authenticity decision. `ota_file`, upgrade-server and bootloader may add checks; no absence-of-authentication conclusion is claimed for them. The encrypted container has not been reopened in this audit.

**Version caveat:** A and B `etc/ota_info:1` contain dotted `1.3.3.46` and `1.3.5.19`, respectively. `local_get_current_version` returns the value verbatim (`ota_local_method.sh:14-17`), while the local/network guard uses integer `-ge` (`local_ota_update.sh:351`; `network_ota_update.sh:331`). These operands are not integer version encodings; an invalid numeric comparison is not an enforced downgrade policy. Exact target BusyBox diagnostics and caller policy were not executed or recovered. Existing `docs/OTA.md:50` should not be read as proving reliable version ordering.

### F06 — A/B root filesystems share writable state and early MCU updates (high)

`A/etc/init.d/rcS:9-11` invokes `A/etc/mount_mmc_ext4_overlay.sh` before normal startup. That script mounts GPT `rootfs_data`, uses common `/overlay/upper` and `/overlay/work`, overlays `/`, then pivots root (`:8-21`). Neither the overlay script nor OTA entrypoint separates that state by slot. `A/etc/init.d/S02mount_mmc_ext4:6` mounts shared `userdata` at `/usr/data`.

A rootfs rollback is consequently not an automatic rollback of upper-layer files, config/schema changes or user data; overlay files can mask newly installed lower files. This directly affects the developer-image provisioning hook and any later release health check.

`A/etc/init.d/S13mcu_update:339-342` runs `auto_update` on startup. Version comparison selects a matching firmware file on **inequality**, invalid version or force (`:93-101`); updates call `mcu_util -u -f` (`:127-142,247-249,276-278,305-307`). Thus booting a rootfs can trigger peripheral firmware changes, even without an explicit Linux OTA RTOS stream. `zero.bin`/RTOS slots must not be equated with all external motion/bed/nozzle MCU firmware. Root-slot rollback is not proven to restore those MCU states.

### F07 — official recovery bundle config is not a ready-to-run matching recovery recipe (high)

`../work/firmware_1.3.3.5/ingenic_extracted/configs/x2000/x2000_mmc0_lpddr3_linux.cfg:63-85` enables U-Boot/kernel/rootfs policies referring to absolute vendor build-machine paths. `:87-117` disables kernel2/rootfs2/ota/sn_mac policies. `:55-58` specifies erase ranges, but `force_erase=0`; `:14` disables readback checking. Configuration presence does not establish which operations a compatible flasher executes or which missing files it resolves.

The bounded local bundle tree contains the two configuration files and `images/rootfs.squashfs`; no U-Boot/SPL or kernel payload was present there. Its offset-oriented layout differs from the recorded live GPT layout (`docs/ARCHITECTURE.md:19-30,49-60`). Do not apply those offsets to this printer or treat archive ownership as proof of an unbrick path. `security_enable=0` in this flashing config (`:35-37`) is not evidence of actual fuse state or bootloader verification behavior. RECOVERY.md correctly leaves tested USB/UART/unbrick gates open (`:10-16`). Its completed backup assertions (`:24-26`) were not independently revalidated against private backup contents here.

### F08 — generated image does not match the checked-in builder's compression setting (high)

Direct 96-byte SquashFS superblock decoding found compression ID **4 (XZ)** in `output/maxout-0.1-dev-rootfs.squashfs`; active and V1.3.5.19 roots use ID **1 (gzip/zlib)**. `tools/build_maxout_image.sh:68` explicitly requests `-comp gzip`. Therefore that output cannot be attributed to the checked-in command unchanged. This does **not** establish XZ is unsupported: target kernel configuration/decompressor compatibility remains unknown.

The builder verifies a base hash (`:36-41`), clones a pinned helper commit (`:51-52`), injects a provisioning call by regex (`:60-64`) and writes a rootfs plus hash (`:68-69`). It does not verify that regex insertion actually occurred, check slot capacity, create a stock OTA package, sign a release, validate image metadata/devices/links, or supply boot-control recovery. `-all-root` normalizes ownership and is not proof that original ownership semantics were retained. The process has a network dependency despite the compatibility build being locally based. It was **not run** in this offline audit.

`docs/DEVELOPER_IMAGE.md:39-46` appropriately keeps metadata/bootability/recovery checks gated. `tests/test_provision.sh:9-30` covers a local provisioning fixture, not boot or OTA. CI (`.github/workflows/validate.yml:15-24`) only compiles Python, checks one inventory script's syntax and rejects firmware files; it does not exercise OTA failure paths or generated images.

## Independently recomputed artifact facts

Hashes below came from local file reads, not copied manifest assertions. Superblock offsets: compression `0x14` (uint16 LE), major version `0x1c`, block size `0x0c` (uint32 LE), bytes-used `0x28` (uint64 LE). These checks do not prove complete filesystem validity.

| Local artifact | Bytes | Fresh integrity result |
| --- | ---: | --- |
| `dumps/CR4CU220812S11_ota_img_V1.3.5.19.img` | 137717018 | SHA-256 `285e98c661c1eab2fe06ff58df31b1e004ef780f5e07254c13066281c7f87c1c` |
| `dumps/xImage-V1.3.5.19` | 4083776 | MD5 `2c6ff292e4ac8dea4c150e3c86d7de6d` |
| `dumps/rootfs-V1.3.5.19.squashfs` | 134684672 | MD5 `5f82899c1f6d89f772f5391d4fdbba30` |
| `dumps/zero-V1.3.5.19.bin` | 514848 | MD5 `f2f9e47eee3f6d8152b6c634398bcd14` |
| `dumps/active-1.3.3.46/rootfs-1.3.3.46.squashfs` | 132882432 | SHA-256 `7d13a32a3e190fb538a7dd90e849b3d883eb946078eff7389b97a8126a636256` |
| `output/maxout-0.1-dev-rootfs.squashfs` | 108023808 | SHA-256 `1181d660f54a346304133a4180c5658babf1e2ad961ea7383dcb0cea4307ec49` |

All three inspected SquashFS files report major 4 and 131072-byte blocks. Bytes-used are respectively 134683753 (V1.3.5.19), 132880183 (active), 108021579 (Maxout). OTA.md:56-63 payload sizes/hashes agree with fresh checks; builder base hash also agrees. Conversely OTA.md:84 still lists active SquashFS capture as future work despite its existing artifact and recovery manifest; kernel/RTOS capture claims remain prior-manifest evidence in this pass.

## Local tool cautions and remaining gates

`tools/firmware_inspect.py:38-59` identifies magic, hashes and selected header fields; it does not validate 7-Zip authentication, SquashFS contents, flash geometry or bootability. `tools/ota_inventory.sh:3` says it does not read raw partition contents, yet `:46-49` invokes fdisk/blkid, which probe block devices. The defensible property is no intentional writes, not no raw reads. It prints sensitive-capable metadata (`:18-27,71-76`) and truncates file display to 240 lines (`:14`), insufficient for the 606-line local updater. Neither inventory script was run.

Machine-readable gaps are in `ota-gaps.json`. Priority remains offline code-level authentication/bootloader analysis under the parent's session ownership; fixture-based failure modeling; provenance and filesystem validation of the generated image; and an explicitly authorized later recovery/thermal validation campaign. **No device experiment is authorized by this report.**
